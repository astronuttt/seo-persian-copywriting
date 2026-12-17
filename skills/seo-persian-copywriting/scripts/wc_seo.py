#!/usr/bin/env python3
"""Unified WooCommerce + Rank Math + Persian SEO operations CLI (stdlib only).

Consolidates read-only catalog inspection, safe SEO copy/meta publishing,
category Rank Math term-meta updates, gallery alt text, 5-field word replace,
attribute/category audits, live ?nocache=1 verification, meta length candidate
building, Google Persian autocomplete, and Woodmart AJAX synonym checks.

Environment variables (only needed for authenticated store subcommands):
  WORDPRESS_SITE_URL            e.g. https://hoshstore.ir
  WOOCOMMERCE_CONSUMER_KEY      ck_...
  WOOCOMMERCE_CONSUMER_SECRET   cs_...
  WP_USERNAME                   WordPress username for App Password routes
  WP_APP_PASSWORD               WordPress Application Password (media + Rank Math)
  STORE_NAME                    Default store name (default: هوش استور)

Subcommands:
  meta-candidates --name "..." --spec "..." [--spec "..."]   # measure 105-130 char metas
  autocomplete "پاوربانک"                                     # Google Suggest (hl=fa)
  verify-live <url> [--expected-zwnj N]                       # ?nocache=1 head/schema/ZWNJ check
  check-synonyms "پاور بانک" "لپ تاپ"                         # Woodmart AJAX search verifier
  query [--search Q] [--category C] [--status any]            # list/search products (read-only)
  get <product_id>                                            # compact SEO snapshot of a product
  apply-product <id> [--desc FILE] [--meta "..."] [--title "..."] [--kw "..."]
                     [--attrs "K:V|K2:V2"] [--mode product|cable|longform] [--dry-run]
  apply-category <term_id> [--desc FILE] [--title "..."] [--meta "..."] [--kw "..."] [--dry-run]
  set-alt <media_id> "alt text"                               # update WP media alt_text
  replace-word <product_id> <old> <new> [--slug] [--dry-run]  # 5-field safe word replacement
  audit-cats                                                  # published vs draft vs empty categories
  audit-attrs [--limit 100]                                   # trailing ':', empty values, ZWNJ in attrs
"""
from __future__ import annotations

import argparse
import base64
import html as html_mod
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import check_copy  # noqa: E402
import sanitize_fa  # noqa: E402

ZWNJ = "\u200c"
UA = "Mozilla/5.0 (compatible; seo-persian-copywriting/1.1)"


# ---------------------------------------------------------------------------
# Pure helpers (unit-testable offline)
# ---------------------------------------------------------------------------

def is_pos_only(product: dict) -> bool:
    if product.get("catalog_visibility") == "hidden":
        return True
    for m in product.get("meta_data", []):
        if m.get("key") == "_hosh_visibility" and "pos" in str(m.get("value", "")).lower():
            return True
    return False


def parse_attrs(spec: str) -> list[dict]:
    """Parse 'Name:Val|Name2:Val2' into WooCommerce options[] attribute payloads."""
    out: list[dict] = []
    for pair in (spec or "").split("|"):
        if not pair.strip():
            continue
        k, sep, v = pair.partition(":")
        if not sep or not k.strip() or not v.strip():
            raise ValueError(f"Invalid attribute pair {pair!r}; expected 'Name:Value'.")
        out.append({"name": k.strip(), "options": [v.strip()], "visible": True})
    return out


def build_meta_candidates(
    name: str,
    specs: list[str],
    store: str = "هوش استور",
    min_len: int = 105,
    max_len: int = 130,
) -> list[dict]:
    """Build standard Persian meta descriptions and measure exact len()."""
    clean_name = sanitize_fa.sanitize(name.strip())
    results: list[dict] = []
    for raw_spec in specs:
        s = sanitize_fa.sanitize(raw_spec.strip())
        if s:
            text = f"خرید {clean_name} با {s}. ضمانت اصالت کالا و ارسال سریع از {store}."
        else:
            text = f"خرید {clean_name}. ضمانت اصالت کالا و ارسال سریع از {store}."
        text = sanitize_fa.sanitize(text)
        n = len(text)
        results.append({
            "spec": s,
            "meta": text,
            "length": n,
            "ok": min_len <= n <= max_len,
        })
    return results


def parse_live_html(html_text: str) -> dict:
    """Extract SEO title, meta description, Product/Offer JSON-LD, and ZWNJ count from HTML."""
    title_m = re.search(r"<title[^>]*>(.*?)</title>", html_text, flags=re.S | re.I)
    title = html_mod.unescape(title_m.group(1)).strip() if title_m else ""

    meta_desc = ""
    for tag in re.findall(r"<meta\b[^>]+>", html_text, flags=re.I):
        if re.search(r'name=["\']description["\']', tag, flags=re.I):
            cm = re.search(r'content=(?:"([^"]*)"|\'([^\']*)\')', tag, flags=re.I)
            if cm:
                meta_desc = html_mod.unescape(cm.group(1) or cm.group(2) or "").strip()
                break

    product_schemas: list[dict] = []
    for raw in re.findall(
        r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        html_text,
        flags=re.S | re.I,
    ):
        try:
            blob = json.loads(raw.strip())
        except Exception:
            continue
        nodes = blob.get("@graph", [blob]) if isinstance(blob, dict) else (blob if isinstance(blob, list) else [])
        for node in nodes:
            if not isinstance(node, dict):
                continue
            ntype = node.get("@type")
            types = ntype if isinstance(ntype, list) else [ntype]
            if "Product" in types:
                offers = node.get("offers")
                if isinstance(offers, list):
                    offers = offers[0] if offers else {}
                offers = offers if isinstance(offers, dict) else {}
                product_schemas.append({
                    "name": node.get("name"),
                    "sku": node.get("sku"),
                    "price": offers.get("price") or offers.get("lowPrice"),
                    "priceCurrency": offers.get("priceCurrency"),
                    "availability": offers.get("availability"),
                })

    desc_m = re.search(r'<div[^>]*class=["\'][^"\']*product-description-seo[^"\']*["\'][^>]*>(.*?)</div>', html_text, flags=re.S | re.I)
    desc_zwnj = desc_m.group(1).count(ZWNJ) if desc_m else None

    return {
        "title": title,
        "title_length": len(title),
        "meta_description": meta_desc,
        "meta_length": len(meta_desc),
        "page_zwnj": html_text.count(ZWNJ),
        "description_zwnj": desc_zwnj,
        "product_schemas": product_schemas,
    }


def audit_product_attributes(products: list[dict]) -> dict:
    """Audit product attributes for trailing colons, empty values, and Persian ZWNJ/Arabic issues."""
    colon_names: list[dict] = []
    empty_values: list[dict] = []
    orthography_issues: list[dict] = []

    for p in products:
        if is_pos_only(p):
            continue
        pid = p.get("id")
        for a in p.get("attributes", []):
            aname = str(a.get("name", ""))
            if aname.rstrip().endswith((":", "：")):
                colon_names.append({"id": pid, "attribute": aname})
            if sanitize_fa.sanitize(aname) != aname:
                orthography_issues.append({"id": pid, "field": "name", "before": aname, "after": sanitize_fa.sanitize(aname)})
            for opt in a.get("options", []):
                val = str(opt)
                if not val.strip():
                    empty_values.append({"id": pid, "attribute": aname})
                elif sanitize_fa.sanitize(val) != val:
                    orthography_issues.append({
                        "id": pid,
                        "field": aname,
                        "before": val,
                        "after": sanitize_fa.sanitize(val),
                    })

    return {
        "products_checked": len(products),
        "trailing_colon_count": len(colon_names),
        "empty_value_count": len(empty_values),
        "orthography_issue_count": len(orthography_issues),
        "trailing_colon": colon_names[:50],
        "empty_values": empty_values[:50],
        "orthography_issues": orthography_issues[:50],
    }


def build_replace_word_payload(product: dict, old: str, new: str, change_slug: bool = False) -> dict:
    """Build a safe 5-field WC PUT payload (name, description, options[] attrs, meta, images[].name)."""
    body = {
        "name": product.get("name", "").replace(old, new),
        "description": product.get("description", "").replace(old, new),
        "attributes": [
            {
                "name": a.get("name", ""),
                "options": [str(o).replace(old, new) for o in a.get("options", [])],
                "visible": a.get("visible", True),
                "variation": a.get("variation", False),
            }
            for a in product.get("attributes", [])
        ],
        "meta_data": [
            {"key": m["key"], "value": str(m.get("value", "")).replace(old, new)}
            for m in product.get("meta_data", [])
            if m.get("key") == "rank_math_description"
        ],
        "images": [
            {"id": img["id"], "name": str(img.get("name") or "").replace(old, new)}
            for img in product.get("images", [])
            if "id" in img
        ],
    }
    if change_slug and product.get("slug"):
        body["slug"] = urllib.parse.unquote(product["slug"]).replace(old, new)
    return body


# ---------------------------------------------------------------------------
# HTTP clients
# ---------------------------------------------------------------------------

class StoreClient:
    def __init__(
        self,
        site: str,
        ck: str = "",
        cs: str = "",
        wp_user: str = "",
        wp_pass: str = "",
        timeout: int = 60,
    ) -> None:
        self.site = site.rstrip("/")
        self.ck = ck
        self.cs = cs
        self.wp_user = wp_user
        self.wp_pass = wp_pass
        self.timeout = timeout
        if not self.site:
            raise RuntimeError("Set WORDPRESS_SITE_URL or pass --site.")

    def _wp_auth_header(self) -> str:
        if not (self.wp_user and self.wp_pass):
            raise RuntimeError("Set WP_USERNAME and WP_APP_PASSWORD for WordPress/Rank Math endpoints.")
        return "Basic " + base64.b64encode(f"{self.wp_user}:{self.wp_pass}".encode()).decode()

    def wc(self, method: str, path: str, params: dict | None = None, body: dict | None = None):
        q = dict(params or {})
        headers = {"Accept": "application/json", "User-Agent": UA}
        if self.ck and self.cs:
            q["consumer_key"] = self.ck
            q["consumer_secret"] = self.cs
        elif self.wp_user and self.wp_pass:
            headers["Authorization"] = self._wp_auth_header()
        else:
            raise RuntimeError(
                "Set WOOCOMMERCE_CONSUMER_KEY + WOOCOMMERCE_CONSUMER_SECRET (or WP_USERNAME + WP_APP_PASSWORD)."
            )
        qs = urllib.parse.urlencode(q)
        url = f"{self.site}/wp-json/wc/v3/{path.lstrip('/')}" + (f"?{qs}" if qs else "")
        data = None
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.loads(r.read().decode("utf-8"))

    def wp_json(self, method: str, endpoint: str, body: dict | None = None):
        headers = {
            "Accept": "application/json",
            "User-Agent": UA,
            "Authorization": self._wp_auth_header(),
        }
        data = None
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        url = f"{self.site}/wp-json/{endpoint.lstrip('/')}"
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.loads(r.read().decode("utf-8"))

    def rankmath_update_meta(self, object_type: str, object_id: int, meta: dict):
        return self.wp_json(
            "POST",
            "rankmath/v1/updateMeta",
            {"objectType": object_type, "objectID": int(object_id), "meta": meta},
        )

    def fetch_all_wc(self, path: str, params: dict | None = None, limit: int | None = None) -> list[dict]:
        out: list[dict] = []
        page = 1
        while True:
            q = dict(params or {})
            q.update({"per_page": 100, "page": page})
            batch = self.wc("GET", path, q)
            if not batch:
                break
            out.extend(batch)
            if limit and len(out) >= limit:
                return out[:limit]
            if len(batch) < 100:
                break
            page += 1
        return out


def _client_from_args(args) -> StoreClient:
    return StoreClient(
        site=args.site or os.environ.get("WORDPRESS_SITE_URL", ""),
        ck=os.environ.get("WOOCOMMERCE_CONSUMER_KEY", ""),
        cs=os.environ.get("WOOCOMMERCE_CONSUMER_SECRET", ""),
        wp_user=os.environ.get("WP_USERNAME", ""),
        wp_pass=os.environ.get("WP_APP_PASSWORD", ""),
    )


# ---------------------------------------------------------------------------
# Subcommand handlers
# ---------------------------------------------------------------------------

def cmd_meta_candidates(args) -> int:
    cands = build_meta_candidates(
        name=args.name,
        specs=args.spec or [""],
        store=args.store,
        min_len=args.min_len,
        max_len=args.max_len,
    )
    if args.json:
        print(json.dumps(cands, ensure_ascii=False, indent=2))
    else:
        for c in cands:
            tag = "OK  " if c["ok"] else "MISS"
            print(f"[{tag}] ({c['length']:3d} chars) {c['meta']}")
    return 0 if any(c["ok"] for c in cands) else 1


def cmd_autocomplete(args) -> int:
    q = urllib.parse.urlencode({"client": "firefox", "hl": args.hl, "q": args.query})
    url = f"https://suggestqueries.google.com/complete/search?{q}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))
    suggestions = data[1] if isinstance(data, list) and len(data) > 1 else []
    if args.json:
        print(json.dumps({"query": args.query, "hl": args.hl, "suggestions": suggestions}, ensure_ascii=False, indent=2))
    else:
        for s in suggestions:
            print(s)
    return 0


def cmd_verify_live(args) -> int:
    sep = "&" if "?" in args.url else "?"
    url = f"{args.url}{sep}nocache={int(time.time())}"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=30) as r:
        status = r.status
        cache_hdr = r.headers.get("x-cache", "")
        html_text = r.read().decode("utf-8", "replace")

    parsed = parse_live_html(html_text)
    parsed["http_status"] = status
    parsed["x_cache"] = cache_hdr
    parsed["url"] = url

    ok = status == 200
    if args.expected_zwnj is not None:
        actual = parsed["description_zwnj"] if parsed["description_zwnj"] is not None else parsed["page_zwnj"]
        parsed["zwnj_match"] = actual == args.expected_zwnj
        if not parsed["zwnj_match"]:
            ok = False

    if args.json:
        print(json.dumps(parsed, ensure_ascii=False, indent=2))
    else:
        print(f"HTTP {status} | x-cache: {cache_hdr or '-'}")
        print(f"Title ({parsed['title_length']}): {parsed['title']}")
        print(f"Meta  ({parsed['meta_length']}): {parsed['meta_description']}")
        print(f"ZWNJ  : desc={parsed['description_zwnj']} | page={parsed['page_zwnj']}")
        if args.expected_zwnj is not None:
            print(f"ZWNJ match expected ({args.expected_zwnj}): {parsed.get('zwnj_match')}")
        print(f"Product schemas: {len(parsed['product_schemas'])}")
        for ps in parsed["product_schemas"]:
            print(f"  - {ps.get('name')} | price={ps.get('price')} {ps.get('priceCurrency')} | {ps.get('availability')}")
    return 0 if ok else 1


def cmd_check_synonyms(args) -> int:
    site = (args.site or os.environ.get("WORDPRESS_SITE_URL", "")).rstrip("/")
    if not site:
        print("error: provide --site or set WORDPRESS_SITE_URL", file=sys.stderr)
        return 2
    results = []
    for term in args.terms:
        data = urllib.parse.urlencode({
            "action": "woodmart_ajax_search",
            "query": term,
            "number": str(args.number),
            "post_type": "product",
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{site}/wp-admin/admin-ajax.php",
            data=data,
            method="POST",
            headers={"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded"},
        )
        with urllib.request.urlopen(req, timeout=20) as r:
            resp = json.loads(r.read().decode("utf-8", "replace"))
        suggestions = resp.get("suggestions", []) if isinstance(resp, dict) else []
        hits = [s for s in suggestions if not s.get("no_results")]
        results.append({"term": term, "hits": len(hits), "sample": [h.get("value") for h in hits[:3]]})
        time.sleep(0.3)

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for r in results:
            status = "OK  " if r["hits"] > 0 else "ZERO"
            print(f"[{status}] {r['term']:<22} -> {r['hits']} hit(s)  {r['sample'][:2]}")
    return 0 if all(r["hits"] > 0 for r in results) else 1


def cmd_query(args) -> int:
    client = _client_from_args(args)
    params: dict[str, object] = {"status": args.status}
    if args.category:
        cats = client.fetch_all_wc("products/categories")
        match = next((c for c in cats if args.category in c.get("name", "")), None)
        if not match:
            print(f"category not found: {args.category}", file=sys.stderr)
            return 1
        params["category"] = match["id"]
    if args.search:
        params["search"] = args.search
    prods = client.fetch_all_wc("products", params, limit=args.limit)
    if args.json:
        print(json.dumps(prods, ensure_ascii=False, indent=2))
    else:
        print(f"# {len(prods)} product(s)")
        for p in prods:
            pos_tag = " [POS-ONLY]" if is_pos_only(p) else ""
            cats = ", ".join(c["name"] for c in p.get("categories", []))
            print(
                f"{p['id']} | {p['status']} | {p['name']} | sku={p.get('sku') or '-'} "
                f"| price={p.get('regular_price') or '-'} | imgs={len(p.get('images', []))} | {cats}{pos_tag}"
            )
    return 0


def cmd_get(args) -> int:
    client = _client_from_args(args)
    p = client.wc("GET", f"products/{args.id}")
    md = {m["key"]: m["value"] for m in p.get("meta_data", [])}
    desc = p.get("description") or ""
    info = {
        "id": p["id"],
        "name": p["name"],
        "slug": urllib.parse.unquote(p.get("slug", "")),
        "permalink": urllib.parse.unquote(p.get("permalink", "")),
        "status": p.get("status"),
        "sku": p.get("sku"),
        "price": p.get("regular_price"),
        "stock_status": p.get("stock_status"),
        "pos_only": is_pos_only(p),
        "images": [{"id": i["id"], "alt": i.get("alt", ""), "src": i.get("src", "")} for i in p.get("images", [])],
        "attributes": {a["name"]: a.get("options", []) for a in p.get("attributes", [])},
        "rank_math_title": md.get("rank_math_title", ""),
        "rank_math_description": md.get("rank_math_description", ""),
        "rank_math_focus_keyword": md.get("rank_math_focus_keyword", ""),
        "description_chars": len(desc),
        "description_zwnj": desc.count(ZWNJ),
    }
    if args.json:
        print(json.dumps(info, ensure_ascii=False, indent=2))
    else:
        for k, v in info.items():
            print(f"{k}: {v}")
    return 0


def cmd_apply_product(args) -> int:
    client = _client_from_args(args)
    p = client.wc("GET", f"products/{args.id}")
    if is_pos_only(p):
        print(f"REFUSED [{args.id}]: product is POS-only / hidden; never touch in SEO runs.", file=sys.stderr)
        return 1

    desc_html = None
    if args.desc is not None:
        raw = Path(args.desc).read_text(encoding="utf-8") if args.desc != "" else ""
        desc_html = sanitize_fa.sanitize(raw) if raw else ""

    meta_str = sanitize_fa.sanitize(args.meta) if args.meta is not None else None
    title_str = args.title

    if not args.skip_check:
        doc_to_check = desc_html if desc_html is not None else (p.get("description") or "")
        findings = check_copy.check(
            doc_to_check,
            name=p["name"],
            title=title_str,
            meta=meta_str,
            mode=args.mode,
            store=args.store,
            keyword=args.kw,
            slug=p.get("slug"),
        )
        errors = [f for f in findings if f["severity"] == "error"]
        if errors:
            for f in findings:
                print(f"[{f['severity'].upper()}] {f['rule']}: {f['message']}", file=sys.stderr)
            return 1

    wc_body: dict = {}
    if desc_html is not None:
        wc_body["description"] = desc_html
    if args.attrs:
        wc_body["attributes"] = parse_attrs(args.attrs)

    rm_meta: dict = {}
    if meta_str is not None:
        rm_meta["rank_math_description"] = meta_str
        wc_body.setdefault("meta_data", []).append({"key": "rank_math_description", "value": meta_str})
    if title_str is not None:
        rm_meta["rank_math_title"] = title_str
        wc_body.setdefault("meta_data", []).append({"key": "rank_math_title", "value": title_str})
    if args.kw is not None:
        rm_meta["rank_math_focus_keyword"] = args.kw
        wc_body.setdefault("meta_data", []).append({"key": "rank_math_focus_keyword", "value": args.kw})

    if not wc_body and not rm_meta:
        print("nothing to update", file=sys.stderr)
        return 2

    if args.dry_run:
        print(json.dumps({"dry_run": True, "product_id": args.id, "wc_body": wc_body, "rankmath_meta": rm_meta}, ensure_ascii=False, indent=2))
        return 0

    updated = client.wc("PUT", f"products/{args.id}", body=wc_body) if wc_body else p
    if rm_meta and client.wp_user and client.wp_pass:
        client.rankmath_update_meta("post", int(args.id), rm_meta)

    live_desc = updated.get("description", "")
    live_zwnj = live_desc.count(ZWNJ)
    expected_zwnj = desc_html.count(ZWNJ) if desc_html is not None else live_zwnj
    print(f"OK [{args.id}] desc={len(live_desc)} chars | ZWNJ={live_zwnj} (expected {expected_zwnj}) | permalink={urllib.parse.unquote(updated.get('permalink', ''))}")
    if live_zwnj != expected_zwnj:
        print("ERROR: ZWNJ count mismatch after PUT!", file=sys.stderr)
        return 1
    return 0


def cmd_apply_category(args) -> int:
    client = _client_from_args(args)
    desc_html = None
    if args.desc is not None:
        desc_html = sanitize_fa.sanitize(Path(args.desc).read_text(encoding="utf-8"))
    meta_str = sanitize_fa.sanitize(args.meta) if args.meta is not None else None

    if not args.skip_check and desc_html is not None:
        findings = check_copy.check(
            desc_html,
            title=args.title,
            meta=meta_str,
            mode="category",
            store=args.store,
            keyword=args.kw,
        )
        errors = [f for f in findings if f["severity"] == "error"]
        if errors:
            for f in findings:
                print(f"[{f['severity'].upper()}] {f['rule']}: {f['message']}", file=sys.stderr)
            return 1

    rm_meta: dict = {}
    if args.title is not None:
        rm_meta["rank_math_title"] = args.title
    if meta_str is not None:
        rm_meta["rank_math_description"] = meta_str
    if args.kw is not None:
        rm_meta["rank_math_focus_keyword"] = args.kw

    if args.dry_run:
        print(json.dumps({"dry_run": True, "term_id": args.id, "has_desc": desc_html is not None, "rankmath_meta": rm_meta}, ensure_ascii=False, indent=2))
        return 0

    if desc_html is not None:
        client.wc("PUT", f"products/categories/{args.id}", body={"description": desc_html})
    if rm_meta:
        res = client.rankmath_update_meta("term", int(args.id), rm_meta)
        print(f"OK term [{args.id}] rankmath={res}")
    else:
        print(f"OK term [{args.id}] description updated")
    return 0


def cmd_set_alt(args) -> int:
    client = _client_from_args(args)
    clean_alt = sanitize_fa.sanitize(args.alt)
    if args.dry_run:
        print(json.dumps({"dry_run": True, "media_id": args.media_id, "alt_text": clean_alt}, ensure_ascii=False))
        return 0
    res = client.wp_json("POST", f"wp/v2/media/{args.media_id}", {"alt_text": clean_alt})
    print(f"OK media [{res.get('id')}] alt_text={res.get('alt_text')!r}")
    return 0


def cmd_replace_word(args) -> int:
    client = _client_from_args(args)
    p = client.wc("GET", f"products/{args.id}")
    if is_pos_only(p):
        print(f"REFUSED [{args.id}]: product is POS-only / hidden.", file=sys.stderr)
        return 1
    body = build_replace_word_payload(p, args.old, args.new, change_slug=args.slug)
    if args.dry_run:
        print(json.dumps({"dry_run": True, "id": args.id, "new_name": body["name"], "slug": body.get("slug")}, ensure_ascii=False, indent=2))
        return 0
    client.wc("PUT", f"products/{args.id}", body=body)
    p2 = client.wc("GET", f"products/{args.id}")
    leftover = (
        p2.get("name", "").count(args.old)
        + p2.get("description", "").count(args.old)
        + sum(str(o).count(args.old) for a in p2.get("attributes", []) for o in a.get("options", []))
        + sum(str(m.get("value", "")).count(args.old) for m in p2.get("meta_data", []) if m.get("key") == "rank_math_description")
        + sum(str(img.get("name") or "").count(args.old) for img in p2.get("images", []))
    )
    print(f"product {args.id}: {p2.get('name')} | remaining {args.old!r}: {leftover}")
    return 0 if leftover == 0 else 1


def cmd_audit_cats(args) -> int:
    client = _client_from_args(args)
    cats = client.fetch_all_wc("products/categories")
    pub = client.fetch_all_wc("products", {"status": "publish", "_fields": "id,categories,catalog_visibility,meta_data"})
    drafts = client.fetch_all_wc("products", {"status": "draft", "_fields": "id,categories"})

    pub_vis: dict[int, int] = {}
    pub_pos: dict[int, int] = {}
    draft_cnt: dict[int, int] = {}
    for p in pub:
        pos = is_pos_only(p)
        for c in p.get("categories", []):
            cid = c["id"]
            if pos:
                pub_pos[cid] = pub_pos.get(cid, 0) + 1
            else:
                pub_vis[cid] = pub_vis.get(cid, 0) + 1
    for p in drafts:
        for c in p.get("categories", []):
            cid = c["id"]
            draft_cnt[cid] = draft_cnt.get(cid, 0) + 1

    rows = []
    for c in sorted(cats, key=lambda x: x["id"]):
        cid = c["id"]
        vis = pub_vis.get(cid, 0)
        pos = pub_pos.get(cid, 0)
        dr = draft_cnt.get(cid, 0)
        if vis == 0 and pos > 0 and dr == 0:
            status = "POS-only"
        elif vis == 0 and dr == 0:
            status = "TRULY EMPTY"
        elif vis == 0 and dr > 0:
            status = "drafts only"
        else:
            status = "active"
        rows.append({"id": cid, "name": c["name"], "visible": vis, "pos_only": pos, "draft": dr, "status": status})

    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        print(f"{'id':>6} {'name':<28} {'vis':>4} {'pos':>4} {'draft':>5}  status")
        print("-" * 64)
        for r in rows:
            print(f"{r['id']:>6} {r['name']:<28} {r['visible']:>4} {r['pos_only']:>4} {r['draft']:>5}  {r['status']}")
    return 0


def cmd_audit_attrs(args) -> int:
    client = _client_from_args(args)
    prods = client.fetch_all_wc("products", {"status": args.status}, limit=args.limit)
    report = audit_product_attributes(prods)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"products checked        : {report['products_checked']}")
        print(f"trailing ':' attributes : {report['trailing_colon_count']}")
        print(f"empty attribute values  : {report['empty_value_count']}")
        print(f"ZWNJ/orthography issues : {report['orthography_issue_count']}")
        for item in report["orthography_issues"][:15]:
            print(f"  [{item['id']}] {item['field']}: {item['before']!r} -> {item['after']!r}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="WooCommerce + Rank Math Persian SEO CLI.")
    ap.add_argument("--site", default="", help="Store base URL (or env WORDPRESS_SITE_URL)")
    ap.add_argument("--store", default=os.environ.get("STORE_NAME", "هوش استور"), help="Store name")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("meta-candidates", help="Build and measure 105-130 char meta candidates")
    p.add_argument("--name", required=True)
    p.add_argument("--spec", action="append", help="Repeat for each candidate spec phrase")
    p.add_argument("--min-len", type=int, default=105)
    p.add_argument("--max-len", type=int, default=130)
    p.set_defaults(func=cmd_meta_candidates)

    p = sub.add_parser("autocomplete", help="Fetch Google Suggest (hl=fa) keyword ideas")
    p.add_argument("query")
    p.add_argument("--hl", default="fa")
    p.set_defaults(func=cmd_autocomplete)

    p = sub.add_parser("verify-live", help="Verify live page with ?nocache=1 (title, meta, schema, ZWNJ)")
    p.add_argument("url")
    p.add_argument("--expected-zwnj", type=int, default=None)
    p.set_defaults(func=cmd_verify_live)

    p = sub.add_parser("check-synonyms", help="Test Woodmart AJAX search synonyms live")
    p.add_argument("terms", nargs="+")
    p.add_argument("--number", type=int, default=5)
    p.set_defaults(func=cmd_check_synonyms)

    p = sub.add_parser("query", help="Read-only product search/list")
    p.add_argument("--search")
    p.add_argument("--category")
    p.add_argument("--status", default="any")
    p.add_argument("--limit", type=int, default=100)
    p.set_defaults(func=cmd_query)

    p = sub.add_parser("get", help="Compact SEO snapshot of a single product")
    p.add_argument("id", type=int)
    p.set_defaults(func=cmd_get)

    p = sub.add_parser("apply-product", help="Sanitize, validate, and apply product description/meta")
    p.add_argument("id", type=int)
    p.add_argument("--desc", help="Path to description HTML file (or empty string to clear for cables)")
    p.add_argument("--meta", help="rank_math_description")
    p.add_argument("--title", help="rank_math_title")
    p.add_argument("--kw", help="rank_math_focus_keyword")
    p.add_argument("--attrs", help='Attributes "Name:Val|Name2:Val2"')
    p.add_argument("--mode", choices=["product", "cable", "longform"], default="product")
    p.add_argument("--skip-check", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(func=cmd_apply_product)

    p = sub.add_parser("apply-category", help="Apply category description and Rank Math term meta")
    p.add_argument("id", type=int)
    p.add_argument("--desc", help="Path to category HTML file")
    p.add_argument("--title", help="rank_math_title")
    p.add_argument("--meta", help="rank_math_description")
    p.add_argument("--kw", help="rank_math_focus_keyword")
    p.add_argument("--skip-check", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(func=cmd_apply_category)

    p = sub.add_parser("set-alt", help="Set alt_text on a WP media item")
    p.add_argument("media_id", type=int)
    p.add_argument("alt")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(func=cmd_set_alt)

    p = sub.add_parser("replace-word", help="Safe 5-field word replacement on a product")
    p.add_argument("id", type=int)
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("--slug", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(func=cmd_replace_word)

    p = sub.add_parser("audit-cats", help="Count visible, POS-only, and draft products per category")
    p.set_defaults(func=cmd_audit_cats)

    p = sub.add_parser("audit-attrs", help="Audit product attributes for colons, blanks, and ZWNJ issues")
    p.add_argument("--status", default="publish")
    p.add_argument("--limit", type=int, default=200)
    p.set_defaults(func=cmd_audit_attrs)

    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
