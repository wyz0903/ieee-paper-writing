#!/usr/bin/env python3
"""Deterministic terminology-drift checker driven by project-writing-profile.md."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from _tex_utils import (
    FORMAT_CHOICES,
    UnsupportedFormatError,
    iter_document_lines,
    load_document_lines,
    rel_loc,
    strip_inline_math,
    strip_markdown_for_prose,
)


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


SKIP_ENVS = {"verbatim", "lstlisting", "minted", "thebibliography", "frontmatter"}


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


def check_terminology(
    tex_path: Path | None,
    profile_path: Path,
    *,
    text: str | None = None,
    fmt: str = "auto",
) -> tuple[list[Finding], int, str]:
    term_rules = parse_profile_terms(profile_path)
    lines, doc_format = load_document_lines(tex_path, text=text, fmt=fmt)
    if not term_rules:
        return [], 0, doc_format

    is_tex = doc_format == "tex"
    compiled = []
    for tr in term_rules:
        for bad in tr.forbidden:
            pat = re.compile(rf"(?<![A-Za-z0-9\-]){re.escape(bad)}(?![A-Za-z0-9\-])", re.IGNORECASE)
            compiled.append((pat, bad, tr.canonical, tr.concept))

    findings: list[Finding] = []
    skip_depth = 0

    for ln, env_stack, _ in iter_document_lines(lines, doc_format):
        code = ln.code
        if any(e in SKIP_ENVS for e in env_stack):
            continue
        if is_tex:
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
            cleaned = strip_inline_math(code)
            cleaned = re.sub(r"\\(?:label|ref|eqref|cite|includegraphics|url|href)\*?(?:\[[^\]]*\])?\{[^}]*\}", " ", cleaned)
        else:
            cleaned = strip_markdown_for_prose(code)

        fstr = rel_loc(ln.file)
        for pat, bad, canonical, concept in compiled:
            if pat.search(cleaned):
                findings.append(Finding(
                    "ERROR", "TERMINOLOGY_DRIFT", fstr, ln.line_no,
                    f"Forbidden synonym '{bad}' found ({concept}); use canonical term '{canonical}'.",
                    code.strip()[:100],
                ))

    return findings, len(term_rules), doc_format


def main() -> int:
    ap = argparse.ArgumentParser(description="Check LaTeX or general text documents for terminology drift using project profile.")
    ap.add_argument("--tex", "--input", dest="input_file", type=Path, default=None, help="Path to input file (.tex, .md, .txt, .docx, .odt, .html, .rtf) or '-' for stdin")
    ap.add_argument("--stdin", action="store_true", help="Read text from standard input")
    ap.add_argument("--format", dest="fmt", choices=FORMAT_CHOICES, default="auto", help="Override input format detection")
    ap.add_argument("--profile", type=Path, required=True, help="Path to project-writing-profile.md")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    args = ap.parse_args()

    if not args.profile.exists():
        print(f"Profile file missing: {args.profile}", file=sys.stderr)
        return 2

    use_stdin = args.stdin or args.input_file is None or str(args.input_file) == "-"
    raw_text: str | None = None
    in_path: Path | None = None
    if use_stdin:
        if sys.stdin.isatty() and args.input_file is None and not args.stdin:
            print("Input file missing (pass --tex/--input or --stdin).", file=sys.stderr)
            return 2
        raw_text = sys.stdin.read()
    else:
        in_path = args.input_file
        if not in_path.exists():
            print(f"Input file missing: {in_path}", file=sys.stderr)
            return 2

    try:
        findings, rule_count, doc_format = check_terminology(in_path, args.profile, text=raw_text, fmt=args.fmt)
    except UnsupportedFormatError as exc:
        if args.json:
            print(json.dumps({"tool": "check_terminology", "error": str(exc)}, ensure_ascii=False, indent=2))
        else:
            print(f"[check_terminology] ERROR: {exc}", file=sys.stderr)
        return 2

    label = "<stdin>" if in_path is None else str(in_path)
    if args.json:
        print(json.dumps({
            "tool": "check_terminology",
            "tex": label,
            "format": doc_format,
            "profile": str(args.profile),
            "term_rules_loaded": rule_count,
            "errors": len(findings),
            "warnings": 0,
            "findings": [asdict(f) for f in findings],
        }, ensure_ascii=False, indent=2))
    else:
        print(f"[check_terminology] {label} ({doc_format}): {rule_count} term rule(s) loaded, {len(findings)} ERROR(s)")
        for f in findings:
            print(f"  {f.severity:7s} [{f.rule}] {f.file}:{f.line} - {f.message}")
            if f.excerpt:
                print(f"          > {f.excerpt}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
