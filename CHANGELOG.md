# Changelog

## [1.2.0] - 2026-12-07

### Added
- GitHub Actions CI pipeline (`.github/workflows/ci.yml`), `pytest.ini`, and expanded `.gitignore`.
- Developer and community policies (`CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`) and technical manuals (`docs/ARCHITECTURE.md`, `docs/API_REFERENCE.md`, `docs/DEVELOPER_GUIDE.md`).
- Default HTTP security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`) and session cookie hardening (`HttpOnly`, `SameSite=Lax`).
- Automated platform diagnostic probe (`scripts/verify_platform.py`) and E2E group settlement integration suite (`tests/test_integration.py`).
- Public & authenticated JSON API endpoints (`/health`, `/api/stats`, `/dashboard/api/summary`, `/groups/api/summary`, `/expenses/api/summary`, `/balances/api/overview`, `/settlements/api/overview`, `/notifications/api/unread-count`, `/reports/api/summary`, `/admin/api/summary`).

## [1.0.0] - 2026-12-02

### Added
- Added brand asset `app/static/images/default-avatar.png`
- Added brand asset `app/static/images/hero-image.png`
- Added brand asset `app/static/images/logo.png`
