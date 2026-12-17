## 4. The shape: Digikala «معرفی» (default product description)

When the owner sends a Digikala link («بخش معرفی کالا رو ببین چجوری نوشته»), that section follows
four moves in order, 3–4 flowing sentences:
1. «[نام کامل محصول] با [مشخصه کلیدی] گزینه‌ای کاربردی برای … است.» (product + main job, third person).
2. حس و جنس — how the coating/body/weight feels in daily use («خوش‌دست», «انعطاف‌پذیر»).
3. موقعیت استفاده — length/capacity balanced for 2–3 real places (desk, car, powerbank).
4. سازگاری و نتیجه — works with which devices and for whom it is more suitable.
Then ONE short second paragraph with one practical positive detail.

**Consequences:** 70–110 words, 1–2 paragraphs, no FAQ, no headings, no item lists; specs live
in the attribute table, not the prose; full product name once in sentence 1; model code not
repeated in body. HTML wrapper:

```html
<div class="product-description-seo">
<h1>{NAME}</h1>
<p>پاراگراف معرفی (۳ تا ۴ جمله، چهار حرکت بالا).</p>
<p>پاراگراف دوم کوتاه (اختیاری).</p>
</div>
```

**Conflict with older playbooks — resolved:** the old orchestrator
(`persian-product-copywriter`) mandates meta = 150–160 chars, a stated limitation, and
mandatory FAQ/H2s. The owner killed all three: meta 105–130, zero negative sentences, FAQ and
headings optional. **The newer, shorter rule wins.** Also 600+ word Rank Math padding is only
chased when a Green editor score is explicitly requested — Google does not count words.

## 5. Product name, H1, Meta

- **Product name format:** `<نوع محصول> <برند فارسی> مدل <MODEL> [مشخصات کلیدی]`
  (e.g. `پاوربانک گرین لاین مدل Rome ظرفیت 20000 میلی‌آمپر ساعت`). Model = SKU minus color.
- **H1 must equal the product name byte-for-byte**, including digit script. In REWRITE mode
  the live product name is the fixed point: never rename the live product to match new copy
  (a rename is a separate 4-field sync: title, slug, meta, H1).
- **Build the name FROM the sanitized H1:** sanitize first (`تایپ سی`→`تایپ‌سی` inside H1 too),
  then re-extract `<h1>` and use byte-for-byte as name and `kw`.
- **No `<img>` inside description HTML** — images live only in the WooCommerce gallery.
  Rank Math Green is achievable without inline images; set alt on native gallery media via
  `/wp/v2/media/<id>` matching the focus keyword.
- **No boilerplate disclaimers** («هیچ وسیله غیررسمی دیگری داخل جعبه وجود ندارد»). List only
  verified box items.
- **Deleted spec disappears from BOTH places:** an attribute row removed on the owner's order must
  also be removed from the prose (send the paragraph back to the model, never hand-edit).

**Meta description (`rank_math_description`):**
- **Target 105–130 characters** — 150+ is truncated on mobile and was rejected («متا خیلی طولانیه»).
  Never stretch a sentence to hit a count; a shorter accurate meta beats a padded one.
- **Standard pattern:**
  `خرید {نام کامل محصول} با {یک مشخصه کلیدی}. ضمانت اصالت کالا و ارسال سریع از هوش استور.`
- Normalize drift: strip marketing tails («برای مشتریان گرامی»، «بهترین قیمت بازار»، «از فروشگاه
  آنلاین …»), stray `</div>`, and fix «تضمین اصالت کالا» → «ضمانت اصالت کالا».
- **Never eyeball the length:** generate 5–7 candidate specs in Python, print `len()` for each,
  keep a 105–130 survivor, write that exact string into the file. Long names eat 60+ chars —
  use ONE short spec, never three.
- The name inside META must match the product name exactly (digit script included).

## 6. Scope rules: what gets prose, what doesn't

- **Cables, adapters, connectors and similar accessories get NO description at all** — only
  spec attributes (clear `description`, keep `rank_math_description`). Fill: رابط ورودی، رابط
  خروجی، حداکثر جریان/توان، سرعت انتقال داده، طول، جنس بدنه/روکش، رنگ، خروجی تصویر. Don't burn
  model calls on them. One batch API call does it.
- **«توضیحات رو کلا حذف کن، فقط مشخصات» is a one-off** unless the owner says «برای همه» — clear
  that product's description, fill attributes, shorten meta to 100–130 chars, keep writing prose
  for the rest. Never generalize.
- **The attribute table is part of every audit, same pass.** Fill it before presenting copy; send
  the table with the PNG. Values: box photo > official page > distributor page > vision on a
  marketing image (last resort — misreads RPM/weight/dimensions). Drop a row when nothing states
  it and say so. Official GTIN → `global_unique_id`, not an attribute. Empty SKU → verify with
  `GET products?sku=<code>` before writing.
- **Writing attributes does NOT write the description:** a POST with only
  `attributes`/`global_unique_id` leaves the old prose live. Run the description apply step too,
  then re-read `description` and grep the decoded permalink before saying it is applied.
- **POS-only products are excluded from all SEO/copy runs:** `catalog_visibility: hidden` or meta
  `_hosh_visibility: pos_only` → must stay `rank_math_robots: ['noindex','nofollow']`, score
  cleared, excluded from sitemap, Torob feed, and 404 on direct web visits.

## 8. Pipeline & delegation

1. **Data source — official manufacturer site FIRST.** web_search the exact model code;
   web_extract the brand page (greenlion.net, porodo.com, anker.com, jbl.com…). Many are
   Cloudflare-blocked from the Hetzner box — fall back to official search snippets + the
   store's own attributes/old description. **NEVER paste manufacturer text verbatim** (duplicate
   content = penalty); it is source data only.
2. **Research is YOURS, only the WRITING goes to the model.** Don't hand identity matching
   (which official page is this SKU) to a subagent. Verify model code + GTIN yourself, then send
   ONE writing task using the template in `prompts/digikala-intro-fa.md`. Subagent
   If your harness has subagents, delegate the writing to one; otherwise call the best Persian-writing model you have via CLI or API (strip any session/timing lines from its stdout).
3. **Never write the Persian copy yourself — not even when model buckets are exhausted.**
   The owner's rule is explicit («نکن داداش خودت ننویس»); a hand-written draft was rejected outright.
   If all buckets are spent: stop, say which models are exhausted, resume later or with a
   sibling model. Your job on bad prose is to change the PROMPT (or feed back a numbered list
   of flaws), never to rewrite the text.
4. **One task at a time on free tiers.** Gemini free quotas are per-model PER-DAY buckets
   (tiny: flash-latest ≈20/day, 3.5-flash ≈5/day, 3.1-flash-lite fresh bucket). Never
   parallel-batch children. On HTTP 429, switch `delegation.model` to a sibling bucket and
   verify with one tiny call first. A subagent whose call 429'd can still report
   `status=completed` with the quota-error text as its summary — grep recovered summaries for
   `429` / `RESOURCE_EXHAUSTED` before re-dispatching. Also: two large delegate calls in one
   message → stream timeout; one delegation per message, args under ~8K tokens, keep the
   compact prompt that still lists the banned patterns.
5. **Sanitize EVERY output** (`sanitize_fa.py`), then humanize, then grep banned patterns = 0.
6. **Present → approve → apply, ONE product at a time.**
   - A full description is NEVER pasted as chat text — mixed Persian/Latin reorders in
     Telegram. Render to a PNG (RTL HTML `dir="rtl"`, Vazirmatn TTF, Playwright Chromium,
     `screenshot(full_page=True)`): one card for copy, one for attributes table, one for META,
     plus flags and gallery ids; attach the `.html` too (render it with Playwright from `dir="rtl"` HTML).
   - Short snippets (one line, META, heading) in a code block — **never retype, copy verbatim**
     (retyping drops ZWNJ; rejected twice). No «...» abbreviations; if summarized say «خلاصه کردم».
   - End the ask with «👍 / 👎» (the owner replies one emoji; real inline buttons aren't supported).
   - Apply only after 👍: PUT `products/<id>` with `description` + meta_data
     `rank_math_description`. Then send the live product link for self-verification.
   - Keep unapproved drafts on a visible pending list.
7. **Flags are APPLIED, not reported.** Found a defect (name double space, wrong model
   attribute, broken values, duplicate gallery images via md5, focus keyword, H1 mismatch in
   stored HTML)? Fix it via your store automation, verify live, report each change in a table. Suggest
   corrected name when the fix is a rename (renames need approval).

## 9. Category copy (Persian)

- Category descriptions are buying guides, not thin lists: `<h2>عنوان راهنمای خرید</h2>`,
  `<p>پاراگراف معرفی</p>`, `<h3>نکات مهم در انتخاب و خرید</h3>`, `<ul><li>…</li></ul>`, and an
  FAQ block `<div class="hosh-category-faq"><h3>سوالات متداول</h3>…</div>`. WooCommerce strips a
  top-level wrapping `<div>`.
- Even 0-product categories get full descriptions; skip only categories whose published products
  are all POS-only, empty shells, and non-public parents.
- **Dual-spelling weaving** (see Part 2 §4): use formal ZWNJ in headings/H1, weave the spaced/
  colloquial variant naturally once in the intro and in FAQ questions.
- Rank Math term meta is NOT writable via wc/v3 `meta_data`: use `POST /wp-json/rankmath/v1/updateMeta`
  with `objectType: "term"` and `meta: {rank_math_title, rank_math_description, rank_math_focus_keyword}`.
  PUT category `name` preserves the slug (safe); changing product names does not.

## 10. Persian copy pitfalls (all hit live)

- Models **skip the intro paragraph** after H1 unless the prompt explicitly demands it
  («پاراگراف معرفی را هیچ‌وقت حذف نکن»). Bold/mandate it.
- Models **invent specs not in the data** (e.g. «میکروفون داخلی» in headphone FAQ). Check every
  claim/FAQ answer against the spec list; drop invented ones.
- Models break HTML: bare text without `<p>`, question glued to answer, missing closing
  `</div>` (sometimes swallowed into the META). Repair structure before sanitizing.
- **Never turn a MISSING spec into a negative certification claim**; leave it out and list the
  missing value in flags for the owner.
- Cross-category contamination in batches (thermal-printer copy leaking into wallets) — sanity
  check category-alien claims (printer, Bluetooth, cartridge, battery) before presenting.
- «هندزفری گردنی» not «هدفون گردنی» for neckband earphones; box branding can mislead — the owner's
  brand statement wins over box OCR.
- Verify bundle/set contents against the official page AND the image; send the image for visual
  confirmation when uncertain.
- Suspicious store data (e.g. «توان ۵ ولت» for a blender): omit dubious specs and flag.
- Retype risk: the main model drops ZWNJ when retyping in chat — always paste verbatim.
- After applying to a store, verify live: count U+200C in the returned content
  (`text.count('\u200c')`) matches the sanitized file; fetch with a cache-buster.

---
