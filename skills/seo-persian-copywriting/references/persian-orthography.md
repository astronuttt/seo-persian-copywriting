## 1. Orthography (نیم‌فاصله / ZWNJ, U+200C) — non-negotiable

Persian compounds take ZWNJ between prefix/stem/suffix; never space-joined, never merged.

| Correct (ZWNJ) | Wrong (space) | Wrong (merged) |
|---|---|---|
| می‌شود، می‌کنید، نمی‌شود | می شود، می کنید | میشود، میکنید |
| پرداخت‌ها، کارت‌ها، ردیف‌ها | پرداخت ها، کارت ها | پرداختهای، کارتها |
| حساب‌های مبدأ، پرداخت‌های ماه | حساب های مبدا | حسابهای مبدا |
| پیش‌نویس، پیش‌خوان | پیش نویس | پیشنویس |
| تأییدشده، صادرشده، انتخاب‌شده | تایید شده | تاییدشده |
| به‌روزرسانی، پیاده‌سازی، دسته‌بندی | به روزرسانی | بهروزرسانی |
| میلی‌آمپر، میلی‌متر، سانتی‌متر، کیلووات | میلی آمپر | میلیآمپر |
| بی‌سیم، بی‌نظیر، هم‌زمان، هم‌راه | بی سیم، هم زمان | بیسیم، همزمان |
| پلی‌کربنات، لیتیوم‌پلیمری، باقی‌مانده | پلی کربنات | پلیکربنات |
| لپ‌تاپ، تاچ‌پد، تایپ‌سی، پاوربانک، فن‌کنسلینگ | لپ تاپ | لپتاپ |
| سیم‌دار، نیم‌قلم، گوشی‌ها، دستگاه‌تان | سیم دار | سیمدار |
| هوش استور، گرین لاین، آی‌سی، مگ‌سیف، فست‌شارژ | هوشاستور، گرینلاین | — |

Rules of thumb (all 8):
1. Plural `ها` on any noun always takes ZWNJ (`پرداخت‌ها`, `کارت‌ها`, `گوشی‌ها`).
2. Plural/Ezafe `های` always takes ZWNJ (`حساب‌های بانکی`, `پرداختی‌های ماه جاری`).
3. Compound prefixes/nouns: `طرف‌حساب`, `پیش‌نویس`, `پیش‌خوان`, `بی`+adj, `هم`+noun.
4. Verbal prefixes `می` / `نمی` (`می‌شود`, `نمی‌کند`).
5. Participles with `شده`/`شدگی` (`تأییدشده`, `تسویه‌شده`, `نهایی‌شده`).
6. Verbal suffixes `سازی`/`بندی` (`به‌روزرسانی`, `یکپارچه‌سازی`, `دسته‌بندی`).
7. SI prefixes `میلی`/`کیلو`/`مگا` (`میلی‌آمپر ساعت`, `مگاپیکسل`).
8. Fix common typos: `ملیون` → `میلیون`.

Preferred unit form: «میلی‌آمپر ساعت» (ZWNJ + space + ساعت).

**Arabic → Persian characters:** always use Persian codepoints in copy and UI strings:
- `ی` (U+06CC) not `ي` (U+064A)
- `ک` (U+06A9) not `ك` (U+0643)
- `ه` not `ة` (U+0629); `ۀ` → `ه‌ی`

**Numbers:** Persian digits (۱۲۳) with a **Latin `,`** thousands separator — «۲۵۰,۰۰۰ تومان»، never `٬` (U+066C). Latin digits only for model codes/SKUs/standards (USB-C, PD, 65W, IP68, DPI, Mbps). H1 must match the product name **including digit script** (name `شارژر 50 وات` must not get H1 `شارژر ۵۰ وات`).

**Store/brand literals survive every regex** — hardcode: `هوشاستور`→`هوش استور`, `گرینلاین`→`گرین لاین`, `سیستمعامل`→`سیستم‌عامل`, `آیسی`→`آی‌سی`, `مگسیف`→`مگ‌سیف`, `فستشارژ`→`فست‌شارژ`.

## 2. Deterministic sanitizer — NEVER trust the model for ZWNJ

LLMs (even strong ones) drop ZWNJ regularly. Run a deterministic multi-stage
script on EVERY model output before showing/applying it. Reference script:
`python3 scripts/sanitize_fa.py < file.txt` (this skill's `scripts/`).

The pipeline MUST handle:
1. Arabic char & digit normalization (`ي`/`ى`→`ی`, `ك`→`ک`, `ة`→`ه`, `ۀ`→`ه‌ی`, Arabic-Indic `٠-٩`→`۰-۹`).
2. **Fully merged words:**
   - Verbal prefixes: `میشود`→`می‌شود`, `میکند`→`می‌کند`, `نمیکند`→`نمی‌کند`.
   - Plural suffixes: `\b([آ-ی]{2,})(های|ها)\b` → `\1\u200c\2`; exclude true roots `تنها، انتها، اشتها، رها، بها`.
   - Comparatives: `\b([آ-ی]{3,})(ترین|تر)\b` → `\1\u200c\2`; exclude `بهتر، بیشتر، کمتر، دفتر، کامپیوتر، فیلتر، اینورتر، استارتر`.
   - Participles: `\b([آ-ی]{3,})(شده|شدگی)\b` → `\1\u200c\2`.
3. **Dynamic space rules:** `\b(می|نمی)\s+([آ-ی]{2,})` → `\1\u200c\2`; `\b([آ-ی]{3,})\s+(ها|های)\b`; `\b([آ-ی]{3,})\s+(تر|ترین)\b`.
4. **Compound dictionary, longest-first**: units (`میلی‌آمپر ساعت` before `میلی‌آمپر`, `میلی‌متر`, `سانتی‌متر`, `گیگابایت`, `مگاپیکسل`), tech (`لپ‌تاپ`, `تاچ‌پد`, `تایپ‌سی`, `پاوربانک`, `نویزکنسلینگ`, `سیستم‌عامل`, `خنک‌کننده`, `نیمه‌هادی`), prepositions (`به‌صورت`, `به‌راحتی`, `بی‌سیم`, `هم‌زمان`, `ضدخش`, `نه‌تنها`, `مقرون‌به‌صرفه`). **Exception (2026-11): «به همراه» stays spaced** — the sanitizer reverts `به‌همراه` back to `به همراه`.
5. **HTML/tag/URL protection**: mask `<a ...>`, `<img>`, URLs before replacements and restore after, so tags/links aren't mangled.
6. **FAQ normalizer**: `<p><strong>Q?</strong> A…</p>` → separate question `<p>` and answer `<p>`.

Sanitizer notes:
- Space-based regexes never touch already-correct ZWNJ text; order longest-first.
- A space-only sanitizer is NOT enough: applying only it to 58 category
  descriptions left 225+ merged words live and the owner caught it. Always include the
  merged pass (implemented in `scripts/sanitize_fa.py`).
- **Finish line = idempotent dry run:** re-run until it reports **0 changes**. One
  pass or eyeballing a sample is not verification.
- The sanitizer fixes ZWNJ, **not digits or separators**: normalize `۱۵۰۰۰` / `۱۵٬۰۰۰` to
  `۱۵,۰۰۰` yourself afterwards (re-check meta `len()` after, since a separator shifts length).
