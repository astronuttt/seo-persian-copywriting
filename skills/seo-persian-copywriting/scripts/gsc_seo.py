#!/usr/bin/env python3
"""Google Search Console CLI for Persian/Iranian WooCommerce stores.

Upgrades and merges gsc.py + gsc_experiment.py:
  - Automatic uppercase percent-escape normalization (%d9 -> %D9) before URL Inspection
    to avoid false "URL is unknown to Google" verdicts on Persian slugs.
  - `quick-wins`: positions 8–25 with impressions, sorted by impressions.
  - `compare`: 28-day vs previous 28-day comparison with weighted avg position & CTR.
  - `sitemaps`, `inspect`, `queries`, `pages`, `coverage`, and `experiment` (baseline/check).
  - Pure analytics/normalization helpers work with Python stdlib only; live API calls
    require `google-auth` and `google-api-python-client`.

Environment variables:
  GSC_KEY_FILE         Path to service-account JSON key file
  GSC_SITE_URL         Search Console property (e.g. sc-domain:hoshstore.ir)
  WORDPRESS_SITE_URL   Base HTTPS URL (e.g. https://hoshstore.ir)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter, OrderedDict
from datetime import date, datetime, timedelta, timezone

SCOPES_RO = ["https://www.googleapis.com/auth/webmasters.readonly"]
SCOPES_RW = ["https://www.googleapis.com/auth/webmasters"]
INDEXING_SCOPE = "https://www.googleapis.com/auth/indexing"
PERCENT_ESCAPE_RE = re.compile(r"%[0-9a-f]{2}")


# ---------------------------------------------------------------------------
# Pure helpers (unit-testable offline, stdlib only)
# ---------------------------------------------------------------------------

def normalize_inspection_url(url: str, base_site: str = "") -> str:
    """Resolve relative paths and uppercase percent-escapes (%d9 -> %D9).

    Google's URL Inspection API matches percent-escapes literally; Rank Math
    sitemaps emit lowercase %d9 while Google stores uppercase %D9.
    """
    u = url.strip()
    if not u.startswith(("http://", "https://")):
        if not base_site:
            raise ValueError("Relative URL requires --web-site or WORDPRESS_SITE_URL.")
        u = base_site.rstrip("/") + "/" + u.lstrip("/")
    # If caller passed raw Persian characters, percent-encode path/query cleanly first
    parsed = urllib.parse.urlsplit(u)
    path = urllib.parse.quote(urllib.parse.unquote(parsed.path), safe="/:@!$&'()*+,;=-._~")
    rebuilt = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, path, parsed.query, parsed.fragment))
    return PERCENT_ESCAPE_RE.sub(lambda m: m.group(0).upper(), rebuilt)


def filter_quick_wins(
    rows: list[dict],
    min_pos: float = 8.0,
    max_pos: float = 25.0,
    min_impressions: int = 1,
    limit: int = 50,
) -> list[dict]:
    """Extract positions min_pos..max_pos with impressions >= min_impressions, sorted by impressions."""
    wins = []
    for r in rows:
        pos = float(r.get("position", 0))
        impr = int(r.get("impressions", 0))
        if min_pos <= pos <= max_pos and impr >= min_impressions:
            keys = r.get("keys", [])
            wins.append({
                "query": keys[0] if len(keys) > 0 else "",
                "page": urllib.parse.unquote(keys[1]) if len(keys) > 1 else "",
                "clicks": int(r.get("clicks", 0)),
                "impressions": impr,
                "ctr": float(r.get("ctr", 0.0)),
                "position": round(pos, 2),
            })
    wins.sort(key=lambda x: (-x["impressions"], x["position"]))
    return wins[:limit]


def summarize_period(rows: list[dict]) -> dict:
    """Compute clicks, impressions, CTR, and impression-weighted avg position."""
    clicks = sum(int(r.get("clicks", 0)) for r in rows)
    impr = sum(int(r.get("impressions", 0)) for r in rows)
    weighted_pos = (
        sum(float(r.get("position", 0.0)) * int(r.get("impressions", 0)) for r in rows) / impr
        if impr
        else 0.0
    )
    ctr = (clicks / impr) if impr else 0.0
    return {
        "days": len(rows),
        "clicks": clicks,
        "impressions": impr,
        "ctr": round(ctr, 4),
        "avg_position": round(weighted_pos, 2),
    }


def compare_periods(date_rows: list[dict], window_days: int = 28) -> dict:
    """Split daily rows into current N days vs previous N days and compute deltas."""
    ordered = sorted(date_rows, key=lambda r: r["keys"][0])
    current = ordered[-window_days:] if len(ordered) >= window_days else ordered
    previous = ordered[-2 * window_days : -window_days] if len(ordered) > window_days else []
    cur_s = summarize_period(current)
    prev_s = summarize_period(previous)
    return {
        "window_days": window_days,
        "current": cur_s,
        "previous": prev_s,
        "delta": {
            "clicks": cur_s["clicks"] - prev_s["clicks"],
            "impressions": cur_s["impressions"] - prev_s["impressions"],
            "ctr": round(cur_s["ctr"] - prev_s["ctr"], 4),
            "avg_position": round(cur_s["avg_position"] - prev_s["avg_position"], 2),
        },
    }


# ---------------------------------------------------------------------------
# Google API client (optional runtime deps)
# ---------------------------------------------------------------------------

def _get_service(key_file: str, scope: str, api: str = "searchconsole", version: str = "v1"):
    if not key_file or not os.path.exists(key_file):
        raise FileNotFoundError(f"GSC service account key not found: {key_file!r} (set GSC_KEY_FILE or --key-file)")
    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise RuntimeError(
            "Install Google API dependencies first: pip install google-auth google-api-python-client"
        ) from exc
    creds = service_account.Credentials.from_service_account_file(key_file, scopes=[scope])
    return build(api, version, credentials=creds, cache_discovery=False)


def _fetch_sitemap_urls(site: str, sitemap_filter: str) -> list[tuple[str, list[str]]]:
    req = urllib.request.Request(f"{site.rstrip('/')}/sitemap_index.xml", headers={"User-Agent": "Mozilla/5.0"})
    idx_xml = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    maps = re.findall(r"<loc>([^<]+)</loc>", idx_xml)
    out = []
    for m in maps:
        if sitemap_filter != "all" and sitemap_filter not in m:
            continue
        sm_xml = urllib.request.urlopen(urllib.request.Request(m, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode("utf-8", "replace")
        urls = [normalize_inspection_url(u, site) for u in re.findall(r"<loc>([^<]+)</loc>", sm_xml)]
        out.append((m.rsplit("/", 1)[-1], urls))
    return out


# ---------------------------------------------------------------------------
# Subcommands
# ---------------------------------------------------------------------------

def cmd_sitemaps(args) -> int:
    svc = _get_service(args.key_file, SCOPES_RO[0])
    res = svc.sitemaps().list(siteUrl=args.site_url).execute()
    sitemaps = res.get("sitemap", [])
    if args.json:
        print(json.dumps(sitemaps, ensure_ascii=False, indent=2))
        return 0
    if not sitemaps:
        print("No sitemaps found.")
        return 0
    for sm in sitemaps:
        print(f"Path: {sm.get('path')} | downloaded={sm.get('lastDownloaded')} | err={sm.get('errors')} warn={sm.get('warnings')}")
        for c in sm.get("contents", []):
            print(f"  - {c.get('type')}: submitted={c.get('submitted')}, indexed={c.get('indexed')}")
    return 0


def cmd_inspect(args) -> int:
    svc = _get_service(args.key_file, SCOPES_RO[0])
    url = normalize_inspection_url(args.url, args.web_site)
    res = svc.urlInspection().index().inspect(body={"inspectionUrl": url, "siteUrl": args.site_url}).execute()
    idx = res.get("inspectionResult", {}).get("indexStatusResult", {})
    out = {"url": url, **idx}
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        for k in ("url", "verdict", "coverageState", "indexingState", "robotsTxtState", "pageFetchState", "googleCanonical", "userCanonical", "lastCrawlTime", "crawledAs"):
            print(f"{k:<18}: {out.get(k)}")
    return 0


def cmd_queries(args) -> int:
    svc = _get_service(args.key_file, SCOPES_RO[0])
    today = date.today()
    body = {
        "startDate": (today - timedelta(days=args.days)).isoformat(),
        "endDate": today.isoformat(),
        "dimensions": ["query"],
        "rowLimit": args.limit,
    }
    rows = svc.searchanalytics().query(siteUrl=args.site_url, body=body).execute().get("rows", [])
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0
    print(f"{'Query':<45} | {'Clicks':>6} | {'Impr':>8} | {'CTR':>6} | {'Pos':>5}")
    print("-" * 82)
    for r in rows:
        print(f"{r['keys'][0]:<45} | {int(r.get('clicks', 0)):>6} | {int(r.get('impressions', 0)):>8} | {r.get('ctr', 0)*100:>5.1f}% | {r.get('position', 0):>5.1f}")
    return 0


def cmd_pages(args) -> int:
    svc = _get_service(args.key_file, SCOPES_RO[0])
    today = date.today()
    body = {
        "startDate": (today - timedelta(days=args.days)).isoformat(),
        "endDate": today.isoformat(),
        "dimensions": ["page"],
        "rowLimit": args.limit,
    }
    rows = svc.searchanalytics().query(siteUrl=args.site_url, body=body).execute().get("rows", [])
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0
    for r in rows:
        page = urllib.parse.unquote(r["keys"][0])
        print(f"- {page}\n  clicks={int(r.get('clicks', 0))} | impr={int(r.get('impressions', 0))} | pos={r.get('position', 0):.1f}")
    return 0


def cmd_quick_wins(args) -> int:
    svc = _get_service(args.key_file, SCOPES_RO[0])
    today = date.today()
    body = {
        "startDate": (today - timedelta(days=args.days)).isoformat(),
        "endDate": today.isoformat(),
        "dimensions": ["query", "page"],
        "rowLimit": 2500,
    }
    rows = svc.searchanalytics().query(siteUrl=args.site_url, body=body).execute().get("rows", [])
    wins = filter_quick_wins(rows, min_pos=args.min_pos, max_pos=args.max_pos, min_impressions=args.min_impressions, limit=args.limit)
    if args.json:
        print(json.dumps(wins, ensure_ascii=False, indent=2))
        return 0
    print(f"Quick Wins (pos {args.min_pos}-{args.max_pos}, last {args.days}d, sorted by impressions):")
    for w in wins:
        print(f"  pos={w['position']:>4.1f} | impr={w['impressions']:>5} | clicks={w['clicks']:>3} | {w['query']} -> {w['page']}")
    return 0


def cmd_compare(args) -> int:
    svc = _get_service(args.key_file, SCOPES_RO[0])
    today = date.today()
    lookback = args.window * 2 + 4
    body = {
        "startDate": (today - timedelta(days=lookback)).isoformat(),
        "endDate": today.isoformat(),
        "dimensions": ["date"],
        "rowLimit": 1000,
    }
    rows = svc.searchanalytics().query(siteUrl=args.site_url, body=body).execute().get("rows", [])
    report = compare_periods(rows, window_days=args.window)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    c, p, d = report["current"], report["previous"], report["delta"]
    print(f"GSC {args.window}-day comparison ({args.site_url}) [Measured]:")
    print(f"  Clicks      : {c['clicks']} (prev {p['clicks']}, delta {d['clicks']:+d})")
    print(f"  Impressions : {c['impressions']} (prev {p['impressions']}, delta {d['impressions']:+d})")
    print(f"  CTR         : {c['ctr']*100:.2f}% (prev {p['ctr']*100:.2f}%, delta {d['ctr']*100:+.2f}pp)")
    print(f"  Weighted Pos: {c['avg_position']:.2f} (prev {p['avg_position']:.2f}, delta {d['avg_position']:+.2f})")
    return 0


def cmd_coverage(args) -> int:
    svc = _get_service(args.key_file, SCOPES_RO[0])
    sitemaps = _fetch_sitemap_urls(args.web_site, args.type)
    stats = OrderedDict()
    for sm_name, urls in sitemaps:
        if args.needle:
            urls = [u for u in urls if args.needle in u]
        if not urls:
            continue
        n = min(args.sample, len(urls))
        step = max(1, len(urls) // n)
        picked = urls[::step][:n]
        counter: Counter = Counter()
        for u in picked:
            try:
                idx = svc.urlInspection().index().inspect(
                    body={"inspectionUrl": u, "siteUrl": args.site_url}
                ).execute()["inspectionResult"]["indexStatusResult"]
                state = idx.get("coverageState") or idx.get("verdict") or "unknown"
            except Exception as exc:
                state = f"ERROR {str(exc)[:60]}"
            counter[state] += 1
            time.sleep(args.sleep)
        stats[sm_name] = {"total": len(urls), "sampled": n, "states": dict(counter)}
        if not args.json:
            print(f"{sm_name} (total {len(urls)}, sampled {n})")
            for st, cnt in counter.most_common():
                print(f"  {cnt:3d}x  {st}")
    if args.json:
        print(json.dumps(stats, ensure_ascii=False, indent=2))
    return 0


def cmd_experiment(args) -> int:
    state_path = args.state
    state = json.loads(open(state_path, encoding="utf-8").read()) if os.path.exists(state_path) else {"urls": {}}
    sc = _get_service(args.key_file, SCOPES_RW[0])

    def _inspect_snap(u: str) -> dict:
        try:
            ir = sc.urlInspection().index().inspect(
                body={"inspectionUrl": u, "siteUrl": args.site_url}
            ).execute()["inspectionResult"]["indexStatusResult"]
            return {
                "verdict": ir.get("verdict"),
                "coverage": ir.get("coverageState"),
                "last_crawl": ir.get("lastCrawlTime"),
                "canonical_ok": (ir.get("googleCanonical") or "") == (ir.get("userCanonical") or "x"),
            }
        except Exception as exc:
            return {"verdict": "ERROR", "coverage": str(exc)[:120], "last_crawl": None, "canonical_ok": None}

    if args.action == "baseline":
        for raw in args.urls:
            u = normalize_inspection_url(raw, args.web_site)
            snap = _inspect_snap(u)
            entry = state["urls"].setdefault(u, {})
            entry["before"] = snap
            print(f"BASELINE {str(snap['coverage']):34} | {u}")
    elif args.action == "check":
        for u, entry in state["urls"].items():
            after = _inspect_snap(u)
            before = entry.get("before") or {}
            changed = before.get("coverage") != after.get("coverage") or before.get("last_crawl") != after.get("last_crawl")
            entry["after"] = after
            print(f"{'MOVED ' if changed else 'same  '} {str(before.get('coverage'))[:28]:28} -> {str(after.get('coverage'))[:28]:28} | {u}")
    elif args.action == "submit":
        idx_svc = _get_service(args.key_file, INDEXING_SCOPE, api="indexing", version="v3")
        for raw in args.urls:
            u = normalize_inspection_url(raw, args.web_site)
            res = idx_svc.urlNotifications().publish(body={"url": u, "type": "URL_UPDATED"}).execute()
            meta = res.get("urlNotificationMetadata", {})
            entry = state["urls"].setdefault(u, {})
            entry["submitted_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            entry["accepted_with_update"] = "latestUpdate" in meta
            entry["before"] = entry.get("before") or _inspect_snap(u)
            print(f"SUBMIT latestUpdate={entry['accepted_with_update']} | {u}")
            if not entry["accepted_with_update"]:
                print("  NOTE: No latestUpdate in response — Google ignores Indexing API for non-JobPosting/BroadcastEvent pages.")

    with open(state_path, "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False, indent=2)
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Google Search Console SEO CLI.")
    ap.add_argument("--key-file", default=os.environ.get("GSC_KEY_FILE", ""), help="Service account JSON key path")
    ap.add_argument("--site-url", default=os.environ.get("GSC_SITE_URL", ""), help="GSC property (e.g. sc-domain:example.ir)")
    ap.add_argument("--web-site", default=os.environ.get("WORDPRESS_SITE_URL", ""), help="Base HTTPS site URL")
    ap.add_argument("--json", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("sitemaps", help="List submitted sitemaps and status")
    p.set_defaults(func=cmd_sitemaps)

    p = sub.add_parser("inspect", help="Inspect one URL (auto-uppercases %XX escapes)")
    p.add_argument("url")
    p.set_defaults(func=cmd_inspect)

    p = sub.add_parser("queries", help="Top search queries")
    p.add_argument("--days", type=int, default=28)
    p.add_argument("--limit", type=int, default=25)
    p.set_defaults(func=cmd_queries)

    p = sub.add_parser("pages", help="Top landing pages")
    p.add_argument("--days", type=int, default=28)
    p.add_argument("--limit", type=int, default=25)
    p.set_defaults(func=cmd_pages)

    p = sub.add_parser("quick-wins", help="Queries in positions 8-25 sorted by impressions")
    p.add_argument("--days", type=int, default=28)
    p.add_argument("--min-pos", type=float, default=8.0)
    p.add_argument("--max-pos", type=float, default=25.0)
    p.add_argument("--min-impressions", type=int, default=1)
    p.add_argument("--limit", type=int, default=50)
    p.set_defaults(func=cmd_quick_wins)

    p = sub.add_parser("compare", help="Compare last N days vs previous N days (weighted position)")
    p.add_argument("--window", type=int, default=28)
    p.set_defaults(func=cmd_compare)

    p = sub.add_parser("coverage", help="Sample index coverage across product/category sitemaps")
    p.add_argument("--sample", type=int, default=8)
    p.add_argument("--type", default="product")
    p.add_argument("--needle", default="")
    p.add_argument("--sleep", type=float, default=0.2)
    p.set_defaults(func=cmd_coverage)

    p = sub.add_parser("experiment", help="Track before/after crawl & coverage state")
    p.add_argument("action", choices=["baseline", "check", "submit"])
    p.add_argument("urls", nargs="*")
    p.add_argument("--state", default="indexing_experiment.json")
    p.set_defaults(func=cmd_experiment)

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
