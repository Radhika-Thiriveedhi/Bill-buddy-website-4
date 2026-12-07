# BillBuddy — Shared Expense & Group Settlement Platform

[![Python](https://img.shields.io/badge/Python-3.11-1B6B50.svg)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0-C9643B.svg)](https://flask.palletsprojects.com)
[![Tests](https://img.shields.io/badge/Tests-43_Passing-1B6B50.svg)](#running-tests)
[![CI](https://github.com/Radhika-Thiriveedhi/Bill-buddy-website-4/actions/workflows/ci.yml/badge.svg)](https://github.com/Radhika-Thiriveedhi/Bill-buddy-website-4/actions/workflows/ci.yml)

BillBuddy is a full-stack FinTech web application built with **Python, Flask, SQLAlchemy, SQLite, Bootstrap 5, Chart.js, ReportLab, and Pytest**. It helps roommates, travel groups, office teams, and families track shared bills, split costs accurately, simplify circular debts, and export clean financial reports.

## Key Features
- **Three User Roles**:
  - **Group Member**: Creates groups, records expenses, views balances, sends reminders, and records external settlements.
  - **Group Organizer**: Automatically assigned to group creators; manages group settings, monthly budgets, custom categories, and member roles/invitations.
  - **Platform Admin**: Dedicated admin dashboard with user activation/role controls, group monitoring, activity timeline, and reported expense resolution.
- **Exact Integer-Paisa Accounting**: Monetary values are stored as integer minor units (`paise`) to prevent floating-point rounding drift.
- **Three Split Methods**: Equal split (with deterministic remainder handling), Custom amount split, and Percentage split (validated to sum to 100%).
- **Simplified Debt Settlement**: Greedy minimum cash-flow optimization eliminates circular debts (e.g., `A → B → C → A` cancels to zero transfers).
- **Multi-Currency, Recurring Expenses, Receipts & Budgets**: Explicit exchange rate conversion records, weekly/monthly/yearly recurring templates, receipt uploads, and monthly budget alerts.
- **Reports & Exports**: Interactive Chart.js visualizations, CSV report downloads, and styled ReportLab PDF statements.

## Setup & Running Locally

```bash
cd BillBuddy
pip install -r requirements.txt
python run.py
```

Open `http://127.0.0.1:5000` in your browser. On first launch, `instance/billbuddy.db` is created automatically and seeded with starter groups and demo accounts:
- **Member / Group Organizer**: `ananya@billbuddy.in` / `Member@123`
- **Member**: `rohan@billbuddy.in` / `Member@123`
- **Platform Admin**: `admin@billbuddy.in` / `Admin@123`

## Running Tests

```bash
cd BillBuddy
python -m pytest -v
python scripts/verify_platform.py
```

## JSON API Endpoints

- `GET /health` — Service readiness status (`status: ok`)
- `GET /api/stats` — Live community user, group, expense, and settlement counts
- `GET /dashboard/api/summary` — Authenticated member balance summary in paise
- `GET /balances/api/overview` — Authenticated detailed contribution and share totals
- `GET /notifications/api/unread-count` — Unread alert counter for signed-in user
- `GET /reports/api/summary` — User expense and category analytics summary
- `GET /groups/api/summary` — Active, archived, and invited group overview
- `GET /expenses/api/summary` — Group-filtered expense count and totals in paise
- `GET /settlements/api/overview` — Recorded settlements and pending transfers
- `GET /admin/api/summary` — Admin-only platform KPI metrics

## Contributors

See [CONTRIBUTORS.md](CONTRIBUTORS.md).

## Documentation & Policies

- [System Architecture](docs/ARCHITECTURE.md) • [JSON API & Export Reference](docs/API_REFERENCE.md) • [Developer Guide](docs/DEVELOPER_GUIDE.md)
- [Contributing Guidelines](CONTRIBUTING.md) • [Code of Conduct](CODE_OF_CONDUCT.md) • [Security Policy](SECURITY.md) • [Changelog](CHANGELOG.md)
