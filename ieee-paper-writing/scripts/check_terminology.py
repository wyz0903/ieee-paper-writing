#!/usr/bin/env python3
"""Deterministic terminology-drift checker driven by project-writing-profile.md."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from _tex_utils import iter_body_lines, load_tex_lines, rel_loc, strip_inline_math


@dataclass
class TermRule:
    concept: str
    canonical: str
    acronym: str
    forbidden: list[str]


@dataclass
class Finding:
    severity: str
    rule: str
    file: str
    line: int
    message: str
    excerpt: str = ""


SKIP_ENVS = {"verbatim", "lstlisting", "minted", "thebibliography"}


def parse_profile_terms(profile_path: Path) -> list[TermRule]:
    """Parse Markdown table under 'Canonical Terminology' in project-writing-profile.md."""
    text = profile_path.read_text(encoding="utf-8", errors="replace")
    rules: list[TermRule] = []
    in_table = False

    for raw in text.splitlines():
        s = raw.strip()
        if not s.startswith("|"):
            if in_table:
                in_table = False
            continue
        cells = [c.strip().strip("`") for c in s.strip("|").split("|")]
        if len(cells) < 4:
            continue
        # Detect header row
        if "canonical" in cells[1].lower() and "forbidden" in cells[3].lower():
            in_table = True
            continue
        if in_table:
            if all(set(c.replace(" ", "")) <= {"-", ":"} for c in cells if c):
                continue
            concept, canonical, acronym, forb_str = cells[0], cells[1], cells[2], cells[3]
            if not canonical or forb_str.lower() in ("", "none", "n/a", "-"):
                continue
            forbidden = [x.strip().strip("`'\"") for x in re.split(r"[,;/]", forb_str) if x.strip()]
            if forbidden:
                rules.append(TermRule(concept=concept, canonical=canonical, acronym=acronym, forbidden=forbidden))
    return rules


def check_terminology(tex_path: Path, profile_path: Path) -> tuple[list[Finding], int]:
    term_rules = parse_profile_terms(profile_path)
    if not term_rules:
        return [], 0

    compiled = []
    for tr in term_rules:
        for bad in tr.forbidden:
            pat = re.compile(rf"(?<![A-Za-z0-9\-]){re.escape(bad)}(?![A-Za-z0-9\-])", re.IGNORECASE)
            compiled.append((pat, bad, tr.canonical, tr.concept))

    lines = load_tex_lines(tex_path)
    findings: list[Finding] = []
    skip_depth = 0

    for ln, env_stack, _ in iter_body_lines(lines):
        code = ln.code
        if any(e in SKIP_ENVS for e in env_stack):
            continue
        if skip_depth > 0:
            for ch in code:
                if ch == "{":
                    skip_depth += 1
                elif ch == "}":
                    skip_depth = max(0, skip_depth - 1)
            continue
        if re.match(r"^\s*\\(?:author|thanks|markboth)\s*(?:\[[^\]]*\])?\s*\{", code):
            for ch in code:
                if ch == "{":
                    skip_depth += 1
                elif ch == "}":
                    skip_depth = max(0, skip_depth - 1)
            continue

        # Strip labels/cites/refs/math so keys like \cite{path_following} do not false-trigger
        cleaned = strip_inline_math(code)
        cleaned = re.sub(r"\\(?:label|ref|eqref|cite|includegraphics|url|href)\*?(?:\[[^\]]*\])?\{[^}]*\}", " ", cleaned)
        fstr = rel_loc(ln.file)
        for pat, bad, canonical, concept in compiled:
            if pat.search(cleaned):
                findings.append(Finding(
                    "ERROR", "TERMINOLOGY_DRIFT", fstr, ln.line_no,
                    f"Forbidden synonym '{bad}' found ({concept}); use canonical term '{canonical}'.",
                    code.strip()[:100],
                ))

    return findings, len(term_rules)


def main() -> int:
    ap = argparse.ArgumentParser(description="Check IEEE LaTeX manuscript for terminology drift using project profile.")
    ap.add_argument("--tex", type=Path, required=True, help="Path to main .tex file")
    ap.add_argument("--profile", type=Path, required=True, help="Path to project-writing-profile.md")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    args = ap.parse_args()

    if not args.tex.exists() or not args.profile.exists():
        print("Input file missing.", file=sys.stderr)
        return 2

    findings, rule_count = check_terminology(args.tex, args.profile)
    if args.json:
        print(json.dumps({
            "tool": "check_terminology",
            "tex": str(args.tex),
            "profile": str(args.profile),
            "term_rules_loaded": rule_count,
            "errors": len(findings),
            "warnings": 0,
            "findings": [asdict(f) for f in findings],
        }, ensure_ascii=False, indent=2))
    else:
        print(f"[check_terminology] {args.tex}: {rule_count} term rule(s) loaded, {len(findings)} ERROR(s)")
        for f in findings:
            print(f"  {f.severity:7s} [{f.rule}] {f.file}:{f.line} - {f.message}")
            if f.excerpt:
                print(f"          > {f.excerpt}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
