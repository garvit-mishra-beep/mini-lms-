-- ==============================================================================
-- MiniLMS Rollback v010: Analytical Views and Stored Programs
-- Non-destructive to row data; drops views and procedures introduced in v010.
-- ==============================================================================

DROP PROCEDURE IF EXISTS `sp_calculate_student_gpa`;
DROP PROCEDURE IF EXISTS `sp_grade_assignment_submission`;
DROP PROCEDURE IF EXISTS `sp_record_attendance_session`;
DROP PROCEDURE IF EXISTS `sp_enroll_student_in_offering`;

DROP VIEW IF EXISTS `v_faculty_workload`;
DROP VIEW IF EXISTS `v_department_performance`;
DROP VIEW IF EXISTS `v_course_offering_summary`;
DROP VIEW IF EXISTS `v_student_academic_summary`;
DROP VIEW IF EXISTS `faculty_allocations`;
DROP VIEW IF EXISTS `faculty`;

DELETE FROM `schema_versions` WHERE `version_no` = 10;
