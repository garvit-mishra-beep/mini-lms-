"""Phase 4 Database Implementation Tests.
Validates:
1. MySQL 8.0 CHECK constraints on domain values.
2. Business integrity triggers (grade ceilings, cross-course isolation, counter sync, audit immutability).
3. Stored procedures (sp_enroll_student_in_offering, sp_record_attendance_session, sp_grade_assignment_submission, sp_calculate_student_gpa).
4. Analytical and compatibility views.
"""
import unittest
from decimal import Decimal
import pymysql
import app.db as db

class Phase4DatabaseTestCase(unittest.TestCase):

    def setUp(self):
        # Fetch an existing test student, course, and offering
        self.student = db.fetch_one("SELECT student_id, user_id FROM students LIMIT 1")
        self.course = db.fetch_one("SELECT course_id, department_id FROM courses LIMIT 1")
        self.teacher = db.fetch_one("SELECT teacher_id, user_id FROM teachers LIMIT 1")
        self.offering = db.fetch_one("SELECT offering_id, course_id, term_id FROM course_offerings LIMIT 1")
        self.term = db.fetch_one("SELECT term_id FROM academic_terms LIMIT 1")

    # ==========================================
    # 1. CHECK CONSTRAINTS TESTS
    # ==========================================

    def test_chk_student_cgpa_bounds(self):
        """Verify student CGPA cannot exceed 10.00 or be negative."""
        with self.assertRaises(pymysql.MySQLError) as ctx:
            db.execute_query("UPDATE students SET cgpa = 11.50 WHERE student_id = %s", (self.student['student_id'],))
        self.assertIn("chk_student_cgpa", str(ctx.exception).lower())

        with self.assertRaises(pymysql.MySQLError) as ctx:
            db.execute_query("UPDATE students SET cgpa = -1.00 WHERE student_id = %s", (self.student['student_id'],))
        self.assertIn("chk_student_cgpa", str(ctx.exception).lower())

    def test_chk_course_credits_bounds(self):
        """Verify course credits must be between 1.0 and 10.0."""
        with self.assertRaises(pymysql.MySQLError) as ctx:
            db.execute_query("UPDATE courses SET credits = 0.5 WHERE course_id = %s", (self.course['course_id'],))
        self.assertIn("chk_course_credits", str(ctx.exception).lower())

        with self.assertRaises(pymysql.MySQLError) as ctx:
            db.execute_query("UPDATE courses SET credits = 15.0 WHERE course_id = %s", (self.course['course_id'],))
        self.assertIn("chk_course_credits", str(ctx.exception).lower())

    def test_chk_term_dates_validity(self):
        """Verify academic term end_date cannot precede start_date."""
        with self.assertRaises(pymysql.MySQLError) as ctx:
            db.execute_query("""
                INSERT INTO academic_terms (term_code, term_name, start_date, end_date, is_current)
                VALUES ('TEST-TERM-ERR', 'Invalid Term Dates', '2025-06-01', '2025-01-01', 0)
            """)
        self.assertIn("chk_term_dates", str(ctx.exception).lower())

    def test_chk_assignment_marks_positive(self):
        """Verify assignment max marks must be strictly positive and <= 500."""
        with self.assertRaises(pymysql.MySQLError) as ctx:
            db.execute_query("""
                INSERT INTO assignments (offering_id, title, max_marks, weightage_pct, due_date, created_by)
                VALUES (%s, 'Zero Mark Assignment', 0.00, 10.00, '2025-12-31 23:59:59', %s)
            """, (self.offering['offering_id'], self.teacher['teacher_id']))
        self.assertIn("chk_assignment_marks", str(ctx.exception).lower())

    # ==========================================
    # 2. TRIGGER INTEGRITY TESTS
    # ==========================================

    def test_trg_grade_bounds_check(self):
        """Verify grade score cannot exceed assignment max_marks."""
        # Find an evaluated submission linked to an assignment
        sub = db.fetch_one("""
            SELECT s.submission_id, s.assignment_id, s.enrollment_id, a.max_marks
            FROM submissions s
            JOIN assignments a ON s.assignment_id = a.assignment_id
            LIMIT 1
        """)
        if sub:
            excessive_score = float(sub['max_marks']) + 25.0
            with self.assertRaises(pymysql.MySQLError) as ctx:
                db.execute_query("""
                    INSERT INTO grades (enrollment_id, submission_id, final_score, published)
                    VALUES (%s, %s, %s, 1)
                """, (sub['enrollment_id'], sub['submission_id'], excessive_score))
            self.assertIn("Awarded marks cannot exceed assignment maximum marks ceiling", str(ctx.exception))

    def test_trg_att_offering_cross_contamination(self):
        """Verify cross-offering attendance record is rejected."""
        # Create a test session in offering 1 and get an enrollment from offering 3 or 4
        offering1 = db.fetch_one("SELECT offering_id FROM course_offerings ORDER BY offering_id ASC LIMIT 1")
        offering_other = db.fetch_one("SELECT offering_id FROM course_offerings WHERE offering_id <> %s LIMIT 1", (offering1['offering_id'],))
        
        # Enrollment in offering_other
        enr_other = db.fetch_one("SELECT enrollment_id FROM enrollments WHERE offering_id = %s LIMIT 1", (offering_other['offering_id'],))
        # Session in offering1
        sess1 = db.fetch_one("SELECT session_id FROM attendance_sessions WHERE offering_id = %s LIMIT 1", (offering1['offering_id'],))

        if enr_other and sess1:
            with self.assertRaises(pymysql.MySQLError) as ctx:
                db.execute_query("""
                    INSERT INTO attendance_records (session_id, enrollment_id, status)
                    VALUES (%s, %s, 'PRESENT')
                """, (sess1['session_id'], enr_other['enrollment_id']))
            self.assertIn("Cross-course data contamination", str(ctx.exception))

    def test_trg_submission_offering_cross_contamination(self):
        """Verify student cannot submit coursework to an assignment of a different offering."""
        assign1 = db.fetch_one("SELECT assignment_id, offering_id FROM assignments LIMIT 1")
        if assign1:
            # Find an enrollment in a different offering
            enr_mismatch = db.fetch_one("""
                SELECT enrollment_id FROM enrollments 
                WHERE offering_id <> %s LIMIT 1
            """, (assign1['offering_id'],))
            if enr_mismatch:
                with self.assertRaises(pymysql.MySQLError) as ctx:
                    db.execute_query("""
                        INSERT INTO submissions (assignment_id, enrollment_id, submission_text, status)
                        VALUES (%s, %s, 'Malicious Cross-Course Submission', 'SUBMITTED')
                    """, (assign1['assignment_id'], enr_mismatch['enrollment_id']))
                self.assertIn("Cross-course data contamination", str(ctx.exception))

    def test_trg_enrollment_seat_counters(self):
        """Verify single counter ownership: enrolled_count updates accurately on insert and cancellation."""
        offering_id = self.offering['offering_id']
        count_before = db.scalar("SELECT enrolled_count FROM course_offerings WHERE offering_id = %s", (offering_id,))

        # Find or create a temporary student not currently in this course
        course_id = self.offering['course_id']
        test_student = db.fetch_one("""
            SELECT s.student_id FROM students s
            WHERE s.student_id NOT IN (
                SELECT student_id FROM enrollments WHERE course_id = %s
            ) LIMIT 1
        """, (course_id,))

        if test_student:
            res = db.execute_query("""
                INSERT INTO enrollments (student_id, course_id, offering_id, status, total_attendance_pct)
                VALUES (%s, %s, %s, 'ACTIVE', 100.00)
            """, (test_student['student_id'], course_id, offering_id))
            new_enr_id = res[1]

            count_after_insert = db.scalar("SELECT enrolled_count FROM course_offerings WHERE offering_id = %s", (offering_id,))
            self.assertEqual(count_after_insert, count_before + 1)

            # Update to CANCELLED
            db.execute_query("UPDATE enrollments SET status = 'CANCELLED' WHERE enrollment_id = %s", (new_enr_id,))
            count_after_cancel = db.scalar("SELECT enrolled_count FROM course_offerings WHERE offering_id = %s", (offering_id,))
            self.assertEqual(count_after_cancel, count_before)

            # Cleanup test enrollment
            db.execute_query("DELETE FROM enrollments WHERE enrollment_id = %s", (new_enr_id,))

    def test_trg_audit_logs_immutability(self):
        """Verify audit_logs records are strictly append-only (cannot be updated or deleted)."""
        # Insert a dummy audit log via runtime connection
        res = db.execute_query("""
            INSERT INTO audit_logs (entity_name, entity_id, action_type, performed_by, details)
            VALUES ('test_table', 9999, 'TEST_ACTION', 1, 'Initial audit log entry')
        """)
        log_id = res[1]

        # Test trigger immutability via privileged connection (runtime role is already blocked at privilege level 1142)
        import os
        admin_conn = pymysql.connect(
            host=db.Config.DB_HOST,
            port=db.Config.DB_PORT,
            user=os.getenv('DB_ADMIN_USER', db.Config.DB_USER),
            password=os.getenv('DB_ADMIN_PASSWORD', db.Config.DB_PASSWORD),
            database=db.Config.DB_NAME,
            autocommit=True
        )
        try:
            with admin_conn.cursor() as cur:
                # Attempt UPDATE -> must fail at trigger
                with self.assertRaises(pymysql.MySQLError) as ctx:
                    cur.execute("UPDATE audit_logs SET details = 'Tampered log' WHERE audit_id = %s", (log_id,))
                self.assertIn("Security Violation: Audit log records are immutable and cannot be updated", str(ctx.exception))

                # Attempt DELETE -> must fail at trigger
                with self.assertRaises(pymysql.MySQLError) as ctx:
                    cur.execute("DELETE FROM audit_logs WHERE audit_id = %s", (log_id,))
                self.assertIn("Security Violation: Audit log records cannot be deleted", str(ctx.exception))
        finally:
            admin_conn.close()

    # ==========================================
    # 3. STORED PROCEDURES TESTS
    # ==========================================

    def test_sp_record_attendance_session(self):
        """Verify sp_record_attendance_session creates lecture session atomically."""
        conn = db.get_connection()
        try:
            with conn.cursor() as cur:
                cur.callproc('sp_record_attendance_session', (
                    self.offering['offering_id'],
                    self.teacher['teacher_id'],
                    '2024-12-01',
                    'Automated Test Lecture on Stored Procedures',
                    0
                ))
                cur.execute("SELECT @_sp_record_attendance_session_4;")
                row = cur.fetchone()
                sess_id = list(row.values())[0] if isinstance(row, dict) else row[0]
                self.assertIsNotNone(sess_id)
                self.assertGreater(sess_id, 0)
                # Cleanup
                cur.execute("DELETE FROM attendance_sessions WHERE session_id = %s;", (sess_id,))
            conn.commit()
        finally:
            conn.close()

    def test_sp_grade_assignment_submission(self):
        """Verify sp_grade_assignment_submission evaluates coursework within bounds."""
        sub = db.fetch_one("SELECT submission_id, assignment_id FROM submissions LIMIT 1")
        if sub:
            assign = db.fetch_one("SELECT max_marks FROM assignments WHERE assignment_id = %s", (sub['assignment_id'],))
            conn = db.get_connection()
            try:
                with conn.cursor() as cur:
                    # Valid grade
                    cur.callproc('sp_grade_assignment_submission', (
                        sub['submission_id'],
                        Decimal('85.00'),
                        'Good work demonstrated in relational design.',
                        self.teacher['teacher_id'],
                        ''
                    ))
                    cur.execute("SELECT @_sp_grade_assignment_submission_4;")
                    row = cur.fetchone()
                    msg = list(row.values())[0] if isinstance(row, dict) else row[0]
                    self.assertIn("SUCCESS", msg)

                    # Out of bounds grade
                    excessive = Decimal(str(assign['max_marks'])) + Decimal('50.00')
                    cur.callproc('sp_grade_assignment_submission', (
                        sub['submission_id'],
                        excessive,
                        'Excessive grade attempt',
                        self.teacher['teacher_id'],
                        ''
                    ))
                    cur.execute("SELECT @_sp_grade_assignment_submission_4;")
                    row = cur.fetchone()
                    err_msg = list(row.values())[0] if isinstance(row, dict) else row[0]
                    self.assertIn("ERROR: Marks out of permissible assignment bounds", err_msg)
            finally:
                conn.close()

    def test_sp_calculate_student_gpa(self):
        """Verify sp_calculate_student_gpa calculates and updates CGPA accurately."""
        conn = db.get_connection()
        try:
            with conn.cursor() as cur:
                cur.callproc('sp_calculate_student_gpa', (self.student['student_id'], Decimal('0.00')))
                cur.execute("SELECT @_sp_calculate_student_gpa_1;")
                row = cur.fetchone()
                cgpa = list(row.values())[0] if isinstance(row, dict) else row[0]
                self.assertIsNotNone(cgpa)
                self.assertGreaterEqual(float(cgpa), 0.0)
                self.assertLessEqual(float(cgpa), 10.0)
        finally:
            conn.close()

    # ==========================================
    # 4. ANALYTICAL VIEWS TESTS
    # ==========================================

    def test_analytical_views_queryable(self):
        """Verify analytical and compatibility views exist and return valid schemas."""
        views = [
            'v_student_academic_summary',
            'v_course_offering_summary',
            'v_department_performance',
            'v_faculty_workload',
            'faculty',
            'faculty_allocations'
        ]
        for v in views:
            res = db.fetch_all(f"SELECT * FROM `{v}` LIMIT 5")
            self.assertIsInstance(res, list, f"View {v} failed to return a list")
            print(f"[OK] View `{v}` verified ({len(res)} sample rows)")

if __name__ == '__main__':
    unittest.main()
