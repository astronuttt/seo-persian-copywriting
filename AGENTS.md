# AGENTS.md

This repository is an agent skill pack for SEO and Persian copywriting.

When a task involves Persian copywriting (product/category descriptions, meta descriptions,
SEO titles) or SEO for an Iranian store, **read `skills/seo-persian-copywriting/SKILL.md`
first** and follow its rules. Load only the reference files you need from
`skills/seo-persian-copywriting/references/`.

Mandatory for any published Persian text:

1. Run `python3 skills/seo-persian-copywriting/scripts/sanitize_fa.py --check <file>` —
   a clean result means **0 changes**.
2. Run `python3 skills/seo-persian-copywriting/scripts/check_copy.py <file> --name ... --title ... --meta ...`
   before delivering copy.
3. Never hand-write Persian prose when the task says to delegate writing to a Persian-writing
   model; your job is research, the prompt, and verification.
