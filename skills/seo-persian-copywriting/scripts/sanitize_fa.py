#!/usr/bin/env python3
"""Deterministic Persian copy sanitizer.

Fixes, in order (longest-first, HTML/URL-safe):
  1. Arabic-specific letters to Persian: ي/ى -> ی, ك -> ک, ۀ -> ه‌ی
  2. Merged and spaced compounds (ZWNJ): می‌شود, کابل‌های, مهم‌ترین, لپ‌تاپ,
     پاوربانک, میلی‌آمپر ساعت, هوش استور, ...
  3. Merged/spaced plural ها/های, comparative تر/ترین, participles شده/شدگی
     (with exception lists for true roots like تنها/بهتر/کامپیوتر)
  4. FAQ HTML: <p><strong>Q?</strong> A...</p> -> <p><strong>Q?</strong></p><p>A...</p>
  5. Whitespace cleanup (duplicate ZWNJ, spaces around ZWNJ, trailing spaces)

The same function is applied repeatedly until stable, so a second run is a no-op.

Usage:
  python3 sanitize_fa.py FILE                 # print sanitized text
  python3 sanitize_fa.py FILE OUT             # write result to OUT
  python3 sanitize_fa.py --in-place FILE      # rewrite FILE in place
  python3 sanitize_fa.py --check FILE         # dry run; exit 1 if changes are needed
  python3 sanitize_fa.py --json --check FILE  # machine-readable report
  cat FILE | python3 sanitize_fa.py           # stdin -> stdout
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ZWNJ = "\u200c"

# (wrong, right) — ordered longest-first at import time.
EXACT_FIXES = [
    ("بهینه سازی شده", "بهینه‌سازی‌شده"),
    ("بهینه‌سازی شده", "بهینه‌سازی‌شده"),
    ("سیستم عامل های", "سیستم‌عامل‌های"),
    ("میلی آمپر ساعت", "میلی‌آمپر ساعت"),
    ("ضد گرد و غبار", "ضد‌گرد و غبار"),
    ("مقرون به صرفه", "مقرون‌به‌صرفه"),
    ("میلی آمپرساعت", "میلی‌آمپر ساعت"),
    ("به روز رسانی", "به‌روزرسانی"),
    ("به هم ریختگی", "به‌هم‌ریختگی"),
    ("جبران ناپذیر", "جبران‌ناپذیر"),
    ("جبرانناپذیری", "جبران‌ناپذیری"),
    ("سیستمعاملهای", "سیستم‌عامل‌های"),
    ("ضد اثر انگشت", "ضد‌اثر انگشت"),
    ("لیتیوم پلیمر", "لیتیوم‌پلیمر"),
    ("نویز کنسلینگ", "نویز‌کنسلینگ"),
    ("پیشرفته ترین", "پیشرفته‌ترین"),
    ("کیلووات ساعت", "کیلووات‌ساعت"),
    ("یکپارچه سازی", "یکپارچه‌سازی"),
    ("به روزرسانی", "به‌روزرسانی"),
    ("به نوبه خود", "به‌نوبه خود"),
    ("تراولماگهای", "تراول‌ماگ‌های"),
    ("جبرانناپذیر", "جبران‌ناپذیر"),
    ("دستهبندیهای", "دسته‌بندی‌های"),
    ("سیستمعاملها", "سیستم‌عامل‌ها"),
    ("مقرونبهصرفه", "مقرون‌به‌صرفه"),
    ("پاوربانک ها", "پاوربانک‌ها"),
    ("یکپارچهسازی", "یکپارچه‌سازی"),
    ("آسیبناپذیر", "آسیب‌ناپذیر"),
    ("اتصالدهنده", "اتصال‌دهنده"),
    ("اسباب بازی", "اسباب‌بازی"),
    ("اسمارت واچ", "اسمارت‌واچ"),
    ("اسپیکر های", "اسپیکر‌های"),
    ("بهروزرسانی", "به‌روزرسانی"),
    ("بههمریختگی", "به‌هم‌ریختگی"),
    ("بهینه سازی", "بهینه‌سازی"),
    ("تراولماگها", "تراول‌ماگ‌ها"),
    ("دستهبندیها", "دسته‌بندی‌ها"),
    ("دستگاه های", "دستگاه‌های"),
    ("ریموتکنترل", "ریموت‌کنترل"),
    ("سیستم عامل", "سیستم‌عامل"),
    ("طولانی مدت", "طولانی‌مدت"),
    ("فوق العاده", "فوق‌العاده"),
    ("قابلیت های", "قابلیت‌های"),
    ("لیتیوم یون", "لیتیوم‌یون"),
    ("همگام سازی", "همگام‌سازی"),
    ("پلی کربنات", "پلی‌کربنات"),
    ("پیشرفته تر", "پیشرفته‌تر"),
    ("چند منظوره", "چند‌منظوره"),
    ("کوئیک شارژ", "کوئیک‌شارژ"),
    ("آیندهمحور", "آینده‌محور"),
    ("ارائه شده", "ارائه‌شده"),
    ("اسباببازی", "اسباب‌بازی"),
    ("اسپیکر ها", "اسپیکر‌ها"),
    ("ایرپاد ها", "ایرپاد‌ها"),
    ("باتری های", "باتری‌های"),
    ("بافته شده", "بافته‌شده"),
    ("بروزرسانی", "به‌روزرسانی"),
    ("بهینهسازی", "بهینه‌سازی"),
    ("تأیید شده", "تأیید‌شده"),
    ("تایید شده", "تأیید‌شده"),
    ("تعبیه شده", "تعبیه‌شده"),
    ("جوی استیک", "جوی‌استیک"),
    ("خنک کننده", "خنک‌کننده"),
    ("خنککنندگی", "خنک‌کنندگی"),
    ("درون شهری", "درون‌شهری"),
    ("درگاه های", "درگاه‌های"),
    ("دسته بندی", "دسته‌بندی"),
    ("دستگاه ها", "دستگاه‌ها"),
    ("ساخته شده", "ساخته‌شده"),
    ("سانتی متر", "سانتی‌متر"),
    ("سیستمعامل", "سیستم‌عامل"),
    ("شارژر های", "شارژر‌های"),
    ("شخصی سازی", "شخصی‌سازی"),
    ("طراحی شده", "طراحی‌شده"),
    ("طولانیمدت", "طولانی‌مدت"),
    ("فوق باریک", "فوق‌باریک"),
    ("فوقالعاده", "فوق‌العاده"),
    ("قابلیت ها", "قابلیت‌ها"),
    ("مگا پیکسل", "مگاپیکسل"),
    ("میافزایند", "می‌افزایند"),
    ("میلی آمپر", "میلی‌آمپر"),
    ("میلی لیتر", "میلی‌لیتر"),
    ("نمیتوانند", "نمی‌توانند"),
    ("نیمه هادی", "نیمه‌هادی"),
    ("هدفون های", "هدفون‌های"),
    ("ویژگی های", "ویژگی‌های"),
    ("پاور بانک", "پاوربانک"),
    ("پیش نمایش", "پیش‌نمایش"),
    ("کوتاه مدت", "کوتاه‌مدت"),
    ("گیگا بایت", "گیگابایت"),
    ("آسیبپذیر", "آسیب‌پذیر"),
    ("باتری ها", "باتری‌ها"),
    ("به راحتی", "به‌راحتی"),
    ("به عنوان", "به‌عنوان"),
    ("به مراتب", "به‌مراتب"),
    ("به‌همراه", "به همراه"),
    ("بین شهری", "بین‌شهری"),
    ("تبلت های", "تبلت‌های"),
    ("ترا بایت", "ترابایت"),
    ("تراولماگ", "تراول‌ماگ"),
    ("تمام شده", "تمام‌شده"),
    ("خنککننده", "خنک‌کننده"),
    ("درونشهری", "درون‌شهری"),
    ("درگاه ها", "درگاه‌ها"),
    ("دستانداز", "دست‌انداز"),
    ("دستهبندی", "دسته‌بندی"),
    ("رنگآمیزی", "رنگ‌آمیزی"),
    ("سانتیمتر", "سانتی‌متر"),
    ("سوپر فست", "سوپر‌فست"),
    ("شارژر ها", "شارژر‌ها"),
    ("شخصیسازی", "شخصی‌سازی"),
    ("فست شارژ", "فست‌شارژ"),
    ("لحیم شده", "لحیم‌شده"),
    ("لپتاپهای", "لپ‌تاپ‌های"),
    ("مگا بایت", "مگابایت"),
    ("میافزاید", "می‌افزاید"),
    ("میتوانند", "می‌توانند"),
    ("میرسانند", "می‌رسانند"),
    ("میلی متر", "میلی‌متر"),
    ("میلیلیتر", "میلی‌لیتر"),
    ("میپردازد", "می‌پردازد"),
    ("میپوشاند", "می‌پوشاند"),
    ("میگذارند", "می‌گذارند"),
    ("نمیتواند", "نمی‌تواند"),
    ("نیاز های", "نیاز‌های"),
    ("نیمههادی", "نیمه‌هادی"),
    ("هدفون ها", "هدفون‌ها"),
    ("هندز فری", "هندزفری"),
    ("هوشاستور", "هوش استور"),
    ("وات ساعت", "وات‌ساعت"),
    ("ویژگی ها", "ویژگی‌ها"),
    ("پر ظرفیت", "پر‌ظرفیت"),
    ("پورت های", "پورت‌های"),
    ("پیش بینی", "پیش‌بینی"),
    ("پیش نیاز", "پیش‌نیاز"),
    ("چند کاره", "چندکاره"),
    ("چند‌کاره", "چندکاره"),
    ("کابل های", "کابل‌های"),
    ("کاربر ها", "کاربر‌ها"),
    ("کلید های", "کلید‌های"),
    ("کوتاهمدت", "کوتاه‌مدت"),
    ("کیلو وات", "کیلو‌وات"),
    ("گرینلاین", "گرین لاین"),
    ("گوشی های", "گوشی‌های"),
    ("به صورت", "به‌صورت"),
    ("به نوبه", "به‌نوبه"),
    ("به ویژه", "به‌ویژه"),
    ("بهراحتی", "به‌راحتی"),
    ("بهعنوان", "به‌عنوان"),
    ("بهمراتب", "به‌مراتب"),
    ("بههمراه", "به همراه"),
    ("بی نظیر", "بی‌نظیر"),
    ("بیدردسر", "بی‌دردسر"),
    ("بینشهری", "بین‌شهری"),
    ("بیکیفیت", "بی‌کیفیت"),
    ("تایپ سی", "تایپ‌سی"),
    ("تبلت ها", "تبلت‌ها"),
    ("تک کاره", "تک‌کاره"),
    ("ثبت شده", "ثبت‌شده"),
    ("دکمه ای", "دکمه‌ای"),
    ("سختکاری", "سخت‌کاری"),
    ("ضد ضربه", "ضد‌ضربه"),
    ("ضدحرارت", "ضد‌حرارت"),
    ("فستشارژ", "فست‌شارژ"),
    ("لپتاپها", "لپ‌تاپ‌ها"),
    ("میآورند", "می‌آورند"),
    ("میبخشند", "می‌بخشند"),
    ("میتواند", "می‌تواند"),
    ("میرساند", "می‌رساند"),
    ("میسازند", "می‌سازند"),
    ("میلیمتر", "میلی‌متر"),
    ("میمانند", "می‌مانند"),
    ("میکردند", "می‌کردند"),
    ("میگذارد", "می‌گذارد"),
    ("میگیرند", "می‌گیرند"),
    ("نمیشوند", "نمی‌شوند"),
    ("نمیکنند", "نمی‌کنند"),
    ("نه تنها", "نه‌تنها"),
    ("نیاز ها", "نیاز‌ها"),
    ("هم زمان", "هم‌زمان"),
    ("همهکاره", "همه‌کاره"),
    ("واتساعت", "وات‌ساعت"),
    ("پرظرفیت", "پر‌ظرفیت"),
    ("پورت ها", "پورت‌ها"),
    ("پیش فرض", "پیش‌فرض"),
    ("چراغقوه", "چراغ‌قوه"),
    ("کابل ها", "کابل‌ها"),
    ("کلید ها", "کلید‌ها"),
    ("کم مصرف", "کم‌مصرف"),
    ("کیلووات", "کیلو‌وات"),
    ("گجت های", "گجت‌های"),
    ("گوشی ها", "گوشی‌ها"),
    ("آببندی", "آب‌بندی"),
    ("آبکاری", "آب‌کاری"),
    ("به شکل", "به‌شکل"),
    ("بهصورت", "به‌صورت"),
    ("بهنوبه", "به‌نوبه"),
    ("بهویژه", "به‌ویژه"),
    ("بی سیم", "بی‌سیم"),
    ("بی صدا", "بی‌صدا"),
    ("بی نقص", "بی‌نقص"),
    ("بیدلیل", "بی‌دلیل"),
    ("بینظیر", "بی‌نظیر"),
    ("تاچ پد", "تاچ‌پد"),
    ("تایپسی", "تایپ‌سی"),
    ("دکمهای", "دکمه‌ای"),
    ("ضد شوک", "ضد‌شوک"),
    ("ضدضربه", "ضد‌ضربه"),
    ("لذتبخش", "لذت‌بخش"),
    ("لپ تاپ", "لپ‌تاپ"),
    ("مگ سیف", "مگ‌سیف"),
    ("مگاوات", "مگا‌وات"),
    ("میآورد", "می‌آورد"),
    ("میآیند", "می‌آیند"),
    ("میبخشد", "می‌بخشد"),
    ("میتوان", "می‌توان"),
    ("میدهند", "می‌دهند"),
    ("میرسند", "می‌رسند"),
    ("میزنند", "می‌زنند"),
    ("میسازد", "می‌سازد"),
    ("میشوند", "می‌شوند"),
    ("میماند", "می‌ماند"),
    ("میکنند", "می‌کنند"),
    ("میگیرد", "می‌گیرد"),
    ("نمیشود", "نمی‌شود"),
    ("نمیکند", "نمی‌کند"),
    ("نهتنها", "نه‌تنها"),
    ("همزمان", "هم‌زمان"),
    ("کم حجم", "کم‌حجم"),
    ("کممصرف", "کم‌مصرف"),
    ("آی سی", "آی‌سی"),
    ("باطری", "باتری"),
    ("بیسیم", "بی‌سیم"),
    ("بینقص", "بی‌نقص"),
    ("تاچپد", "تاچ‌پد"),
    ("ضد آب", "ضد‌آب"),
    ("ضد خش", "ضد‌خش"),
    ("ضدشوک", "ضد‌شوک"),
    ("لپتاپ", "لپ‌تاپ"),
    ("ملیون", "میلیون"),
    ("مگسیف", "مگ‌سیف"),
    ("میآید", "می‌آید"),
    ("میدهد", "می‌دهد"),
    ("میرسد", "می‌رسد"),
    ("میزند", "می‌زند"),
    ("میشود", "می‌شود"),
    ("میکرد", "می‌کرد"),
    ("میکند", "می‌کند"),
    ("وب کم", "وب‌کم"),
    ("کمحجم", "کم‌حجم"),
    ("آیسی", "آی‌سی"),
    ("ضدآب", "ضد‌آب"),
    ("ضدخش", "ضد‌خش"),
]

# Keep the newer 2026-11 spelling decision explicit regardless of the list above.
EXACT_FIXES = [(w, "به همراه") if "همراه" in w else (w, r) for w, r in EXACT_FIXES]
EXACT_FIXES = sorted(
    ((w, r) for w, r in EXACT_FIXES if w != r),
    key=lambda pair: (-len(pair[0]), pair[0]),
)

HA_EXCEPTIONS = {
    "تنها", "انتها", "اشتها", "رها", "بها", "روها", "سوها", "نها", "اینها", "آنها",
}
TAR_EXCEPTIONS = {
    "بهتر", "بهترین", "کمتر", "کمترین", "بیشتر", "بیشترین", "بالاتر", "بالاترین",
    "پایین‌تر", "پایین‌ترین", "مهتر", "دفتر", "اختر", "دختر", "بستر", "گستر", "کبوتر",
    "استر", "انگشتر", "خاکستر", "استارتر", "اینورتر", "دفاتر", "رجیستر", "فیلتر",
    "کامپیوتر", "نانومتر", "فراتر", "باختر",
}

_TAG_OR_URL = re.compile(r"<[^>]+>|https?://[^\s<>\"']+")


def normalize_chars(text: str) -> str:
    """Arabic-specific letters -> Persian."""
    text = text.replace("\u064A", "\u06CC")  # ي -> ی
    text = text.replace("\u0649", "\u06CC")  # ى -> ی
    text = text.replace("\u0643", "\u06A9")  # ك -> ک
    text = text.replace("\u06C0", f"\u0647{ZWNJ}\u06CC")  # ۀ -> ه‌ی
    return text


def _apply_exact(text: str) -> str:
    for wrong, right in EXACT_FIXES:
        if wrong in text:
            text = text.replace(wrong, right)
    return text


def _fix_participles(text: str) -> str:
    def repl(m: re.Match) -> str:
        base, suffix = m.group(1), m.group(2)
        if base == "گم":
            return m.group(0)
        return f"{base}{ZWNJ}{suffix}"

    return re.sub(r"([آ-ی]{3,})(شده|شدگی)\b", repl, text)


def _fix_comparatives(text: str) -> str:
    def repl(m: re.Match) -> str:
        base, suffix = m.group(1), m.group(2)
        full = m.group(0)
        if full in TAR_EXCEPTIONS:
            return full
        return f"{base}{ZWNJ}{suffix}"

    return re.sub(r"([آ-ی]{3,})(ترین|تر)\b", repl, text)


def _fix_plurals(text: str) -> str:
    def repl(m: re.Match) -> str:
        base, suffix = m.group(1), m.group(2)
        full = m.group(0)
        if full in HA_EXCEPTIONS or full.startswith("تنها"):
            return full
        return f"{base}{ZWNJ}{suffix}"

    return re.sub(r"([آ-ی]{2,})(های|ها)\b", repl, text)


def _fix_spaced(text: str) -> str:
    text = re.sub(r"\b(می|نمی)\s+([آ-ی]{2,})\b", lambda m: f"{m.group(1)}{ZWNJ}{m.group(2)}", text)
    text = re.sub(r"\b([آ-ی]{3,})\s+(ها|های)\b", lambda m: f"{m.group(1)}{ZWNJ}{m.group(2)}", text)
    text = re.sub(r"\b([آ-ی]{3,})\s+(تر|ترین)\b", lambda m: f"{m.group(1)}{ZWNJ}{m.group(2)}", text)
    return text


def fix_faq(text: str) -> str:
    """Split <p><strong>Q?</strong> A...</p> into a question and an answer paragraph."""
    pattern = re.compile(r"<p><strong>([^<]+?)</strong>\s*(.*?)</p>", re.S)

    def repl(m: re.Match) -> str:
        q, a = m.group(1).strip(), m.group(2).strip()
        if not a:
            return m.group(0)
        if not (q.endswith("؟") or q.endswith("?") or "آیا" in q or "چگونه" in q or "چرا" in q):
            return m.group(0)
        return f"<p><strong>{q}</strong></p>\n<p>{a}</p>"

    return pattern.sub(repl, text)


def clean_spaces(text: str) -> str:
    text = re.sub(rf"{ZWNJ}+", ZWNJ, text)
    text = re.sub(rf"\s+{ZWNJ}", ZWNJ, text)
    text = re.sub(rf"{ZWNJ}\s+", ZWNJ, text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    lines = [line.rstrip() for line in text.splitlines()]
    return "\n".join(lines).strip()


def _sanitize_once(text: str) -> str:
    protected: list[str] = []

    def save(m: re.Match) -> str:
        protected.append(m.group(0))
        return f"\uE000{len(protected) - 1}\uE001"

    text = _TAG_OR_URL.sub(save, text)
    text = normalize_chars(text)
    text = _apply_exact(text)
    text = _fix_participles(text)
    text = _fix_comparatives(text)
    text = _fix_plurals(text)
    text = _fix_spaced(text)
    for idx, original in enumerate(protected):
        text = text.replace(f"\uE000{idx}\uE001", original)
    text = fix_faq(text)
    text = clean_spaces(text)
    return text


def sanitize(text: str) -> str:
    """Run the pipeline until the output is stable (idempotent)."""
    if not text:
        return ""
    for _ in range(4):
        nxt = _sanitize_once(text)
        if nxt == text:
            return nxt
        text = nxt
    return text


def _read(path: str | None) -> str:
    if path:
        return Path(path).expanduser().read_text(encoding="utf-8")
    return sys.stdin.read()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Deterministic Persian sanitizer (ZWNJ, Arabic letters, FAQ HTML).")
    ap.add_argument("file", nargs="?", help="UTF-8 input file; omit for stdin")
    ap.add_argument("output", nargs="?", help="optional output file")
    ap.add_argument("--check", action="store_true", help="dry run: report whether changes are needed; exit 1 if so")
    ap.add_argument("--in-place", action="store_true", help="rewrite FILE in place")
    ap.add_argument("--json", action="store_true", help="machine-readable report with --check")
    args = ap.parse_args(argv)

    src = _read(args.file)
    out = sanitize(src)
    changed = out != src

    if args.check:
        report = {
            "file": args.file,
            "changed": changed,
            "before_chars": len(src),
            "after_chars": len(out),
            "zwnj_before": src.count(ZWNJ),
            "zwnj_after": out.count(ZWNJ),
        }
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            status = "NEEDS FIXES" if changed else "OK (0 changes)"
            print(f"{status}: {args.file or 'stdin'} | ZWNJ {report['zwnj_before']} -> {report['zwnj_after']} | chars {report['before_chars']} -> {report['after_chars']}")
        return 1 if changed else 0

    if args.in_place:
        if not args.file:
            ap.error("--in-place needs FILE")
        Path(args.file).expanduser().write_text(out, encoding="utf-8")
        print(f"wrote {args.file}: {'changed' if changed else 'unchanged'}")
        return 0

    if args.output:
        Path(args.output).expanduser().write_text(out, encoding="utf-8")
        return 0

    sys.stdout.write(out)
    if not out.endswith("\n"):
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
