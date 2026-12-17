"""Tests for check_copy.py (stdlib unittest only)."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "seo-persian-copywriting" / "scripts" / "check_copy.py"
SAMPLES_MD = ROOT / "skills" / "seo-persian-copywriting" / "references" / "samples.md"
sys.path.insert(0, str(SCRIPT.parent))

import check_copy  # noqa: E402
import sanitize_fa  # noqa: E402

NAME = "پاوربانک گرین لاین مدل Rome ظرفیت 20000 میلی‌آمپر ساعت"
TITLE = "قیمت و خرید پاوربانک 20000 گرین لاین Rome"
META = (
    "خرید پاوربانک گرین لاین مدل Rome ظرفیت 20000 میلی‌آمپر ساعت با توان ۲۲.۵ وات. "
    "ضمانت اصالت کالا و ارسال سریع از هوش استور."
)
GOOD_HTML = (
    '<div class="product-description-seo"><h1>' + NAME + "</h1>"
    "<p>پاوربانک گرین لاین مدل Rome با ظرفیت ۲۰,۰۰۰ میلی‌آمپر ساعت برای شارژ چندباره گوشی و تبلت "
    "در طول سفر و روزهای کاری ساخته‌شده است. بدنه پلی‌کربنات با روکش مات در دست محکم می‌نشیند و در "
    "کیف لپ‌تاپ جمع‌وجور جا می‌شود. دو درگاه USB-A و یک درگاه USB-C امکان شارژ هم‌زمان سه دستگاه را "
    "فراهم می‌کند. خروجی ۲۲.۵ وات گوشی‌های موبایل را در زمان کوتاه شارژ می‌کند و نمایشگر LED "
    "میزان شارژ باقی‌مانده را نشان می‌دهد.</p></div>"
)


def rules(findings, severity=None):
    return {f["rule"] for f in findings if severity is None or f["severity"] == severity}


class GoodCopy(unittest.TestCase):
    def test_fixture_is_clean(self):
        self.assertEqual(sanitize_fa.sanitize(GOOD_HTML), GOOD_HTML, "fixture must already be sanitized")
        self.assertTrue(105 <= len(META) <= 130, f"fixture meta length {len(META)}")
        self.assertLessEqual(len(TITLE), 50)

    def test_good_copy_has_no_errors(self):
        findings = check_copy.check(GOOD_HTML, name=NAME, title=TITLE, meta=META)
        errors = [f for f in findings if f["severity"] == "error"]
        self.assertEqual(errors, [], json.dumps(errors, ensure_ascii=False, indent=1))

    def test_cli_exit_zero_on_good_copy(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "copy.html"
            p.write_text(GOOD_HTML, encoding="utf-8")
            r = subprocess.run(
                [sys.executable, str(SCRIPT), str(p), "--name", NAME, "--title", TITLE, "--meta", META, "--json"],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertTrue(json.loads(r.stdout)["ok"])

    def test_samples_md_good_examples_pass(self):
        txt = SAMPLES_MD.read_text(encoding="utf-8")
        blocks = re.findall(r"### ✅[^\n]*\n>\s*([^\n]+)", txt)
        self.assertGreaterEqual(len(blocks), 5)
        for i, block in enumerate(blocks, 1):
            self.assertEqual(sanitize_fa.sanitize(block), block, f"samples.md block {i} needs sanitization")
            html = f'<div class="product-description-seo"><h1>X</h1><p>{block}</p></div>'
            findings = check_copy.check(html)
            self.assertEqual(findings, [], f"samples.md block {i} findings: {findings}")


class BadCopy(unittest.TestCase):
    def test_meta_too_short(self):
        f = check_copy.check(GOOD_HTML, name=NAME, title=TITLE, meta="خرید پاوربانک.")
        self.assertIn("meta_length", rules(f, "error"))

    def test_meta_markup_and_tails(self):
        meta = META + "</div> بهترین قیمت بازار"
        f = check_copy.check(GOOD_HTML, name=NAME, meta=meta)
        self.assertIn("meta_markup", rules(f, "error"))
        self.assertIn("meta_tail", rules(f, "error"))

    def test_meta_zwnj_error(self):
        meta = META.replace("میلی‌آمپر", "میلی آمپر")
        f = check_copy.check(GOOD_HTML, name=NAME, meta=meta)
        self.assertIn("meta_zwnj", rules(f, "error"))

    def test_h1_mismatch(self):
        bad = GOOD_HTML.replace("<h1>", "<h1>X ")
        f = check_copy.check(bad, name=NAME)
        self.assertIn("h1_mismatch", rules(f, "error"))

    def test_missing_intro_and_img(self):
        bad = GOOD_HTML.replace("<p>", "<img src='x.jpg'><div>")
        f = check_copy.check(bad, name=NAME)
        self.assertIn("inline_img", rules(f, "error"))
        self.assertIn("intro_missing", rules(f, "error"))

    def test_zwnj_and_arabic_and_separator(self):
        bad = GOOD_HTML.replace("می‌شود", "میشود").replace("میزان", "ميزان").replace("۲۰,۰۰۰", "۲۰٬۰۰۰")
        f = check_copy.check(bad, name=None)
        self.assertIn("zwnj", rules(f, "error"))
        self.assertIn("arabic_chars", rules(f, "error"))
        self.assertIn("digits_separator", rules(f, "error"))

    def test_arabic_indic_digits_error(self):
        bad = GOOD_HTML.replace("۲۲.۵", "٢٢.٥")
        f = check_copy.check(bad, name=NAME)
        self.assertIn("arabic_digits", rules(f, "error"))

    def test_prose_ascii_digits_warn_but_model_allowed(self):
        bad = GOOD_HTML.replace("۲۰,۰۰۰", "20000")
        f = check_copy.check(bad, name=NAME)
        self.assertIn("prose_ascii_digits", rules(f, "warn"))
        # Latin model digits like "AirPods 5" or "Phone 2" should not warn
        ok = GOOD_HTML.replace("گوشی‌های موبایل", "گوشی Phone 2 و هدفون AirPods 5")
        f_ok = check_copy.check(ok, name=NAME)
        self.assertNotIn("prose_ascii_digits", rules(f_ok, "warn"))

    def test_title_rules_and_custom_store(self):
        f = check_copy.check(GOOD_HTML, title="خرید پاوربانک گرین لاین مدل Rome اصل با گارانتی + قیمت | هوش استور")
        self.assertIn("title_boilerplate", rules(f, "error"))
        self.assertIn("title_length", rules(f, "error"))
        f_store = check_copy.check(GOOD_HTML, title="قیمت و خرید پاوربانک 20000 Rome دیجی‌کالا", store="دیجی‌کالا")
        self.assertIn("title_boilerplate", rules(f_store, "error"))

    def test_title_unanchored_warn(self):
        f = check_copy.check(GOOD_HTML, name=NAME, title="قیمت و خرید پاوربانک 30000 گرین لاین Titan")
        self.assertIn("title_unanchored", rules(f, "warn"))

    def test_banned_voice_and_ellipsis_patterns(self):
        bad = GOOD_HTML.replace(
            "در دست محکم می‌نشیند",
            "بسیار بی‌نظیر و شگفت‌انگیز است و شما آن را دوست دارید. نه‌تنها سبک است بلکه سریع است. اگر به‌دنبال شارژر هستید این مدل عالی است",
        )
        f = check_copy.check(bad, name=NAME)
        r = rules(f, "error")
        self.assertIn("banned:promotional_puffery", r)
        self.assertIn("banned:second_person", r)
        self.assertIn("banned:negative_parallelism", r)
        self.assertIn("banned:banned_openers", r)

    def test_negative_sentence(self):
        bad = GOOD_HTML.replace("جا می‌شود", "جا می‌شود اما ضدآب نیست")
        f = check_copy.check(bad, name=NAME)
        self.assertIn("banned:negative_sentences", rules(f, "error"))

    def test_keyword_and_slug_checks(self):
        f = check_copy.check(
            GOOD_HTML,
            name=NAME,
            title=TITLE,
            meta=META,
            keyword="پاوربانک 20000, پاور بانک 20000",
            slug="powerbank-green-lion-rome-20000-mah-super-long-slug-exceeding-limit",
        )
        self.assertNotIn("keyword_in_title", rules(f, "error"))
        self.assertIn("slug_length", rules(f, "warn"))

        f_bad_kw = check_copy.check(GOOD_HTML, name=NAME, title=TITLE, keyword="شارژر فندکی")
        self.assertIn("keyword_in_title", rules(f_bad_kw, "error"))

    def test_modes_category_cable_longform(self):
        # Cable mode rejects prose, passes empty description
        f_cable_bad = check_copy.check(GOOD_HTML, mode="cable", title=TITLE, meta=META)
        self.assertIn("cable_prose", rules(f_cable_bad, "error"))
        f_cable_ok = check_copy.check("", mode="cable", title=TITLE, meta=META)
        self.assertEqual([x for x in f_cable_ok if x["severity"] == "error"], [])

        # Category mode rejects <h1>, requires <h2>
        cat_bad = "<h1>پاوربانک</h1><p>متن کوتاه</p>"
        f_cat_bad = check_copy.check(cat_bad, mode="category")
        self.assertIn("category_h1", rules(f_cat_bad, "error"))
        self.assertIn("h2_missing", rules(f_cat_bad, "error"))

        cat_ok = "<h2>راهنمای خرید پاوربانک</h2><p>پاوربانک‌های جدید برای سفر و کار روزمره کاربردی هستند.</p>"
        f_cat_ok = check_copy.check(cat_ok, mode="category", keyword="پاوربانک")
        self.assertEqual([x for x in f_cat_ok if x["severity"] == "error"], [])

        # Longform mode requires <h2>
        f_lf = check_copy.check(GOOD_HTML, name=NAME, mode="longform")
        self.assertIn("h2_missing", rules(f_lf, "error"))

    def test_cli_exit_one_on_errors(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.html"
            p.write_text(GOOD_HTML.replace("</h1>", "</h1><img src='a.jpg'>"), encoding="utf-8")
            r = subprocess.run([sys.executable, str(SCRIPT), str(p), "--name", NAME], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
