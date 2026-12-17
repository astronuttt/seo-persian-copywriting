# SEO + Persian Copywriting Skills

A unified, **harness-agnostic** skill pack for SEO and Persian commercial copywriting on
Iranian websites (built for WooCommerce + Rank Math stores, but the rules apply to any CMS).
It works with any agent that can read files and run Python — Claude Code, Codex, OpenCode,
Hermes, Cursor, or a plain script. No plugins, no machine-specific paths, no vendor lock-in.

Supersedes and consolidates the older `persian-writing-skills` pack: the four separate
skills (humanizer, simple-tech, product-copywriter, products-extractor), the SEO playbook,
and the rules learned from real store operations are now one skill with deep references.

## What's inside

```text
.
├── skills/seo-persian-copywriting/
│   ├── SKILL.md                 # always-readable core rules + reference map
│   ├── prompts/
│   │   └── digikala-intro-fa.md # ready prompt template for a Persian-writing model
│   ├── references/
│   │   ├── persian-orthography.md      # ZWNJ rules, exceptions, sanitizer pipeline
│   │   ├── persian-voice-humanizer.md  # voice rules, banned AI patterns, humanize pass
│   │   ├── samples.md                  # curated Persian before/after few-shot samples
│   │   ├── banned-patterns.json        # machine-readable banned words/patterns
│   │   ├── product-copy-playbook.md    # Digikala «معرفی» shape, meta method, workflow
│   │   ├── seo-onpage.md               # keywords, titles, meta, links, E-E-A-T, quality gates
│   │   ├── seo-technical.md            # robots, sitemap≠catalog, schema, CWV, local, GEO
│   │   ├── seo-measurement.md          # GSC playbook, Indexing API caveats, Rank Math scoring
│   │   ├── category-copy-bank.md       # category angles + classification traps
│   │   └── dual-spelling-search.md     # ZWNJ vs space vs merged: synonyms + verification
│   └── scripts/
│       ├── sanitize_fa.py            # deterministic ZWNJ / Arabic-letter / FAQ sanitizer
│       ├── check_copy.py             # copy + meta + title + keyword + banned-pattern validator
│       ├── wc_seo.py                 # WooCommerce + Rank Math SEO ops, live verify, synonyms, meta builder
│       ├── sitemap_catalog_diff.py   # live Rank Math sitemap vs WooCommerce catalog auditor
│       ├── gsc_seo.py                # GSC quick-wins, 28d compare, %XX-safe URL inspection & coverage
│       └── rankmath_eval.py          # optional Playwright Rank Math analyzer.js score evaluator
├── tests/                            # stdlib unittest suite (offline, zero external deps)
├── AGENTS.md                    # pointer for AGENTS.md-aware harnesses
└── .github/workflows/ci.yml
```

## Install (any harness)

Copy the skill folder into the directory your agent reads skills from, or clone the repo and
point your agent at it.

```bash
git clone https://github.com/astronuttt/seo-persian-copywriting.git
```

| Harness | Where to put it |
|---|---|
| Claude Code / Claude skills | `.claude/skills/seo-persian-copywriting/` (project) or `~/.claude/skills/` (user) |
| Hermes Agent | `~/.hermes/skills/marketing/seo-persian-copywriting/` or any category folder |
| Codex / OpenCode / Cursor / others | Keep the repo in the project and let `AGENTS.md` point here; or copy `skills/seo-persian-copywriting/` into your skills folder |
| Anything else | Read `skills/seo-persian-copywriting/SKILL.md` and pass the referenced files on demand |

No dependency install is required for core scripts (`sanitize_fa.py`, `check_copy.py`,
`wc_seo.py`, `sitemap_catalog_diff.py`): they use Python 3.10+ stdlib only.
Optional live API/browser scripts: `gsc_seo.py` uses `google-auth` + `google-api-python-client`;
`rankmath_eval.py` uses `playwright`.

### Store / GSC environment variables (never hardcoded)

```bash
export WORDPRESS_SITE_URL="https://example.ir"
export WOOCOMMERCE_CONSUMER_KEY="ck_..."
export WOOCOMMERCE_CONSUMER_SECRET="cs_..."
export WP_USERNAME="your-wp-user"
export WP_APP_PASSWORD="xxxx xxxx xxxx xxxx"
export GSC_KEY_FILE="/path/to/gsc-credentials.json"
export GSC_SITE_URL="sc-domain:example.ir"
export STORE_NAME="هوش استور"
```

## Quick start

```bash
S=skills/seo-persian-copywriting

# 1. Fix ZWNJ, Arabic letters, compounds, FAQ HTML (deterministic)
python3 $S/scripts/sanitize_fa.py draft.txt                # prints sanitized text
python3 $S/scripts/sanitize_fa.py --in-place draft.txt     # rewrites the file
python3 $S/scripts/sanitize_fa.py --check draft.txt        # exit 1 while fixes remain

# 2. Validate copy, meta description and SEO title (modes: product | category | cable | longform)
python3 $S/scripts/check_copy.py copy.html \
  --mode product \
  --name "پاوربانک گرین لاین مدل Rome ظرفیت 20000 میلی‌آمپر ساعت" \
  --title "قیمت و خرید پاوربانک 20000 گرین لاین Rome" \
  --meta "خرید پاوربانک ... ضمانت اصالت کالا و ارسال سریع از هوش استور." \
  --keyword "پاوربانک 20000, پاور بانک 20000" \
  --slug "powerbank-green-lion-rome-20000"

# 3. Build 105-130 char meta candidates, check Google Suggest (fa), verify live page, or diff sitemap vs catalog
python3 $S/scripts/wc_seo.py meta-candidates --name "پاوربانک گرین لاین مدل Rome ظرفیت 20000 میلی‌آمپر ساعت" --spec "توان ۲۲.۵ وات"
python3 $S/scripts/wc_seo.py autocomplete "پاوربانک گرین لاین"
python3 $S/scripts/wc_seo.py verify-live "https://hoshstore.ir/product/..."
python3 $S/scripts/sitemap_catalog_diff.py --site https://hoshstore.ir
python3 $S/scripts/gsc_seo.py quick-wins --days 28

# 4. Ask a model to write (fill the placeholders first)
cat $S/prompts/digikala-intro-fa.md
```

`check_copy.py` exits 0 when there are no errors, 1 when there are; `--json` gives
machine-readable output for CI.

## The rules in one screen

- **ZWNJ is deterministic**: every model output goes through `sanitize_fa.py` and the finish
  line is a `--check` run reporting **0 changes**.
- **Voice**: third person, formal, affirmative, concrete subject + action verb, one fact per
  sentence; no puffery, no AI openers, no direct address, no bureaucratic passive.
- **Product copy**: 70–110 words Digikala «معرفی» shape, H1 byte-identical to the product name,
  mandatory intro paragraph, no `<img>`, specs in the attribute table, facts only from data.
- **Meta**: 105–130 chars, `خرید {name} با {spec}. ضمانت اصالت کالا و ارسال سریع از {store}.`,
  measured with `len()` — never eyeballed.
- **SEO title**: ≤50 chars, «قیمت و خرید» prefix, Persian + Latin brand/model, ASCII digit, no
  store suffix; every token must already exist in the H1 or first paragraph.
- **Focus keyword**: ≤4 words + comma variants, exact (ZWNJ/word order) in title, meta, first
  10% and one H2; URL ≤75 chars.
- **SEO facts**: FAQPage rich results retired 7 May 2026, HowTo removed Sept 2023, CWV uses
  INP (LCP ≤2.5s / INP ≤200ms / CLS ≤0.1), Indexing API does not support product pages,
  sitemap ≠ catalog, never invent metrics.

Full rules and evidence: `skills/seo-persian-copywriting/SKILL.md` and its `references/`.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

The suite covers sanitizer idempotency, exceptions, HTML/URL protection, CLI exit codes,
and the copy/title/meta validator (good copy passes, each rule failure is caught).

## Customize

- **Store name**: replace `{STORE_NAME}` in the prompt and pass `--store "<name>"` to
  `check_copy.py` (the repo defaults to `هوش استور`).
- **Meta band**: `check_copy.py --meta-min 105 --meta-max 130` (adjust if your SERP needs it).
- **Word band**: `--min-words 70 --max-words 120` for the default short shape.
- **Banned words**: edit `skills/seo-persian-copywriting/references/banned-patterns.json`
  (used by both the prompt and the validator).

## License & credits

MIT — see [LICENSE](LICENSE). Patterns inspired by WikiProject AI Cleanup and the
`humanizer` project; controlled-language rules inspired by ASD-STE100; calibrated against
Iranian e-commerce listings (Digikala, Technolife).
