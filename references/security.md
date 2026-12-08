# Security (all platforms)

Priority order when auditing: remote code execution / SQL injection → auth & access control → XSS / CSRF → secrets → information leaks → hardening.

## Input → processing → output

1. **Validate** type, length, format, allow-list (enums, IDs, MIME types). Reject, don't "fix", anything invalid.
2. **Sanitize** on input for storage (strip what is not allowed).
3. **Escape** on output, late, for the exact context: HTML body, attribute, URL, JS, CSS, SQL. Escaping on input is not a substitute.
4. **Parameterize** every query (prepared statements / `$wpdb->prepare`). Never concatenate input into SQL, shell commands, file paths or `include`.

## Access control

- Every state-changing request (create/update/delete/send/pay) needs: authentication, authorization (capability/role check on *this* object — check ownership, not only role) and CSRF protection (nonce / SameSite cookie + token).
- Deny by default. Public endpoints are explicit and reviewed.
- IDs from the client are untrusted: re-check that the current user may access that ID (IDOR).

## Files

- Uploads: allow-list extensions **and** verify real MIME; random file names; store outside executable paths or block execution (`.htaccess` / nginx rule); size limits; never trust client-provided paths (`../`).
- No direct access to PHP includes (`defined('ABSPATH') || exit;` in WP; front controller elsewhere).
- Do not ship `.git`, `.env`, backups (`*.bak`, `*.zip`, `*.sql`), `phpinfo()`, test or debug files.

## Dangerous functions

Avoid or tightly control: `eval`, `assert` with strings, `create_function`, `preg_replace` with `/e`, `unserialize` on untrusted data (use JSON), `extract`, `system/exec/shell_exec/passthru/proc_open`, dynamic `include/require`, `innerHTML`/`document.write`/`insertAdjacentHTML` with untrusted data (use `textContent` or sanitize), `new Function`, `setTimeout(string)`.

## Transport and headers

- HTTPS only; TLS verification never disabled; HSTS when the whole site is HTTPS.
- Recommended headers (server or `send_headers` hook): `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `X-Frame-Options: SAMEORIGIN` (or CSP `frame-ancestors`), `Permissions-Policy` limiting camera/mic/geolocation. Content-Security-Policy where feasible — which is why inline `<script>`/`onclick=` should be avoided.
- Cookies you set: `Secure; HttpOnly; SameSite=Lax` (or Strict).

## Abuse resistance

- Rate-limit login, forms, search, AI/API proxies, password reset, OTP/SMS sending.
- Forms: nonce + honeypot field + server-side validation; CAPTCHA only when abuse is real.
- Do not reveal whether a username/email exists in error messages.

## Errors and logs

- Users see a plain message that says what to do; details go to the server log.
- Never log secrets, passwords, full card data, OTPs or full personal data; mask (`09******123`).
- Production: `display_errors = Off`, `WP_DEBUG_DISPLAY = false`.

## Dependencies

- Pin versions with lockfiles (`composer.lock`, `package-lock.json`); run `composer audit` / `npm audit --omit=dev` / `pip-audit` when available.
- Prefer zero dependencies for small features. Every library is attack surface and weight.
- Bundle third-party assets locally instead of hot-linking CDNs (supply-chain + privacy); if a CDN is unavoidable, use Subresource Integrity (`integrity` + `crossorigin`).

## Front-end JavaScript

- No secrets (see `secrets.md`). No business rules whose bypass costs money (prices, discounts, limits) — re-check on server.
- Build DOM with `textContent` / `createElement`; when HTML is required, sanitize with an allow-list.
- `postMessage`: verify `event.origin`. `target="_blank"` links get `rel="noopener"`.
- Store nothing sensitive in `localStorage` (readable by any XSS).
