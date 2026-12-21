# MiniLMS Database Design and Relational Architecture

## 1. Relational Design Principles

The MiniLMS database (`minilms_db`) is engineered on **MySQL 8.0 InnoDB** to support academic operations, transactional integrity, and analytical reporting. The physical schema consists of **30 physical base tables** (29 in BCNF, plus `grades` in 2NF with justified controlled denormalization), backed by declarative constraints, stored routines, database triggers, and workload-specific B-tree indexes.

---

## 2. Authoritative Physical Inventory

| Object Category | Verified Count | Primary Implementation Purpose |
| :--- | :---: | :--- |
| **Base Relational Tables** | **30** | Core academic, LMS, operational, and governance entities |
| **Relational Views** | **14** | Analytical rollups, compatibility views, and privacy masking |
| **Stored Procedures** | **11** | Transactional workflows (`sp_enroll_student_in_offering`, `sp_record_attendance_session`, etc.) |
| **Stored Functions** | **2** | Deterministic computations (`fn_calculate_risk_score`, `fn_letter_grade`) |
| **Database Triggers** | **23** | Automated auditing, seat counters, grade bounds, cross-offering guards |
| **Primary Keys** | **30** | 26 single-column + 4 composite primary keys |
| **Foreign Keys (Declared)** | **41** | Referential integrity (`ON DELETE RESTRICT` / `CASCADE` / `SET NULL`) |
| **Logical Relationships** | **5** | Nullable/legacy ID links validated at service/procedure level |
| **Unique Constraints** | **22** | Uniqueness guarantees (emails, roll numbers, enrollment pairs, session pairs) |
| **CHECK Constraints** | **19** | Domain validations (marks, weightage, capacity, CGPA, dates, semesters) |
| **Custom Performance Indexes** | **19** | B-tree index coverage for high-frequency queries and joins |

---

## 3. All 30 Physical Base Tables

### 3.1 Shared Identity & Role Profiles
- `users`: Common supertype account table (`ADMIN`, `COORDINATOR`, `TEACHER`, `STUDENT`), storing `password_hash` (scrypt/pbkdf2), `status`, and optional `department_id`.
- `students`: 1:1 subtype profile linked via unique `user_id` FK (`roll_no`, `enrollment_no`, `current_semester`, `cgpa`).
- `teachers`: 1:1 subtype profile linked via unique `user_id` FK (`employee_code`, `qualification`, `bio`, `phone_no`).

### 3.2 Academic Structure & Content
- `departments`: Academic departments (`department_code`, `department_name`, `building`, `is_active`).
- `academic_terms`: Academic periods (`term_code`, `term_name`, `start_date`, `end_date`, `is_current`).
- `courses`: Reusable course catalogue (`course_code`, `title`, `status`, `credits`, optional `department_id`).
- `course_offerings`: Term-specific course sections (`course_id`, `term_id`, `section_name`, `max_capacity`, `enrolled_count`, `status`).
- `course_instructors`: M:N faculty-to-course/offering assignments (`PK(course_id, teacher_id)`).
- `modules`: Ordered learning modules within a course (`PK module_id`, `FK course_id`).
- `lessons`: Instructional units within a module (`PK lesson_id`, `FK module_id`).
- `lesson_prerequisites`: Recursive M:N dependency table (`PK(lesson_id, prerequisite_lesson_id)`).

### 3.3 Enrollment, Progress & Attendance
- `enrollments`: Student registrations (`enrollment_id`, `student_id`, `course_id`, `offering_id`, `status`, generated `active_course_id`, `total_attendance_pct`).
- `lesson_progress`: Dependent associative table tracking lesson completions (`PK(enrollment_id, lesson_id)`).
- `completions`: Dependent completion state per enrollment (`PK/FK enrollment_id`).
- `certificates`: Optional issued certificates (`certificate_id`, `FK/UK enrollment_id`, `certificate_code`).
- `attendance_sessions`: Scheduled class sessions (`session_id`, `offering_id`, `teacher_id`, `session_date`).
- `attendance_records`: Weak/dependent entity recording per-session attendance (`PK(session_id, enrollment_id)`).

### 3.4 Coursework, Quizzes & Grading
- `assignments`: Coursework definitions (`assignment_id`, `offering_id`, `max_marks`, `weightage_pct`, `created_by`).
- `submissions`: Student coursework submissions (`submission_id`, `assignment_id`, `enrollment_id`, `marks_obtained`, `status`).
- `quizzes`: Lesson-linked assessments (`quiz_id`, `lesson_id`, `max_score`, `allowed_attempts`).
- `quiz_questions`: Questions belonging to a quiz (`question_id`, `quiz_id`, `points`).
- `quiz_options`: Answer choices belonging to a question (`option_id`, `question_id`, `is_correct`).
- `attempts`: Student quiz attempts (`attempt_id`, `quiz_id`, `enrollment_id`, `attempt_no`, `score`).
- `attempt_answers`: Individual question responses (`answer_id`, `attempt_id`, `question_id`, `selected_option_id`).
- `grades`: Final enrollment grades (`grade_id`, `FK/UK enrollment_id`, `final_score`, `letter_grade`, `published`, optional `submission_id`).
- `grade_change_history`: Immutable log of grade edits (`change_id`, `grade_id`, `changed_by`, `old_score`, `new_score`, `reason`).

### 3.5 Governance, Risk Analytics & DevOps
- `announcements`: Global or offering-specific notices (`announcement_id`, `offering_id`, `author_id`).
- `academic_risks`: Explainable Early Warning System assessments (`risk_id`, `student_id`, `offering_id`, `risk_score`, `risk_classification`, `review_status`, `reviewer_id`, `rule_version`).
- `audit_logs`: Append-only security & mutation audit trail (`audit_id`, `entity_name`, `entity_id`, `action_type`, `performed_by`).
- `schema_versions`: Standalone DevOps migration ledger (`version_no`, `description`, `applied_at`).

---

## 4. Normalization Status (BCNF & Controlled Denormalization)

**29 of 30 base tables** satisfy **Boyce-Codd Normal Form (BCNF)** (and 3NF).

### Exception Case Study: `grades` (2NF with Justified Controlled Denormalization)
- **Attributes:** `grade_id` (PK), `enrollment_id` (UK/FK), `final_score`, `letter_grade`, `published`, `published_at`, `updated_at`, `submission_id`, `feedback`.
- **Functional Dependencies:** Under a fixed grading scale (`fn_letter_grade`), `enrollment_id → final_score` and `final_score → letter_grade`. Since `final_score` is not a superkey, storing `letter_grade` alongside `final_score` introduces a transitive dependency (`2NF`, failing `3NF`/`BCNF`).
- **Justification:** Retained intentionally as a **controlled denormalization** so published historical transcripts preserve the exact `letter_grade` awarded at publication time even if future institutional grading thresholds change. Consistency is enforced by `sp_publish_grade`, `sp_correct_published_grade`, and `fn_letter_grade`.

---

## 5. Relational Views (14)

- **Analytical Rollups:** `v_student_academic_summary`, `v_course_offering_summary`, `v_department_performance`, `v_faculty_workload`, `v_course_enrollments`, `v_course_completion`, `v_quiz_performance`, `v_student_courses`, `v_student_grades`, `v_academic_risk_summary`.
- **Compatibility Views:** `faculty`, `faculty_allocations`.
- **Privacy Masking Views:** `v_student_public_directory` (masks contact emails), `v_audit_summary_masked` (masks actor emails and truncates details).

---

## 6. Stored Programs & Database Triggers

- **Stored Procedures (11):** `sp_enroll`, `sp_enroll_student_in_offering`, `sp_record_attendance_session`, `sp_grade_assignment_submission`, `sp_calculate_student_gpa`, `sp_publish_grade`, `sp_correct_published_grade`, `sp_start_attempt`, `sp_submit_attempt`, `sp_update_completion`, `sp_assess_student_academic_risk`.
- **Stored Functions (2):** `fn_calculate_risk_score`, `fn_letter_grade`.
- **Database Triggers (23):** Enforce audit log immutability (`trg_audit_logs_immutable`, `trg_audit_logs_no_delete`), seat counters (`trg_enrollment_seat_increment`, `trg_enrollment_seat_decrement`), cross-offering consistency (`trg_att_offering_validate`, `trg_submission_offering_validate`), attendance recalculation, grade bounds/history, and quiz attempt validation.
