# BillBuddy JSON API & Export Reference

| Endpoint | Auth Scope | Purpose |
| --- | --- | --- |
| `GET /health` | Public | Service readiness probe (`{"status": "ok", "service": "BillBuddy"}`) |
| `GET /api/stats` | Public | Live user, group, expense, and settlement counts |
| `GET /dashboard/api/summary` | Login | Member owed, owe, net balance (`paise`), and group count |
| `GET /balances/api/overview` | Login | Detailed user contribution, share, and net balance (`paise`) |
| `GET /notifications/api/unread-count` | Login | Unread alert count for current user |
| `GET /reports/api/summary` | Login | Total spent, total settled, expense count, and categories |
| `GET /admin/api/summary` | Admin | Platform-wide KPI counts and open report tally |
| `GET /reports/export/csv` | Login | Download CSV financial breakdown (`?group_id=`, `?year=`) |
| `GET /reports/export/pdf` | Login | Download ReportLab PDF statement (`?group_id=`, `?year=`) |
| `GET /groups/api/summary` | Login | Active, archived, and invited group summary for user |
| `GET /expenses/api/summary` | Login | Expense count and total amount (`paise`), optional `?group_id=` |
| `GET /settlements/api/overview` | Login | Settlement count, settled total (`paise`), pending transfers |
