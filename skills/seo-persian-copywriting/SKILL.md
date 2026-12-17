---
name: seo-persian-copywriting
description: "Use when writing SEO or Persian copy for Iranian sites."
version: 1.0.0
license: MIT
---

# SEO + Persian Copywriting (unified, harness-agnostic)

One self-contained skill for SEO and Persian commercial copy on Iranian sites —
especially WooCommerce + Rank Math stores. It works with any agent or harness that can
read files and run Python; nothing here depends on a specific tool, model, or machine.

Paths in this file are relative to this skill's folder. Run the scripts with:

| Step | Command |
|---|---|
| Sanitize ZWNJ / Arabic chars / FAQ | `python3 scripts/sanitize_fa.py FILE` (`--check` = dry run, exit 1 if dirty) |
| Validate copy + meta + title | `python3 scripts/check_copy.py FILE --mode product --name "..." --title "..." --meta "..." --keyword "..." --slug "..."` |
| Store SEO ops + meta/live/synonyms | `python3 scripts/wc_seo.py <meta-candidates\|autocomplete\|verify-live\|check-synonyms\|query\|get\|apply-product\|apply-category\|set-alt\|replace-word\|audit-cats\|audit-attrs>` |
| Sitemap vs live catalog diff | `python3 scripts/sitemap_catalog_diff.py --site https://...` |
| GSC analytics, quick wins, inspection | `python3 scripts/gsc_seo.py <sitemaps\|inspect\|queries\|pages\|quick-wins\|compare\|coverage\|experiment>` |
| Rank Math JS score (optional) | `python3 scripts/rankmath_eval.py --product-id ID --wp-scripts-dir ... --analyzer-js ...` |
| Write product copy | fill `prompts/digikala-intro-fa.md` and send it to a strong Persian-writing model |
| Deep rules | `references/*.md` (see map at the end) |

## When to Use

- Writing, rewriting, auditing or optimizing Persian product / category copy.
- SEO: keyword research, titles, meta descriptions, H1/H2, slugs, alt text, internal links.
- Technical SEO checks: sitemap vs catalog, robots, index coverage, schema, CWV, GSC reports.
- Any published Persian text: ZWNJ, tone, digits and meta length are mandatory.

**Don't use for:** non-Persian copy where the orthography rules don't apply; cases where the
owner explicitly asked you to hand writing to another model — then your job is the prompt,
the verification and the deterministic checks (see "Delegation").

---

## Persian copy — non-negotiable rules

1. **Orthography is deterministic, not a model's best effort.** Run `scripts/sanitize_fa.py`
   on every model output. It fixes Arabic → Persian letters (`ي`→`ی`, `ك`→`ک`, `ۀ`→`ه‌ی`),
   ZWNJ in merged words (`میشود`, `کابلهای`, `مهمترین`) and spaced words (`می شود`, `کابل ها`),
   compound units/terms, and FAQ HTML. **Finish line = a `--check` run reporting 0 changes.**
   Full table + exceptions: `references/persian-orthography.md`.
2. **Digits:** Persian digits (۱۲۳) with a **Latin `,`** thousands separator (`۲۵۰,۰۰۰ تومان`,
   never `٬`). Latin digits only for model codes/standards (`USB-C`, `PD`, `65W`, `IP68`).
   The sanitizer does not fix digits — normalize them yourself.
3. **Voice — the style that gets accepted:** third person, formal, informative; concrete
   subject + action verb (`می‌کند`, `می‌زند`, `جا می‌شود`); **every sentence affirmative**
   (no `نیست/نمی‌شود/ندارد/نشده/کافی نیست`, no `بدون X`; turn a limit into a positive use-case
   or drop it); no puffery (`انقلابی`, `بی‌نظیر`, `شگفت‌انگیز`, `شاهکار`); no formulaic openers
   (`در دنیای پرشتاب امروز`, `اگر به‌دنبال … هستید`, `برند X مدل Y را عرضه کرده است`);
   no direct address (`شما`, `می‌توانید`, `باید بدانید`); no bureaucratic passive
   (`تأمین می‌شود`, `صورت می‌گیرد`, `برخوردار است`); no abstract noun as subject
   (`انرژی`, `توان`, `طراحی`); no coined adjectives or three-item noun lists; one fact per
   sentence (≤20–25 words). Mild sensory adjectives are fine (`خوش‌دست`, `جمع‌وجور`,
   `متعادل`). Details + banned-pattern list: `references/persian-voice-humanizer.md`,
   `references/banned-patterns.json`.
4. **Shape (default product description — Digikala «معرفی»):** 70–110 words, 1–2 paragraphs,
   no FAQ, no headings, no lists; specs live in the attribute table. Four moves in order:
   (1) full product name + main job in third person, (2) feel/material, (3) real use
   situations, (4) compatibility + who it suits.
   ```html
   <div class="product-description-seo">
   <h1>{NAME}</h1>
   <p>…</p>
   </div>
   ```
   `<h1>` must equal the product name **byte-for-byte** (including digit script). The intro
   paragraph is mandatory. No `<img>` tags — images belong to the native gallery. No
   boilerplate disclaimer sentences. Never invent a spec; missing values go to the owner as
   flags. (An older long-form playbook with FAQ/H2s/600+ words exists — use it only when a
   Rank Math *editor* Green score is explicitly requested.)
5. **Meta description:** **105–130 characters** (150+ gets truncated and was rejected). Pattern:
   `خرید {نام کامل محصول} با {یک مشخصه کلیدی}. ضمانت اصالت کالا و ارسال سریع از {STORE_NAME}.`
   «ضمانت» not «تضمین». No tails (`بهترین قیمت بازار`, `برای مشتریان گرامی`), no stray `</div>`.
   **Measure with `len()`** over 5–7 candidate specs; pick a 105–130 survivor. Name inside
   meta must match the product name exactly.
6. **Product name:** `<نوع محصول> <برند فارسی> مدل <MODEL> [مشخصات کلیدی]`; model = SKU minus
   color code. Never rename a live product to fix copy or a title (slug/link breakage) — a
   rename needs approval and its 4-field sync (title, slug, meta, H1).
7. **Scope:** cables, adapters, connectors = **no prose at all**, only spec attributes (clear
   description, keep meta). One-off instructions («توضیحات رو کلا حذف کن») apply to that
   product only. The attribute table is filled in the same pass as the copy. POS-only /
   hidden products (`catalog_visibility: hidden` or `pos_only` meta) are never touched.
   A deleted spec must be removed from **both** the attribute row and the prose.
8. **Fact sourcing:** official manufacturer page first; verified specs only. Priority:
   product/box photo the owner sent > official page > distributor page > vision on a
   marketing image (last resort). Search the exact model code, verify model + GTIN. Never
   paste manufacturer text verbatim (duplicate content). Bundle/set contents are verified
   against the official page and the image. When the owner names a brand, that wins over box OCR.
9. **Delegation & approval:** research is yours; the **writing** goes to a strong
   Persian-writing model (subagent or CLI/API call — whatever your harness has) with the
   template in `prompts/digikala-intro-fa.md` and two approved examples as few-shot. Never
   hand-write the Persian prose when the owner asked you to delegate; on bad output, change
   the prompt or send a numbered list of flaws, don't rewrite the text yourself. Present
   **one product at a time** as an RTL PNG (mixed Persian/Latin reorders in chat) with the
   attribute table and meta; ask for 👍/👎; apply only after approval; then verify live with a
   cache-buster and count U+200C to confirm the sanitized text landed. Fix defects you find
   (flags are applied, not just reported). Full workflow: `references/product-copy-playbook.md`.
10. **Category copy:** buying-guide HTML (`<h2>` intro, `<h3>` buying tips, `<ul>`, optional
    FAQ block), formal ZWNJ in headings, spaced/colloquial variant woven once into the intro
    or FAQ. Term meta via `rankmath/v1/updateMeta` (`objectType: "term"`), not wc/v3
    `meta_data`. Even empty categories get descriptions; skip POS-only-only categories.

---

## SEO — non-negotiable rules

1. **Intent first:** match page type to intent (informational / commercial / transactional /
   navigational). Persian research: Torob listing titles (demand oracle), Google Autocomplete
   with `hl=fa`, and the client's own GSC queries. Focus keyword = **≤4 words** + comma-separated
   variants (`فن خنک‌کننده ممو مدل CX07, فن cx07, فن خنک کننده cx07`). Rank Math matching is
   **exact phrase, exact ZWNJ**.
2. **Title tag:** `قیمت و خرید <نوع محصول> <برند فارسی + برند/مدل لاتین> <مشخصه>` —
   **≤50 chars** (hard ceiling 55), «قیمت و خرید» prefix, both Persian and Latin brand/model,
   at least one ASCII digit, **no store/boilerplate suffix** (`+ قیمت | هوش استور`,
   `| هوش استور 2026`). Every token in the title (Latin model, number) must already exist in
   the H1 or paragraph one — `<title>` is a superset of the H1, never a replacement.
3. **On-page:** exact keyword in title, meta, opening 10% and one `<h2>` (byte-identical);
   density 1.0–2.0%; slug contains the keyword; total URL ≤75 chars (slug ≤44 under
   `/product/`); one H1; internal link to parent category; one external link to the official
   manufacturer (`rel="noopener"`); image alt = natural product name + keyword; WebP/AVIF.
4. **Content:** unique, first-hand, fact-based — never copy manufacturer/competitor text.
   E-E-A-T signals, visible price/stock/warranty, update dates, no invented claims. General
   quality floors: category 400 words, home 500, service 800, blog 1,500, long-form product
   400+ (note: this store's default short product copy is 70–110 words and works fine for
   Google); doorway-page warning at 30+ location pages, hard stop at 50+. **Dual-spelling:**
   formal ZWNJ in titles; spaced/merged variants once in body/FAQ; focus keyword comma
   variants; on-site search synonyms in theme settings (never hand-edit serialized options in
   MySQL) — verify via the AJAX endpoint, not the cached page.
5. **Technical:** static `robots.txt` at root with sitemap line; `sitemap_index.xml` (Rank
   Math) is **not** the catalog — diff against live products (published / indexable / sitemap /
   301 orphans / missing / frozen `lastmod`); sitemap cache purge is UI-only. Self-referencing
   canonical, 301 for renames (renames cost weeks at low crawl rates), 404 dead ends, noindex
   on POS-only/hidden products and internal search. One hostname, HTTPS, hreflang `fa-IR` when
   multilingual. Details: `references/seo-technical.md`.
6. **Schema:** JSON-LD only. Product + Offer (price, priceCurrency, availability) — no
   `regular_price` or `outofstock` means no/demoted offer (business follow-up, don't silently
   change price/stock); IRR ×10 for Toman stores is correct; strip hand-pasted broken inline
   JSON-LD. **FAQPage rich results retired 7 May 2026 — never recommend adding it or claim AI
   citation benefit; existing FAQPage is Info only.** **HowTo rich results removed Sept 2023 —
   never recommend.** QAPage for genuine single-question pages. No confirmed schema uplift
   claims for AI answers.
7. **Core Web Vitals:** LCP ≤2.5s, INP ≤200ms, CLS ≤0.1 — field data (CrUX, 75th percentile,
   page + origin), a tiebreaker signal. INP replaced FID (2024); there is no VSI/CWV 2.0.
   LCP subparts: TTFB <800ms, load delay, load duration, render delay.
8. **AI search (GEO):** allow AI crawlers you want citations from; keep answers in plain HTML;
   answer-first structure, question-shaped headings, entities, tables, real numbers, primary
   sources. `llms.txt` is emerging — no confirmed ranking guarantee. Never fabricate citation
   counts.
9. **Local & links:** complete Google Business Profile, exact NAP consistency, real reviews +
   responses, LocalBusiness schema, genuinely unique local pages; backlinks = relevance and
   quality over count, natural anchors, no buying.
10. **Measurement honesty:** label numbers Measured vs Estimated; GSC data only when real.
    Quick wins = positions 8–25 with impressions, sorted by impressions; 28-day comparisons
    with weighted position. **Indexing API only supports JobPosting and BroadcastEvent/
    VideoObject — never promise instant product indexing; a 200 response with no
    `latestUpdate` means Google ignored it.** IndexNow does nothing for Google. URL Inspection
    matches percent-escapes literally: uppercase them (`%d9` → `%D9`) before inspecting.
    google update status: check primary sources (status.search.google.com). Report shape and
    ownership split (what an agent can fix via API vs what needs UI clicks): see
    `references/seo-measurement.md`.

---

## Verify before delivering

**All Persian pages & copy:**
- [ ] `scripts/sanitize_fa.py --check` reports **0 changes**; Arabic letters/digits gone; store literals correct; U+200C count matches after publish.
- [ ] `scripts/check_copy.py` passes with **0 errors** (use `--mode product|category|cable|longform`).
- [ ] Digits Persian + Latin `,`; model codes/standards Latin.
- [ ] Voice: third person, affirmative, concrete subject, no puffery/openers/direct address/bureaucratic passive; one fact per sentence.
- [ ] Meta 105–130 chars (measured), standard pattern, «ضمانت», exact name inside, no tails.
- [ ] Title ≤50 chars, «قیمت و خرید» prefix, Persian + Latin brand/model, ASCII digit, no store suffix, tokens already in H1/intro.
- [ ] Focus keyword ≤4 words + variants; exact match in title, meta, first 10%; URL ≤75 chars.
- [ ] POS-only untouched; cables/adapters attributes-only; attribute table filled same pass; gallery alts set.
- [ ] Presented as RTL PNG, one product at a time, 👍/👎, applied only after approval, live verified with cache-buster.
- [ ] No FAQPage/HowTo recommendations; CWV uses INP; all metrics labeled; sitemap≠catalog checked.

**Default short product copy (`--mode product`):**
- [ ] H1 == product name byte-for-byte; intro `<p>` immediately after H1; 70–110 words; no `<img>`, no headings/lists/FAQ; no boilerplate disclaimers; specs only from verified data.

**Category buying guide (`--mode category`) or explicit Rank Math long-form (`--mode longform`):**
- [ ] Exact focus keyword in at least one `<h2>`; internal parent-category link + one official external link (`rel="noopener"`); dual-spelling variant woven once in body/FAQ.

## Reference map

| File | Contents |
|---|---|
| `references/persian-orthography.md` | ZWNJ table + rules, Arabic→Persian chars, digits, store literals, sanitizer pipeline + exceptions, pitfalls |
| `references/persian-voice-humanizer.md` | Voice pillars, banned AI patterns, 5-step humanize pass, rejection handling |
| `references/samples.md` | Curated before/after Persian samples (few-shot for prompts) |
| `references/banned-patterns.json` | Machine-readable banned words/patterns (used by `check_copy.py`) |
| `references/product-copy-playbook.md` | Digikala «معرفی» shape, meta method, scope rules, pipeline, approval workflow, pitfalls |
| `references/seo-onpage.md` | Keyword research (Torob, autocomplete), title evidence/formula, meta, dual spelling, links, E-E-A-T, quality gates |
| `references/seo-technical.md` | robots, sitemap vs catalog, canonical, schema, CWV, local, backlinks, GEO |
| `references/seo-measurement.md` | GSC tools, quick wins, 28-day comparison, Indexing API caveats, URL case trap, report shape, Rank Math scoring |
| `references/category-copy-bank.md` | Product/category angles (powerbanks, audio, chargers, cases, outdoor, gaming…) + classification traps |
| `references/dual-spelling-search.md` | ZWNJ vs space vs merged: synonym mapping, verification, where each spelling goes |
| `prompts/digikala-intro-fa.md` | Ready prompt template for a Persian-writing model (fill `{NAME}`, `{STORE_NAME}`, `{SPECS}`) |
| `scripts/sanitize_fa.py` | Deterministic sanitizer (`--check`, `--in-place`, `--json`) |
| `scripts/check_copy.py` | Copy/SEO validator (`--mode product\|category\|cable\|longform`, meta, title, keyword, slug, ZWNJ, banned patterns) |
| `scripts/wc_seo.py` | Env-driven WooCommerce + Rank Math SEO CLI (query, POS-safe apply, term meta, alt text, 5-field replace, audits, live `?nocache=1` verify, Woodmart synonyms, autocomplete, meta length builder) |
| `scripts/sitemap_catalog_diff.py` | Live Rank Math sitemap vs WooCommerce catalog diff (missing, orphan 301s, frozen `lastmod`, boilerplate/price/meta gaps) |
| `scripts/gsc_seo.py` | GSC CLI with automatic `%XX` uppercase normalization, `quick-wins` (pos 8–25), 28-day weighted `compare`, coverage sampling, experiment tracking |
| `scripts/rankmath_eval.py` | Optional Playwright headless Rank Math `analyzer.js` score evaluator (single product or batch) |
