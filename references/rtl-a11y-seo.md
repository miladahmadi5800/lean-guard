# RTL, accessibility and SEO

## RTL and Persian

- `<html lang="fa" dir="rtl">` (WordPress sets this from the site language — don't hard-code in themes).
- Use CSS logical properties so one stylesheet works both directions: `margin-inline-start`, `padding-inline-end`, `inset-inline-start`, `border-start-start-radius`, `text-align: start`. Avoid `left/right` unless truly physical.
- Directional icons (arrows, chevrons, "next") flip in RTL: `[dir="rtl"] .icon-next { transform: scaleX(-1); }`. Don't flip logos, play buttons, clocks or charts' time axis without thought.
- Mixed content (Latin brand names, numbers, URLs, codes inside Persian): use `<bdi>` or `unicode-bidi: isolate`; phone numbers and SKUs in `dir="ltr"` spans.
- Persian digits vs Latin digits: decide per context (prices and dates usually Persian digits for display, inputs accept both and normalize `۰-۹` / `٠-٩` → `0-9` on the server).
- Use the Persian characters `ی` (U+06CC) and `ک` (U+06A9), not Arabic `ي` / `ك`; normalize on input for search.
- ZWNJ (U+200C, نیم‌فاصله) must survive sanitization and fonts must include it.
- Line height for Persian body text: ~1.8–2; avoid letter-spacing on Persian text (it breaks joining).
- Dates: Jalali display when the audience expects it; store in UTC/ISO.

## Accessibility (WCAG 2.2 AA)

- Semantic HTML first: `button` for actions, `a` for navigation, headings in order, `label` for every input, `fieldset/legend` for groups, `nav/main/header/footer` landmarks, one `h1`.
- Visible focus (`:focus-visible` outline with ≥ 3:1 contrast); never `outline: none` without replacement. Logical tab order; skip link to main content.
- Contrast: text ≥ 4.5:1 (large ≥ 3:1), UI components ≥ 3:1.
- Touch targets ≥ 24×24 CSS px (44×44 recommended on mobile).
- Images: meaningful `alt`; decorative `alt=""`. Icon-only buttons have an accessible name (`aria-label` or visually hidden text).
- Dynamic updates (cart count, form errors, AI results) announced via `aria-live="polite"`; errors tied to inputs with `aria-describedby`.
- Modals: `<dialog>` with focus trap and Esc to close; return focus to the trigger.
- `@media (prefers-reduced-motion: reduce)` removes non-essential animation; nothing flashes > 3 times/second.
- ARIA only when HTML can't express it; wrong ARIA is worse than none.

## SEO built into the code

- One `h1` per page; heading hierarchy follows content, not styling.
- Title and meta description handled by the SEO plugin (Yoast / Rank Math) — themes use `title-tag` support and don't print their own `<title>`; plugins don't duplicate canonical/OG tags already output by the SEO plugin.
- Structured data as JSON-LD (Product, Offer, BreadcrumbList, Organization, Article, FAQPage only when the content is really a FAQ). Valid, matches visible content; don't duplicate what the SEO plugin already outputs.
- Links are real `<a href>` (crawlable), not JS click handlers; descriptive anchor text.
- Content rendered server-side (or at least present in initial HTML) for important pages; lazy-loaded content must not hide primary text.
- Pagination with real URLs; filters/facets that create infinite URL combinations get `noindex` or canonical to the base.
- Images: descriptive file names and `alt`, correct dimensions, modern formats.
- Speed and CLS are ranking signals — the performance rules apply.
- No accidental `noindex`, blocked CSS/JS in robots.txt, or staging URLs left in canonicals/sitemaps.
- `hreflang` when the site has multiple languages.
