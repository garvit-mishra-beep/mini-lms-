"""Tests for Workload Index Presence and Performance Regression Bounds."""
import time
import pytest
from app.db import fetch_all, fetch_one, scalar

def test_all_workload_optimization_indexes_exist():
    """Verify all 5 workload optimization indexes created in v012 exist in the database."""
    expected_indexes = [
        ('attendance_records', 'idx_att_rec_perf_covering'),
        ('enrollments', 'idx_enr_offering_status_perf'),
        ('grades', 'idx_grades_ranking_perf'),
        ('submissions', 'idx_sub_assign_enr_status'),
        ('academic_risks', 'idx_academic_risk_perf')
    ]
    
    rows = fetch_all("""
        SELECT TABLE_NAME AS table_name, INDEX_NAME AS index_name 
        FROM information_schema.statistics 
        WHERE table_schema = DATABASE();
    """)
    idx_set = {(r.get('table_name') or r.get('TABLE_NAME'), r.get('index_name') or r.get('INDEX_NAME')) for r in rows}

    for tbl, idx in expected_indexes:
        assert (tbl, idx) in idx_set, f"Missing workload index: {idx} on {tbl}"

def test_attendance_summary_query_latency():
    """Verify OPT-01 attendance summary query executes within latency bounds (< 500ms budget)."""
    sql = """
        SELECT e.offering_id, e.student_id,
            COUNT(ar.session_id) AS total_sessions,
            SUM(CASE WHEN ar.status = 'PRESENT' THEN 1 ELSE 0 END) AS present_count
        FROM enrollments e
        LEFT JOIN attendance_records ar ON e.enrollment_id = ar.enrollment_id
        WHERE e.status = 'ACTIVE' AND e.offering_id IS NOT NULL
        GROUP BY e.offering_id, e.student_id;
    """
    fetch_one("SELECT 1")
    t0 = time.perf_counter()
    rows = fetch_all(sql)
    dur_ms = (time.perf_counter() - t0) * 1000.0
    assert dur_ms < 500.0, f"Query exceeded 500ms latency budget: {dur_ms:.2f}ms"

def test_offering_capacity_query_latency():
    """Verify OPT-02 offering capacity query executes within latency bounds (< 500ms budget)."""
    sql = """
        SELECT co.offering_id, co.section_name, co.max_capacity,
            COUNT(e.enrollment_id) AS active_enrolled
        FROM course_offerings co
        LEFT JOIN enrollments e ON co.offering_id = e.offering_id AND e.status = 'ACTIVE'
        GROUP BY co.offering_id, co.section_name, co.max_capacity;
    """
    fetch_one("SELECT 1")
    t0 = time.perf_counter()
    rows = fetch_all(sql)
    dur_ms = (time.perf_counter() - t0) * 1000.0
    assert dur_ms < 500.0, f"Capacity query exceeded 500ms latency budget: {dur_ms:.2f}ms"

def test_academic_ranking_query_latency():
    """Verify OPT-03 academic ranking query executes within latency bounds (< 500ms budget)."""
    sql = """
        SELECT e.offering_id, e.student_id, g.final_score,
            DENSE_RANK() OVER (PARTITION BY e.offering_id ORDER BY g.final_score DESC) AS rank_in_section
        FROM enrollments e
        JOIN grades g ON e.enrollment_id = g.enrollment_id
        WHERE g.published = 1 AND e.offering_id IS NOT NULL;
    """
    fetch_one("SELECT 1")
    t0 = time.perf_counter()
    rows = fetch_all(sql)
    dur_ms = (time.perf_counter() - t0) * 1000.0
    assert dur_ms < 500.0, f"Ranking query exceeded 500ms latency budget: {dur_ms:.2f}ms"

def test_risk_triage_query_latency():
    """Verify OPT-05 risk triage query executes within latency bounds (< 500ms budget including connection)."""
    sql = """
        SELECT ar.risk_id, ar.student_id, ar.offering_id, ar.risk_score, ar.risk_classification
        FROM academic_risks ar
        WHERE ar.risk_classification IN ('HIGH', 'MODERATE')
        ORDER BY ar.risk_score DESC
        LIMIT 50;
    """
    # Warmup connection
    fetch_one("SELECT 1")
    t0 = time.perf_counter()
    rows = fetch_all(sql)
    dur_ms = (time.perf_counter() - t0) * 1000.0
    assert dur_ms < 500.0, f"Risk query exceeded 500ms latency budget: {dur_ms:.2f}ms"
