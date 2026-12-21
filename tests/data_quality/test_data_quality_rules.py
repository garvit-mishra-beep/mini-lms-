"""Tests for Database Data Quality Rules, Invariants, and Cleaning Logic."""
import pytest
from app.db import fetch_all, fetch_one, scalar
from scripts.validate_data_quality import validate_dirty_record, normalize_record

def test_attendance_status_domain_constraint():
    """Verify all attendance records have valid ENUM statuses."""
    invalid_att = scalar("""
        SELECT COUNT(*) FROM attendance_records 
        WHERE status NOT IN ('PRESENT', 'ABSENT', 'LATE', 'EXCUSED');
    """)
    assert invalid_att == 0, "Found attendance records with invalid status values"

def test_grade_bounds_constraint():
    """Verify all published grades satisfy 0 <= final_score <= 100."""
    invalid_grades = scalar("""
        SELECT COUNT(*) FROM grades 
        WHERE final_score < 0.00 OR final_score > 100.00;
    """)
    assert invalid_grades == 0, "Found grades with out-of-bounds final scores"

def test_academic_term_chronological_ordering():
    """Verify all academic terms have start_date < end_date."""
    invalid_terms = scalar("""
        SELECT COUNT(*) FROM academic_terms 
        WHERE start_date >= end_date;
    """)
    assert invalid_terms == 0, "Found academic terms with inverted dates"

def test_seat_counter_invariants():
    """Verify offering enrolled_count is non-negative and <= max_capacity."""
    invalid_seats = scalar("""
        SELECT COUNT(*) FROM course_offerings 
        WHERE enrolled_count < 0 OR (max_capacity IS NOT NULL AND enrolled_count > max_capacity);
    """)
    assert invalid_seats == 0, "Found course offerings with invalid enrolled_count"

def test_orphan_enrollment_referential_integrity():
    """Verify 0 orphan records in enrollments referencing non-existent students, courses, or offerings."""
    student_course_orphans = scalar("""
        SELECT COUNT(*) FROM enrollments e
        LEFT JOIN students s ON e.student_id = s.student_id
        LEFT JOIN courses c ON e.course_id = c.course_id
        WHERE s.student_id IS NULL OR c.course_id IS NULL;
    """)
    assert student_course_orphans == 0, "Found orphan enrollment records missing students or courses"

    offering_orphans = scalar("""
        SELECT COUNT(*) FROM enrollments e
        LEFT JOIN course_offerings co ON e.offering_id = co.offering_id
        WHERE e.offering_id IS NOT NULL AND co.offering_id IS NULL;
    """)
    assert offering_orphans == 0, "Found enrollments referencing invalid course offerings"

def test_dirty_record_detector_rejection():
    """Verify dirty record detector flags negative score, invalid status, and missing student."""
    dirty_rec = {
        'student_id': 999999,
        'offering_id': 1,
        'final_score': -15.0,
        'grade_letter': 'INVALID',
        'status': 'UNKNOWN_STATUS'
    }
    is_valid, errors = validate_dirty_record(dirty_rec)
    assert not is_valid
    assert len(errors) >= 3

def test_data_cleaning_normalization():
    """Verify whitespace stripping and uppercase code formatting."""
    raw = {
        'course_code': '  cs101  ',
        'email': '  STUDENT@ITM.EDU  ',
        'roll_no': ' roll123 '
    }
    clean = normalize_record(raw)
    assert clean['course_code'] == 'CS101'
    assert clean['email'] == 'student@itm.edu'
    assert clean['roll_no'] == 'ROLL123'
