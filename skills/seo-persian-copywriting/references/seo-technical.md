## 7. Technical SEO

- **robots.txt** at web root (static file; nginx may block `.txt` from reaching WP) with `Allow: /`
  and `Sitemap: <sitemap_index>`; verify HTTP 200 + contents.
- **Sitemap:** Rank Math `sitemap_index.xml` (products, categories, brands, pages). Reached with
  `curl -sI`; `x-cache: BYPASS` + `cache-control: no-cache` means the CDN is not serving a stale
  copy — a stale sitemap is Rank Math's own cache.
- **Never treat the sitemap as the catalog.** Diff against live WC REST
  (an audit script of your own, if available): published / indexable / sitemap URLs / orphan old-slug
  301s / missing live products / lastmod vs newest `date_modified` / title-boilerplate count.
  Rank Math's per-page sitemap cache can freeze (all `<lastmod>` older than the newest product)
  and silently drop whole batches while serving old renamed slugs. GSC `Submitted: N, Indexed: 0`
  reveals none of this. **Sitemap cache purge is UI-only** — Rank Math → Sitemap Settings → Save, or
  Status & Tools → Database Tools → Delete Sitemap Cache. Re-saving product meta only invalidates
  that post's entry, not the frozen file.
- **Canonical:** one canonical per page, self-referencing, absolute HTTPS; filters/sort/pagination/
  tracking parameters canonicalize to the clean URL. No `?nocache` in canonicals.
- **Status codes:** 200 indexable; 301 for moved/renamed URLs; 404 for genuinely dead; no 302
  chains. After a rename, old URL 301s, new URL may show "unknown to Google" for weeks — report
  crawl date, not a verdict.
- **Indexability:** `noindex` on POS-only/hidden products and internal search/checkout; never
  block CSS/JS or product images in robots; sitemap lists only canonical indexable URLs.
- **HTTPS everywhere**, HSTS, no mixed content. Single hostname (no www/non-www duplicates).
- **International:** `fa-IR` hreflang self + `x-default` if multi-language; real translated URLs,
  not cookies; RTL `dir="rtl"` + Persian fonts.
- **Renames cost weeks at low crawl rates** (32 clicks/172 impressions per 90 days): fix order =
  GSC Request indexing (UI) + internal link + sitemap cache purge.

## 8. Structured data (schema)

- Use **JSON-LD** only (`<script type="application/ld+json">`); Google recommends it.
- **Product + Offer:** name, image, description, sku, brand, offers{price, priceCurrency,
  availability, url}. Products without `regular_price` get no valid Offer → no price schema;
  `outofstock` renders `availability: OutOfStock` (Google demotes) → business follow-up, don't
  silently change stock/price.
- **Currency:** price rendered as IRR ×10 for a Toman store (7,840,000 Toman → 78,400,000 IRR) is
  correct, not a bug.
- **Strip broken inline schema** hand-pasted in descriptions (`price:"0"/"۰"`, wrong currency,
  conflicts with Rank Math) so the plugin generates correct schema:
  `re.sub(r'<script[^>]*application/ld\+json[^>]*>.*?</script>', '', desc, re.S)`.
- Common types: Organization, WebSite, BreadcrumbList, Product/Offer, Article/BlogPosting,
  Person, VideoObject, Event, JobPosting, LocalBusiness, QAPage (genuine single-question pages),
  ProductGroup (variants).
- **FAQPage rich results fully retired May 7, 2026** (for all sites). Existing FAQPage: flag Info,
  don't recommend removal solely for that; adding new FAQPage gives no Google SERP benefit; do not
  claim AI/LLM citation benefit (unconfirmed). Use QAPage for genuine user Q&A.
- **HowTo rich results removed Sept 2023** — never recommend HowTo schema.
- Do not claim a confirmed schema uplift for AI answers without a primary source.

## 9. Core Web Vitals & performance

| Metric | Good | Needs improvement | Poor |
|---|---|---|---|
| LCP | ≤2.5s | 2.5–4.0s | >4.0s |
| INP | ≤200ms | 200–500ms | >500ms |
| CLS | ≤0.1 | 0.1–0.25 | >0.25 |

- Field data (CrUX, 75th percentile, page & origin level) is what Google uses; lab data (Lighthouse)
  is for debugging. CWV are a **tiebreaker** signal.
- **INP replaced FID** (Mar 12, 2024); FID was removed from CrUX/PSI (Sep 9, 2024). Use INP, never FID.
- There is no “VSI”, “CWV 2.0”, or “Engagement Reliability” — ignore blog claims of tightened
  thresholds; the three metrics above are the whole set.
- LCP subparts: TTFB (<800ms), resource load delay, resource load duration, element render delay.
  Fix: compress/WebP/AVIF + preload hero, defer/async JS, critical CSS inline, CDN/edge cache,
  `font-display: swap` + preload fonts, defer third-party.
- INP: break long tasks (<50ms), debounce handlers, `requestAnimationFrame`, trim DOM (>1,500
  elements is concerning), remove synchronous XHR/localStorage, avoid layout thrashing.
- CLS: width/height on images, reserve ad/embed space, no injected banners, avoid web-font swaps.
- SPA: soft navigations are measured per route only from Chrome 151's Soft Navigations API; CrUX
  field data still counts hard navigations only — warn about this blind spot.

## 10. Links & local SEO (concise)

- **Backlinks:** relevance and editorial quality over raw count; referring-domain diversity;
  natural anchor mix (brand/URL/partial/exact); monitor for toxic/spam links before disavowing;
  brand-mention signals. Don't buy links.
- **Local:** Google Business Profile complete (categories, hours, services, photos, posts), NAP
  exact and consistent everywhere, real reviews + responses, LocalBusiness schema, service areas,
  local citations, localized landing pages with genuinely unique local content (see doorway limits).

## 11. AI search / GEO (answer engines)

- Allow AI crawlers you want citations from in robots.txt (don't blanket-block); keep content
  crawlable as HTML (no JS-only answers).
- Answer-first structure: direct answer in the first 1–2 sentences, question-shaped headings,
  clear entities, tables for comparisons, real numbers/specs, author/expertise signals, citations
  to primary sources.
- `llms.txt` / discovery files are emerging; no confirmed ranking guarantee — don't claim one.
- Measure AI visibility only with real tools/data; never report fabricated citation counts.
- Open a page audit with the same check as Google: is the answer on the page in plain text?
