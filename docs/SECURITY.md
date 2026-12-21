# MiniLMS Security Architecture and Compliance

## 1. Security Overview

MiniLMS incorporates multi-layered defense-in-depth security covering least-privilege database accounts, server-side Role-Based Access Control (RBAC), session hygiene, parameterized SQL execution, privacy-masking views, and trigger-enforced audit logging.

---

## 2. Role-Based Access Control (RBAC)

The application enforces strict server-side authorization across the **four implemented stakeholder roles** (`ADMIN`, `COORDINATOR`, `TEACHER`, `STUDENT`):

```
┌────────────────────────────────────────────────────────────────────────┐
│                              ADMIN                                     │
│  - System configuration, user & role provisioning, course management   │
│  - Full access to security audit trails (AR-01) and analytics          │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
       ┌────────────────────────────┼────────────────────────────┐
       ▼                            ▼                            ▼
┌──────────────┐            ┌──────────────┐            ┌──────────────┐
│ COORDINATOR  │            │   TEACHER    │            │   STUDENT    │
│ - Offerings  │            │ - Attendance │            │ - Enrollment │
│ - Executive  │            │ - Coursework │            │ - Lessons    │
│ - MR/TR/ER/OR│            │ - OR/ER Repts│            │ - Quizzes    │
└──────────────┘            └──────────────┘            └──────────────┘
```

- **Route Enforcement:** Endpoints are protected via `@login_required` and `@role_required(...)` / `@admin_required` / `@coordinator_required` / `@teacher_required` decorators (`app/auth/decorators.py`).
- **Reporting Least Privilege:** In `app/routes/analytics.py`, `AR-01` (Security Audit Trail) is strictly `ADMIN`-only, `MR-*`/`TR-*`/Executive Dashboard are restricted to `ADMIN` and `COORDINATOR`, `OR-*`/`ER-*` are accessible to `ADMIN`/`COORDINATOR`/`TEACHER`, and `STUDENT` access to analytics/reporting routes returns HTTP `403`.
- **Session Protection:** Flask sessions enforce `HttpOnly` and `SameSite=Lax`. Production startup (`ENV=production`) blocks `root` database users, missing secrets, and `DEMO_MODE=true`.

---

## 3. SQL Injection & File Upload Defense

- **100% Parameterized SQL:** All queries pass user inputs as bound tuple parameters through `app/db.py` (`fetch_all`, `fetch_one`, `execute_query`).
- **File Upload Validation:** `app/services/file_service.py` enforces strict extension allowlists, rejects null-byte injections and dangerous executables, sanitizes filenames, and enforces a 10 MB size limit.

---

## 4. Password Security & Credential Management

- Passwords are stored exclusively as salted `scrypt` / `pbkdf2` cryptographic hashes via Werkzeug (`generate_password_hash` / `check_password_hash`).
- Database role credentials (`minilms_app`, `minilms_reporter`, `minilms_audit`) are provisioned via environment variables (`scripts/provision_db_roles.py`) and never hardcoded in tracked source files.

---

## 5. Privacy Masking & Immutable Audit Trails

- **Privacy Views:** `v_student_public_directory` and `v_audit_summary_masked` mask personal email identifiers for restricted reporting contexts.
- **Database RBAC:** `app_runtime_role` has `SELECT, INSERT` only (no `UPDATE` or `DELETE`) on `audit_logs` and `grade_change_history`; `reporting_role` is read-only on views and catalog tables; `audit_role` is read-only on audit/version tables.
- **Trigger-Based Immutability:** `trg_audit_logs_immutable` and `trg_audit_logs_no_delete` reject any `UPDATE` or `DELETE` on `audit_logs` with `SQLSTATE '45000'` (`1644`).
