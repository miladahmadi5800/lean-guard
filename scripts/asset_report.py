#!/usr/bin/env python3
"""Report front-end asset sizes (raw + gzip), budget violations and unminified files.

Usage:
  python3 -I asset_report.py <dir>                       # sizes + checks
  python3 -I asset_report.py <dir> --before <old_dir>    # before → after comparison
  python3 -I asset_report.py <dir> --json
Standard library only (Brotli shown if the 'brotli' module happens to be installed).
"""
import gzip
import json
import os
import sys

SKIP_DIRS = {".git", "node_modules", "vendor", "__pycache__"}
KINDS = {
    ".js": "js", ".mjs": "js", ".css": "css",
    ".woff2": "font", ".woff": "font", ".ttf": "font", ".otf": "font", ".eot": "font",
    ".jpg": "img", ".jpeg": "img", ".png": "img", ".gif": "img", ".webp": "img", ".avif": "img", ".svg": "img",
    ".mp4": "video", ".webm": "video",
}
# per-file budgets (bytes); gzip for text, raw for binary
BUDGET = {"js": 50_000, "css": 30_000, "font": 60_000, "img": 200_000, "video": 2_000_000}

try:
    import brotli  # type: ignore
except Exception:  # pragma: no cover
    brotli = None


def human(n):
    if n is None:
        return "—"
    for unit in ("B", "KB", "MB"):
        if n < 1024 or unit == "MB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


def looks_unminified(path, data):
    name = os.path.basename(path)
    if ".min." in name or len(data) < 2000:
        return False
    text = data.decode("utf-8", errors="ignore")
    lines = text.count("\n") + 1
    avg = len(text) / lines
    comments = text.count("/*") + text.count("\n//")
    return avg < 120 or comments > 20


def collect(root):
    out = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for n in filenames:
            ext = os.path.splitext(n)[1].lower()
            kind = KINDS.get(ext)
            if not kind:
                continue
            p = os.path.join(dirpath, n)
            rel = os.path.relpath(p, root)
            with open(p, "rb") as fh:
                data = fh.read()
            text_like = kind in ("js", "css") or ext == ".svg"
            gz = len(gzip.compress(data, 9)) if text_like else None
            br = len(brotli.compress(data)) if (brotli and text_like) else None
            issues = []
            size_for_budget = gz if gz is not None else len(data)
            if size_for_budget > BUDGET[kind]:
                issues.append(f"over budget ({human(BUDGET[kind])}{' gz' if gz is not None else ''})")
            if kind in ("js", "css") and looks_unminified(p, data):
                in_src = any(part in ("src", "source", "scss") for part in rel.split(os.sep))
                if not in_src:
                    issues.append("looks unminified")
            if kind == "font" and ext != ".woff2":
                issues.append("use woff2")
            if kind == "img" and ext in (".png", ".jpg", ".jpeg", ".gif") and len(data) > 100_000:
                issues.append("convert to WebP/AVIF")
            if ext == ".gif":
                issues.append("GIF → muted <video> or WebP")
            out[rel] = {"kind": kind, "raw": len(data), "gzip": gz, "brotli": br, "issues": issues}
    return out


def main():
    args = sys.argv[1:]
    if not args or not os.path.isdir(args[0]):
        print(__doc__)
        sys.exit(2)
    root = args[0]
    before = None
    if "--before" in args:
        bdir = args[args.index("--before") + 1]
        before = collect(bdir)
    now = collect(root)

    if "--json" in args:
        print(json.dumps({"after": now, "before": before}, indent=2))
        return

    has_br = brotli is not None
    header = "| File | Type | Raw | Gzip |" + (" Brotli |" if has_br else "") + (" Before (gz/raw) |" if before else "") + " Notes |"
    print(header)
    print("|" + "---|" * (header.count("|") - 1))
    totals = {}
    for rel in sorted(now, key=lambda r: (now[r]["kind"], -now[r]["raw"])):
        f = now[rel]
        t = totals.setdefault(f["kind"], [0, 0])
        t[0] += f["raw"]
        t[1] += f["gzip"] or f["raw"]
        row = f"| {rel} | {f['kind']} | {human(f['raw'])} | {human(f['gzip'])} |"
        if has_br:
            row += f" {human(f['brotli'])} |"
        if before is not None:
            b = before.get(rel)
            row += f" {human((b['gzip'] or b['raw'])) if b else 'new'} |"
        row += f" {', '.join(f['issues']) or 'ok'} |"
        print(row)
    print()
    for kind, (raw, gz) in totals.items():
        line = f"Total {kind}: {human(raw)} raw, {human(gz)} gzip/raw"
        if before is not None:
            braw = sum(v["raw"] for v in before.values() if v["kind"] == kind)
            bgz = sum((v["gzip"] or v["raw"]) for v in before.values() if v["kind"] == kind)
            if bgz:
                pct = 100 * (bgz - gz) / bgz
                line += f"  (before {human(bgz)}, " + (f"{pct:.0f}% smaller)" if pct >= 0 else f"{-pct:.0f}% larger)")
        print(line)
    if before is not None:
        removed = sorted(set(before) - set(now))
        if removed:
            print("Removed files: " + ", ".join(removed))
    flagged = sum(1 for f in now.values() if f["issues"])
    print(f"\n{flagged} file(s) with notes. Totals cover all files found; what one page loads depends on conditional enqueueing.")


if __name__ == "__main__":
    main()
