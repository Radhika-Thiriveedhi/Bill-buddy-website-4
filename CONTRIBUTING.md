# Contributing to BillBuddy

Thank you for helping improve **BillBuddy** across exact integer-paise expense accounting, multi-currency conversion, split precision, simplified settlements, and exports.

## Local Workflow

1. Create a virtual environment and install dependencies:
   ```bash
   python -m venv venv
   pip install -r requirements.txt
   ```
2. Run the full test suite and platform diagnostic check before opening any pull request:
   ```bash
   python -m pytest -v
   python scripts/verify_platform.py
   ```

## Guidelines

- Keep routes concise and encapsulate domain logic inside `app/services/`.
- Use integer minor units (`paise`) for all monetary arithmetic to avoid floating-point rounding drift.
- Isolate tests via `TestConfig` (`sqlite:///:memory:`) so local `instance/billbuddy.db` is never mutated.
- Use Conventional Commits (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `ci:`).
