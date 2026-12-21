-- MiniLMS User Identities & Least-Privilege Role Bindings
-- Template SQL: Passwords must be injected at runtime via environment variables
-- (e.g., `python scripts/provision_db_roles.py`) and NEVER hardcoded in version control.

-- 1. User: minilms_app (Application Runtime Service Account)
CREATE USER IF NOT EXISTS 'minilms_app'@'localhost' IDENTIFIED BY '${DB_APP_PASSWORD}';
GRANT 'app_runtime_role' TO 'minilms_app'@'localhost';
SET DEFAULT ROLE 'app_runtime_role' TO 'minilms_app'@'localhost';

-- 2. User: minilms_reporter (Reporting & BI Analytic Identity)
CREATE USER IF NOT EXISTS 'minilms_reporter'@'localhost' IDENTIFIED BY '${DB_REPORTER_PASSWORD}';
GRANT 'reporting_role' TO 'minilms_reporter'@'localhost';
SET DEFAULT ROLE 'reporting_role' TO 'minilms_reporter'@'localhost';

-- 3. User: minilms_audit (Compliance & Security Auditor Identity)
CREATE USER IF NOT EXISTS 'minilms_audit'@'localhost' IDENTIFIED BY '${DB_AUDIT_PASSWORD}';
GRANT 'audit_role' TO 'minilms_audit'@'localhost';
SET DEFAULT ROLE 'audit_role' TO 'minilms_audit'@'localhost';

FLUSH PRIVILEGES;
