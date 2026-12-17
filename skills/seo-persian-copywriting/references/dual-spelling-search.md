# Persian dual-spelling search: ZWNJ vs space vs merged

Persian buyers split between `لپ‌تاپ`, `لپ تاپ` and `لپتاپ` (same for پاوربانک, بی‌سیم,
موس/ماوس). Google handles all three once the page carries them; WooCommerce's default
MySQL `LIKE '%query%'` does **not** — an exact «پاور بانک» search returns zero results
when product titles contain «پاوربانک».

## 1. Google (zero-penalty coverage)

| Where | Spelling |
|---|---|
| H1 / product name / category `<title>` | formal ZWNJ only |
| Body intro, buying criteria | weave spaced/colloquial variant once, naturally |
| FAQ questions | use the variant searchers type (`آیا خرید لپ تاپ استوک ...`) |
| `rank_math_focus_keyword` | primary with ZWNJ + comma + spaced variant (`لپ‌تاپ, لپ تاپ`) |

## 2. On-site search — standard synonym mapping

One pair per line, bidirectional. Paste into **Woodmart → Theme Settings → Search →
Search Synonyms** (`xts-woodmart-options['search_synonyms']`). Never hand-edit that option
in MySQL: it is one PHP-serialized array and a byte-count mismatch silently resets every
theme option.

```text
لپ تاپ = لپ‌تاپ, لپتاپ
لپ‌تاپ = لپ تاپ, لپتاپ
پاور بانک = پاوربانک, پاور‌بانک
پاوربانک = پاور بانک, پاور‌بانک
بی سیم = بی‌سیم, بیسیم
بی‌سیم = بی سیم, بیسیم
بیسیم = بی‌سیم, بی سیم
هندزفری = ایرپاد, هندز فری
ایرپاد = هندزفری, ایر پاد
ایر پاد = ایرپاد, هندزفری
هندز فری = هندزفری, ایرپاد
موس = ماوس
ماوس = موس
فن خنک کننده = فن خنک‌کننده
فن خنک‌کننده = فن خنک کننده
چند راهی = چندراهی
چندراهی = چند راهی
گجت های = گجت‌های
دکمه ای = دکمه‌ای
اسمارت واچ = ساعت هوشمند
```

## 3. Verify through the AJAX endpoint, never the results page

The results page is CDN-cached and lies. POST to `/wp-admin/admin-ajax.php` with
`action=woodmart_ajax_search&query=<term>&number=5&post_type=product` and read
`suggestions[].no_results`. Resolved pairs worth re-testing after any theme change:
«پاور بانک», «موس»/«ماوس», «لپ تاپ»/«لپ‌تاپ», «بی سیم»/«بیسیم»/«بی‌سیم».

On other themes, test the store's live search endpoint directly and confirm synonyms in
the theme settings; the same pattern applies (one canonical spelling in titles, synonyms
at the search layer).

## 4. Batch weaving

A small script can weave the alternate spelling once into category headings/FAQ
(dry-run by default, `--apply` pushes; sleep ≥1.2s between term updates). The
canonical spelling in titles never changes.
