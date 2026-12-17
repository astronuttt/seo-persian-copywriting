"""Tests for check_copy.py (stdlib unittest only)."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "seo-persian-copywriting" / "scripts" / "check_copy.py"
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
    "<p>پاوربانک گرین لاین مدل Rome با ظرفیت ۲۰۰۰۰ میلی‌آمپر ساعت برای شارژ چندبارهٔ گوشی و تبلت "
    "در طول سفر و روز‌های کاری ساخته‌شده است. بدنهٔ پلی‌کربنات با روکش مات در دست محکم می‌نشیند و در "
    "کیف لپ‌تاپ جمع‌وجور جا می‌شود. دو درگاه USB-A و یک درگاه USB-C امکان شارژ هم‌زمان سه دستگاه را "
    "فراهم می‌کند. توان خروجی ۲۲.۵ وات گوشی‌های موبایل را در زمان کوتاه شارژ می‌کند و نمایشگر LED "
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


class BadCopy(unittest.TestCase):
    def test_meta_too_short(self):
        f = check_copy.check(GOOD_HTML, name=NAME, title=TITLE, meta="خرید پاوربانک.")
        self.assertIn("meta_length", rules(f, "error"))

    def test_meta_markup_and_tails(self):
        meta = META + "</div> بهترین قیمت بازار"
        f = check_copy.check(GOOD_HTML, name=NAME, meta=meta)
        self.assertIn("meta_markup", rules(f, "error"))
        self.assertIn("meta_tail", rules(f, "error"))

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
        bad = GOOD_HTML.replace("می‌شود", "میشود").replace("میزان", "ميزان").replace("۲۰۰۰۰", "۲۰٬۰۰۰")
        f = check_copy.check(bad, name=None)
        self.assertIn("zwnj", rules(f, "error"))
        self.assertIn("arabic_chars", rules(f, "error"))
        self.assertIn("digits_separator", rules(f, "error"))

    def test_title_rules(self):
        f = check_copy.check(GOOD_HTML, title="خرید پاوربانک گرین لاین مدل Rome اصل با گارانتی + قیمت | هوش استور")
        self.assertIn("title_boilerplate", rules(f, "error"))
        self.assertIn("title_length", rules(f, "error"))

    def test_banned_voice_patterns(self):
        bad = GOOD_HTML.replace("در دست محکم می‌نشیند", "بسیار بی‌نظیر و شگفت‌انگیز است و شما آن را دوست دارید")
        f = check_copy.check(bad, name=NAME)
        msgs = json.dumps(f, ensure_ascii=False)
        self.assertIn("promotional_puffery", msgs)
        self.assertIn("second_person", msgs)

    def test_negative_sentence(self):
        bad = GOOD_HTML.replace("جا می‌شود", "جا می‌شود اما ضدآب نیست")
        f = check_copy.check(bad, name=NAME)
        self.assertIn("banned:negative_sentences", rules(f, "error"))

    def test_cli_exit_one_on_errors(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.html"
            p.write_text(GOOD_HTML.replace("</h1>", "</h1><img src='a.jpg'>"), encoding="utf-8")
            r = subprocess.run([sys.executable, str(SCRIPT), str(p), "--name", NAME], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
