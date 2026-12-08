# Lean Guard — اسکیل بهینه‌سازی و امنیت کد برای Claude و ChatGPT

اسکیلی برای Claude که هر قالب، افزونه یا اسکریپتی که می‌نویسد یا بررسی می‌کند را **سبک، سریع، امن و سازگار** تحویل می‌دهد، همراه با یک گزارش اندازه‌گیری‌شده. تمرکز اصلی روی وردپرس و ووکامرس است، ولی برای هر سایتی (HTML، PHP، Node، Python، React) هم کار می‌کند.

## چه کاری می‌کند

- **سبک:** فایل‌ها فقط در صفحه‌ای لود می‌شوند که لازم‌اند. jQuery و کتابخانهٔ اضافه فقط در صورت نیاز واقعی اضافه می‌شود. کد مرده حذف می‌شود و خروجی minify‌شده همراه با سورس خوانا تحویل داده می‌شود.
- **سریع:** هدف‌های Core Web Vitals (LCP زیر ۲.۵ ثانیه، INP زیر ۲۰۰ میلی‌ثانیه، CLS زیر ۰.۱) و بودجهٔ حجم برای JS، CSS، فونت و تصویر رعایت می‌شود. فونت فارسی woff2 و subset است. کار سنگین در کش یا کرون انجام می‌شود.
- **امن:** ورودی‌ها sanitize و خروجی‌ها escape می‌شوند. هر عملیات nonce و بررسی دسترسی دارد و کوئری‌ها prepared هستند. هر REST route یک permission_callback واقعی دارد و آپلودها محدود می‌شوند.
- **کلیدهای API هیچ‌وقت به مرورگر نمی‌رسند:** کلید در env یا wp-config.php یا به صورت رمزنگاری‌شده با sodium نگهداری می‌شود. فراخوانی API از سمت سرور و با محدودیت تعداد درخواست انجام می‌شود. در پنل فقط بخشی از کلید (ماسک‌شده) نمایش داده می‌شود و کد بدون کلید واقعی تحویل داده می‌شود تا در گیت یا چت‌های هوش مصنوعی پخش نشود.
- **سازگار:** با PHP 8.1 تا 8.4، اعلام سازگاری با HPOS ووکامرس، کش صفحه، Elementor و Gutenberg، و حذف تمیز داده‌ها هنگام حذف افزونه.
- **فارسی، RTL، دسترس‌پذیری و سئو:** CSS با logical properties نوشته می‌شود. نیم‌فاصله و تبدیل ی/ک رعایت می‌شود. استاندارد WCAG AA و schema درست هم رعایت می‌شود.
- **گزارش تحویل:** حجم قبل و بعد، چک‌لیست امنیت و عملکرد، و نتیجهٔ تست‌ها در هر تحویل آمده است.

## ساختار

```
lean-guard/
├── SKILL.md                     # دستورالعمل اصلی
├── chatgpt/                     # نسخهٔ ChatGPT (Custom GPT)
├── references/
│   ├── security.md              # امنیت عمومی
│   ├── secrets.md               # کلیدهای API و رمزها
│   ├── performance.md           # سرعت و حجم
│   ├── wordpress.md             # وردپرس و ووکامرس
│   ├── rtl-a11y-seo.md          # فارسی/RTL، دسترس‌پذیری، سئو
│   └── delivery-report.md       # قالب گزارش تحویل
└── scripts/                     # فقط Python 3 استاندارد، بدون نصب پکیج
    ├── scan_secrets.py          # پیدا کردن کلید و توکن در کد
    ├── wp_audit.py              # بررسی امنیت/عملکرد/HPOS افزونه و قالب وردپرس
    └── asset_report.py          # حجم فایل‌ها (raw/gzip)، بودجه، مقایسه قبل و بعد
```

## نصب

**Claude Code:** پوشهٔ `lean-guard` را در `~/.claude/skills/` (برای همهٔ پروژه‌ها) یا در `.claude/skills/` داخل پروژه کپی کنید.

**Claude.ai / اپ Claude:** پوشه را zip کنید (فایل `SKILL.md` باید داخل پوشهٔ `lean-guard` باشد) و به عنوان اسکیل سفارشی آپلود کنید. این کار در صورتی ممکن است که سازمان یا پلن شما اجازهٔ آن را بدهد.

**ChatGPT:** راهنمای ساخت Custom GPT در [`chatgpt/README.md`](chatgpt/README.md) آمده است.

## استفاده

کافی است درخواست را بنویسید. اسکیل با کلمه‌هایی مثل «بهینه سازی»، «افزونه»، «قالب»، «optimize» یا «audit» فعال می‌شود:

- «یک افزونه وردپرس بنویس که با API هوش مصنوعی توضیح محصول بسازد.»
- «این قالب را بهینه سازی کن.» (پوشه یا zip قالب را ضمیمه کنید)
- «امنیت این افزونه را بررسی کن و مشکلاتش را درست کن.»

اسکریپت‌ها را دستی هم می‌توانید اجرا کنید:

```bash
python3 scripts/scan_secrets.py  ./my-plugin
python3 scripts/wp_audit.py      ./my-plugin
python3 scripts/asset_report.py  ./my-plugin --before ./my-plugin-old
```

> `wp_audit.py` بررسی الگومحور (heuristic) انجام می‌دهد و جای بازبینی انسانی یا ابزارهایی مثل PHPCS با استاندارد WordPress را نمی‌گیرد.

## نکتهٔ مهم دربارهٔ کلیدها

هر چیزی که به مرورگر برسد عمومی است. مبهم‌سازی، base64 یا minify کلید را مخفی نمی‌کند. تنها راه این است که کلید هیچ‌وقت از سرور خارج نشود. اگر کلیدی تا به حال در گیت یا جای عمومی قرار گرفته، اول آن را نزد سرویس‌دهنده عوض (rotate) کنید.

---

## English

**Lean Guard** is a Claude skill that makes every theme, plugin or script Claude writes or reviews lean, fast, secure and compatible, and proves it with a measured delivery report. WordPress/WooCommerce first, works for any web stack.

Highlights: conditional asset loading, no unnecessary dependencies, minified output + readable source, Core Web Vitals budgets, Persian/RTL-aware fonts and CSS, full WordPress security APIs (nonces, capabilities, sanitize/escape, prepared SQL, REST permission callbacks), API keys kept server-side only (env / wp-config / sodium-encrypted), server-side rate-limited API proxy, HPOS compatibility, clean uninstall, WCAG AA, SEO-safe markup, and three zero-dependency audit scripts.

Install: copy the `lean-guard` folder to `~/.claude/skills/` (Claude Code) or upload it zipped as a custom skill where your Claude plan allows it.

## License

MIT — see [LICENSE](LICENSE).

**Author:** میلاد احمدی (Milad Ahmadi)
