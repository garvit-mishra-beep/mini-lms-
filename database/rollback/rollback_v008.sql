-- ==============================================================================
-- MiniLMS Rollback v008: Core Academic Enhancements
-- WARNING: Destructive to v008 tables (announcements, submissions, assignments,
--          attendance_records, attendance_sessions, course_offerings,
--          academic_terms, departments). Always take a verified backup before running.
-- ==============================================================================

SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0;

DROP TABLE IF EXISTS `announcements`;
DROP TABLE IF EXISTS `submissions`;
DROP TABLE IF EXISTS `assignments`;
DROP TABLE IF EXISTS `attendance_records`;
DROP TABLE IF EXISTS `attendance_sessions`;
DROP TABLE IF EXISTS `course_offerings`;
DROP TABLE IF EXISTS `academic_terms`;
DROP TABLE IF EXISTS `departments`;

DELETE FROM `schema_versions` WHERE `version_no` = 8;

SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS;
