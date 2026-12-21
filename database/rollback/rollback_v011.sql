-- ==============================================================================
-- MiniLMS Rollback v011: Intelligent Academic Early Warning Engine
-- WARNING: Dropping academic_risks removes stored risk evaluations and review notes.
-- ==============================================================================

SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0;

DROP VIEW IF EXISTS `v_academic_risk_summary`;
DROP PROCEDURE IF EXISTS `sp_assess_student_academic_risk`;
DROP FUNCTION IF EXISTS `fn_calculate_risk_score`;
DROP TABLE IF EXISTS `academic_risks`;

DELETE FROM `schema_versions` WHERE `version_no` = 11;

SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS;
