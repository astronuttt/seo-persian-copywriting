## 12. Measurement & reporting (GSC)

- **GSC access:** use the Search Console API (or an existing CLI wrapper) for queries, pages, URL
  inspection, sitemaps and the Indexing API. For an experiment, record each URL's coverage +
  lastCrawlTime before, submit, then re-inspect later and diff the two. Use an owner-level service
  account.
- **Quick wins:** filter `dimensions=['query','page']` positions **8.0–25.0**, impressions ≥1, sort
  by impressions. Cross-reference the landing product: missing Latin brand/model → add it; verbose
  6+ word focus keyword → shorten + comma variants; low CTR with good position → rewrite title/meta.
- **28-day period comparison:** query with `dimensions=['date']` over 60–90 days; split last 28 vs
  previous 28; weighted avg position = `sum(position*impressions)/sum(impressions)`; CTR =
  clicks/impressions. Report clicks, impressions, avg position, CTR, and trend.
- **Indexing API caveat:** it only supports `JobPosting` and `BroadcastEvent`/`VideoObject`
  markup. Never promise «products index instantly»; publish returns 200 with no `latestUpdate` and
  metadata 404 — that silent-accept is Google ignoring unsupported types. Real levers for product
  indexing: internal links from indexed pages, healthy sitemap, GSC Request indexing (UI only),
  patience. IndexNow (Bing/Yandex/etc.) excludes Google; it does nothing for Google.
- **URL Inspection API:** ~7s per call, 2,000/day → always sample, never claim a total catalog
  number. **Uppercase percent-escapes before inspecting:** Rank Math sitemaps
  emit `%d9%be…`, Google indexes `%D9%BE…`; URL Inspection matches literally — normalize with
  `re.sub(r'%[0-9a-f]{2}', lambda m: m.group(0).upper(), url)` or you get false «unknown to Google».
- **Never compare sitemap↔catalog with raw strings:** `unquote(url).rstrip('/').lower()`; verify
  suspected orphans with `curl -s -o /dev/null -w '%{http_code} %{redirect_url}' <url>` (301=rename
  leftover, 404=dead).
- **Fetch WC REST JSON in-process** (urllib + Basic auth), not `curl` piped through the shell —
  Persian payloads get mangled and `json.loads` dies on `Invalid \uXXXX escape`.
- **Never invent metrics.** Label Measured / Estimated; GSC numbers only from real data.
- **Google update questions:** answer from primary sources (status.search.google.com, Search Central updates) — don't state a rollout is finished without it.
- **Report shape (storewide audit):** 1) period trend table (clicks, impressions, avg position, CTR);
  2) technical + sitemap-vs-catalog gap number FIRST; 3) index coverage sample; 4) top queries/pages;
  5) title health (boilerplate count, >62-char count, indexable products without price/Offer schema);
  6) prioritized actions (internal linking, Rank Math meta, cross-linking); 7) **ownership split:**
  «what I can fix now via REST» (titles/meta/alt/schema) vs «UI-only clicks you must do» (sitemap
  cache purge, pricing). The owner decides on that split and never waits for SSH.

## 13. E-commerce specifics (Rank Math scoring)

- Rank Math computes its editor score **client-side in JS**; REST writes don't trigger it. Stored
  `rank_math_seo_score` is only written on editor save; API-created products show 0. Persist via
  `rankmath/v1/updateSeoScore` if needed; audit real scores with a headless-browser evaluator if you have one
  (Playwright + analyzer.js; set `window.lodash = window._`, `parentDomain: 'hoshstore.ir'`, don't
  strip HTML from `Paper.setText`).
- Readability uses English Flesch rules → Persian always scores "very difficult", structurally
  capping the editor score. Don't chase 90+ on Persian stores, and tell the owner Google never
  sees this number.
- **Focus keyword placement for Green:** exact keyword in opening 10%, in one `<h2>` byte-for-byte,
  density 1.0–2.0%, internal link to parent category, one external link to the official site,
  title with ASCII digit, URL ≤75 chars containing keyword.
- **Word count:** Rank Math warns under 600 words (green requires ~600+). This is an editor-score
  rule, not Google. The owner's accepted product copy is 70–110 words with no FAQ/headings — default to
  that; only expand to 750–950 words (with H2s, internal/external links, FAQ) when a Green score
  is explicitly requested. Category descriptions carry the long-form buying-guide burden.
- Rank Math content AI score (`rank_math_contentai_score`) can be identical across all products
  (one broken analysis) — treat as suspect unless values vary.
- **Batch updates over ArvanCloud:** sleep 1.5–2.5s between products (2s for wc/v3 meta PUTs,
  1.2s between term `updateMeta` calls) to avoid 502/504. Keep a resumable progress file
  (`seo_<category>_done.json`).
- **Verify live, always cache-busted:** `curl -s "https://site/product/<slug>/?nocache=1"`; check
  `<title>`, `<meta name="description"`, and `class="rank-math-schema"` `@graph` Product node.
  ArvanCloud serves the stale head otherwise.
- `wc/v3` attribute updates require `options` (array), NOT `value`: `{"name":"X","options":["Y"],
  "visible":true}`; a `value` payload returns 200 and silently leaves 0 attributes. Keep names
  identical to existing global attributes. wc/v3 `search` can be dropped by the MCP gateway → use
  REST curl for searching. `wp/v2` base is `product` singular; brand is `product_brand`.
- Category meta via `rankmath/v1/updateMeta` returns `{"slug":true}` on accept — re-fetch to verify;
  wc/v3 categories expose no `rank_math_*` keys.
