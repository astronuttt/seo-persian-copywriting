## 1. Search intent & keyword research (Persian)

- Classify intent: informational («چیست»، «چطور»), commercial investigation («بهترین»، «مقایسه»،
  «کدام»), transactional («خرید»، «قیمت»), navigational (brand/model). Match page type to intent.
- **Torob is the Persian demand oracle:** `torob_search` with the exact English product name →
  top listing **titles** are the keywords buyers use; cheapest price/seller is a pricing/meta
  reference. Product not on Torob → demand is thin → target the category keyword instead.
  Torob may return ARCaptcha 490 (datacenter IP) → ask the owner to solve it; never hammer retries.
- **Google Autocomplete (fa) works from the box:**
  `curl "https://suggestqueries.google.com/complete/search?client=firefox&hl=fa&q=<persian+query>"`
  → long-tail Persian ideas and question phrasing.
- **Dual-spelling reality:** users type spaced (`پاور بانک`, `لپ تاپ`, `بی سیم`, `ایر پاد`),
  merged (`بیسیم`), colloquial (`فن cx07`), or Latin (`jbl go 4`) — not only formal ZWNJ. See §4.
- Focus keyword: ≤4 words, natural, plus comma-separated variants in
  `rank_math_focus_keyword` (`فن خنک‌کننده ممو مدل CX07, فن cx07, فن خنک کننده cx07`).
  The 6–8 word full product name as focus keyword fails exact-match tests.
- Rank Math keyword tests are **EXACT-phrase (word order + ZWNJ)**: the first comma term must
  appear verbatim in SEO title, meta description, content, and at least one `<h2>`. A ZWNJ
  mismatch (`بیسیم` vs `بی‌سیم`) silently loses the subheading points.
- Density 1.0–2.0% (≈8–12 occurrences in 800 words); exact keyword in the first 10% (opening
  sentence), once in H1, naturally in the intro. Don't stuff or cycle synonyms.
- Check what already ranks (positions 8–25 quick wins, §9) before choosing new targets.

## 2. Title tag — Persian winning formula

```
قیمت و خرید <نوع محصول> <برند فارسی + برند/مدل لاتین> <مهم‌ترین صفت یا مشخصه>
```

- **≤50 characters** (target 42–52; mobile truncates past ~55). Count characters, not words.
- **Intent prefix «قیمت و خرید»** captures both «خرید …» and «قیمت …» searchers.
- **Dual language:** if searchers query the brand/model in Latin (JBL Go 4, MEMO CX07, Deepk),
  include BOTH Latin and Persian transliteration (`قیمت و خرید اسپیکر JBL Go 4 جی بی ال اورجینال`).
- **At least one ASCII digit [0-9]** — Rank Math `titleHasNumber` rejects Persian digits.
- **NEVER append boilerplate**: `+ قیمت | هوش استور`, `اصل با گارانتی + قیمت | هوش استور`,
  `| هوش استور 2026`. It eats 25–35 chars, pushes titles over the limit, triggers Google
  rewrites, and crowds out Latin keywords. Competitor baseline: Digikala uses H1 + «قیمت و خرید»
  prefix only; Janebi title == H1; nobody uses a shared store suffix.
- **Anchor the title to the H1:** Google builds title links from `<title>`, `<h1>`, `og:title`,
  prominent text, anchors, and rewrites ~61% of titles. A model/number token only in `<title>`
  gets dropped ~25.8% of the time; present in both H1 and title it survives 97.3%. So the Latin
  brand/model must already exist in `post_title` or paragraph one — the `<title>` is a superset
  of the H1, never a replacement. Never rename `post_title` to achieve it (breaks slug/links).
- **Look up `cleanForSlug`: keyword in URL** — keep the keyword's tokens in the slug so
  `keywordInPermalink` passes.
- **Example rewrites:** `قیمت و خرید اسپیکر JBL Go 4 جی بی ال اورجینال` (45);
  `قیمت و خرید فن خنک‌کننده ممو Memo CX07 رادیاتوری` (48);
  `قیمت و خرید پاوربانک 10000 دیپک Deepk DB-B12` (44).
- **Grep the batch scripts** before re-running: old batch scripts may still build
  `خرید {kw} اصل با گارانتی + قیمت | هوش استور`; grep your scripts for `قیمت | هوش استور`
  or a bulk re-run silently restores the losing pattern.
- **Never use naive substring replacement on titles:** `title.replace("اصل", …)` corrupts
  «ماشین اصلاح» (اصلاح contains اصل). Append numbers after separators at the end instead.
- Category titles: same prefix with the colloquial variant folded in
  (`قیمت و خرید گوشی ساده و دکمه ای ارزان نوکیا`).

## 3. Meta description (SEO rules)

- 105–130 chars target for the store (mobile truncates ~155–160; never pad).
- Must contain the exact focus keyword, core spec, and CTA/store promise.
- Pattern and normalization: see Part 1 §5.
- Older generic advice (150–160 chars, «بهترین قیمت بازار» tails) is retired for Persian stores.

## 4. Dual-spelling search & SEO strategy (ZWNJ vs space vs merged)

Persian queries split between formal ZWNJ (`لپ‌تاپ`, `پاوربانک`, `بی‌سیم`), spaced (`لپ تاپ`),
and merged (`بیسیم`).

1. **Google (zero-penalty coverage):** Primary titles/H1 ALWAYS formal ZWNJ. Weave the spaced/
   colloquial variant naturally once in the body intro or buying criteria and inside FAQ questions
   (`❓ آیا خرید لپ تاپ استوک با لپ تاپ کارکرده تفاوتی دارد؟`). Google indexes both.
   `rank_math_focus_keyword`: primary with ZWNJ + comma + spaced variant (`لپ‌تاپ, لپ تاپ`).
2. **On-site search (WooCommerce MySQL `LIKE '%q%'`):** an exact «پاور بانک» returns ZERO results
   when titles say «پاوربانک». Fix via Woodmart **Theme Settings → Search → Search Synonyms**
   (`xts-woodmart-options['search_synonyms']`). NEVER hand-edit this PHP-serialized array in
   MySQL — one byte-count mismatch silently resets every theme option. Hand the owner the UI clicks.
3. **Verify via the AJAX endpoint, not the results page** (CDN-cached, lies):
   `POST /wp-admin/admin-ajax.php` with `action=woodmart_ajax_search&query=<term>&number=5&post_type=product`
   → read `suggestions[].no_results`. Batch variant: a small batch script can weave the variants
   (dry-run; `--apply` pushes). Standard 20+ mapping pairs in `hoshstore-seo` →
   `references/dual-spelling-search.md`.

## 5. URL, headings, links, images

- **Slug:** match focus keyword; total URL `https://site/product/<slug>/` ≤75 chars → slug ≤44
  with the ~30-char prefix. Strip filler words (`مدل`, `برای`, `با`). Persian encoded slugs are OK.
  Category `name` edits preserve slug; product renames change slug → 301 + GSC re-crawl (weeks).
- **Headings:** exactly one H1 per page = product name; `<h2>`/`<h3>` form a real outline. Theme
  already renders product title as H1; description HTML must not add a second top-level heading
  unless the template convention demands its H1 mirror.
- **Internal links:** link to the parent category (`/product-category/<cat>/`, exact permalink) and
  related products/pages that are already indexed. Internal links from `/`, `/shop/` and
  category pages are the #1 lever for getting new products crawled.
- **External links:** link to the official manufacturer page with `target="_blank" rel="noopener"`
  (dofollow for the score); one relevant authority link, no link farms.
- **Images:** alt = natural description/product name with keyword, filename descriptive, WebP/AVIF,
  dimensions set, loading=lazy below the fold; gallery alts set via WP REST media.
- Product descriptions: no hardcoded `<img>` (native gallery), never copy-paste templates with
  fixed image URLs (smartwatch photo inside a cable listing).

## 6. Content quality & E-E-A-T

- **Unique, first-hand, fact-based.** Never copy manufacturer or competitor text verbatim —
  duplicate content. Rewrite from verified specs; add practical calculations, compatibility,
  care, real use cases.
- **E-E-A-T:** real about/author/contact pages, first-hand product knowledge (spec provenance:
  box, official page), citations/official links, visible price/stock/warranty policy, freshness
  (update date), and no invented claims. You are also the store: consistent brand, reviews, support
  details.
- **Minimum content (quality gates):** homepage 500 words; service/feature 800; primary location
  600 (60% unique); secondary location 500 (40%); blog 1,500; product 400 (80% unique — the
  store's own copy is shorter, 70–110 words, and that is fine for Google); category 400; about 400;
  landing 600; FAQ 800. Values are floors, not quotas; substance beats length.
- **Doorway / thin pages:** WARNING at 30+ location pages (enforce 60%+ unique content each),
  HARD STOP at 50+ (require explicit justification). Programmatic pages safe at scale: integrations,
  tools/templates, glossaries (200+ words), products with unique specs, UGC profiles. Risky: cities
  with only the name swapped, keyword-stuffed URLs, no local signals.
- Content structure: answer-first openings, question-form H2s matching real queries, lists/tables
  for specs and comparisons, one idea per paragraph. Keep FAQ only where it serves users (see
  schema note) — optional in the owner's short product copy.
- Never invent metrics: label Measured vs Estimated; GSC numbers only from real GSC data.
