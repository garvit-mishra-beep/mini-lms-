"""Automated Test Suite for Phase 10: Intelligent Academic Risk Detection & AI Audit.
Tests:
  - Transparent heuristic formula calculation & weights
  - Cold-start & insufficient data protection
  - Stored function fn_calculate_risk_score in MySQL
  - Stored procedure sp_assess_student_academic_risk
  - Human-in-the-loop oversight review & audit logging
  - Web routes (/intelligence/risks, /intelligence/my-support)
"""
import pytest
from app import create_app
from app.db import get_connection
from app.services import risk_service

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        # Authenticated as Coordinator/Admin
        with client.session_transaction() as sess:
            sess['_user_id'] = '1'
            sess['role'] = 'ADMIN'
            sess['full_name'] = 'System Administrator'
        yield client

def test_heuristic_formula_calculation():
    # Case 1: Low risk (Attendance 85%, Grade 75%, 0 Overdue)
    r1 = risk_service.calculate_heuristic_risk(85.0, 75.0, 0, total_sessions=10)
    assert r1['risk_score'] == 0.0
    assert r1['risk_classification'] == 'LOW'
    assert r1['data_sufficiency'] == 'SUFFICIENT'

    # Case 2: Moderate risk (Attendance 65%, Grade 55%, 1 Overdue)
    # att_deficit = (75 - 65)/75 * 100 = 13.33 -> 0.4 * 13.33 = 5.33
    # grade_deficit = 0 -> 0
    # overdue_factor = 25 -> 0.2 * 25 = 5.0
    # composite = 10.33 -> classification depends on score or attendance
    r2 = risk_service.calculate_heuristic_risk(65.0, 55.0, 1, total_sessions=10)
    assert r2['risk_score'] > 0.0

    # Case 3: High risk (Attendance 50%, Grade 30%, 3 Overdue)
    # att_pct < 60% automatically triggers HIGH risk
    r3 = risk_service.calculate_heuristic_risk(50.0, 30.0, 3, total_sessions=10)
    assert r3['risk_classification'] == 'HIGH'

def test_cold_start_insufficient_data():
    # Sessions < 3 should be flagged as INSUFFICIENT_DATA
    cold = risk_service.calculate_heuristic_risk(40.0, 20.0, 2, total_sessions=1)
    assert cold['data_sufficiency'] == 'INSUFFICIENT_DATA'
    assert cold['risk_classification'] == 'INSUFFICIENT_DATA'
    assert cold['risk_score'] == 0.0
    assert "Minimum 3 sessions required" in cold['explanation']

def test_stored_function_fn_calculate_risk_score():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # Test MySQL stored function with known inputs
            cur.execute("SELECT fn_calculate_risk_score(50.00, 30.00, 2) AS score")
            score = float(cur.fetchone()['score'])
            # att_deficit: (75-50)/75 * 100 = 33.33 -> * 0.4 = 13.33
            # grade_deficit: (50-30)/50 * 100 = 40.0 -> * 0.4 = 16.0
            # overdue: 2 * 25 = 50.0 -> * 0.2 = 10.0
            # total expected ~ 39.33
            assert 39.0 <= score <= 40.0
    finally:
        conn.close()

def test_stored_procedure_sp_assess_student_academic_risk():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # Assess student 1 in offering 3
            cur.execute("""
                CALL sp_assess_student_academic_risk(1, 3, @out_score, @out_class, @out_expl)
            """)
            cur.execute("SELECT @out_score as score, @out_class as class, @out_expl as expl")
            res = cur.fetchone()
            assert res['score'] is not None
            assert res['class'] in ('LOW', 'MODERATE', 'HIGH', 'INSUFFICIENT_DATA')
            assert len(res['expl']) > 0

            # Verify persisted row in academic_risks
            cur.execute("SELECT * FROM academic_risks WHERE student_id = 1 AND offering_id = 3")
            persisted = cur.fetchone()
            assert persisted is not None
            assert persisted['risk_classification'] == res['class']
    finally:
        conn.close()

def test_human_oversight_review_workflow():
    # Fetch a risk record to review
    risks = risk_service.get_academic_risks()
    assert len(risks) > 0
    target_risk = risks[0]
    rid = target_risk['risk_id']

    # Submit human review
    notes = "Automated audit test: Intervention scheduled with academic counselor."
    success = risk_service.submit_human_review(
        risk_id=rid,
        reviewer_id=1,
        review_status='INTERVENTION_PLANNED',
        review_notes=notes
    )
    assert success is True

    # Verify review updated in view
    updated = risk_service.get_academic_risks(review_status='INTERVENTION_PLANNED')
    matching = [r for r in updated if r['risk_id'] == rid]
    assert len(matching) == 1
    assert matching[0]['review_notes'] == notes

    # Verify immutable audit log recorded
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM audit_logs WHERE entity_name = 'academic_risks' AND entity_id = %s", (rid,))
            log_entry = cur.fetchone()
            assert log_entry is not None
            assert log_entry['action_type'] == 'HUMAN_RISK_REVIEW'
    finally:
        conn.close()

def test_intelligence_web_routes(client):
    # Risks dashboard loads
    resp_dash = client.get('/intelligence/risks')
    assert resp_dash.status_code == 200
    assert b"Intelligent Academic Early Warning System" in resp_dash.data

    # Filtered view loads
    resp_high = client.get('/intelligence/risks?classification=HIGH')
    assert resp_high.status_code == 200

    # Student support profile route (as student Aarav)
    with client.session_transaction() as sess:
        sess['_user_id'] = '4'
        sess['role'] = 'STUDENT'
        sess['student_id'] = 1
        sess['full_name'] = 'Aarav Sharma'

    resp_support = client.get('/intelligence/my-support')
    assert resp_support.status_code == 200
    assert b"Personalized Academic Support" in resp_support.data
