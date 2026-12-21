"""Tests for WSGI Application Factory, Production Configuration, and Deployment Readiness."""
import os
import pytest
from wsgi import application

def test_wsgi_application_instantiation():
    """Verify that wsgi.application is properly instantiated."""
    assert application is not None
    assert application.name == 'app'

def test_wsgi_production_configuration():
    """Verify production security configuration parameters."""
    assert application.config['DEBUG'] is False
    assert application.config['TESTING'] is False

def test_wsgi_health_endpoint():
    """Verify /health endpoint returns HTTP 200 and accurate database object count."""
    client = application.test_client()
    resp = client.get('/health')
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['status'] == 'connected'
    assert data['tables'] == 30

def test_database_observability_telemetry():
    """Verify collect_telemetry function reports HEALTHY and 30 base tables."""
    from scripts.run_health_checks import collect_telemetry
    report = collect_telemetry()
    assert report['status'] == 'HEALTHY'
    assert report['metrics']['base_tables_count'] == 30
    assert report['metrics']['views_count'] == 14
    assert report['metrics']['triggers_count'] == 23

def test_latest_backup_integrity():
    """Verify the latest backup file in database/backup passes verification."""
    import pytest
    from scripts.verify_backup import find_latest_backup, verify_backup_file
    latest = find_latest_backup()
    if latest is None:
        pytest.skip("No local backup dump present in database/backup/ (gitignored).")
    verified, msg = verify_backup_file(latest)
    assert verified is True
