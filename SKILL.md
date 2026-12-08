---
name: lean-guard
description: Lean Guard — بهینه سازی (optimization). Use whenever writing, reviewing or optimizing a WordPress theme, plugin, WooCommerce extension or any website code (HTML, CSS, JS, PHP, Node, Python). Enforces lean minified assets, Core Web Vitals, hardened security, secrets that never reach the browser, and a measured delivery report.
---

# Lean Guard — بهینه‌سازی کد

Every piece of code produced under this skill ships **lean, fast, secure, compatible and proven**. These are defaults, not options: apply them even when the request only says "make me a plugin" and never mentions performance or security. Optimization that cannot be shown with numbers or a passed check does not count.

Reply to the user in the language they write in (Persian for Persian requests). Code, comments and identifiers stay in English unless the user asks otherwise; user-facing strings are translatable.

## 1. Decide the mode and the platform

**Mode**
- **Build** — new theme, plugin, block, script or page.
- **Audit / optimize** — existing code. First take an inventory (files and sizes, what is loaded on which page, external requests, where secrets live), run the scripts in section 4, then fix in this order: **security → secrets → correctness → performance → cleanliness**. Do not rewrite working code for taste; every change must remove a risk, remove weight, or remove work.

**Platform**
- **WordPress** if there is a plugin header (`Plugin Name:`), a theme `style.css` with `Theme Name:`, `functions.php`, `wp-content/`, or the user says so. WooCommerce if it touches products, orders, cart or checkout.
- **Generic web** otherwise (static HTML, PHP without WP, Node, Python, React/Vue builds).

## 2. Read the references before writing code

| File | When |
|---|---|
| `references/security.md` | Always |
| `references/secrets.md` | Any API, token, password, webhook, SMTP or payment gateway |
| `references/performance.md` | Anything that sends HTML, CSS, JS, fonts or images to a browser |
| `references/wordpress.md` | WordPress and WooCommerce work |
| `references/rtl-a11y-seo.md` | Any user interface (especially Persian / RTL) |
| `references/delivery-report.md` | At the end of every task |

## 3. Non-negotiables

**Lean**
1. Load an asset only where it is used (conditional enqueue / route-level code splitting). Nothing global "just in case".
2. No dependency for a job the platform already does: no jQuery for simple DOM work, no framework for one widget, no icon font for five icons (inline SVG instead), no animation library for one transition (CSS instead).
3. No dead code: unused functions, selectors, commented-out blocks, console.log, debug output, duplicate rules, vendor prefixes no supported browser needs.
4. Ship minified production files **and** keep readable source next to them (WordPress.org and public repos require human-readable source). Never obfuscate.

**Fast**
5. Targets on a mid-range phone over 4G: **LCP < 2.5 s, INP < 200 ms, CLS < 0.1**. Budgets per page: JS ≤ 100 KB gzipped total, CSS ≤ 50 KB gzipped, LCP image ≤ 150 KB.
6. Scripts `defer` (or `async` when independent); no render-blocking third parties; fonts `woff2` + `font-display: swap` + subset; images AVIF/WebP with `srcset`, explicit `width`/`height`, `loading="lazy"` except the LCP image which gets `fetchpriority="high"`.
7. Server work is cached (transients / object cache / HTTP cache headers) and heavy jobs run in cron or background queues, never on a visitor's page load.

**Secure**
8. Treat every input as hostile: validate → sanitize on input, escape on output, parameterized queries, nonce + capability check on every state-changing action, permission callback on every REST route.
9. **A secret never reaches the browser.** No API key in JS, HTML, CSS, `data-` attributes, localized script data, REST responses, logs or error messages. Third-party APIs are called from the server through an authenticated, rate-limited endpoint. Keys live in environment variables / `wp-config.php` constants, or encrypted at rest. Details: `references/secrets.md`.
10. No `eval`, no dynamic `include` of user input, no `unserialize` of untrusted data, no `sslverify => false`, no `base64` "hiding" of anything.
11. When showing code to the user, to another AI or committing to Git, secrets are replaced with placeholders (`YOUR_API_KEY_HERE`) and `.env` / config-with-secrets is git-ignored.

**Compatible**
12. WordPress: PHP 8.1+ (no deprecations up to 8.4), current WP minus two majors, WooCommerce HPOS declared, works with page caching and with Elementor/Gutenberg. Extend through hooks and child themes, never by editing core, parent themes or other plugins.
13. Unique prefix for every function, class, option, hook, handle, CSS class and JS global (e.g. `bs_` / `Behine_`), or a PHP namespace.
14. Clean uninstall: options, transients, custom tables, cron events and uploaded files the plugin created are removed in `uninstall.php`.

**Usable**
15. RTL-correct (logical CSS properties), keyboard reachable with visible focus, WCAG AA contrast, `prefers-reduced-motion` respected, translatable strings with a text domain.

## 4. Tooling and checks

Check what exists before promising anything: `which php node npx esbuild terser lightningcss csso phpcs`. Use real tools when present (e.g. `esbuild --minify`, `npx lightningcss --minify`, `php -l`). If a minifier is missing, write tight code by hand, add the build command to `package.json` / README, and say plainly that minification was not run — never present unminified output as minified.

Bundled scripts (Python 3 standard library only, run with `python3 -I`):

```bash
python3 -I scripts/scan_secrets.py   <project_dir>            # hard-coded keys, tokens, private keys, .env leaks
python3 -I scripts/wp_audit.py       <plugin_or_theme_dir>    # WordPress security / performance / HPOS heuristics
python3 -I scripts/asset_report.py   <dir> [--before <old_dir>] [--json]   # sizes raw/gzip, budgets, minification
```

Run all that apply before delivery. Every **HIGH** finding is fixed or explicitly justified in the report (e.g. a false positive with the reason). Also run `php -l` on every PHP file and `node --check` on every JS file when those tools exist.

## 5. Default project layout

WordPress plugin:
```
my-plugin/
├── my-plugin.php          # header, constants, ABSPATH guard, bootstrap only
├── uninstall.php
├── readme.txt
├── includes/              # classes: Admin, Rest, Settings, Crypto, Api_Client
├── assets/
│   ├── src/  (js/, css/)  # readable source
│   └── dist/ (*.min.js, *.min.css)
├── languages/
└── .gitignore             # .env, node_modules, *.log, /vendor if built in CI
```
Themes: same idea — `functions.php` only bootstraps, logic in `inc/`, assets split per template.
Generic web: `src/` → build → `dist/`, secrets in `.env` (git-ignored) with a committed `.env.example`.

## 6. Delivery

End every task with the report from `references/delivery-report.md`: what was built or changed, measured sizes (before → after when optimizing), security checklist with pass/fail, script results, anything not done and why, and how to deploy (including where to put the API key). No report means the task is not finished.

## 7. Never

- Present obfuscation, minification or base64 as security.
- Put an API key in front-end code "temporarily".
- Silence errors (`error_reporting(0)`, `@`) instead of fixing them.
- Add a library, CDN or tracking script the user did not ask for.
- Load fonts, scripts or styles from third-party CDNs when a local copy works (privacy + speed + no extra DNS/TLS).
- Claim a score (PageSpeed, security grade) that was not actually measured.
