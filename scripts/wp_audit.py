#!/usr/bin/env python3
"""Heuristic security / performance / compatibility audit for a WordPress plugin or theme.

Usage: python3 -I wp_audit.py <plugin_or_theme_dir> [--json]
Heuristics, not proof: review every finding; mark false positives in the delivery report.
Exit code 1 if any HIGH finding. Standard library only.
"""
import json
import os
import re
import sys

SKIP_DIRS = {".git", "node_modules", "vendor", "languages", "tests", "test"}

SANITIZERS = re.compile(
    r"sanitize_\w+|absint|intval|floatval|\(int\)|\(float\)|\(bool\)|wp_unslash|isset|empty|"
    r"wp_verify_nonce|check_ajax_referer|check_admin_referer|esc_\w+|wp_kses\w*|is_numeric|in_array|"
    r"array_key_exists|filter_var|filter_input|rest_sanitize_\w+|wc_clean|ctype_\w+|preg_match")
ESCAPERS = re.compile(
    r"esc_\w+|wp_kses\w*|absint|intval|\(int\)|wp_json_encode|json_encode|number_format\w*|wc_price|"
    r"selected\(|checked\(|disabled\(|wp_nonce_field|submit_button|settings_fields|do_settings_sections|"
    r"get_\w+_template|the_\w+\(|wp_\w+_url\(|__\(\s*['\"]|_e\(|wp_get_attachment_image")

RULES = [
    ("HIGH", "eval()", re.compile(r"\beval\s*\(")),
    ("HIGH", "create_function()", re.compile(r"\bcreate_function\s*\(")),
    ("HIGH", "shell execution", re.compile(r"\b(?:shell_exec|exec|system|passthru|proc_open|popen)\s*\(")),
    ("HIGH", "TLS verification disabled", re.compile(r"sslverify['\"]?\s*=>\s*false|CURLOPT_SSL_VERIFYPEER\s*,\s*(?:false|0)", re.I)),
    ("HIGH", "unserialize() — use JSON for untrusted data", re.compile(r"\bunserialize\s*\(\s*\$_")),
    ("HIGH", "dynamic include from input", re.compile(r"\b(?:include|require)(?:_once)?\s*\(?[^;]*\$_(?:GET|POST|REQUEST|COOKIE)")),
    ("MEDIUM", "base64_decode() — often used to hide code", re.compile(r"\bbase64_decode\s*\(")),
    ("MEDIUM", "extract()", re.compile(r"\bextract\s*\(")),
    ("MEDIUM", "unserialize()", re.compile(r"\bunserialize\s*\((?!\s*\$_)")),
    ("MEDIUM", "is_admin() used as permission check?", re.compile(r"if\s*\(\s*!?\s*is_admin\s*\(\s*\)\s*\)\s*\{?\s*(?:return|wp_die|die|exit)")),
    ("MEDIUM", "file_get_contents on URL — use wp_remote_get", re.compile(r"file_get_contents\s*\(\s*['\"]https?://")),
    ("MEDIUM", "curl_* — use the WP HTTP API", re.compile(r"\bcurl_init\s*\(")),
    ("LOW", "errors silenced", re.compile(r"error_reporting\s*\(\s*0\s*\)|ini_set\s*\(\s*['\"]display_errors")),
    ("LOW", "posts_per_page => -1 (unbounded query)", re.compile(r"(?:posts_per_page|numberposts)['\"]?\s*=>\s*-1")),
    ("LOW", "jQuery dependency — needed?", re.compile(r"wp_enqueue_script\s*\([^;]*['\"]jquery['\"]")),
    ("LOW", "external CDN asset — self-host if possible", re.compile(r"wp_enqueue_(?:script|style)\s*\([^;]*['\"]https?://(?!['\"])", re.S)),
    ("LOW", "inline <script> — prefer enqueued file (CSP)", re.compile(r"<script(?![^>]*\bsrc=)(?![^>]*application/(?:ld\+)?json)[^>]*>", re.I)),
]


def php_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for n in filenames:
            if n.endswith(".php"):
                yield os.path.join(dirpath, n)


def add(findings, sev, rule, file, line, detail=""):
    findings.append({"severity": sev, "rule": rule, "file": file, "line": line, "detail": detail.strip()[:140]})


def audit(root):
    findings = []
    all_text = {}
    for path in php_files(root):
        rel = os.path.relpath(path, root)
        try:
            text = open(path, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        all_text[rel] = text
        lines = text.splitlines()
        head = "\n".join(lines[:40])
        is_silence = len(text.strip()) < 60 and "silence" in text.lower()

        if not is_silence and not re.search(r"ABSPATH|WP_UNINSTALL_PLUGIN|WPINC", head) \
                and not re.search(r"^\s*(?:namespace|declare)\b", head, re.M):
            add(findings, "MEDIUM", "missing ABSPATH guard (direct access)", rel, 1)

        for i, line in enumerate(lines, 1):
            s = line.strip()
            if s.startswith(("//", "*", "/*", "#")):
                continue
            for sev, rule, rx in RULES:
                if rx.search(line):
                    add(findings, sev, rule, rel, i, s)
            if re.search(r"\$_(?:GET|POST|REQUEST|COOKIE|SERVER|FILES)\s*\[", line) and not SANITIZERS.search(line):
                add(findings, "HIGH", "superglobal used without sanitize/validate", rel, i, s)
            if re.search(r"\b(?:echo|print)\b", line) and "$" in line and not ESCAPERS.search(line):
                add(findings, "MEDIUM", "possibly unescaped output", rel, i, s)
            if re.search(r"\$wpdb->(?:query|get_results|get_var|get_row|get_col)\s*\(", line) \
                    and "prepare" not in line and re.search(r"\$(?!wpdb\b)\w+|\{\$", line.split("(", 1)[1]):
                # allow table-name only interpolation like {$wpdb->prefix}
                if not re.fullmatch(r".*\{\$wpdb->\w+\}[^$]*", line):
                    add(findings, "HIGH", "SQL with variables but no $wpdb->prepare()", rel, i, s)

        # REST routes without permission_callback
        for m in re.finditer(r"register_rest_route\s*\(", text):
            chunk = text[m.start(): m.start() + 1500]
            ln = text.count("\n", 0, m.start()) + 1
            if "permission_callback" not in chunk:
                add(findings, "HIGH", "REST route without permission_callback", rel, ln)
            elif re.search(r"permission_callback['\"]?\s*=>\s*['\"]__return_true", chunk):
                add(findings, "LOW", "public REST route (__return_true) — confirm it is read-only and rate-limited", rel, ln)

        # AJAX handlers without nonce
        if re.search(r"add_action\s*\(\s*['\"]wp_ajax_", text) and not re.search(
                r"check_ajax_referer|wp_verify_nonce|check_admin_referer", text):
            add(findings, "HIGH", "AJAX handler file has no nonce check", rel, 0)
        if re.search(r"add_action\s*\(\s*['\"]wp_ajax_", text) and "current_user_can" not in text:
            add(findings, "MEDIUM", "AJAX handler file has no capability check", rel, 0)

        # Form processing without nonce
        if re.search(r"\$_POST\s*\[", text) and not re.search(
                r"wp_verify_nonce|check_admin_referer|check_ajax_referer|settings_fields|register_setting", text):
            add(findings, "HIGH", "processes $_POST without nonce verification", rel, 0)

        # Options autoload
        for m in re.finditer(r"\b(add_option|update_option)\s*\(([^;]*)\);", text):
            args = m.group(2)
            depth, parts, cur = 0, [], ""
            for ch in args:
                if ch in "([{":
                    depth += 1
                elif ch in ")]}":
                    depth -= 1
                if ch == "," and depth == 0:
                    parts.append(cur)
                    cur = ""
                else:
                    cur += ch
            parts.append(cur)
            need = 4 if m.group(1) == "add_option" else 3
            if len(parts) < need:
                ln = text.count("\n", 0, m.start()) + 1
                add(findings, "LOW", f"{m.group(1)} without explicit autoload (set false if not needed on every page)", rel, ln)

        # Enqueue on every page
        if re.search(r"add_action\s*\(\s*['\"]wp_enqueue_scripts", text) and re.search(r"wp_enqueue_(?:script|style)", text) \
                and not re.search(r"\bis_(?:singular|page|single|front_page|home|archive|product|shop|cart|checkout|woocommerce|tax|category|admin)\b|has_shortcode|has_block|return;", text):
            add(findings, "LOW", "front-end assets may load on every page — enqueue conditionally", rel, 0)
        if re.search(r"add_action\s*\(\s*['\"]admin_enqueue_scripts", text) and not re.search(r"\$hook|get_current_screen|\$screen", text):
            add(findings, "LOW", "admin assets may load on every admin screen — check $hook_suffix", rel, 0)

        # HPOS
        if re.search(r"get_post_meta\s*\(\s*\$order|shop_order['\"]", text):
            add(findings, "MEDIUM", "order data via post APIs — use wc_get_order()/->get_meta() (HPOS)", rel, 0)
        if re.search(r"\$wpdb->posts[^;]*shop_order|post_type\s*=\s*['\"]shop_order", text):
            add(findings, "MEDIUM", "direct SQL on orders in posts table — breaks with HPOS", rel, 0)

        # PHP 8.2 deprecations
        if re.search(r"\"[^\"]*\$\{\w+", text):
            add(findings, "LOW", "${var} string interpolation deprecated in PHP 8.2", rel, 0)

    # Project-level checks
    joined = "\n".join(all_text.values())
    main_plugin = [f for f, t in all_text.items() if re.search(r"^\s*\*?\s*Plugin Name\s*:", t, re.M)]
    is_theme = os.path.exists(os.path.join(root, "style.css")) and "Theme Name" in open(
        os.path.join(root, "style.css"), encoding="utf-8", errors="ignore").read(2000)
    if main_plugin:
        if not os.path.exists(os.path.join(root, "uninstall.php")) and "register_uninstall_hook" not in joined:
            add(findings, "LOW", "no uninstall.php — plugin data stays in the database after deletion", ".", 0)
        if re.search(r"\bwc_|WooCommerce|woocommerce_", joined) and "custom_order_tables" not in joined:
            add(findings, "MEDIUM", "uses WooCommerce but does not declare HPOS compatibility", main_plugin[0], 0)
        header = all_text[main_plugin[0]][:3000]
        for key in ("Requires PHP", "Requires at least", "Text Domain", "Version"):
            if key not in header:
                add(findings, "LOW", f"plugin header missing '{key}'", main_plugin[0], 0)
    if not main_plugin and not is_theme:
        add(findings, "INFO", "no plugin header or theme style.css found — is this the right folder?", ".", 0)
    return findings


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args or not os.path.isdir(args[0]):
        print(__doc__)
        sys.exit(2)
    findings = audit(args[0])
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2, "INFO": 3}
    findings.sort(key=lambda f: (order[f["severity"]], f["file"], f["line"]))
    if "--json" in sys.argv:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
    else:
        counts = {k: sum(1 for f in findings if f["severity"] == k) for k in order}
        print("wp_audit: " + ", ".join(f"{v} {k}" for k, v in counts.items()))
        for f in findings:
            loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
            print(f"[{f['severity']}] {f['rule']}\n        {loc}" + (f"  →  {f['detail']}" if f["detail"] else ""))
    sys.exit(1 if any(f["severity"] == "HIGH" for f in findings) else 0)


if __name__ == "__main__":
    main()
