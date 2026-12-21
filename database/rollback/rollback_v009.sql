-- ==============================================================================
-- MiniLMS Rollback v009: Integrity Constraints and Triggers
-- Non-destructive to row data; removes CHECK constraints and triggers added in v009.
-- ==============================================================================

SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0;

DROP TRIGGER IF EXISTS `trg_audit_logs_no_delete`;
DROP TRIGGER IF EXISTS `trg_audit_logs_immutable`;
DROP TRIGGER IF EXISTS `trg_update_attendance_pct_after_update`;
DROP TRIGGER IF EXISTS `trg_update_attendance_pct_after_insert`;
DROP TRIGGER IF EXISTS `trg_enrollment_seat_decrement`;
DROP TRIGGER IF EXISTS `trg_enrollment_seat_increment`;
DROP TRIGGER IF EXISTS `trg_submission_offering_validate`;
DROP TRIGGER IF EXISTS `trg_att_offering_validate`;
DROP TRIGGER IF EXISTS `trg_grade_bounds_check`;

ALTER TABLE `enrollments` DROP CHECK `chk_enrollment_att_pct`;
ALTER TABLE `grades` DROP CHECK `chk_grade_final_score`;
ALTER TABLE `assignments`
  DROP CHECK `chk_assignment_weightage`,
  DROP CHECK `chk_assignment_marks`;
ALTER TABLE `academic_terms` DROP CHECK `chk_term_dates`;
ALTER TABLE `course_offerings`
  DROP CHECK `chk_offering_enrolled`,
  DROP CHECK `chk_offering_capacity`;
ALTER TABLE `courses` DROP CHECK `chk_course_credits`;
ALTER TABLE `students`
  DROP CHECK `chk_student_semester`,
  DROP CHECK `chk_student_cgpa`;

DELETE FROM `schema_versions` WHERE `version_no` = 9;

SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS;
