-- ==============================================================================
-- MiniLMS Migration v013: Grades 3NF / BCNF Remediation
-- ==============================================================================
-- Eliminates the transitive dependency enrollment_id -> final_score -> letter_grade
-- by converting `grades.letter_grade` into a deterministic STORED generated column.
-- Updates `sp_publish_grade` and `sp_correct_published_grade` to omit direct
-- writes to the generated `letter_grade` column.

ALTER TABLE `grades`
    MODIFY COLUMN `letter_grade` VARCHAR(2)
    GENERATED ALWAYS AS (
        CASE
            WHEN `final_score` >= 90 THEN 'A'
            WHEN `final_score` >= 75 THEN 'B'
            WHEN `final_score` >= 60 THEN 'C'
            WHEN `final_score` >= 40 THEN 'D'
            ELSE 'F'
        END
    ) STORED;

DROP PROCEDURE IF EXISTS `sp_publish_grade`;
DELIMITER $$
CREATE PROCEDURE `sp_publish_grade`(IN p_enrollment INT)
BEGIN
 DECLARE avg_pct DECIMAL(6,2);
 DECLARE cnt INT;
 SELECT COUNT(*),ROUND(AVG(a.score/q.max_score*100),2) INTO cnt,avg_pct
 FROM attempts a JOIN quizzes q ON q.quiz_id=a.quiz_id
 WHERE a.enrollment_id=p_enrollment AND a.status='SUBMITTED';
 IF cnt=0 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='No submitted attempts'; END IF;
 INSERT INTO grades(enrollment_id,final_score,published,published_at)
 VALUES(p_enrollment,avg_pct,TRUE,NOW())
 ON DUPLICATE KEY UPDATE published=TRUE,published_at=NOW();
END$$
DELIMITER ;

DROP PROCEDURE IF EXISTS `sp_correct_published_grade`;
DELIMITER $$
CREATE PROCEDURE `sp_correct_published_grade`(IN p_grade INT,IN p_score DECIMAL(6,2),IN p_actor INT,IN p_reason VARCHAR(255))
BEGIN
 DECLARE actor_role VARCHAR(20); DECLARE actor_status VARCHAR(20);
 IF p_reason IS NULL OR LENGTH(TRIM(p_reason))=0 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Reason is required'; END IF;
 SELECT role,status INTO actor_role,actor_status FROM users WHERE user_id=p_actor;
 IF actor_status<>'ACTIVE' OR actor_role NOT IN ('ADMIN','TEACHER') THEN
  SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Unauthorized grade correction'; END IF;
 IF p_score<0 OR p_score>100 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Invalid grade percentage'; END IF;
 SET @grade_actor=p_actor; SET @grade_reason=p_reason; SET @grade_change_approved=1;
 UPDATE grades SET final_score=p_score
 WHERE grade_id=p_grade AND published=1;
 SET @grade_change_approved=NULL; SET @grade_actor=NULL; SET @grade_reason=NULL;
END$$
DELIMITER ;

INSERT IGNORE INTO `schema_versions` (`version_no`, `description`)
VALUES (13, 'Normalize grades table to 3NF/BCNF via deterministic STORED generated letter_grade');
