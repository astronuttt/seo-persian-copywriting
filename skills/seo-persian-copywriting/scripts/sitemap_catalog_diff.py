#!/usr/bin/env python3
"""Diff a live Rank Math sitemap against the real WooCommerce catalog.

Answers, in one run:
  - how many products are indexable (published minus POS-only/hidden/noindex)
  - how many sitemap URLs are live products  -> `missing`  = live products absent from sitemap
  - how many sitemap URLs point at old slugs -> `orphan`   = 301s burning crawl budget / stale cache
  - how many excluded (POS-only/noindex) products leak into the sitemap
  - whether the sitemap cache is frozen (max <lastmod> vs newest product date_modified)
  - how widespread title boilerplate, >62-char titles, missing price/Offer, or missing meta are

Auth (env vars, either pair works):
  WORDPRESS_SITE_URL           e.g. https://hoshstore.ir
  WOOCOMMERCE_CONSUMER_KEY     ck_...  (with WOOCOMMERCE_CONSUMER_SECRET)
  WP_USERNAME + WP_APP_PASSWORD        (Basic auth fallback if WC keys are unset)

Exit code: 0 = sitemap matches live indexable catalog, 1 = missing, orphan, or POS-leaked URLs found, 2 = config error.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from collections import Counter

DEFAULT_UA = {"User-Agent": "Mozilla/5.0 (compatible; seo-persian-copywriting/1.2)"}
# Archive URLs that Rank Math legitimately places in product-sitemap1.xml
ARCHIVE_PATHS = {"/shop", "/فروشگاه"}


def norm_url(url: str) -> str:
    """Case-insensitive, decoded, trailing-slash-normalized URL comparison key.

    Rank Math sitemaps emit lowercase %d9.. while WC REST emits %D9..;
    comparing raw strings invents false orphans on Persian slugs.
    """
    return urllib.parse.unquote(url or "").rstrip("/").lower()


def is_shop_archive_url(url: str) -> bool:
    path = urllib.parse.unquote(urllib.parse.urlsplit(url or "").path).rstrip("/").lower()
    return path in ARCHIVE_PATHS


def meta_val(product: dict, key: str):
    for m in product.get("meta_data", []):
        if m.get("key") == key:
            return m.get("value")
    return None


def is_pos_or_noindex(product: dict) -> bool:
    if product.get("catalog_visibility") == "hidden":
        return True
    vis = str(meta_val(product, "_hosh_visibility") or "").lower()
    if "pos" in vis:
        return True
    robots = meta_val(product, "rank_math_robots")
    if isinstance(robots, list):
        return any("noindex" in str(x).lower() for x in robots)
    return isinstance(robots, str) and "noindex" in robots.lower()


def _prod_brief(p: dict) -> dict:
    return {
        "id": p.get("id"),
        "date_created": (p.get("date_created") or "")[:10],
        "name": p.get("name", ""),
        "permalink": urllib.parse.unquote(p.get("permalink", "")),
        "catalog_visibility": p.get("catalog_visibility"),
        "hosh_visibility": meta_val(p, "_hosh_visibility"),
        "rank_math_robots": meta_val(p, "rank_math_robots"),
        "rank_math_title": str(meta_val(p, "rank_math_title") or ""),
    }


def analyze_catalog(
    sitemap_urls: list[str],
    lastmods: list[str],
    products: list[dict],
    store_name: str = "هوش استور",
) -> dict:
    """Pure diff computation (unit-testable without network)."""
    archive_urls = [u for u in sitemap_urls if is_shop_archive_url(u)]
    product_sm_urls = [u for u in sitemap_urls if not is_shop_archive_url(u)]

    indexable = [p for p in products if not is_pos_or_noindex(p)]
    excluded = [p for p in products if is_pos_or_noindex(p)]

    sm_norm = {norm_url(u) for u in product_sm_urls}
    live_norm = {norm_url(p.get("permalink", "")) for p in products if p.get("permalink")}

    missing = [p for p in indexable if norm_url(p.get("permalink", "")) not in sm_norm]
    orphan = [u for u in product_sm_urls if norm_url(u) not in live_norm]
    pos_leaked = [p for p in excluded if norm_url(p.get("permalink", "")) in sm_norm]

    def mstr(p: dict, k: str) -> str:
        return str(meta_val(p, k) or "")

    boilerplate = [
        p for p in indexable
        if (store_name and store_name in mstr(p, "rank_math_title"))
        or "+ قیمت" in mstr(p, "rank_math_title")
        or "|" in mstr(p, "rank_math_title")
    ]
    overlen = [p for p in indexable if len(mstr(p, "rank_math_title")) > 62]
    noprice = [p for p in indexable if not p.get("price") and not p.get("regular_price")]
    nodesc = [p for p in indexable if not mstr(p, "rank_math_description").strip()]

    newest_prod = max((p.get("date_modified", "") for p in products), default="-")
    oldest_lm = min(lastmods) if lastmods else "-"
    newest_lm = max(lastmods) if lastmods else "-"
    cache_frozen = bool(
        newest_lm != "-" and newest_prod not in ("", "-") and newest_prod[:10] > newest_lm[:10]
    )

    return {
        "published_products": len(products),
        "indexable_products": len(indexable),
        "excluded_pos_or_noindex": len(excluded),
        "excluded_visibility": dict(Counter(p.get("catalog_visibility") for p in excluded)),
        "sitemap_archive_urls": len(archive_urls),
        "sitemap_urls": len(product_sm_urls),
        "matched_live_urls": len(product_sm_urls) - len(orphan),
        "orphan_count": len(orphan),
        "missing_count": len(missing),
        "pos_leaked_count": len(pos_leaked),
        "sitemap_lastmod_min": oldest_lm,
        "sitemap_lastmod_max": newest_lm,
        "newest_product_modified": newest_prod,
        "cache_frozen": cache_frozen,
        "titles_with_boilerplate": len(boilerplate),
        "titles_over_62_chars": len(overlen),
        "indexable_without_price": len(noprice),
        "indexable_without_meta": len(nodesc),
        "missing_sample": [_prod_brief(p) for p in missing[:50]],
        "orphan_sample": [urllib.parse.unquote(u) for u in orphan[:50]],
        "pos_leaked_items": [_prod_brief(p) for p in pos_leaked[:50]],
        "boilerplate_items": [_prod_brief(p) for p in boilerplate[:50]],
        "overlen_items": [_prod_brief(p) for p in overlen[:50]],
        "without_price_items": [_prod_brief(p) for p in noprice[:50]],
        "without_meta_items": [_prod_brief(p) for p in nodesc[:50]],
        "ok": not (missing or orphan or pos_leaked),
    }


def _http_get(url: str, headers: dict | None = None, timeout: int = 90) -> str:
    req = urllib.request.Request(url, headers={**DEFAULT_UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def fetch_sitemap_products(site: str) -> tuple[list[str], list[str]]:
    idx = _http_get(f"{site}/sitemap_index.xml")
    maps = re.findall(r"<loc>(.*?)</loc>", idx)
    urls: list[str] = []
    lastmods: list[str] = []
    for m in maps:
        if "product-sitemap" not in m or "cat" in m or "brand" in m:
            continue
        xml = _http_get(m)
        urls.extend(re.findall(r"<loc>(.*?)</loc>", xml))
        lastmods.extend(re.findall(r"<lastmod>(.*?)</lastmod>", xml))
    return urls, lastmods


def fetch_wc_products(site: str, ck: str = "", cs: str = "", wp_user: str = "", wp_pass: str = "") -> list[dict]:
    headers: dict[str, str] = {}
    auth_qs = ""
    if ck and cs:
        auth_qs = "&" + urllib.parse.urlencode({"consumer_key": ck, "consumer_secret": cs})
    elif wp_user and wp_pass:
        token = base64.b64encode(f"{wp_user}:{wp_pass}".encode()).decode()
        headers["Authorization"] = f"Basic {token}"
    else:
        raise RuntimeError(
            "Set WOOCOMMERCE_CONSUMER_KEY + WOOCOMMERCE_CONSUMER_SECRET (or WP_USERNAME + WP_APP_PASSWORD)."
        )

    out: list[dict] = []
    page = 1
    while True:
        url = f"{site}/wp-json/wc/v3/products?per_page=100&page={page}&status=publish{auth_qs}"
        batch = json.loads(_http_get(url, headers=headers))
        if not batch:
            break
        out.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Diff Rank Math product sitemap against live WooCommerce catalog.")
    ap.add_argument("--site", default=os.environ.get("WORDPRESS_SITE_URL", ""), help="Store base URL (or env WORDPRESS_SITE_URL)")
    ap.add_argument("--store", default=os.environ.get("STORE_NAME", "هوش استور"), help="Store name checked for title boilerplate")
    ap.add_argument("--json", action="store_true", help="Emit JSON report")
    args = ap.parse_args(argv)

    site = args.site.rstrip("/")
    if not site:
        print("error: provide --site or set WORDPRESS_SITE_URL", file=sys.stderr)
        return 2

    ck = os.environ.get("WOOCOMMERCE_CONSUMER_KEY", "")
    cs = os.environ.get("WOOCOMMERCE_CONSUMER_SECRET", "")
    wp_user = os.environ.get("WP_USERNAME", "")
    wp_pass = os.environ.get("WP_APP_PASSWORD", "")

    try:
        sm_urls, lastmods = fetch_sitemap_products(site)
        products = fetch_wc_products(site, ck=ck, cs=cs, wp_user=wp_user, wp_pass=wp_pass)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    report = analyze_catalog(sm_urls, lastmods, products, store_name=args.store)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"published products        : {report['published_products']}")
        print(f"indexable (visible)       : {report['indexable_products']}")
        print(f"POS-only / noindex        : {report['excluded_pos_or_noindex']}  visibility={report['excluded_visibility']}")
        print(f"sitemap product URLs      : {report['sitemap_urls']} (+{report['sitemap_archive_urls']} shop archive ignored)")
        print(f"  matched live products   : {report['matched_live_urls']}")
        print(f"  ORPHAN (old slugs, 301) : {report['orphan_count']}")
        print(f"  POS/noindex LEAKED      : {report['pos_leaked_count']}")
        print(f"MISSING live products     : {report['missing_count']}  <-- invisible to Google")
        print(f"sitemap lastmod range     : {report['sitemap_lastmod_min']} .. {report['sitemap_lastmod_max']}")
        print(f"newest product modified   : {report['newest_product_modified']}")
        if report["cache_frozen"]:
            print("  => sitemap cache looks FROZEN; purge via Rank Math > Sitemap Settings > Save or Database Tools > Delete Sitemap Cache")
        print(f"titles w/ boilerplate     : {report['titles_with_boilerplate']}")
        print(f"titles over 62 chars      : {report['titles_over_62_chars']}")
        print(f"indexable w/o price       : {report['indexable_without_price']} (no Offer price in schema)")
        print(f"indexable w/o meta desc   : {report['indexable_without_meta']}")
        if report["pos_leaked_items"]:
            print("\nPOS-only / noindex products leaking into sitemap:")
            for p in report["pos_leaked_items"][:10]:
                print(f"  [{p['id']}] vis={p['catalog_visibility']} hosh={p['hosh_visibility']} robots={p['rank_math_robots']} | {p['name'][:55]}")
        if report["missing_sample"]:
            print("\nfirst missing:")
            for p in report["missing_sample"][:10]:
                print("  ", p["id"], p["date_created"], p["name"][:55])
        if report["orphan_sample"]:
            print("\nfirst orphans (check HTTP 301 target):")
            for u in report["orphan_sample"][:5]:
                print("  ", u[-70:])

    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
