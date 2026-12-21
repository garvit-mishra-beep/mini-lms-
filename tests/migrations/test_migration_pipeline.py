"""Tests for Migration Automation Pipeline and Schema Versioning."""
import os
import pytest
from app.db import fetch_all, fetch_one
from scripts.run_migrations import discover_migrations, get_applied_versions, get_connection

def test_migration_files_discovery():
    """Verify all expected migration files v006 through v012 exist and parse correctly."""
    migrations = discover_migrations()
    versions = [m['version_no'] for m in migrations]
    for expected_v in [6, 7, 8, 9, 10, 11, 12]:
        assert expected_v in versions, f"Migration v{expected_v} not discovered"

def test_schema_versions_ledger_completeness():
    """Verify that schema_versions has records up to version 12."""
    rows = fetch_all("SELECT version_no, description, applied_at FROM schema_versions ORDER BY version_no;")
    applied_versions = {r['version_no'] for r in rows}
    # Check that core migrations 6-12 are recorded
    for v in [6, 7, 8, 9, 10, 11, 12]:
        assert v in applied_versions, f"Version v{v} missing from schema_versions ledger"

def test_migration_runner_idempotency():
    """Verify that executing run_migrations when up-to-date returns 0 (no-op)."""
    from scripts.run_migrations import run_migrations
    ret = run_migrations(dry_run=True)
    assert ret == 0

def test_rollback_scripts_exist():
    """Verify rollback scripts exist for major migrations."""
    rollback_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'database', 'rollback')
    assert os.path.exists(rollback_dir)
    assert os.path.exists(os.path.join(rollback_dir, 'rollback_v012.sql'))

def test_schema_versions_structure():
    """Verify schema_versions primary key and column constraints."""
    cols = fetch_all("""
        SELECT COLUMN_NAME, IS_NULLABLE, COLUMN_KEY 
        FROM information_schema.columns 
        WHERE table_schema = DATABASE() AND table_name = 'schema_versions';
    """)
    col_map = {c['COLUMN_NAME']: c for c in cols}
    assert 'version_no' in col_map
    assert col_map['version_no']['COLUMN_KEY'] == 'PRI'
    assert 'description' in col_map
