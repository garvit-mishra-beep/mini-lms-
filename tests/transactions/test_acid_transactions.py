"""Automated Test Suite for Phase 7: Transactions, ACID Properties, and TCL.
Tests:
  - TX-01: Course Enrollment Atomic Execution & Constraints
  - TX-02: Attendance Session & Trigger Percentages
  - TX-03: Assignment Grading, Evaluation Status & Bounds
  - ACID: Atomicity, Consistency, Isolation, Durability
  - TCL: SAVEPOINT and Partial Rollback
"""
import pytest
import pymysql
from app.db import get_connection

def test_tx01_enrollment_success_and_conflict():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            student_id = 12
            offering_id = 1 # Course 3 (PUBLISHED)

            # Clean up test student enrollment if present (clean completions first)
            cur.execute("""
                DELETE FROM completions 
                WHERE enrollment_id IN (
                    SELECT enrollment_id FROM enrollments 
                    WHERE student_id = %s AND offering_id = %s
                )
            """, (student_id, offering_id))
            cur.execute("DELETE FROM enrollments WHERE student_id = %s AND offering_id = %s", (student_id, offering_id))
            cur.execute("""
                UPDATE course_offerings 
                SET status = 'OPEN', max_capacity = 10, enrolled_count = (SELECT COUNT(*) FROM enrollments WHERE offering_id = %s AND status = 'ENROLLED') 
                WHERE offering_id = %s
            """, (offering_id, offering_id))
            conn.commit()

            # First enrollment must succeed
            cur.execute("CALL sp_enroll_student_in_offering(%s, %s, @out_id, @out_msg)", (student_id, offering_id))
            cur.execute("SELECT @out_id AS eid, @out_msg AS msg")
            r1 = cur.fetchone()
            assert r1['eid'] > 0, f"Enrollment failed with msg: {r1['msg']}"
            assert 'SUCCESS' in r1['msg']

            # Duplicate enrollment must conflict
            cur.execute("CALL sp_enroll_student_in_offering(%s, %s, @out_id, @out_msg)", (student_id, offering_id))
            cur.execute("SELECT @out_id AS eid, @out_msg AS msg")
            r2 = cur.fetchone()
            assert r2['eid'] == 0
            assert 'CONFLICT' in r2['msg']

            # Post-test cleanup (delete completions first, then enrollments)
            cur.execute("""
                DELETE FROM completions 
                WHERE enrollment_id IN (
                    SELECT enrollment_id FROM enrollments 
                    WHERE student_id = %s AND offering_id = %s
                )
            """, (student_id, offering_id))
            cur.execute("DELETE FROM enrollments WHERE student_id = %s AND offering_id = %s", (student_id, offering_id))
            cur.execute("""
                UPDATE course_offerings 
                SET status = 'OPEN', max_capacity = 10, enrolled_count = (SELECT COUNT(*) FROM enrollments WHERE offering_id = %s AND status = 'ENROLLED') 
                WHERE offering_id = %s
            """, (offering_id, offering_id))
            conn.commit()
    finally:
        conn.close()

def test_tx02_bulk_attendance_atomic_calculation():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # Find an active enrollment with a valid offering_id
            cur.execute("SELECT enrollment_id, offering_id FROM enrollments WHERE status = 'ACTIVE' AND offering_id IS NOT NULL LIMIT 1")
            enr = cur.fetchone()
            enr_id = enr['enrollment_id']
            off_id = enr['offering_id']

            # Create session for the matching offering
            cur.execute("""
                INSERT INTO attendance_sessions (offering_id, teacher_id, session_date, topic_covered) 
                VALUES (%s, 1, '2026-11-25', 'ACID Testing Lecture')
            """, (off_id,))
            sess_id = conn.insert_id()

            # Record attendance for enrollment
            cur.execute("INSERT INTO attendance_records (session_id, enrollment_id, status) VALUES (%s, %s, 'PRESENT')", (sess_id, enr_id))
            conn.commit()

            # Verify total_attendance_pct is populated and between 0 and 100
            cur.execute("SELECT total_attendance_pct FROM enrollments WHERE enrollment_id = %s", (enr_id,))
            pct = cur.fetchone()['total_attendance_pct']
            assert pct is not None
            assert 0.0 <= float(pct) <= 100.0

            # Clean up
            cur.execute("DELETE FROM attendance_records WHERE session_id = %s", (sess_id,))
            cur.execute("DELETE FROM attendance_sessions WHERE session_id = %s", (sess_id,))
            conn.commit()
    finally:
        conn.close()

def test_tx03_grading_bounds_and_evaluation():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT submission_id, assignment_id FROM submissions LIMIT 1")
            sub = cur.fetchone()
            sub_id = sub['submission_id']

            cur.execute("SELECT max_marks FROM assignments WHERE assignment_id = %s", (sub['assignment_id'],))
            max_marks = float(cur.fetchone()['max_marks'])

            # 1. Test out-of-bounds marks rejection
            cur.execute("CALL sp_grade_assignment_submission(%s, %s, 'Too high', 1, @out_msg)", (sub_id, max_marks + 50.0))
            cur.execute("SELECT @out_msg AS msg")
            out_err = cur.fetchone()['msg']
            assert 'ERROR' in out_err or 'exceeds' in out_err.lower()

            # 2. Test valid grading
            cur.execute("CALL sp_grade_assignment_submission(%s, %s, 'Valid Automated Grade', 1, @out_msg)", (sub_id, max_marks - 5.0))
            cur.execute("SELECT @out_msg AS msg")
            out_ok = cur.fetchone()['msg']
            assert 'SUCCESS' in out_ok

            cur.execute("SELECT status, marks_obtained FROM submissions WHERE submission_id = %s", (sub_id,))
            evaluated_sub = cur.fetchone()
            assert evaluated_sub['status'] == 'EVALUATED'
            assert float(evaluated_sub['marks_obtained']) == max_marks - 5.0
    finally:
        conn.close()

def test_acid_atomicity_rollback():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS c FROM announcements")
            count_before = cur.fetchone()['c']

            conn.begin()
            try:
                cur.execute("INSERT INTO announcements (offering_id, author_id, title, content) VALUES (1, 1, 'Temp', 'Body')")
                # Intentional FK error
                cur.execute("INSERT INTO announcements (offering_id, author_id, title, content) VALUES (999999, 1, 'Err', 'Body')")
                conn.commit()
            except Exception:
                conn.rollback()

            cur.execute("SELECT COUNT(*) AS c FROM announcements")
            count_after = cur.fetchone()['c']
            assert count_before == count_after
    finally:
        conn.close()

def test_acid_consistency_check_constraint():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            with pytest.raises(pymysql.MySQLError):
                # Violates chk_assignment_marks
                cur.execute("INSERT INTO assignments (offering_id, title, max_marks, weightage_pct, created_by) VALUES (1, 'Negative Marks', -10.0, 10.0, 1)")
                conn.commit()
    finally:
        conn.close()

def test_tcl_savepoint_and_partial_rollback():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            conn.begin()
            cur.execute("INSERT INTO announcements (offering_id, author_id, title, content) VALUES (1, 1, 'TCL Test 1', 'Content 1')")
            id1 = conn.insert_id()

            cur.execute("SAVEPOINT sp_test")

            cur.execute("INSERT INTO announcements (offering_id, author_id, title, content) VALUES (1, 1, 'TCL Test 2', 'Content 2')")
            id2 = conn.insert_id()

            # Rollback to savepoint: id2 should be undone, id1 preserved
            cur.execute("ROLLBACK TO SAVEPOINT sp_test")
            conn.commit()

            cur.execute("SELECT announcement_id FROM announcements WHERE announcement_id = %s", (id2,))
            assert cur.fetchone() is None

            cur.execute("SELECT announcement_id FROM announcements WHERE announcement_id = %s", (id1,))
            assert cur.fetchone() is not None

            # Clean up
            cur.execute("DELETE FROM announcements WHERE announcement_id = %s", (id1,))
            conn.commit()
    finally:
        conn.close()
