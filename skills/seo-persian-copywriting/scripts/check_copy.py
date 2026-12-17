#!/usr/bin/env python3
"""Validate Persian product/category copy and SEO metadata against the skill's hard rules.

Modes (--mode):
  product  (default) — Digikala «معرفی» short shape: 1 H1 == product name, intro <p>,
                       no <img>, 70-120 words, warns on H2/FAQ.
  category           — Buying guide HTML: <h2> + <p> intro, no <h1>, no <img>, >=400 words.
  cable              — Attributes-only SKU (cables/adapters/connectors): empty description,
                       validates meta/title/keyword/slug.
  longform           — Rank Math long-form mode: 1 H1 == product name, intro <p>, >=1 <h2>,
                       >=600 words, internal + external links.

Usage:
  python3 check_copy.py copy.html --name "نام محصول" --title "SEO title" --meta "Meta..."
  python3 check_copy.py copy.html --mode category --keyword "لپ‌تاپ استوک, لپ تاپ استوک" --title "..." --meta "..."
  python3 check_copy.py --mode cable --name "..." --title "..." --meta "..." < /dev/null

Exit code: 0 = no errors (warnings allowed), 1 = errors found, 2 = usage/file problem.
"""
from __future__ import annotations

import argparse
import html as html_mod
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
SKILL_ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import sanitize_fa  # noqa: E402

BANNED_PATH = SKILL_ROOT / "references" / "banned-patterns.json"

ZWNJ = "\u200c"
TAG_RE = re.compile(r"<[^>]+>")
ARABIC_SEP = "\u066c"  # ٬ Arabic thousands separator
ARABIC_DIGITS_RE = re.compile(r"[\u0660-\u0669]")
PERSIAN_TO_ASCII = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
TAIL_PATTERNS = [
    "بهترین قیمت بازار",
    "برای مشتریان گرامی",
    "از فروشگاه آنلاین",
    "بهترین قیمت ۲۰۲۵",
    "بهترین قیمت ۲۰۲۶",
]
SENTENCE_SPLIT_RE = re.compile(r"[.!؟?\n]+")
# Standalone ASCII number in Persian prose (not glued to Latin/punctuation and not part of a Latin model name like "AirPods 5" or "Gen 1").
STANDALONE_ASCII_NUM_RE = re.compile(
    r"(?<![A-Za-z0-9./:+-])(?<![A-Za-z]\s)[0-9]+(?:[.,][0-9]+)?(?![A-Za-z0-9./:+-])"
)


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
    """Match `word` not glued to a letter or ZWNJ on either side.

    Patterns containing `...` or `…` match up to 120 non-sentence-ending chars in between.
    """
    left = r"(?<![\u0600-\u06FFA-Za-z\u200c])"
    right = r"(?![\u0600-\u06FFA-Za-z\u200c])"
    parts = re.split(r"\s*(?:\.\.\.|…)\s*", word.strip())
    if len(parts) > 1:
        body = r"[^.!؟\n]{1,120}".join(re.escape(p) for p in parts if p)
    else:
        body = re.escape(word)
    return re.compile(left + body + right)


def _normalize_digits(s: str) -> str:
    return s.translate(PERSIAN_TO_ASCII).replace(",", "")


def check(
    doc: str,
    name: str | None = None,
    title: str | None = None,
    meta: str | None = None,
    mode: str = "product",
    store: str = "هوش استور",
    keyword: str | None = None,
    slug: str | None = None,
    min_words: int | None = None,
    max_words: int | None = None,
    meta_min: int = 105,
    meta_max: int = 130,
    max_sentence_words: int = 28,
) -> list[dict]:
    findings: list[dict] = []

    def add(severity: str, rule: str, message: str) -> None:
        findings.append({"severity": severity, "rule": rule, "message": message})

    if mode not in {"product", "category", "cable", "longform"}:
        add("error", "mode", f"Unknown mode {mode!r}; expected product, category, cable, or longform.")
        return findings

    # Default word bounds by mode
    if min_words is None:
        min_words = {"product": 70, "category": 400, "cable": 0, "longform": 600}[mode]
    if max_words is None:
        max_words = 120 if mode == "product" else None

    stripped_doc = doc.strip()

    # --- Cable (attributes-only) mode ---------------------------------------
    if mode == "cable":
        if stripped_doc:
            add("error", "cable_prose", "Cables/adapters/connectors must have an empty description (attributes only).")
    else:
        # --- ZWNJ / chars ---------------------------------------------------
        cleaned = sanitize_fa.sanitize(doc)
        if cleaned != doc:
            changes = sum(1 for a, b in zip(doc, cleaned) if a != b) + abs(len(doc) - len(cleaned))
            add("error", "zwnj", f"Persian sanitizer would change the copy (~{changes} chars). Run sanitize_fa.py first.")
        if "ي" in doc or "ك" in doc:
            add("error", "arabic_chars", "Arabic ي/ك present; use Persian ی/ک.")
        if ARABIC_DIGITS_RE.search(doc):
            add("error", "arabic_digits", "Arabic-Indic digits (٠-٩) found; use Persian digits (۰-۹).")
        if ARABIC_SEP in doc:
            add("error", "digits_separator", "Arabic thousands separator ٬ found; use Latin comma ۱۵,۰۰۰.")

        # --- HTML structure -------------------------------------------------
        h1s = [strip_tags(m).strip() for m in re.findall(r"<h1[^>]*>(.*?)</h1>", doc, flags=re.S | re.I)]
        h2s = [strip_tags(m).strip() for m in re.findall(r"<h2[^>]*>(.*?)</h2>", doc, flags=re.S | re.I)]
        ps = [strip_tags(m).strip() for m in re.findall(r"<p[^>]*>(.*?)</p>", doc, flags=re.S | re.I)]

        if re.search(r"<img\b", doc, flags=re.I):
            add("error", "inline_img", "<img> found in description HTML; images belong to the native gallery.")

        if mode in {"product", "longform"}:
            if not h1s:
                add("error", "h1_missing", "No <h1> in description HTML.")
            elif len(h1s) > 1:
                add("error", "h1_multiple", f"{len(h1s)} <h1> tags found; exactly one allowed.")
            if name and h1s and h1s[0] != name.strip():
                add("error", "h1_mismatch", f"H1 is not byte-identical to product name.\n    H1  : {h1s[0]}\n    name: {name.strip()}")
            if not re.search(r"</h1>\s*<p\b", doc, flags=re.S | re.I):
                add("error", "intro_missing", "No <p> paragraph immediately after </h1> (mandatory intro).")

        if mode == "product":
            if h2s:
                add("warn", "headings", "<h2> present; the default Digikala «معرفی» shape uses no headings (allowed only if requested).")
            if "سوالات متداول" in doc or "FAQ" in doc:
                add("warn", "faq", "FAQ block present; optional in this store's default copy style.")
        elif mode == "category":
            if h1s:
                add("error", "category_h1", "Category description must not contain <h1> (the theme renders the category H1); start with <h2>.")
            if not h2s:
                add("error", "h2_missing", "Category buying guide needs at least one <h2> heading.")
            if not ps:
                add("error", "intro_missing", "Category description needs an intro <p> paragraph.")
        elif mode == "longform":
            if not h2s:
                add("error", "h2_missing", "Long-form Rank Math copy needs at least one <h2> heading.")
            if not re.search(r"<a\b[^>]+href=", doc, flags=re.I):
                add("warn", "links_missing", "Long-form SEO copy should include internal parent-category and official external links.")

        # --- Word count, prose digits, sentence length ----------------------
        text = strip_tags(doc)
        words = [w for w in text.split() if w.strip()]
        if min_words and len(words) < min_words:
            add("warn", "word_count", f"{len(words)} words (<{min_words}); expected at least {min_words} for {mode} mode.")
        elif max_words is not None and len(words) > max_words:
            add("warn", "word_count", f"{len(words)} words (>{max_words}); keep {mode} mode concise unless long-form was requested.")

        # Check standalone ASCII digits in body prose (excluding <h1>, which mirrors product name)
        body_no_h1 = re.sub(r"<h1[^>]*>.*?</h1>", " ", doc, flags=re.S | re.I)
        body_text = strip_tags(body_no_h1)
        ascii_nums = STANDALONE_ASCII_NUM_RE.findall(body_text)
        if ascii_nums:
            sample = ", ".join(ascii_nums[:4])
            add("warn", "prose_ascii_digits", f"Standalone ASCII digits in Persian prose ({sample}); use Persian digits ۰-۹ (Latin only for model/standards).")

        for sent in SENTENCE_SPLIT_RE.split(body_text):
            sw = [w for w in sent.split() if w.strip()]
            if len(sw) > max_sentence_words:
                preview = " ".join(sw[:8]) + "…"
                add("warn", "sentence_length", f"Sentence has {len(sw)} words (>{max_sentence_words}): «{preview}»")

        # --- Banned patterns ------------------------------------------------
        banned = load_banned()
        strict_categories = {
            "promotional_puffery", "bureaucratic_passive",
            "second_person", "negative_sentences", "banned_openers", "negative_certification",
            "formulaic_openers", "philosophical_filler", "negative_parallelism",
            "rhetorical_questions", "vague_attribution", "formulaic_endings",
        }
        # In category/longform FAQ, questions may legitimately address buyers or contain FAQ phrasing;
        # still check strict patterns on the whole copy.
        for cat in banned.get("banned_patterns", []):
            cname = cat.get("category", "")
            sev = "error" if cname in strict_categories else "warn"
            for word in cat.get("words", []):
                if not word:
                    continue
                if word_regex(word).search(text):
                    add(sev, f"banned:{cname}", f"Banned pattern found: «{word}»")

        # --- Title-to-H1 / intro anchor check -------------------------------
        if title is not None and mode in {"product", "longform"}:
            anchor_zone = " ".join(h1s[:1] + ps[:1])
            anchor_norm = _normalize_digits(anchor_zone).lower()
            if anchor_norm:
                missing_tokens: list[str] = []
                for tok in re.findall(r"[A-Za-z]{2,}", title):
                    if tok.lower() not in anchor_norm:
                        missing_tokens.append(tok)
                for num in re.findall(r"\b\d+\b", title):
                    if num not in anchor_norm:
                        missing_tokens.append(num)
                if missing_tokens:
                    add(
                        "warn",
                        "title_unanchored",
                        f"Title token(s) missing from H1/first paragraph ({', '.join(missing_tokens)}); Google drops unanchored title tokens.",
                    )

        # --- Focus keyword checks against body ------------------------------
        if keyword:
            primary_kw = keyword.split(",")[0].strip()
            if primary_kw:
                intro_slice_len = max(120, int(len(text) * 0.15))
                if primary_kw.lower() not in text[:intro_slice_len].lower():
                    add("warn", "keyword_in_intro", f"Primary focus keyword «{primary_kw}» not found verbatim in opening section.")
                if mode in {"category", "longform"} and h2s:
                    if not any(primary_kw.lower() in h.lower() for h in h2s):
                        add("warn", "keyword_in_h2", f"Primary focus keyword «{primary_kw}» not found verbatim in any <h2>.")

    # --- Focus keyword general checks (apply in all modes) ------------------
    if keyword:
        primary_kw = keyword.split(",")[0].strip()
        if primary_kw:
            kw_words = primary_kw.split()
            if len(kw_words) > 4:
                add("warn", "keyword_length", f"Primary focus keyword has {len(kw_words)} words (target <=4 words + comma variants).")
            if title is not None and primary_kw.lower() not in title.lower():
                add("error", "keyword_in_title", f"Primary focus keyword «{primary_kw}» not found verbatim in SEO title.")
            if meta is not None and primary_kw.lower() not in meta.lower():
                add("warn", "keyword_in_meta", f"Primary focus keyword «{primary_kw}» not found verbatim in meta description.")

    # --- URL / Slug check ---------------------------------------------------
    if slug is not None:
        raw_slug = slug.strip()
        decoded = unquote(raw_slug)
        if raw_slug.startswith("http://") or raw_slug.startswith("https://"):
            if len(decoded) > 75:
                add("warn", "url_length", f"URL length {len(decoded)} > 75 chars.")
        else:
            clean_slug = decoded.strip("/")
            if len(clean_slug) > 44:
                add("warn", "slug_length", f"Slug length {len(clean_slug)} > 44 chars (total URL with /product/ exceeds 75 chars).")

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
        if ARABIC_SEP in meta:
            add("error", "meta_separator", "Arabic thousands separator ٬ found in meta; use Latin comma.")
        if sanitize_fa.sanitize(meta) != meta:
            add("error", "meta_zwnj", "Meta description has ZWNJ/Arabic-char issues; run sanitize_fa.py on it.")

    # --- SEO title ----------------------------------------------------------
    if title is not None:
        tlen = len(title)
        if tlen > 55:
            add("error", "title_length", f"Title length {tlen} > 55 chars (mobile truncates).")
        elif tlen > 50:
            add("warn", "title_length", f"Title length {tlen}; target <=50 chars.")
        if not title.startswith("قیمت و خرید"):
            add("warn", "title_prefix", "Title should start with «قیمت و خرید».")
        if "+ قیمت" in title or "|" in title or (store and store in title):
            add("error", "title_boilerplate", "Title contains store/boilerplate suffix; remove it.")
        if mode != "category" and not re.search(r"[0-9]", title):
            add("warn", "title_digit", "Title has no ASCII digit (Rank Math titleHasNumber rejects Persian digits).")
        if mode != "category" and not re.search(r"[A-Za-z]{2,}", title):
            add("warn", "title_latin", "Title has no Latin brand/model token (needed for English queries).")
        if re.search(r"[\u06F0-\u06F9\u0660-\u0669]", title):
            add("warn", "title_persian_digits", "Title contains non-ASCII digits; use ASCII digits [0-9].")

    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Validate Persian copy / SEO metadata.")
    ap.add_argument("file", nargs="?", help="HTML or text file; omit for stdin")
    ap.add_argument("--mode", choices=["product", "category", "cable", "longform"], default="product")
    ap.add_argument("--name", help="exact product name (compared against <h1>)")
    ap.add_argument("--title", help="SEO title (rank_math_title)")
    ap.add_argument("--meta", help="meta description")
    ap.add_argument("--meta-file", help="read meta description from a file instead of --meta")
    ap.add_argument("--keyword", help="focus keyword (comma-separated variants allowed)")
    ap.add_argument("--slug", help="product/category slug or full URL")
    ap.add_argument("--store", default="هوش استور", help="store name (checked for title boilerplate)")
    ap.add_argument("--min-words", type=int, default=None)
    ap.add_argument("--max-words", type=int, default=None)
    ap.add_argument("--meta-min", type=int, default=105)
    ap.add_argument("--meta-max", type=int, default=130)
    ap.add_argument("--json", action="store_true", help="emit JSON")
    args = ap.parse_args(argv)

    try:
        if args.file:
            doc = Path(args.file).expanduser().read_text(encoding="utf-8")
        elif args.mode == "cable" and sys.stdin.isatty():
            doc = ""
        else:
            doc = sys.stdin.read()
    except OSError as exc:
        print(f"error: cannot read input: {exc}", file=sys.stderr)
        return 2
    meta = args.meta
    if args.meta_file:
        meta = Path(args.meta_file).expanduser().read_text(encoding="utf-8").strip()

    findings = check(
        doc,
        name=args.name,
        title=args.title,
        meta=meta,
        mode=args.mode,
        store=args.store,
        keyword=args.keyword,
        slug=args.slug,
        min_words=args.min_words,
        max_words=args.max_words,
        meta_min=args.meta_min,
        meta_max=args.meta_max,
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
