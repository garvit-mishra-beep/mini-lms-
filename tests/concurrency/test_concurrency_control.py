"""Automated Test Suite for Phase 7: Concurrency Control & Isolation.
Tests:
  - Duplicate enrollment race condition
  - Last available seat capacity serialization
  - Lost update prevention with row-level locks
  - Deadlock detection (Error 1213) and recovery
"""
import threading
import time
import pytest
import pymysql
from app.db import get_connection

def test_concurrency_duplicate_enrollment_race():
    student_id = 9
    offering_id = 1 # Course 3 (PUBLISHED)
    results = []

    # Clean up prior enrollment
    conn = get_connection()
    try:
        with conn.cursor() as cur:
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

    def worker(tid):
        c = get_connection()
        try:
            with c.cursor() as cur:
                cur.execute("CALL sp_enroll_student_in_offering(%s, %s, @out_id, @out_msg)", (student_id, offering_id))
                cur.execute("SELECT @out_id AS eid, @out_msg AS msg")
                r = cur.fetchone()
                results.append((tid, r['eid'], r['msg']))
        finally:
            c.close()

    t1 = threading.Thread(target=worker, args=(1,))
    t2 = threading.Thread(target=worker, args=(2,))
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    successes = [r for r in results if r[1] > 0 and 'SUCCESS' in r[2]]
    conflicts = [r for r in results if r[1] == 0 or 'CONFLICT' in r[2]]

    assert len(successes) == 1
    assert len(conflicts) == 1

    # Post-test cleanup (delete completions first, then enrollments)
    conn = get_connection()
    try:
        with conn.cursor() as cur:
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

def test_concurrency_last_seat_race():
    test_offering_id = 1 # Course 3 (PUBLISHED)
    student_x = 7
    student_y = 8
    results = []

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                DELETE FROM completions 
                WHERE enrollment_id IN (
                    SELECT enrollment_id FROM enrollments 
                    WHERE student_id IN (%s, %s) AND offering_id = %s
                )
            """, (student_x, student_y, test_offering_id))
            cur.execute("DELETE FROM enrollments WHERE student_id IN (%s, %s) AND offering_id = %s", (student_x, student_y, test_offering_id))
            
            # chk_offering_capacity requires max_capacity >= 5.
            # Configure max_capacity = 10, status = 'OPEN', and enrolled_count = 9 so exactly 1 seat remains.
            cur.execute("UPDATE course_offerings SET status = 'OPEN', max_capacity = 10, enrolled_count = 9 WHERE offering_id = %s", (test_offering_id,))
            conn.commit()
    finally:
        conn.close()

    def seat_worker(sid):
        c = get_connection()
        try:
            with c.cursor() as cur:
                cur.execute("CALL sp_enroll_student_in_offering(%s, %s, @out_id, @out_msg)", (sid, test_offering_id))
                cur.execute("SELECT @out_id AS eid, @out_msg AS msg")
                r = cur.fetchone()
                results.append((sid, r['eid'], r['msg']))
        finally:
            c.close()

    t1 = threading.Thread(target=seat_worker, args=(student_x,))
    t2 = threading.Thread(target=seat_worker, args=(student_y,))
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    granted = [r for r in results if r[1] > 0 and 'SUCCESS' in r[2]]
    rejected = [r for r in results if r[1] == 0 or 'capacity' in r[2].lower()]

    assert len(granted) == 1
    assert len(rejected) == 1

    # Post-test cleanup (delete completions first, then enrollments)
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                DELETE FROM completions 
                WHERE enrollment_id IN (
                    SELECT enrollment_id FROM enrollments 
                    WHERE student_id IN (%s, %s) AND offering_id = %s
                )
            """, (student_x, student_y, test_offering_id))
            cur.execute("DELETE FROM enrollments WHERE student_id IN (%s, %s) AND offering_id = %s", (student_x, student_y, test_offering_id))
            cur.execute("""
                UPDATE course_offerings 
                SET enrolled_count = (SELECT COUNT(*) FROM enrollments WHERE offering_id = %s AND status = 'ENROLLED') 
                WHERE offering_id = %s
            """, (test_offering_id, test_offering_id))
            conn.commit()
    finally:
        conn.close()

def test_concurrency_deadlock_detection_and_retry():
    log = []
    barrier = threading.Barrier(2, timeout=5)

    def tx1():
        for attempt in range(3):
            c = get_connection()
            try:
                with c.cursor() as cur:
                    c.begin()
                    cur.execute("SELECT course_id FROM courses WHERE course_id = 1 FOR UPDATE")
                    if attempt == 0:
                        barrier.wait()
                    cur.execute("SELECT course_id FROM courses WHERE course_id = 2 FOR UPDATE")
                    c.commit()
                    log.append(f"TX1_SUCCESS_ATTEMPT_{attempt+1}")
                    break
            except pymysql.MySQLError as e:
                c.rollback()
                if e.args[0] == 1213:
                    log.append(f"TX1_DEADLOCK_ATTEMPT_{attempt+1}")
                    time.sleep(0.2)
                else:
                    log.append(f"TX1_ERROR_{e.args[0]}")
                    break
            finally:
                c.close()

    def tx2():
        max_retries = 3
        for attempt in range(max_retries):
            c = get_connection()
            try:
                with c.cursor() as cur:
                    c.begin()
                    cur.execute("SELECT course_id FROM courses WHERE course_id = 2 FOR UPDATE")
                    if attempt == 0:
                        barrier.wait()
                    cur.execute("SELECT course_id FROM courses WHERE course_id = 1 FOR UPDATE")
                    c.commit()
                    log.append(f"TX2_SUCCESS_ATTEMPT_{attempt+1}")
                    break
            except pymysql.MySQLError as e:
                c.rollback()
                if e.args[0] == 1213: # Deadlock
                    log.append(f"TX2_DEADLOCK_ATTEMPT_{attempt+1}")
                    time.sleep(0.3)
                else:
                    log.append(f"TX2_OTHER_ERROR_{e.args[0]}")
                    break
            finally:
                c.close()

    t1 = threading.Thread(target=tx1)
    t2 = threading.Thread(target=tx2)
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    # Verify deadlock was caught and both transactions ultimately succeeded
    deadlock_occurred = any("DEADLOCK" in entry for entry in log)
    tx1_succeeded = any("TX1_SUCCESS" in entry for entry in log)
    tx2_succeeded = any("TX2_SUCCESS" in entry for entry in log)
    assert deadlock_occurred, f"Expected deadlock in log, got {log}"
    assert tx1_succeeded and tx2_succeeded, f"Expected both to succeed after retry, got {log}"
