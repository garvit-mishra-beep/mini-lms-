"""Seed secure development password hashes for synthetic demo accounts.
Reads DEMO_USER_PASSWORD strictly from environment variables (no hardcoded fallback).
"""
import os
import pymysql
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

load_dotenv()

def seed_passwords():
    demo_pwd = os.getenv('DEMO_USER_PASSWORD', '').strip()
    if not demo_pwd:
        raise RuntimeError("DEMO_USER_PASSWORD must be set in environment or .env before seeding passwords.")

    db_user = os.getenv('DB_ADMIN_USER') or os.getenv('DB_USER')
    db_password = os.getenv('DB_ADMIN_PASSWORD') or os.getenv('DB_PASSWORD')
    if not db_user or not db_password:
        raise RuntimeError("Database credentials (DB_USER/DB_PASSWORD or DB_ADMIN_USER/DB_ADMIN_PASSWORD) must be set.")

    conn = pymysql.connect(
        host=os.getenv('DB_HOST', '127.0.0.1'),
        port=int(os.getenv('DB_PORT', 3306)),
        user=db_user,
        password=db_password,
        database=os.getenv('DB_NAME', 'minilms_db'),
        charset='utf8mb4',
        autocommit=False
    )

    hashed = generate_password_hash(demo_pwd)
    updated = 0
    with conn.cursor() as cur:
        cur.execute("SELECT user_id, email, password_hash, role FROM users;")
        users = cur.fetchall()
        for uid, email, phash, role in users:
            if phash in ('NOT_A_REAL_HASH', 'DEMO_ONLY') or (not phash.startswith('scrypt:') and not phash.startswith('pbkdf2:')):
                cur.execute("UPDATE users SET password_hash = %s WHERE user_id = %s;", (hashed, uid))
                updated += 1
                print(f"Updated user #{uid} ({email}, {role}) with secure hash.")
    conn.commit()
    conn.close()
    print(f"Password seeding complete: {updated} user(s) updated using DEMO_USER_PASSWORD from environment.")

if __name__ == '__main__':
    seed_passwords()
