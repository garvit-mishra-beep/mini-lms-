"""Automated Test Suite for Phase 8: Security, Privacy, and Auditing.
Tests:
  - Database least-privilege role enforcement (minilms_reporter, minilms_audit)
  - Audit log append-only immutability (triggers preventing UPDATE/DELETE)
  - SQL Injection resilience across parameterized queries
  - File upload validation & path traversal defenses
  - Cross-role authorization barriers & CSRF protection
"""
import os
import pytest
import pymysql
from app import create_app
from app.config import Config
from app.db import get_connection
from app.services.file_service import validate_file_upload

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = True
    with app.test_client() as client:
        yield client

# 1. Database Least-Privilege Role Tests
def test_reporter_role_least_privilege():
    rep_pw = os.getenv('DB_REPORTER_PASSWORD')
    if not rep_pw:
        pytest.skip("DB_REPORTER_PASSWORD not configured in environment")
    conn = pymysql.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user='minilms_reporter',
        password=rep_pw,
        database='minilms_db'
    )
    try:
        with conn.cursor() as cur:
            # Permitted view read
            cur.execute("SELECT COUNT(*) FROM v_student_academic_summary")
            res = cur.fetchone()
            assert res is not None

            # Denied DML (INSERT)
            with pytest.raises(pymysql.MySQLError) as exc_info:
                cur.execute("INSERT INTO courses (course_code, title) VALUES ('FAIL101', 'Illegal Course')")
            assert exc_info.value.args[0] in (1142, 1143) # ER_TABLEACCESS_DENIED_ERROR
    finally:
        conn.close()

def test_audit_role_least_privilege():
    aud_pw = os.getenv('DB_AUDIT_PASSWORD')
    if not aud_pw:
        pytest.skip("DB_AUDIT_PASSWORD not configured in environment")
    conn = pymysql.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user='minilms_audit',
        password=aud_pw,
        database='minilms_db'
    )
    try:
        with conn.cursor() as cur:
            # Permitted audit read
            cur.execute("SELECT COUNT(*) FROM audit_logs")
            assert cur.fetchone() is not None

            # Denied read on grades table
            with pytest.raises(pymysql.MySQLError) as exc_info:
                cur.execute("SELECT * FROM grades")
            assert exc_info.value.args[0] in (1142, 1143) # Access denied
    finally:
        conn.close()

# 2. Tamper-Resistant Audit Log Immutability
def test_audit_logs_immutable_triggers():
    # First verify runtime app user cannot UPDATE/DELETE audit_logs (1142),
    # then verify admin connection is still blocked by immutability triggers (1644).
    app_conn = get_connection()
    try:
        with app_conn.cursor() as cur:
            cur.execute("SELECT audit_id FROM audit_logs LIMIT 1")
            row = cur.fetchone()
            if not row:
                pytest.skip("No audit log records available to test immutability")
            aid = row['audit_id']
            if Config.DB_USER.lower() != 'root':
                with pytest.raises(pymysql.MySQLError) as exc_priv:
                    cur.execute("UPDATE audit_logs SET details = 'Tampered' WHERE audit_id = %s", (aid,))
                assert exc_priv.value.args[0] == 1142
    finally:
        app_conn.close()

    admin_user = os.getenv('DB_ADMIN_USER', Config.DB_USER)
    admin_pw = os.getenv('DB_ADMIN_PASSWORD', Config.DB_PASSWORD)
    conn = pymysql.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=admin_user,
        password=admin_pw,
        database=Config.DB_NAME,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False
    )
    try:
        with conn.cursor() as cur:
            # Test UPDATE rejection by trigger
            with pytest.raises(pymysql.MySQLError) as exc_update:
                cur.execute("UPDATE audit_logs SET details = 'Tampered' WHERE audit_id = %s", (aid,))
            assert exc_update.value.args[0] == 1644 # Trigger signal

            # Test DELETE rejection by trigger
            with pytest.raises(pymysql.MySQLError) as exc_delete:
                cur.execute("DELETE FROM audit_logs WHERE audit_id = %s", (aid,))
            assert exc_delete.value.args[0] == 1644 # Trigger signal
    finally:
        conn.close()

# 3. SQL Injection Resilience
def test_sql_injection_resilience():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # Classic injection payloads
            payloads = [
                "' OR '1'='1",
                "'; DROP TABLE users; --",
                "1 UNION SELECT null, full_name, email, password_hash, role, status FROM users --",
                "admin' --",
                "' OR 1=1; #"
            ]
            for payload in payloads:
                # Querying users by username/email using parameterized SQL
                cur.execute("SELECT user_id, email, role FROM users WHERE email = %s", (payload,))
                rows = cur.fetchall()
                # Must return 0 rows (treated as literal non-existent email), NOT leak all rows
                assert len(rows) == 0
    finally:
        conn.close()

# 4. File Upload Validation & Path Traversal
def test_file_upload_validation():
    # Valid file
    ok, msg = validate_file_upload("assignment_solution.pdf", 500 * 1024)
    assert ok is True
    assert msg == "assignment_solution.pdf"

    # Executable extension
    ok, msg = validate_file_upload("payload.exe", 1024)
    assert ok is False
    assert "strictly prohibited" in msg

    # Script extension
    ok, msg = validate_file_upload("exploit.php", 1024)
    assert ok is False
    assert "strictly prohibited" in msg

    # Path traversal attempt
    ok, msg = validate_file_upload("../../../etc/passwd.pdf", 1024)
    assert ok is True
    assert msg == "etc_passwd.pdf" # Sanitized by secure_filename without directories

    # Null byte injection
    ok, msg = validate_file_upload("legit.png\x00.exe", 1024)
    assert ok is False
    assert "Null byte" in msg

    # Oversized file (> 10 MB)
    ok, msg = validate_file_upload("giant_file.pdf", 11 * 1024 * 1024)
    assert ok is False
    assert "exceeds the maximum limit" in msg

# 5. Cross-Role Access Control & CSRF Rejection
def test_csrf_protection_on_post(client):
    # Post without CSRF token to a protected route
    response = client.post('/courses/enroll/1')
    # Should be rejected with 400 Bad Request (missing or invalid CSRF token)
    assert response.status_code in (400, 302)

def test_cross_role_student_access_denied_to_faculty(client):
    # Log in as Student Aarav (user_id 4)
    with client.session_transaction() as sess:
        sess['_user_id'] = '4'
        sess['role'] = 'STUDENT'
        sess['full_name'] = 'Aarav Sharma'

    # Student attempts to access coordinator dashboard
    response = client.get('/coordinator/dashboard')
    assert response.status_code in (403, 302) # Must be denied (403 Forbidden or 302 Redirect)

# 6. Analytics & Reporting RBAC Regression Tests (Stage 1 Remediation)
def _login_session(client, user_id, role, full_name):
    with client.session_transaction() as sess:
        sess['_user_id'] = str(user_id)
        sess['role'] = role
        sess['full_name'] = full_name

def test_analytics_unauthenticated_redirect(client):
    for path in ['/analytics/', '/analytics/reports', '/analytics/report/AR-01', '/analytics/report/OR-01/export', '/analytics/executive']:
        resp = client.get(path)
        assert resp.status_code == 302
        assert '/auth/login' in resp.headers.get('Location', '')

def test_student_denied_analytics_and_reports(client):
    _login_session(client, 4, 'STUDENT', 'Aarav Sharma')
    for path in ['/analytics/', '/analytics/reports', '/analytics/report/OR-01', '/analytics/report/OR-01/export', '/analytics/report/AR-01', '/analytics/executive']:
        resp = client.get(path)
        assert resp.status_code == 403

def test_teacher_analytics_least_privilege(client):
    # Teacher user_id=2 (from seed)
    _login_session(client, 2, 'TEACHER', 'Dr. Priya Nair')
    # Allowed operational & exception reports
    assert client.get('/analytics/').status_code == 200
    assert client.get('/analytics/reports').status_code == 200
    assert client.get('/analytics/report/OR-01').status_code == 200
    assert client.get('/analytics/report/OR-01/export').status_code == 200
    # Denied audit, management, and executive reports
    assert client.get('/analytics/report/AR-01').status_code == 403
    assert client.get('/analytics/report/AR-01/export').status_code == 403
    assert client.get('/analytics/report/MR-01').status_code == 403
    assert client.get('/analytics/executive').status_code == 403

def test_coordinator_analytics_least_privilege(client):
    _login_session(client, 17, 'COORDINATOR', 'Academic Coordinator')
    assert client.get('/analytics/executive').status_code == 200
    assert client.get('/analytics/report/MR-01').status_code == 200
    # Security Audit Trail strictly ADMIN only
    assert client.get('/analytics/report/AR-01').status_code == 403
    assert client.get('/analytics/report/AR-01/export').status_code == 403

def test_admin_analytics_full_access_and_invalid_id(client):
    _login_session(client, 1, 'ADMIN', 'System Admin')
    assert client.get('/analytics/report/AR-01').status_code == 200
    assert client.get('/analytics/report/AR-01/export').status_code == 200
    assert client.get('/analytics/executive').status_code == 200
    # Report ID manipulation rejected
    assert client.get('/analytics/report/INVALID_999').status_code == 404
    assert client.get('/analytics/report/../../etc/passwd').status_code == 404

def test_production_config_rejects_unsafe_defaults():
    class UnsafeRootProdConfig(Config):
        ENV = 'production'
        DB_USER = 'root'
        DB_PASSWORD = 'some-password'
        DEMO_MODE = False

    with pytest.raises(RuntimeError, match="non-root"):
        create_app(UnsafeRootProdConfig)

def test_teacher_object_level_report_scoping_and_param_tampering(client):
    """Teachers only see courses they are assigned to; query params cannot widen scope."""
    import os
    from app.db import fetch_all
    # Find a teacher who does NOT teach all courses
    rows = fetch_all("""
        SELECT t.teacher_id, t.user_id, u.full_name,
               (SELECT COUNT(*) FROM course_instructors ci WHERE ci.teacher_id = t.teacher_id) AS own_cnt
        FROM teachers t JOIN users u ON t.user_id = u.user_id
        ORDER BY own_cnt ASC LIMIT 1
    """)
    assert rows, "Need at least one teacher in DB"
    teacher = rows[0]
    other_courses = fetch_all("""
        SELECT c.course_code FROM courses c
        WHERE NOT EXISTS (
            SELECT 1 FROM course_instructors ci
            WHERE ci.course_id = c.course_id AND ci.teacher_id = %s
        )
    """, (teacher['teacher_id'],))

    _login_session(client, teacher['user_id'], 'TEACHER', teacher['full_name'])
    # Even if attacker passes ?teacher_id=1 or ?course_id=1, scope remains restricted
    resp_html = client.get('/analytics/report/OR-01?teacher_id=1&course_id=1')
    assert resp_html.status_code == 200
    resp_csv = client.get('/analytics/report/OR-01/export?teacher_id=1')
    assert resp_csv.status_code == 200
    csv_text = resp_csv.get_data(as_text=True)
    for oc in other_courses:
        assert oc['course_code'] not in csv_text, f"Teacher leaked unassigned course {oc['course_code']}"

def test_minilms_app_least_privilege_denies_ddl_and_audit_delete():
    """Verify minilms_app runtime DB user cannot run DDL or delete audit_logs."""
    import os
    import pymysql
    from dotenv import load_dotenv
    load_dotenv()
    pw = os.environ.get('DB_PASSWORD')
    if not pw:
        pytest.skip("DB_PASSWORD not configured in environment")
    conn = pymysql.connect(
        host=os.environ.get('DB_HOST', 'localhost'),
        port=int(os.environ.get('DB_PORT', 3306)),
        user=os.environ.get('DB_USER', 'minilms_app'),
        password=pw,
        database=os.environ.get('DB_NAME', 'minilms_db'),
        autocommit=True,
    )
    try:
        with conn.cursor() as cur:
            with pytest.raises(pymysql.err.OperationalError):
                cur.execute("CREATE TABLE _unauthorized_test_tbl (id INT)")
            with pytest.raises(pymysql.err.OperationalError):
                cur.execute("DELETE FROM audit_logs WHERE audit_id = -1")
    finally:
        conn.close()


    class UnsafeDemoProdConfig(Config):
        ENV = 'production'
        DB_USER = 'minilms_app'
        DB_PASSWORD = 'some-password'
        DEMO_MODE = True

    with pytest.raises(RuntimeError, match="DEMO_MODE"):
        create_app(UnsafeDemoProdConfig)

