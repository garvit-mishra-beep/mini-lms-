# MiniLMS — Database-Driven Learning Management System

A database-first, role-based Learning Management System built with **Python 3.14**, **Flask**, **PyMySQL** (explicit SQL, no ORM), **Chart.js**, and **MySQL 8.0 (InnoDB)**.

MiniLMS replaces fragmented spreadsheets with a normalized relational schema, row-locked ACID transactions, database triggers, stored routines, version-controlled schema migrations, and institutional reporting.

## Key Features

- **Multi-Role Access Control:** Separate workflows for `ADMIN`, `COORDINATOR`, `TEACHER`, and `STUDENT`, with server-side route guards and object-level course scoping for teacher reports.
- **Course & Syllabus Management:** Departments, academic terms, course offerings, faculty allocations, sequential modules, lessons, and DAG lesson prerequisites with cycle detection.
- **Transactional Operations:** Row-locked enrollment (`SELECT ... FOR UPDATE`), atomic attendance roll call, and moderated grade publishing with immutable audit trails.
- **Assessments & Outcomes:** Quizzes, attempts, assignments, submissions, deterministic letter-grade computation (`STORED GENERATED` column via `v013`), course completions, and certificates.
- **Reporting & Analytics:** 16 institutional reports (`OR-01`–`OR-05`, `MR-01`–`MR-05`, `TR-01`–`TR-03`, `ER-01`–`ER-02`, `AR-01`) with RFC 4180 CSV export and a Chart.js executive dashboard.
- **Explainable Early Warning Engine:** Deterministic rule-based heuristic (40% attendance deficit, 40% grade deficit, 20% overdue factor) with cold-start protection (`<3` sessions) and mandatory human review.
- **Database Tooling:** Built-in Database Explorer, 13 versioned migrations (`v001`–`v013`) with compensating rollback scripts, health checks, and SHA-256 verified backup/restore scripts.

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.14, Flask 3.x, Flask-Login, Waitress |
| Database Access | PyMySQL (explicit parameterized SQL, no ORM) |
| Database Engine | MySQL 8.0 (InnoDB, `utf8mb4`) |
| Frontend | Jinja2 (52 HTML templates), CSS, JavaScript, Chart.js |
| Testing | `pytest` (12 test modules) |

## Architecture

```text
Browser (Jinja2 + Chart.js)
        │
        ▼
Flask Application Factory (19 blueprints · 74 routes)
  ├── Role & Object-Level RBAC + Custom CSRF (secrets.compare_digest)
  └── 9 Service Modules (enrollment, grading, quiz, reporting, risk, ...)
        │  Parameterized SQL (PyMySQL, least-privilege minilms_app)
        ▼
MySQL 8.0 InnoDB (minilms_db @ v013)
  ├── 30 Base Tables (202 cols · 41 FKs · 5 logical links · 19 CHECKs)
  ├── 14 Views (incl. 2 PII-masked views)
  ├── 11 Stored Procedures · 2 Stored Functions · 23 Triggers
  └── Immutable audit_logs & grade_change_history
```

## Database Engineering Summary

| Component | Count (Verified on `minilms_db` @ `v013`) |
|---|---:|
| Relational base tables | 30 |
| Columns | 202 |
| Declared foreign keys (+ documented logical links) | 41 (+ 5) |
| Named CHECK constraints | 19 |
| SQL views | 14 |
| Stored procedures / functions | 11 / 2 |
| Triggers | 23 |
| Schema migration versions | 13 (`v001`–`v013`) |
| SQL portfolio queries | 27 (`Q01`–`Q22`, `SM01`–`SM05`) |
| Institutional reports | 16 |

## Application Preview

| Login Portal | Administrator Dashboard |
|---|---|
| ![Login](docs/screenshots/login.png) | ![Admin Dashboard](docs/screenshots/admin-dashboard.png) |

| Coordinator Dashboard | Teacher Workspace |
|---|---|
| ![Coordinator Dashboard](docs/screenshots/coordinator-dashboard.png) | ![Teacher Dashboard](docs/screenshots/teacher-dashboard.png) |

| Student Dashboard | Executive Analytics |
|---|---|
| ![Student Dashboard](docs/screenshots/student-dashboard.png) | ![Executive Analytics](docs/screenshots/executive-analytics.png) |

## Quick Start

```bash
git clone https://github.com/garvit-mishra-beep/mini-lms-.git
cd mini-lms-
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Fill in local DB credentials and FLASK_SECRET_KEY
```

### Database Setup

1. Ensure MySQL 8.0 is running locally.
2. Initialize schema and apply migrations (`v001`–`v013`):
   ```bash
   python scripts/setup_database.py
   python scripts/run_migrations.py
   ```
3. Provision least-privilege roles (`minilms_app`, `minilms_reporter`, `minilms_audit`) using env vars from `.env`:
   ```bash
   python scripts/provision_db_roles.py
   ```
4. Seed synthetic development accounts and passwords (reads `DEMO_USER_PASSWORD` from `.env`):
   ```bash
   python database/seed/seed_dev_data.py
   python database/seed_passwords.py
   ```
5. Start the application:
   ```bash
   python run.py
   ```
   Demo 1-click login shortcuts are **disabled by default** and appear only when `DEMO_MODE=true` is explicitly set for local loopback testing.

## Testing

Run the full automated suite against your configured database:

```bash
pytest tests -v
```

Latest verified local run (Python 3.14.6, MySQL 8.0.46): **`96 passed, 14 warnings in 45.96s`** (warnings originate from `flask_login`'s `datetime.utcnow()` deprecation in the third-party library).

## Deployment

- **Local / Waitress WSGI (Verified):** `python run_production.py` (`wsgi.py`). Production startup rejects `DB_USER=root`, empty passwords, missing `FLASK_SECRET_KEY`, and `DEMO_MODE=true`.
- **Docker Compose (Configured, NOT Runtime-Verified Locally):** `deployment/docker-compose.yml` uses required environment variables and the `minilms_app` account. Docker Engine was not installed on the local development host, so container startup has not been runtime-verified here.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Database Design](docs/DATABASE_DESIGN.md)
- [Installation Guide](docs/INSTALLATION.md)
- [Security Guide](docs/SECURITY.md)
- [Chen ER Diagram](docs/diagrams/MINILMS_CHEN_ER_FINAL.png)
- [AI Usage Log](docs/ai-disclosure/usage-log.md) & [AI Output Audit](docs/ai-disclosure/output-audit.md)
- [Contributing Guide](CONTRIBUTING.md) & [Security Policy](SECURITY.md)

## Known Limitations

- **30-table schema** extends beyond a minimal 10–15-table academic baseline to support quizzes, assignments, certificates, risk tracking, and auditing.
- **3 legacy `enrolled_count` mismatches** exist in the seeded `minilms_db` (`offering_id` 1, 3, and 4 store `0` vs. active counts `2`, `8`, and `7`); `minilms_benchmark_db` has `0` mismatches.
- **Academic Early Warning Engine** is a deterministic rule-based heuristic requiring human review—not a trained machine-learning model.
- **Benchmark database (`minilms_benchmark_db`)** remains pre-`v013` with an empty `academic_risks` table; `Study 05` does not demonstrate an index improvement.
- **Docker Compose** deployment has not been runtime-verified in this environment.
- **Demo password in Git history:** Older commits in repository history contained hardcoded development defaults; current local MySQL role credentials were rotated. Treat historical credentials as compromised.

## Contributors

- **Garvit Mishra** — Team Lead
- **Somil Shrama**
- **Rudransh**
- **Jeetendra Kushwah**

## Project Background

MiniLMS originated as a Semester III B.Tech. CSE Database Management Systems (CSL0311) project at ITM University, Gwalior.

## License

This project is distributed under the [MIT License](LICENSE).
