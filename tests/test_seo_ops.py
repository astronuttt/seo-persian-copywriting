"""Offline unit tests for sitemap_catalog_diff.py, wc_seo.py, and gsc_seo.py (stdlib only)."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "seo-persian-copywriting" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import gsc_seo  # noqa: E402
import sitemap_catalog_diff as smd  # noqa: E402
import wc_seo  # noqa: E402


class SitemapCatalogDiffTests(unittest.TestCase):
    def test_case_insensitive_percent_escape_matching(self):
        # Rank Math emits /shop/ archive + %d9..., WC REST emits %D9... — must match without false orphans
        sm_urls = [
            "https://example.ir/shop/",
            "https://example.ir/product/%d9%be%d8%a7%d9%88%d8%b1%d8%a8%d8%a7%d9%86%da%a9/",
            "https://example.ir/product/old-renamed-slug/",
            "https://example.ir/product/pos-hidden/",
        ]
        lastmods = ["2026-10-01T00:00:00+00:00", "2026-10-05T00:00:00+00:00"]
        products = [
            {
                "id": 1,
                "name": "پاوربانک",
                "permalink": "https://example.ir/product/%D9%BE%D8%A7%D9%88%D8%B1%D8%A8%D8%A7%D9%86%DA%A9/",
                "date_created": "2026-10-01T00:00:00",
                "date_modified": "2026-10-20T00:00:00",
                "price": "1500000",
                "catalog_visibility": "visible",
                "meta_data": [
                    {"key": "rank_math_title", "value": "قیمت و خرید پاوربانک 20000 Rome"},
                    {"key": "rank_math_description", "value": "توضیح متا"},
                ],
            },
            {
                "id": 2,
                "name": "محصول جدید",
                "permalink": "https://example.ir/product/new-missing-item/",
                "date_created": "2026-10-19T00:00:00",
                "date_modified": "2026-10-19T00:00:00",
                "price": "",
                "catalog_visibility": "visible",
                "meta_data": [
                    {"key": "rank_math_title", "value": "خرید محصول + قیمت | هوش استور"},
                ],
            },
            {
                "id": 3,
                "name": "محصول POS",
                "permalink": "https://example.ir/product/pos-hidden/",
                "date_created": "2026-10-15T00:00:00",
                "date_modified": "2026-10-15T00:00:00",
                "price": "500000",
                "catalog_visibility": "hidden",
                "meta_data": [{"key": "_hosh_visibility", "value": "pos_only"}],
            },
        ]
        rep = smd.analyze_catalog(sm_urls, lastmods, products)
        self.assertEqual(rep["published_products"], 3)
        self.assertEqual(rep["indexable_products"], 2)
        self.assertEqual(rep["excluded_pos_or_noindex"], 1)
        self.assertEqual(rep["sitemap_archive_urls"], 1)
        self.assertEqual(rep["matched_live_urls"], 2)
        self.assertEqual(rep["orphan_count"], 1)
        self.assertEqual(rep["pos_leaked_count"], 1)
        self.assertEqual(rep["missing_count"], 1)
        self.assertTrue(rep["cache_frozen"])
        self.assertEqual(rep["titles_with_boilerplate"], 1)
        self.assertEqual(rep["indexable_without_price"], 1)
        self.assertEqual(rep["indexable_without_meta"], 1)
        self.assertFalse(rep["ok"])


class WcSeoHelpersTests(unittest.TestCase):
    def test_meta_candidates_measures_band(self):
        cands = wc_seo.build_meta_candidates(
            name="پاوربانک گرین لاین مدل Rome ظرفیت 20000 میلی آمپر ساعت",
            specs=["توان ۲۲.۵ وات", "دو درگاه خروجی پرسرعت و نمایشگر دیجیتال و بدنه بسیار مقاوم پلی‌کربنات"],
        )
        self.assertEqual(len(cands), 2)
        self.assertTrue(cands[0]["ok"])
        self.assertIn("میلی‌آمپر ساعت", cands[0]["meta"])
        self.assertIn("ضمانت اصالت کالا", cands[0]["meta"])
        self.assertFalse(cands[1]["ok"])

    def test_meta_candidates_cli(self):
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "wc_seo.py"),
                "--json",
                "meta-candidates",
                "--name",
                "پاوربانک گرین لاین مدل Rome ظرفیت 20000 میلی‌آمپر ساعت",
                "--spec",
                "توان ۲۲.۵ وات",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertTrue(data[0]["ok"])

    def test_parse_attrs_uses_options_array(self):
        attrs = wc_seo.parse_attrs("ظرفیت:۲۰,۰۰۰ میلی‌آمپر ساعت|رنگ:مشکی")
        self.assertEqual(
            attrs,
            [
                {"name": "ظرفیت", "options": ["۲۰,۰۰۰ میلی‌آمپر ساعت"], "visible": True},
                {"name": "رنگ", "options": ["مشکی"], "visible": True},
            ],
        )

    def test_pos_only_detection(self):
        self.assertTrue(wc_seo.is_pos_only({"catalog_visibility": "hidden"}))
        self.assertTrue(wc_seo.is_pos_only({"meta_data": [{"key": "_hosh_visibility", "value": "pos_only"}]}))
        self.assertFalse(wc_seo.is_pos_only({"catalog_visibility": "visible", "meta_data": []}))

    def test_parse_live_html(self):
        html = (
            '<html><head><title>قیمت و خرید پاوربانک 20000 Rome</title>'
            '<meta name="description" content="خرید پاوربانک با توان ۲۲.۵ وات.">'
            '<script type="application/ld+json">'
            '{"@graph":[{"@type":"Product","name":"Rome","sku":"GN-1",'
            '"offers":{"price":"15000000","priceCurrency":"IRR","availability":"https://schema.org/InStock"}}]}'
            '</script></head><body>'
            '<div class="product-description-seo"><h1>Rome</h1><p>می‌شود و می‌ماند</p></div>'
            '</body></html>'
        )
        out = wc_seo.parse_live_html(html)
        self.assertEqual(out["title"], "قیمت و خرید پاوربانک 20000 Rome")
        self.assertEqual(out["meta_description"], "خرید پاوربانک با توان ۲۲.۵ وات.")
        self.assertEqual(out["description_zwnj"], 2)
        self.assertEqual(len(out["product_schemas"]), 1)
        self.assertEqual(out["product_schemas"][0]["priceCurrency"], "IRR")

    def test_audit_product_attributes_and_replace_word(self):
        products = [
            {
                "id": 10,
                "name": "هولدر مگنتیک",
                "slug": "holder-مگنتیک",
                "description": "<p>هولدر مگنتیک</p>",
                "catalog_visibility": "visible",
                "attributes": [
                    {"name": "نوع اتصال:", "options": ["مگنتیک بی سیم"], "visible": True},
                    {"name": "رنگ", "options": [""], "visible": True},
                ],
                "meta_data": [{"key": "rank_math_description", "value": "خرید هولدر مگنتیک"}],
                "images": [{"id": 5, "name": "هولدر مگنتیک"}],
            }
        ]
        rep = wc_seo.audit_product_attributes(products)
        self.assertEqual(rep["trailing_colon_count"], 1)
        self.assertEqual(rep["empty_value_count"], 1)
        self.assertGreaterEqual(rep["orthography_issue_count"], 1)

        payload = wc_seo.build_replace_word_payload(products[0], "مگنتیک", "مگنتی", change_slug=True)
        self.assertEqual(payload["name"], "هولدر مگنتی")
        self.assertEqual(payload["slug"], "holder-مگنتی")
        self.assertEqual(payload["attributes"][0]["options"], ["مگنتی بی سیم"])
        self.assertEqual(payload["meta_data"][0]["value"], "خرید هولدر مگنتی")
        self.assertEqual(payload["images"][0]["name"], "هولدر مگنتی")


class GscSeoHelpersTests(unittest.TestCase):
    def test_normalize_inspection_url_uppercases_percent_escapes(self):
        u = "https://hoshstore.ir/product/%d9%be%d8%a7%d9%88%d8%b1/"
        self.assertEqual(gsc_seo.normalize_inspection_url(u), "https://hoshstore.ir/product/%D9%BE%D8%A7%D9%88%D8%B1/")
        rel = gsc_seo.normalize_inspection_url("/product/پاوربانک/", "https://hoshstore.ir")
        self.assertTrue(rel.startswith("https://hoshstore.ir/product/%D9%BE"))
        self.assertNotRegex(rel, r"%(?:[a-f][0-9a-fA-F]|[0-9a-fA-F][a-f])")

    def test_filter_quick_wins(self):
        rows = [
            {"keys": ["top", "https://x.ir/1"], "position": 3.0, "impressions": 500, "clicks": 50, "ctr": 0.1},
            {"keys": ["win-small", "https://x.ir/2"], "position": 12.0, "impressions": 40, "clicks": 1, "ctr": 0.025},
            {"keys": ["win-big", "https://x.ir/3"], "position": 18.4, "impressions": 300, "clicks": 4, "ctr": 0.013},
            {"keys": ["deep", "https://x.ir/4"], "position": 40.0, "impressions": 900, "clicks": 0, "ctr": 0.0},
        ]
        wins = gsc_seo.filter_quick_wins(rows)
        self.assertEqual([w["query"] for w in wins], ["win-big", "win-small"])

    def test_compare_periods_weighted_position(self):
        rows = [
            {"keys": ["2026-10-01"], "clicks": 1, "impressions": 100, "position": 20.0},
            {"keys": ["2026-10-02"], "clicks": 2, "impressions": 100, "position": 10.0},
            {"keys": ["2026-10-03"], "clicks": 10, "impressions": 300, "position": 5.0},
            {"keys": ["2026-10-04"], "clicks": 5, "impressions": 100, "position": 15.0},
        ]
        rep = gsc_seo.compare_periods(rows, window_days=2)
        self.assertEqual(rep["previous"]["clicks"], 3)
        self.assertEqual(rep["previous"]["avg_position"], 15.0)
        self.assertEqual(rep["current"]["clicks"], 15)
        self.assertEqual(rep["current"]["impressions"], 400)
        # Weighted avg: (300*5 + 100*15) / 400 = 3000 / 400 = 7.5
        self.assertEqual(rep["current"]["avg_position"], 7.5)
        self.assertEqual(rep["delta"]["clicks"], 12)
        self.assertEqual(rep["delta"]["avg_position"], -7.5)


if __name__ == "__main__":
    unittest.main()
