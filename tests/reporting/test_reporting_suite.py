"""Automated Test Suite for Phase 9: SQL Portfolio, Reports, and Analytics.
Tests:
  - Validation of all 16 institutional reports
  - RFC 4180 CSV export generation
  - Analytics web endpoints (/analytics/reports, /analytics/report/<id>, /analytics/executive)
  - Live query portfolio execution integrity
"""
import importlib.util
from pathlib import Path
import pytest
from app import create_app
from app.services import reporting_service

# Load execute_portfolio explicitly to avoid namespace collision with tests/database/
_exec_path = Path(__file__).resolve().parent.parent.parent / "database" / "queries" / "execute_portfolio.py"
_spec = importlib.util.spec_from_file_location("exec_portfolio_mod", _exec_path)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
execute_all_queries = _mod.execute_all_queries

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        # Establish authenticated session as Academic Coordinator (user_id 17 or Admin 1)
        with client.session_transaction() as sess:
            sess['_user_id'] = '1'
            sess['role'] = 'ADMIN'
            sess['full_name'] = 'System Administrator'
        yield client

def test_query_portfolio_execution():
    """Verify all 25 queries execute without syntax errors on MySQL 8.0."""
    results = execute_all_queries()
    assert len(results) >= 27
    failures = [r for r in results if r['status'] != 'SUCCESS']
    assert len(failures) == 0, f"Queries failed: {failures}"

def test_all_sixteen_reports_execution():
    """Verify all 16 reports execute and produce valid column headers."""
    catalog = reporting_service.get_report_catalog()
    assert len(catalog) == 16

    for report_code in catalog.keys():
        data = reporting_service.execute_report(report_code)
        assert data['meta']['code'] == report_code
        assert len(data['headers']) > 0, f"Report {report_code} returned empty headers"
        assert isinstance(data['rows'], (list, tuple))

def test_csv_generation():
    """Verify CSV export formats metadata, headers, and rows correctly."""
    csv_text = reporting_service.generate_report_csv('OR-01')
    assert "MiniLMS Institutional Report: Student Course Enrollment Roster" in csv_text
    assert "Enrollment ID" in csv_text
    assert "Roll No" in csv_text

    csv_exception = reporting_service.generate_report_csv('ER-01')
    assert "Critical Low Attendance Exception" in csv_exception
    assert "Roll No" in csv_exception

def test_analytics_reports_catalog_route(client):
    """Verify reports catalog endpoint loads successfully."""
    response = client.get('/analytics/reports')
    assert response.status_code == 200
    assert b"Institutional Report Catalog" in response.data
    assert b"OR-01" in response.data
    assert b"ER-01" in response.data

def test_analytics_view_individual_report_route(client):
    """Verify individual report table view loads."""
    response = client.get('/analytics/report/OR-01')
    assert response.status_code == 200
    assert b"Student Course Enrollment Roster" in response.data

def test_analytics_report_csv_export_route(client):
    """Verify CSV download response headers and payload."""
    response = client.get('/analytics/report/OR-01/export')
    assert response.status_code == 200
    assert response.mimetype == 'text/csv'
    assert 'attachment' in response.headers.get('Content-Disposition', '')
    assert b"MiniLMS Institutional Report" in response.data

def test_analytics_executive_dashboard_route(client):
    """Verify executive leadership dashboard loads with KPI cards and chart json."""
    response = client.get('/analytics/executive')
    assert response.status_code == 200
    assert b"Executive Leadership Dashboard" in response.data
    assert b"deptCgpaChart" in response.data
    assert b"capacityUtilChart" in response.data
