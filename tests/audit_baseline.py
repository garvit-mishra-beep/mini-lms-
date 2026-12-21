import os
import pymysql
from app.db import get_connection

def audit():
    conn = get_connection()
    cur = conn.cursor(pymysql.cursors.Cursor)

    # 1. Base tables
    cur.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'minilms_db' AND table_type = 'BASE TABLE'
        ORDER BY table_name;
    """)
    tables = [row[0] for row in cur.fetchall()]
    print(f"=== Total Base Tables: {len(tables)} ===")
    total_rows = 0
    for t in tables:
        cur.execute(f"SELECT COUNT(*) FROM `{t}`")
        cnt = cur.fetchone()[0]
        total_rows += cnt
        print(f"  {t}: {cnt} rows")
    print(f"TOTAL SYSTEM ROWS: {total_rows}\n")

    # 2. Views
    cur.execute("""
        SELECT table_name 
        FROM information_schema.views 
        WHERE table_schema = 'minilms_db'
        ORDER BY table_name;
    """)
    views = [row[0] for row in cur.fetchall()]
    print(f"=== Total Views: {len(views)} ===")
    for v in views:
        print(f"  {v}")
    print()

    # 3. Routines
    cur.execute("""
        SELECT routine_name, routine_type 
        FROM information_schema.routines 
        WHERE routine_schema = 'minilms_db'
        ORDER BY routine_name;
    """)
    routines = cur.fetchall()
    print(f"=== Total Routines: {len(routines)} ===")
    for r in routines:
        print(f"  {r[0]} ({r[1]})")
    print()

    # 4. Triggers
    cur.execute("""
        SELECT trigger_name, event_manipulation, event_object_table 
        FROM information_schema.triggers 
        WHERE trigger_schema = 'minilms_db'
        ORDER BY trigger_name;
    """)
    triggers = cur.fetchall()
    print(f"=== Total Triggers: {len(triggers)} ===")
    for tr in triggers:
        print(f"  {tr[0]} ({tr[1]} ON {tr[2]})")
    print()

    # 5. Check constraints
    cur.execute("""
        SELECT constraint_name, table_name 
        FROM information_schema.table_constraints 
        WHERE constraint_schema = 'minilms_db' AND constraint_type = 'CHECK'
        ORDER BY table_name, constraint_name;
    """)
    checks = cur.fetchall()
    print(f"=== Total Check Constraints: {len(checks)} ===")
    for c in checks:
        print(f"  {c[0]} ON {c[1]}")
    print()

    # 6. Foreign Keys
    cur.execute("""
        SELECT constraint_name, table_name 
        FROM information_schema.table_constraints 
        WHERE constraint_schema = 'minilms_db' AND constraint_type = 'FOREIGN KEY'
        ORDER BY table_name, constraint_name;
    """)
    fks = cur.fetchall()
    print(f"=== Total Foreign Keys: {len(fks)} ===")
    for fk in fks:
        print(f"  {fk[0]} ON {fk[1]}")
    print()

    # 7. Check specific legacy tables: lesson_prerequisites, lesson_progress
    print("=== Checking Legacy Feature Tables ===")
    for legacy in ['lesson_prerequisites', 'lesson_progress', 'completions', 'lessons']:
        cur.execute(f"""
            SELECT table_name FROM information_schema.tables 
            WHERE table_schema = 'minilms_db' AND table_name = '{legacy}';
        """)
        exists = cur.fetchone()
        print(f"Table '{legacy}' exists: {bool(exists)}")
        if exists:
            cur.execute(f"DESCRIBE `{legacy}`")
            cols = [col[0] for col in cur.fetchall()]
            print(f"  Columns in '{legacy}': {cols}")

    conn.close()

if __name__ == '__main__':
    audit()
