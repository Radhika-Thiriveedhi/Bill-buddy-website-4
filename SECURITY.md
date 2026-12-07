# Security Policy

## Supported Version

| Branch | Status |
| --- | --- |
| `main` (v1.2.x) | Active |
| `< v1.0.0` | Unsupported |

## Built-in Security Safeguards

- **Authentication & CSRF**: Credentials use Werkzeug password hashing alongside `Flask-WTF` CSRF protection (`WTF_CSRF_ENABLED = True` outside isolated `TestConfig`).
- **Session & Response Hardening**: Responses attach `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, and `Referrer-Policy` headers alongside `HttpOnly` and `SameSite=Lax` session cookies.
- **Upload Allowlist**: Uploaded images and receipts pass extension filtering and sanitized filename generation (`save_uploaded_file`).
- **Role & Group Isolation**: Group membership (`@require_group_member`, `@require_group_organizer`) and admin checks (`@admin_required`) enforce strict server-side authorization.

## Reporting a Vulnerability

Please report suspected vulnerabilities privately to `radhikathiriveedhi@gmail.com` with steps to reproduce and affected modules.
