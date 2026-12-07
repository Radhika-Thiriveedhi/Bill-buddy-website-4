# BillBuddy — Shared Expense & Group Settlement Platform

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
pytest -v
```

## JSON API Endpoints

- `GET /health` — Service readiness status (`status: ok`)
- `GET /api/stats` — Live community user, group, expense, and settlement counts
- `GET /dashboard/api/summary` — Authenticated member balance summary in paise
- `GET /balances/api/overview` — Authenticated detailed contribution and share totals
- `GET /notifications/api/unread-count` — Unread alert counter for signed-in user
- `GET /reports/api/summary` — User expense and category analytics summary
- `GET /admin/api/summary` — Admin-only platform KPI metrics

## Contributors

See [CONTRIBUTORS.md](CONTRIBUTORS.md).
