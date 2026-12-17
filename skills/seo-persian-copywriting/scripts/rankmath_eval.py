#!/usr/bin/env python3
"""Optional headless Rank Math analyzer.js score evaluator (single product or batch).

Rank Math computes its editor score client-side in JS; REST writes do not trigger it.
Use this ONLY when a Rank Math editor score audit is explicitly requested (Google never
sees this score, and English Flesch readability structurally caps Persian scores).

Requires:
  - `playwright` Python package + Chromium
  - Local copies of WP/Rank Math JS assets (`--wp-scripts-dir` and `--analyzer-js`)
  - Env vars: WORDPRESS_SITE_URL, WOOCOMMERCE_CONSUMER_KEY, WOOCOMMERCE_CONSUMER_SECRET

Usage:
  python3 rankmath_eval.py --product-id 4410 --wp-scripts-dir /tmp/wp-scripts --analyzer-js /tmp/analyzer.js
  python3 rankmath_eval.py --batch-json products.json --out results.json --wp-scripts-dir /tmp/wp-scripts --analyzer-js /tmp/analyzer.js
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

TESTS = [
    "keywordInTitle", "keywordInMetaDescription", "keywordInPermalink",
    "keywordIn10Percent", "keywordInContent", "lengthContent",
    "keywordInSubheadings", "keywordInImageAlt", "keywordDensity",
    "lengthPermalink", "linksHasExternals", "linksNotAllExternals",
    "linksHasInternal", "titleStartWithKeyword", "titleSentiment",
    "titleHasPowerWords", "titleHasNumber", "contentHasTOC",
    "contentHasShortParagraphs", "contentHasAssets",
]
WP_SCRIPTS = [
    "jquery.min.js", "lodash.min.js", "hooks.min.js",
    "i18n.min.js", "autop.min.js", "url.min.js", "wordcount.min.js",
]


def fetch_product_item(site: str, ck: str, cs: str, product_id: int) -> dict:
    q = urllib.parse.urlencode({"consumer_key": ck, "consumer_secret": cs})
    url = f"{site.rstrip('/')}/wp-json/wc/v3/products/{int(product_id)}?{q}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    prod = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))
    meta = {m["key"]: m["value"] for m in prod.get("meta_data", [])}
    return {
        "id": prod["id"],
        "title": meta.get("rank_math_title") or prod.get("name", ""),
        "desc": meta.get("rank_math_description", ""),
        "keyword": meta.get("rank_math_focus_keyword", ""),
        "content": prod.get("description", ""),
        "permalink": urllib.parse.unquote(prod.get("permalink", "")),
    }


def evaluate_items(items: list[dict], site: str, wp_scripts_dir: str, analyzer_js: str, batch_size: int = 50) -> list[dict]:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("Install playwright first: pip install playwright && playwright install chromium") from exc

    domain = urllib.parse.urlsplit(site).netloc
    results: list[dict] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto("about:blank")
        page.evaluate(
            """([siteUrl, domain, tests]) => {
                window.rankMath = {
                    localeFull: 'fa_IR',
                    links: {},
                    siteUrl,
                    domain,
                    parentDomain: domain,
                    postType: 'product',
                    assessor: { isReviewEnabled: true, hasProductSchema: true, diacritics: {}, researchesTests: tests }
                };
            }""",
            [site.rstrip("/"), domain, TESTS],
        )
        for s in WP_SCRIPTS:
            page.add_script_tag(path=str(Path(wp_scripts_dir) / s))
        page.evaluate("""() => {
            window.lodash = window.lodash || window._;
            globalThis.lodash = window.lodash;
            globalThis.jQuery = window.jQuery;
            globalThis.$ = window.jQuery;
        }""")
        page.add_script_tag(path=str(Path(analyzer_js)))

        for i in range(0, len(items), batch_size):
            chunk = items[i : i + batch_size]
            res_chunk = page.evaluate(
                """async ([batch, tests]) => {
                    var analyzer = new window.rankMathAnalyzer.Analyzer({ i18n: window.wp.i18n, analysis: tests });
                    var out = [];
                    for (var item of batch) {
                        try {
                            var rm = new window.rankMathAnalyzer.ResultManager();
                            var paper = new window.rankMathAnalyzer.Paper();
                            paper.setTitle(item.title || '');
                            paper.setDescription(item.desc || '');
                            paper.setText(item.content || '');
                            paper.setKeyword(item.keyword || '');
                            paper.setKeywords([item.keyword || '']);
                            paper.setPermalink(item.permalink || '');
                            paper.setUrl(item.permalink || '');
                            paper.setPostType('product');
                            var res = await analyzer.analyzeSome(tests, paper);
                            rm.update(paper.getKeyword(), res, true);
                            var score = rm.getScore(paper.getKeyword());
                            var failed = [];
                            for (var t of tests) {
                                if (res[t] && res[t].hasScore && !res[t].hasScore()) failed.push(t);
                            }
                            out.push({ id: item.id, title: item.title, keyword: item.keyword, score, failed_tests: failed });
                        } catch (err) {
                            out.push({ id: item.id, title: item.title, keyword: item.keyword, score: 0, error: String(err) });
                        }
                    }
                    return out;
                }""",
                [chunk, TESTS],
            )
            results.extend(res_chunk)
        browser.close()
    return results


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Evaluate real Rank Math analyzer.js score via Playwright.")
    ap.add_argument("--site", default=os.environ.get("WORDPRESS_SITE_URL", ""))
    ap.add_argument("--product-id", type=int, help="Fetch and evaluate a single WooCommerce product")
    ap.add_argument("--batch-json", help="Path to JSON list of {id,title,desc,keyword,content,permalink}")
    ap.add_argument("--out", help="Write JSON results to file")
    ap.add_argument("--wp-scripts-dir", required=True, help="Directory with WP JS dependencies")
    ap.add_argument("--analyzer-js", required=True, help="Path to Rank Math analyzer.js")
    args = ap.parse_args(argv)

    site = args.site.rstrip("/")
    if not site:
        print("error: provide --site or set WORDPRESS_SITE_URL", file=sys.stderr)
        return 2

    if args.product_id:
        ck = os.environ.get("WOOCOMMERCE_CONSUMER_KEY", "")
        cs = os.environ.get("WOOCOMMERCE_CONSUMER_SECRET", "")
        if not (ck and cs):
            print("error: set WOOCOMMERCE_CONSUMER_KEY and WOOCOMMERCE_CONSUMER_SECRET", file=sys.stderr)
            return 2
        items = [fetch_product_item(site, ck, cs, args.product_id)]
    elif args.batch_json:
        items = json.loads(Path(args.batch_json).read_text(encoding="utf-8"))
    else:
        print("error: pass --product-id or --batch-json", file=sys.stderr)
        return 2

    results = evaluate_items(items, site, args.wp_scripts_dir, args.analyzer_js)
    if args.out:
        Path(args.out).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
