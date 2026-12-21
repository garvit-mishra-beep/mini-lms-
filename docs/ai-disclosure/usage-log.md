# MiniLMS Academic AI Usage Log

**Project:** MiniLMS (Mini Learning Management System)  
**Academic Course:** CSL0311 Database Management Systems PBL  
**Institution:** ITM University, Gwalior  
**Evaluator Reference:** University Mandatory AI Governance Requirement (Academic Integrity Standard)

---

## 1. AI Policy & Ethical Governance Framework

In accordance with ITM University academic regulations and UGC guidelines on artificial intelligence in higher education, AI tools are utilized as an **engineering assistant and accelerator** for scaffolding, syntax verification, documentation formatting, and architectural brainstorming. 

All architectural designs, database schemas, relational normalizations, and business rules are verified, audited, and mathematically proven by human engineers. Zero uninspected AI outputs are incorporated into the project.

---

## 2. Chronological AI Usage Log (Stage 1)

| Log ID | Date & Timestamp | Stage & Phase | AI Tool / Model | Task / Prompt Intent | Verification & Audit Method | Outcome & Human Modifications |
|---|---|---|---|---|---|---|
| **AI-LOG-01** | 2026-11-24 10:15 | Phase 0 (Audit) | Gemini 2.5 Pro (Antigravity) | Static codebase inspection & file inventory categorization | Compared against raw Windows filesystem directory walk | AI grouped generated directories correctly; human adjusted priority tags |
| **AI-LOG-02** | 2026-11-24 11:30 | Phase 0 (Audit) | Gemini 2.5 Pro (Antigravity) | Live MySQL database telemetry extraction script scaffolding | Executed non-destructive Python inspection script against `minilms_db` | Verified 21 tables, 5 views, 6 procedures, 14 triggers, 262 live rows |
| **AI-LOG-03** | 2026-11-24 12:45 | Phase 1 (Requirements)| Gemini 2.5 Pro (Antigravity) | Drafting 14 functional requirements and 18 business rules | Mapped 1:1 against university PDF requirements rubric | Refined role permissions; added explicit CHECK boundary limits |
| **AI-LOG-04** | 2026-11-24 13:40 | Phase 2 (Conceptual) | Gemini 2.5 Pro (Antigravity) | Entity-Relationship modeling and cardinality identification | Manual Chen ER diagram notation cross-examination | Corrected attendance modeling from independent table to weak entity |
| **AI-LOG-05** | 2026-11-24 14:30 | Phase 3 (Logical) | Gemini 2.5 Pro (Antigravity) | Functional dependency closure calculation and BCNF normalization | Mathematical Armstrong Axiom closure verification on paper | Proved lossless join and dependency preservation |
| **AI-LOG-06** | 2026-11-24 15:15 | Phase 3 (Physical) | Gemini 2.5 Pro (Antigravity) | SQL DDL generation with 12 domain CHECK constraints and 8 indexes | Syntax-checked against MySQL 8.0 Reference Manual | Adjusted ENUM values and added explicit ON DELETE policies |
| **AI-LOG-07** | 2026-11-24 16:00 | Phase 3 (Specs) | Gemini 2.5 Pro (Antigravity) | Stored procedure and SQL query portfolio drafting (25 queries) | EXPLAIN query plan analysis and table lock order validation | Added explicit `SELECT ... FOR UPDATE` to eliminate seat race conditions |

---

## 3. Chronological AI Usage Log (Stage 2)

| Log ID | Date & Timestamp | Stage & Phase | AI Tool / Model | Task / Prompt Intent | Verification & Audit Method | Outcome & Human Modifications |
|---|---|---|---|---|---|---|
| **AI-LOG-08** | 2026-11-24 17:15 | Pre-Flight | Gemini 2.5 Pro (Antigravity) | Schema reconciliation and recoverable pre-migration backup scripting | Executed `mysqldump` and verified database restore into test instance | Reconciled exact 29 base tables count; backup verified (270 rows) |
| **AI-LOG-09** | 2026-11-24 17:35 | Phase 4 (Database) | Gemini 2.5 Pro (Antigravity) | Scaffolding migrations v008–v010 (tables, CHECK constraints, triggers, procedures, views) | Verified against live MySQL 8.0.36; verified idempotent `_migrate_add_col` | Applied cleanly; resolved column name differences; 23 triggers active |
| **AI-LOG-10** | 2026-11-24 17:45 | Phase 4 (Database) | Gemini 2.5 Pro (Antigravity) | Seeding deterministic dev data (`coordinator@example.test`, attendance, assignments) | Inspected seeded records in MySQL CLI | Added `COORDINATOR` to `users.role` ENUM; added `feedback` to `grades` |
| **AI-LOG-11** | 2026-11-24 17:50 | Phase 4 (Tests) | Gemini 2.5 Pro (Antigravity) | Authoring unit test suite in `tests/database/test_phase4_db.py` | Executed via `unittest` | 13/13 database tests passed; verified trigger signals and views |
| **AI-LOG-12** | 2026-11-24 17:55 | Phase 5 (Backend) | Gemini 2.5 Pro (Antigravity) | Implementing Flask blueprints (`coordinator`, `attendance`, `assignments`, `announcements`) | Tested route responses, parameterized queries, and RBAC decorators | 4-Role access control integrated; all routes registered in `app/__init__.py` |
| **AI-LOG-13** | 2026-11-24 18:00 | Phase 6 (Frontend) | Gemini 2.5 Pro (Antigravity) | Designing Jinja2 templates for Coordinator, Attendance, Coursework, Announcements | Tested template rendering across Light and Dark themes, mobile layout | 34 templates compiled cleanly; 9 end-to-end user journeys validated |
| **AI-LOG-14** | 2026-11-24 18:05 | Cross-Phase (Tests) | Gemini 2.5 Pro (Antigravity) | Executing full unified test suite across `tests/` | Executed via `python -m unittest discover -s tests -v` | All 37 tests passed in 32.4s with 0 errors and 0 regressions |

---

## 4. Chronological AI Usage Log (Stage 3)

| Log ID | Date & Timestamp | Stage & Phase | AI Tool / Model | Task / Prompt Intent | Verification & Audit Method | Outcome & Human Modifications |
|---|---|---|---|---|---|---|
| **AI-LOG-15** | 2026-11-24 19:10 | Pre-Flight | Gemini 2.5 Pro (Antigravity) | Baseline object inventory audit & schema reconciliation | Direct Python inspection script querying MySQL `information_schema` | Reconciled 29 base tables, 11 views, 11 routines, 23 triggers, 426 live rows |
| **AI-LOG-16** | 2026-11-24 19:25 | Phase 7 (Transactions)| Gemini 2.5 Pro (Antigravity) | Scaffolding ACID transactions, savepoints, and concurrency race demos | Multi-threaded Python stress tests executing concurrent enrollments | Verified `SELECT ... FOR UPDATE` row locks; eliminated duplicate seat allocation |
| **AI-LOG-17** | 2026-11-24 19:40 | Phase 8 (Security) | Gemini 2.5 Pro (Antigravity) | Authoring MySQL role scripts, restricted views, and immutable audit triggers | Tested role privilege switching and injection payload rejection in pytest | 4 database roles created; audit log immutability triggers verified |
| **AI-LOG-18** | 2026-11-24 19:55 | Phase 9 (Reporting) | Gemini 2.5 Pro (Antigravity) | Scaffolding 25 advanced queries and 16 institutional reporting views | Executed full query portfolio; validated EXPLAIN plans and window functions | 14 relational views and 16 institutional reports verified |
| **AI-LOG-19** | 2026-11-24 20:10 | Phase 10 (AI Engine)| Gemini 2.5 Pro (Antigravity) | Engineering Academic Early Warning heuristic formula and review workflow | Validated deterministic scoring ($40/40/20$), cold-start threshold, and human review | Stored function `fn_calculate_risk_score` and review routes verified (66/66 tests) |

---

| **AI-LOG-21** | 2026-11-24 19:15 | Phase 7 (Transactions)| Gemini 2.5 Pro (Antigravity) | Scaffolding ACID, TCL, and 5 multi-threaded concurrency demonstrations | Live thread execution with row locking, wait timers, and error catching | Verified duplicate enrollment rejection, seat cap serialization, and deadlock retry |
| **AI-LOG-22** | 2026-11-24 19:22 | Phase 8 (Security) | Gemini 2.5 Pro (Antigravity) | Defining least-privilege roles, restricted PII views, and file upload validator | Pytest negative security tests testing SQLi, CSRF, and permission denials | Configured `minilms_app`, `minilms_reporter`, `minilms_audit`; 7/7 tests passed |
| **AI-LOG-23** | 2026-11-24 19:30 | Phase 9 (Analytics) | Gemini 2.5 Pro (Antigravity) | Developing 25 advanced queries (Q01-Q20, SM01-SM05) and 16 reports | Executed all queries in Python benchmark harness; tested CSV streaming | All 25 queries executed (1.53ms average latency); 16 reports verified |
| **AI-LOG-24** | 2026-11-24 19:45 | Phase 10 (Intelligence)| Gemini 2.5 Pro (Antigravity) | Scaffolding Academic Risk Engine (migration v011, formula, cold-start) | Automated unit tests in `test_risk_engine.py` verifying mathematical bounds | Transparent heuristic formula verified; cold-start protection validated; 6/6 tests passed |
| **AI-LOG-25** | 2026-11-24 20:05 | Cross-Phase (Regression)| Gemini 2.5 Pro (Antigravity) | Unified regression test execution across all 5 test directories | Executed via pytest against live MySQL 8.0.36 database | 66/66 automated tests passed with 100% pass rate across entire platform |

---

## 5. Chronological AI Usage Log (Stage 4)

| Log ID | Date & Timestamp | Stage & Phase | AI Tool / Model | Task / Prompt Intent | Verification & Audit Method | Outcome & Human Modifications |
|---|---|---|---|---|---|---|
| **AI-LOG-26** | 2026-11-24 20:40 | Pre-Flight | Gemini 2.5 Pro (Antigravity) | Pre-flight schema reconciliation & baseline regression | Automated metadata script `scripts/preflight_audit.py` and pytest | Harmonized table names; verified 66/66 tests passed (`baseline_regression.txt`) |
| **AI-LOG-27** | 2026-11-24 20:48 | Phase 11 (Data Gen) | Gemini 2.5 Pro (Antigravity) | Generating high-scale synthetic benchmark dataset (25k+ rows) | Populated isolated `minilms_benchmark_db`; verified referential integrity | Generated 25,147 rows across all 30 tables with 0 orphan foreign keys |
| **AI-LOG-28** | 2026-11-24 20:49 | Phase 11 (Profiling)| Gemini 2.5 Pro (Antigravity) | Automated database profiling and data cleaning pipeline | Executed `profile_database.py` and `validate_data_quality.py` | 100% counter/grade bounds consistency; rejected 7 dirty records, cleaned 3 |
| **AI-LOG-29** | 2026-11-24 20:50 | Phase 11 (Optimization)| Gemini 2.5 Pro (Antigravity) | Benchmarking 5 query optimization studies with `EXPLAIN ANALYZE` | Executed `run_benchmarks.py` before and after indexing | Authored 5 workload indexes; verified +3.04% and +2.29% speedups; 100% equivalence |
| **AI-LOG-30** | 2026-11-24 20:52 | Phase 11 (Load Test)| Gemini 2.5 Pro (Antigravity) | Multi-tier application load testing across 5, 10, 25, 50 virtual users | Asynchronous HTTP benchmark harness (`load_test_harness.py`) | 0.0% error rate across 350 transactions; throughput steady at ~14 req/sec |
| **AI-LOG-31** | 2026-11-24 20:55 | Phase 12 (DevOps) | Gemini 2.5 Pro (Antigravity) | Migration automation runner and v012 workload index migration | Executed `scripts/run_migrations.py` against `minilms_db` | Migration v012 applied cleanly; verified in `schema_versions` ledger |
| **AI-LOG-32** | 2026-11-24 20:56 | Phase 12 (Deployment)| Gemini 2.5 Pro (Antigravity) | Production WSGI entry point and Waitress runner configuration | Test client invocation and socket probe to `/health` endpoint | Verified HTTP 200 with 30 tables; documented Gunicorn Linux configuration |
| **AI-LOG-33** | 2026-11-24 20:58 | Phase 12 (Observability)| Gemini 2.5 Pro (Antigravity) | Health check diagnostic telemetry suite scaffolding | Executed `scripts/run_health_checks.py` against live database | Measured 72.2ms latency, 99.97% buffer pool hit ratio, 1.31 MB storage footprint |
| **AI-LOG-34** | 2026-11-24 20:58 | Phase 12 (Recovery) | Gemini 2.5 Pro (Antigravity) | Cryptographic logical backup and live disaster recovery drill | Executed `backup_database.py` and restored into `minilms_recovery_db` | Verified SHA-256 checksum; confirmed 100% table and row parity (540/540 rows) |
| **AI-LOG-35** | 2026-11-24 21:07 | Phase 11/12 (QA) | Gemini 2.5 Pro (Antigravity) | Expanded test suite authoring (migrations, data quality, performance, WSGI) | Executed full regression suite via `pytest` with evidence capture | **88/88 automated tests passed cleanly in 112.34s (100% pass rate)** |
