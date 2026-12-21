# Contributing to MiniLMS

Thank you for your interest in contributing to MiniLMS.

## Local Setup

1. Fork and clone the repository.
2. Create a virtual environment and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and configure isolated local MySQL 8.0 credentials (`DB_USER=minilms_app`, never `root` in production).
4. Initialize the schema and run migrations (`v001`–`v013`).

## Guidelines

- **Branches:** Create feature/fix branches (e.g., `feat/short-name`, `fix/short-name`).
- **Commits:** Use concise Conventional Commit prefixes (`feat:`, `fix:`, `docs:`, `chore:`, `test:`, `ci:`).
- **Database Changes:** Never edit applied historical migrations. Add a new versioned script under `database/migrations/` and a matching compensating rollback script under `database/rollback/`.
- **Security:** Never commit `.env` files, passwords, private keys, or real student PII. Use parameterized SQL queries (`%s`) everywhere.
- **Testing:** Run `pytest tests -v` and ensure all tests pass before opening a pull request.
