# Performance (front end and server)

## Targets and budgets

Measured on a mid-range phone, 4G (Lighthouse mobile / PageSpeed Insights / CrUX field data):

| Metric | Good | Budget per page (gzipped) |
|---|---|---|
| LCP | < 2.5 s | JS total ≤ 100 KB |
| INP | < 200 ms | CSS total ≤ 50 KB |
| CLS | < 0.1 | Fonts ≤ 2 files, ≤ 60 KB each (woff2, subset) |
| TTFB | < 0.8 s | LCP image ≤ 150 KB |

If a request cannot meet a budget, say so and explain what consumes it.

## JavaScript

- Vanilla first. Use `querySelector`, `fetch`, `classList`, `dataset`, `IntersectionObserver`, `<dialog>`, `<details>` instead of jQuery/plugins.
- Load with `defer` (`type="module"` is deferred by default). `async` only for independent scripts. Nothing in `<head>` that blocks rendering.
- Load per feature/page; lazy-load heavy widgets on interaction or visibility (`import()` / injecting the script on first click).
- Event delegation instead of hundreds of listeners; passive listeners for scroll/touch; `requestAnimationFrame` for visual updates; debounce input/resize.
- Break long tasks (> 50 ms) with `await scheduler.yield?.()` / `setTimeout(0)` chunks — this is what improves INP.
- Third parties (chat widgets, analytics, maps, video embeds): load after interaction or use a facade (static thumbnail that loads the real embed on click).
- Minify for production (`esbuild --minify`, `terser`), keep source; remove `console.*`, dead branches, unused polyfills (target evergreen browsers).

## CSS

- One small critical CSS for above-the-fold (inline only if tiny, < ~10 KB), rest loaded normally; split per template/page instead of one giant file.
- Remove unused selectors (check against templates; tools like PurgeCSS only with a safelist for dynamic classes).
- Use custom properties for tokens, logical properties for RTL, `clamp()` for fluid type instead of many media queries.
- Avoid expensive patterns on large areas: huge `box-shadow`/`filter: blur` animations, `background-attachment: fixed`, animating `top/left/width/height` (animate `transform`/`opacity`).
- `content-visibility: auto` + `contain-intrinsic-size` for long below-the-fold sections.
- Minify (`lightningcss --minify`, `csso`).

## Fonts (important for Persian sites)

- Self-host `woff2` only. Subset to the characters used (Persian + Arabic glyphs, Latin basic, digits, punctuation) — e.g. `pyftsubset Font.ttf --unicodes="U+0020-007E,U+0600-06FF,U+200C-200F,U+FB50-FDFF,U+FE70-FEFF" --flavor=woff2`.
- Prefer a variable font (one file for all weights) or at most 2 static weights.
- `font-display: swap`; `<link rel="preload" as="font" type="font/woff2" crossorigin>` for the one font used above the fold.
- Match fallback metrics (`size-adjust`, `ascent-override`) to cut CLS on swap.
- Never load Google Fonts or icon fonts from a CDN when a local subset works.

## Images and media

- AVIF/WebP with fallback; `srcset` + `sizes`; always `width` and `height` (or `aspect-ratio`) to prevent CLS.
- LCP image: no lazy-load, `fetchpriority="high"`, preload if it is a CSS background.
- Others: `loading="lazy" decoding="async"`.
- SVG for icons/logos (optimized, inline when small). No GIFs — use muted looping `<video>`.
- Video embeds via facade; self-hosted video with `preload="none"` and a poster.

## HTML and network

- Minimal DOM (< ~1,500 nodes); avoid wrappers-of-wrappers from page builders.
- `preconnect` only to origins truly used early; `dns-prefetch` for later ones. No more than 2–3 preconnects.
- Long cache for versioned static files (`Cache-Control: public, max-age=31536000, immutable`) with cache-busting version in the file name or query.
- Compression: Brotli (or gzip) on the server.
- HTTP/2 or HTTP/3; avoid many tiny requests only when it matters — do not merge everything into one giant bundle that loads on every page.

## Server side

- Cache expensive results: transients / object cache (Redis) / full-page cache. Invalidate on the right hooks, not on a timer only.
- No remote HTTP calls during a visitor's page render; fetch in cron and store.
- Indexes for custom queries; never `SELECT *` on big tables; paginate; avoid N+1 loops.
- Heavy jobs (image processing, imports, AI generation) in background queues (WP-Cron / Action Scheduler / workers).

## Measuring (always report what was actually measured)

- Sizes: `scripts/asset_report.py` (raw, gzip; before → after).
- Lab: Lighthouse / PageSpeed Insights mobile. Field: CrUX / Search Console Core Web Vitals.
- WordPress: Query Monitor for slow queries, hooks, enqueued assets per page.
- If the environment cannot run a measurement, state that and give the user the exact steps to run it.
