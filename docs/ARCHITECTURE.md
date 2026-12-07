# BillBuddy System Architecture

BillBuddy separates HTTP route controllers, exact integer-paise financial services, WTForms validators, and relational SQLAlchemy models:

- **Application Factory (`app/__init__.py`)**: Registers 10 blueprints (`auth`, `dashboard`, `groups`, `members`, `expenses`, `balances`, `settlements`, `reports`, `notifications`, `admin`), installs Jinja currency formatters, configures error pages (`403`, `404`, `500`), and attaches HTTP security headers.
- **Domain Services (`app/services/`)**:
  - `split_service`: Equal split with remainder distribution, custom split, and percentage split.
  - `balance_service`: Exact minor-unit (`paise`) group ledger & greedy minimum-cash-flow debt simplification.
  - `expense_service` & `settlement_service`: Multi-currency exchange conversion and transfer validation.
  - `report_service`: Chart aggregation, CSV streams, and ReportLab PDF statement exports.
  - `notification_service`: Activity auditing and in-app notification queues.
- **Database Models (`app/models/`)**: `User`, `Group`, `GroupMember`, `Category`, `Expense`, `ExpenseSplit`, `Settlement`, `Notification`, and `ActivityLog`.
