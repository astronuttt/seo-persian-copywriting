#!/usr/bin/env python3
"""Validate Persian product copy / SEO metadata against the skill's hard rules.

Checks:
  - ZWNJ & Arabic-character issues (delegates to sanitize_fa.sanitize)
  - H1 present and byte-identical to the product name (when --name is given)
  - Intro paragraph present after H1; no <img>; word count band
  - Meta description: 105-130 chars, standard pattern, no tails/markup, "ضمانت" not "تضمین"
  - SEO title: <=50 chars (max 55), «قیمت و خرید» prefix, no store/boilerplate suffix,
    contains an ASCII digit and a Latin token
  - Banned AI/puffery/negative/address patterns from references/banned-patterns.json
  - Arabic thousands separator ٬ (must be Latin ,)

Usage:
  python3 check_copy.py copy.html --name "نام محصول" --title "SEO title" --meta "Meta..."
  python3 check_copy.py copy.html --name "..." --title "..." --meta "..." --json
  cat copy.html | python3 check_copy.py --name "..." --meta "..."

Exit code: 0 = no errors (warnings allowed), 1 = errors found, 2 = usage/file problem.
"""
from __future__ import annotations

import argparse
import html as html_mod
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL_ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import sanitize_fa  # noqa: E402

BANNED_PATH = SKILL_ROOT / "references" / "banned-patterns.json"

ZWNJ = "\u200c"
TAG_RE = re.compile(r"<[^>]+>")
ASCII_SEP = "\u066c"  # ٬ Arabic thousands separator
TAIL_PATTERNS = ["بهترین قیمت بازار", "برای مشتریان گرامی", "از فروشگاه آنلاین"]
# Words whose check is advisory (false-positive risk in live copy)
TAIL_PATTERNS += ["بهترین قیمت ۲۰۲۵", "بهترین قیمت ۲۰۲۶"]


def strip_tags(s: str) -> str:
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"</p>|</div>|</li>|</h[1-6]>", "\n", s, flags=re.I)
    return html_mod.unescape(TAG_RE.sub(" ", s))


def load_banned() -> dict:
    if not BANNED_PATH.exists():
        return {}
    return json.loads(BANNED_PATH.read_text(encoding="utf-8"))


def word_regex(word: str) -> re.Pattern:
    """Match `word` not glued to a letter or ZWNJ on either side."""
    left = r"(?<![\u0600-\u06FFA-Za-z\u200c])"
    right = r"(?![\u0600-\u06FFA-Za-z\u200c])"
    return re.compile(left + re.escape(word) + right)


def check(
    doc: str,
    name: str | None = None,
    title: str | None = None,
    meta: str | None = None,
    min_words: int = 70,
    max_words: int = 120,
    meta_min: int = 105,
    meta_max: int = 130,
) -> list[dict]:
    findings: list[dict] = []

    def add(severity: str, rule: str, message: str) -> None:
        findings.append({"severity": severity, "rule": rule, "message": message})

    # --- ZWNJ / chars -------------------------------------------------------
    cleaned = sanitize_fa.sanitize(doc)
    if cleaned != doc:
        changes = sum(1 for a, b in zip(doc, cleaned) if a != b) + abs(len(doc) - len(cleaned))
        add("error", "zwnj", f"Persian sanitizer would change the copy (~{changes} chars). Run sanitize_fa.py first.")
    if "ي" in doc or "ك" in doc:
        add("error", "arabic_chars", "Arabic ي/ك present; use Persian ی/ک.")
    if ASCII_SEP in doc:
        add("error", "digits_separator", "Arabic thousands separator ٬ found; use Latin comma ۱۵,۰۰۰.")

    # --- HTML structure -----------------------------------------------------
    h1s = [strip_tags(m).strip() for m in re.findall(r"<h1[^>]*>(.*?)</h1>", doc, flags=re.S | re.I)]
    if not h1s:
        add("error", "h1_missing", "No <h1> in description HTML.")
    elif len(h1s) > 1:
        add("error", "h1_multiple", f"{len(h1s)} <h1> tags found; exactly one allowed.")
    if name and h1s and h1s[0] != name.strip():
        add("error", "h1_mismatch", f"H1 is not byte-identical to product name.\n    H1  : {h1s[0]}\n    name: {name.strip()}")
    if re.search(r"<img\b", doc, flags=re.I):
        add("error", "inline_img", "<img> found in description HTML; images belong to the native gallery.")
    if not re.search(r"</h1>\s*<p\b", doc, flags=re.S | re.I):
        add("error", "intro_missing", "No <p> paragraph immediately after </h1> (mandatory intro).")
    if re.search(r"<h2\b", doc, flags=re.I):
        add("warn", "headings", "<h2> present; the default Digikala «معرفی» shape uses no headings (allowed only if requested).")
    if "سوالات متداول" in doc or "FAQ" in doc:
        add("warn", "faq", "FAQ block present; optional in this store's default copy style.")

    text = strip_tags(doc)
    words = [w for w in text.split() if w.strip()]
    if len(words) < min_words:
        add("warn", "word_count", f"{len(words)} words (<{min_words}); default Digikala shape is 70-110 words.")
    elif len(words) > max_words:
        add("warn", "word_count", f"{len(words)} words (>{max_words}); keep the default shape short unless long-form was requested.")

    # --- Banned patterns ----------------------------------------------------
    banned = load_banned()
    # Advisory: coined adjectives overlap everyday compounds («گوشی هوشمند»).
    strict_categories = {
        "promotional_puffery", "bureaucratic_passive",
        "second_person", "negative_sentences", "banned_openers", "negative_certification",
        "formulaic_openers", "philosophical_filler", "negative_parallelism",
        "rhetorical_questions", "vague_attribution", "formulaic_endings",
    }
    for cat in banned.get("banned_patterns", []):
        cname = cat.get("category", "")
        sev = "error" if cname in strict_categories else "warn"
        for word in cat.get("words", []):
            if not word:
                continue
            if word_regex(word).search(text):
                add(sev, f"banned:{cname}", f"Banned pattern found: «{word}»")

    # --- Meta description ---------------------------------------------------
    if meta is not None:
        mlen = len(meta)
        if mlen < meta_min or mlen > meta_max:
            add("error", "meta_length", f"Meta length {mlen} outside {meta_min}-{meta_max} chars.")
        if "تضمین اصالت" in meta:
            add("error", "meta_wording", "Use «ضمانت اصالت کالا», not «تضمین».")
        if "ضمانت اصالت کالا" not in meta:
            add("warn", "meta_pattern", "Meta lacks the standard store promise «ضمانت اصالت کالا».")
        if "<" in meta or ">" in meta or "</div>" in meta:
            add("error", "meta_markup", "Meta contains markup; it must be plain text.")
        if "خرید" not in meta:
            add("warn", "meta_pattern", "Meta does not start from the standard «خرید …» pattern.")
        for tail in TAIL_PATTERNS:
            if tail in meta:
                add("error", "meta_tail", f"Meta contains marketing tail «{tail}».")
        if name and name.strip() not in meta:
            add("warn", "meta_name", "Product name is not present verbatim in meta.")
        if "\n" in meta:
            add("error", "meta_newline", "Meta contains a newline.")

    # --- SEO title ----------------------------------------------------------
    if title is not None:
        tlen = len(title)
        if tlen > 55:
            add("error", "title_length", f"Title length {tlen} > 55 chars (mobile truncates).")
        elif tlen > 50:
            add("warn", "title_length", f"Title length {tlen}; target <=50 chars.")
        if not title.startswith("قیمت و خرید"):
            add("warn", "title_prefix", "Title should start with «قیمت و خرید».")
        if "+ قیمت" in title or "هوش استور" in title or "|" in title:
            add("error", "title_boilerplate", "Title contains store/boilerplate suffix; remove it.")
        if not re.search(r"[0-9]", title):
            add("warn", "title_digit", "Title has no ASCII digit (Rank Math titleHasNumber rejects Persian digits).")
        if not re.search(r"[A-Za-z]{2,}", title):
            add("warn", "title_latin", "Title has no Latin brand/model token (needed for English queries).")
        if re.search(r"[\u06F0-\u06F9]", title):
            add("warn", "title_persian_digits", "Title contains Persian digits; use ASCII digits [0-9].")

    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Validate Persian copy / SEO metadata.")
    ap.add_argument("file", nargs="?", help="HTML or text file; omit for stdin")
    ap.add_argument("--name", help="exact product name (compared against <h1>)")
    ap.add_argument("--title", help="SEO title (rank_math_title)")
    ap.add_argument("--meta", help="meta description")
    ap.add_argument("--meta-file", help="read meta description from a file instead of --meta")
    ap.add_argument("--min-words", type=int, default=70)
    ap.add_argument("--max-words", type=int, default=120)
    ap.add_argument("--meta-min", type=int, default=105)
    ap.add_argument("--meta-max", type=int, default=130)
    ap.add_argument("--json", action="store_true", help="emit JSON")
    args = ap.parse_args(argv)

    try:
        if args.file:
            doc = Path(args.file).expanduser().read_text(encoding="utf-8")
        else:
            doc = sys.stdin.read()
    except OSError as exc:
        print(f"error: cannot read input: {exc}", file=sys.stderr)
        return 2
    meta = args.meta
    if args.meta_file:
        meta = Path(args.meta_file).expanduser().read_text(encoding="utf-8").strip()

    findings = check(
        doc, name=args.name, title=args.title, meta=meta,
        min_words=args.min_words, max_words=args.max_words,
        meta_min=args.meta_min, meta_max=args.meta_max,
    )
    errors = [f for f in findings if f["severity"] == "error"]
    warns = [f for f in findings if f["severity"] == "warn"]

    if args.json:
        print(json.dumps({"ok": not errors, "errors": len(errors), "warnings": len(warns), "findings": findings}, ensure_ascii=False, indent=2))
    else:
        for f in findings:
            label = "ERROR" if f["severity"] == "error" else "warn "
            print(f"[{label}] {f['rule']}: {f['message']}")
        print(f"\n{len(errors)} error(s), {len(warns)} warning(s) — {'FAIL' if errors else 'PASS'}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
