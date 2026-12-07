# BillBuddy Developer Operating Guide

## 1. Environment & Dependencies

```bash
python -m venv venv
venv\Scripts\activate      # Windows PowerShell
pip install -r requirements.txt
```

## 2. Launching Locally

```bash
python run.py
```

Open `http://127.0.0.1:5000`. On initial launch outside `TestConfig`, SQLite tables and starter demo accounts (`ananya@billbuddy.in`, `rohan@billbuddy.in`, `admin@billbuddy.in`) seed automatically.

## 3. Running Tests & Health Diagnostics

```bash
python -m pytest -v
python scripts/verify_platform.py
```

All tests execute cleanly under `TestConfig` using isolated in-memory SQLite (`sqlite:///:memory:`).

## 4. Configuration Keys (`config.py`)

- `SECRET_KEY`: Flask session & CSRF signing key.
- `DATABASE_URL`: Optional SQLAlchemy database connection URI.
