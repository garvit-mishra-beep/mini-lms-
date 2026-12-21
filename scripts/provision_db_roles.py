"""Safe Database Role & Least-Privilege Account Provisioner.
Reads role passwords from environment variables (.env) rather than hardcoded SQL.
"""
import os
import sys
from pathlib import Path
import pymysql
from dotenv import load_dotenv

load_dotenv()

def provision_roles():
    app_pw = os.getenv('DB_APP_PASSWORD')
    rep_pw = os.getenv('DB_REPORTER_PASSWORD')
    aud_pw = os.getenv('DB_AUDIT_PASSWORD')
    if not all([app_pw, rep_pw, aud_pw]):
        raise RuntimeError(
            "Missing required environment variables: DB_APP_PASSWORD, DB_REPORTER_PASSWORD, DB_AUDIT_PASSWORD"
        )

    admin_user = os.getenv('DB_ADMIN_USER', os.getenv('DB_USER', 'root'))
    admin_pw = os.getenv('DB_ADMIN_PASSWORD', os.getenv('DB_PASSWORD', ''))
    conn = pymysql.connect(
        host=os.getenv('DB_HOST', '127.0.0.1'),
        port=int(os.getenv('DB_PORT', 3306)),
        user=admin_user,
        password=admin_pw,
        charset='utf8mb4',
        autocommit=True
    )
    try:
        roles_sql = Path(__file__).resolve().parent.parent / 'database' / 'security' / 'roles.sql'
        with open(roles_sql, 'r', encoding='utf-8') as f:
            clean_lines = [l for l in f if not l.strip().startswith('--')]
            statements = [s.strip() for s in ''.join(clean_lines).split(';') if s.strip()]
        with conn.cursor() as cur:
            for stmt in statements:
                cur.execute(stmt)
            accounts = [
                ('minilms_app', app_pw, 'app_runtime_role'),
                ('minilms_reporter', rep_pw, 'reporting_role'),
                ('minilms_audit', aud_pw, 'audit_role'),
            ]
            for user, pw, role in accounts:
                cur.execute(f"CREATE USER IF NOT EXISTS %s@'localhost' IDENTIFIED BY %s", (user, pw))
                cur.execute(f"GRANT `{role}` TO %s@'localhost'", (user,))
                cur.execute(f"SET DEFAULT ROLE `{role}` TO %s@'localhost'", (user,))
            cur.execute("FLUSH PRIVILEGES")
        print("[OK] Least-privilege roles and service accounts provisioned safely.")
    finally:
        conn.close()

if __name__ == '__main__':
    provision_roles()
