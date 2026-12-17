"""Tests for the deterministic Persian sanitizer (stdlib unittest only)."""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "seo-persian-copywriting" / "scripts" / "sanitize_fa.py"
sys.path.insert(0, str(SCRIPT.parent))

import sanitize_fa as s  # noqa: E402

ZWNJ = "\u200c"


class SanitizeBasics(unittest.TestCase):
    def test_merged_verbs_get_zwnj(self):
        self.assertEqual(s.sanitize("میشود و نمیکند"), "می‌شود و نمی‌کند")
        self.assertEqual(
            s.sanitize("میدارد و میبرد و میخورد و مینشیند و میچسبد و میتوانید"),
            "می‌دارد و می‌برد و می‌خورد و می‌نشیند و می‌چسبد و می‌توانید",
        )

    def test_mi_nouns_untouched(self):
        for word in ["میلیون", "میکروفون", "میزان", "میدان", "میدانی", "میان‌رده", "مینیمال", "میز", "میله"]:
            self.assertEqual(s.sanitize(word), word, word)

    def test_spaced_verbs_get_zwnj(self):
        self.assertEqual(s.sanitize("می شود و نمی کند"), "می‌شود و نمی‌کند")

    def test_plurals_merged_and_spaced(self):
        self.assertEqual(s.sanitize("کتابهای من و کابل های شارژ"), "کتاب‌های من و کابل‌های شارژ")

    def test_non_joining_stems_no_redundant_zwnj(self):
        self.assertEqual(s.sanitize("صداهای محیط و میزهای کار و روزهای سفر"), "صداهای محیط و میزهای کار و روزهای سفر")
        self.assertEqual(s.sanitize("تأیید شده و تایید شده و تأییدشده"), "تأییدشده و تأییدشده و تأییدشده")
        self.assertEqual(s.sanitize("کیلووات ساعت و کیلو وات"), "کیلووات‌ساعت و کیلووات")

    def test_comparative_and_participles(self):
        self.assertEqual(s.sanitize("مهمترین ویژگی و بافته شده"), "مهم‌ترین ویژگی و بافته‌شده")

    def test_compounds_and_units(self):
        self.assertEqual(
            s.sanitize("پاور بانک 20000 میلی آمپر ساعت با لپ تاپ و تاچ پد"),
            "پاوربانک 20000 میلی‌آمپر ساعت با لپ‌تاپ و تاچ‌پد",
        )

    def test_store_literals(self):
        self.assertEqual(s.sanitize("هوشاستور و گرینلاین"), "هوش استور و گرین لاین")

    def test_arabic_letters_and_digits_to_persian(self):
        self.assertEqual(s.sanitize("كتابي مي‌شود"), "کتابی می‌شود")
        self.assertEqual(s.sanitize("قوة ١٢٣ و 456"), "قوه ۱۲۳ و 456")

    def test_be_hamrah_stays_spaced(self):
        self.assertEqual(s.sanitize("به‌همراه کابل"), "به همراه کابل")
        self.assertEqual(s.sanitize("به همراه کابل"), "به همراه کابل")

    def test_exceptions_untouched(self):
        words = [
            "تنها", "انتها", "انتهای", "اشتهای", "بهای", "منتها", "اژدها",
            "بهتر", "بیشتر", "کمتر", "کامپیوتر", "دفتر", "فیلتر", "اینها", "آنها",
            "پرینتر", "اسپلیتر", "بوستر", "کنورتر", "روتر", "شاتر", "تستر", "هیتر",
            "کیلومتر", "پارامتر", "کاراکتر", "کلانتر",
        ]
        for word in words:
            self.assertEqual(s.sanitize(word), word, word)

    def test_html_and_url_are_protected(self):
        src = 'این <a href="https://example.com/a b?x=1&y=2">می شود</a> و https://x.com/a_b سالم می ماند'
        out = s.sanitize(src)
        self.assertIn('<a href="https://example.com/a b?x=1&y=2">', out)
        self.assertIn("https://x.com/a_b", out)
        self.assertIn(">می‌شود</a>", out)

    def test_faq_split_only_for_questions(self):
        q = "<p><strong>آیا این کالا اصل است؟</strong> بله اصل است.</p>"
        self.assertEqual(s.sanitize(q), "<p><strong>آیا این کالا اصل است؟</strong></p>\n<p>بله اصل است.</p>")
        label = "<p><strong>قیمت:</strong> ۱۰۰ تومان</p>"
        self.assertEqual(s.sanitize(label), label)

    def test_idempotent(self):
        samples = [
            "میشود و کابل های من و مهمترین ویژگی و پاور بانک 20000 میلی آمپر",
            "<div><h1>لپ تاپ</h1><p>بافته شده و گوشی ها سالم می مانند</p></div>",
            "مليون تومان براي خريد كتاب و پرینتر و کیلووات ساعت",
        ]
        for src in samples:
            once = s.sanitize(src)
            self.assertEqual(s.sanitize(once), once, src)


class SanitizeCLI(unittest.TestCase):
    def test_check_exit_codes(self):
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "bad.txt"
            good = Path(td) / "good.txt"
            bad.write_text("میشود", encoding="utf-8")
            good.write_text("می‌شود", encoding="utf-8")
            r_bad = subprocess.run([sys.executable, str(SCRIPT), "--check", str(bad)], capture_output=True, text=True)
            r_good = subprocess.run([sys.executable, str(SCRIPT), "--check", str(good)], capture_output=True, text=True)
            self.assertEqual(r_bad.returncode, 1, r_bad.stdout)
            self.assertEqual(r_good.returncode, 0, r_good.stdout)

    def test_in_place_rewrites_file(self):
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "c.txt"
            f.write_text("میشود", encoding="utf-8")
            subprocess.run([sys.executable, str(SCRIPT), "--in-place", str(f)], check=True, capture_output=True)
            self.assertEqual(f.read_text(encoding="utf-8"), "می‌شود")


if __name__ == "__main__":
    unittest.main()
