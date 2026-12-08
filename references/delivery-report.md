# Delivery report

Every task ends with this report, in the user's language, short and factual. Only include numbers that were actually measured; write "not measured" otherwise.

```markdown
## گزارش تحویل — <project name> v<version>

**What was done:** 2–4 sentences.

### Size (gzipped)
| File | Before | After |
|---|---|---|
| assets/dist/app.min.js | 84.2 KB | 21.7 KB |
| assets/dist/app.min.css | 31.0 KB | 9.4 KB |
| Total loaded on <page> | … | … |
(from scripts/asset_report.py; "new" when building from scratch)

### Security checklist
- [x] Inputs sanitized / validated, outputs escaped
- [x] Nonce + capability on every state-changing action
- [x] REST routes have real permission_callback
- [x] SQL via prepare / WP APIs only
- [x] No secrets in front-end, repo or logs (scan_secrets.py: 0 findings)
- [x] API calls server-side, rate-limited
- [x] Uploads restricted (or: n/a)
- [x] ABSPATH guard in all PHP files
- [ ] … anything not done, with the reason

### Performance checklist
- [x] Assets load only on: <pages>
- [x] JS deferred, no jQuery dependency (or: why it is needed)
- [x] Fonts woff2 + swap + subset (or: n/a)
- [x] Images sized + lazy (LCP excluded)
- [x] Expensive work cached / in cron
- Lighthouse mobile: <score / LCP / CLS / INP> or "not measured — run PageSpeed Insights on <URL>"

### Compatibility
PHP 8.1–8.4 · WP ≥ 6.4 · WooCommerce HPOS declared (or n/a) · tested with <cache plugin / page builder> (or: not tested)

### Check results
- php -l: all files OK
- wp_audit.py: 0 HIGH, n MEDIUM (listed + justified)
- scan_secrets.py: 0 findings

### Deploy / setup
1. Where to put the API key (e.g. add `define( 'MYP_OPENAI_KEY', 'YOUR_API_KEY_HERE' );` to wp-config.php).
2. Install / update steps, cache to purge.
3. Anything the user must decide or test.
```

Rules:
- Unchecked items are listed with a reason, never silently dropped.
- Don't pad the report. If a section does not apply, write "n/a" in one line.
- If the user asked only for a small snippet, a 3–5 line version of the report is enough (what changed, security notes, where the key goes).
