#!/usr/bin/env python3
"""Safe mechanical micro-typography auto-fixer for IEEE LaTeX and BibTeX (--dry-run by default)."""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path

from _tex_utils import strip_comment

UNITS_RE = re.compile(
    r"(?<![A-Za-z\\])(\d+(?:\.\d+)?)\s+(s|ms|us|ns|Hz|kHz|MHz|GHz|mm|cm|m|km|m/s|rad/s|rad|deg|dB|V|mV|A|mA|W|mW|N|Nm|kg|g|min|h|fps|dpi)\b"
)
ORDINAL_HYPHEN_RE = re.compile(r"\b([ijkntm])-th\b")
ORDINAL_SUP_RE = re.compile(r"\$([ijkntm])\^\{?(?:\\text\{th\}|\\mathrm\{th\}|th)\}?\s*\$")
PLAIN_ET_AL_RE = re.compile(r"(?<!\\emph\{)(?<!\\textit\{)(?<!\\it\s)\bet\s+al\.")

SKIP_ENVS = {"verbatim", "lstlisting", "minted", "tikzpicture", "equation", "equation*", "align", "align*"}


def fix_tex_content(text: str, etal_style: str = "italic") -> tuple[str, list[str]]:
    lines = text.splitlines(keepends=True)
    changes: list[str] = []
    out_lines: list[str] = []

    has_doc = any(r"\begin{document}" in l for l in lines)
    in_doc = not has_doc
    env_stack: list[str] = []
    begin_re = re.compile(r"\\begin\{([^}]+)\}")
    end_re = re.compile(r"\\end\{([^}]+)\}")

    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i]
        newline = "\r\n" if raw.endswith("\r\n") else ("\n" if raw.endswith("\n") else "")
        body = raw[:-len(newline)] if newline else raw

        code = strip_comment(body)
        comment_part = body[len(code):]

        if not in_doc:
            if r"\begin{document}" in code:
                in_doc = True
            out_lines.append(raw)
            i += 1
            continue

        if r"\end{document}" in code:
            out_lines.append(raw)
            i += 1
            continue

        for m in begin_re.finditer(code):
            if m.group(1) != "document":
                env_stack.append(m.group(1))

        in_skip = any(e in SKIP_ENVS for e in env_stack)
        new_code = code

        if not in_skip:
            # 1. Units non-breaking space
            updated = UNITS_RE.sub(r"\1~\2", new_code)
            if updated != new_code:
                changes.append(f"L{i+1}: unit non-breaking space '~'")
                new_code = updated

            # 2. IEEE ordinals
            updated = ORDINAL_HYPHEN_RE.sub(r"$\1$th", new_code)
            updated = ORDINAL_SUP_RE.sub(r"$\1$th", updated)
            if updated != new_code:
                changes.append(f"L{i+1}: IEEE ordinal '$k$th'")
                new_code = updated

            # 3. Italic et al.
            if etal_style == "italic":
                updated = PLAIN_ET_AL_RE.sub(r"\\emph{et al.}", new_code)
                if updated != new_code:
                    changes.append(f"L{i+1}: italic '\\emph{{et al.}}'")
                    new_code = updated

        out_lines.append(new_code + comment_part + newline)

        # 4. Equation trailing blank-line fixes
        if r"\end{equation" in code and i + 1 < n:
            nxt_raw = lines[i + 1]
            nxt_code = strip_comment(nxt_raw).strip()
            if nxt_code == "" and i + 2 < n:
                after_code = strip_comment(lines[i + 2]).strip()
                if re.match(r"^(?:\\noindent\s*)?(where|with)\b", after_code):
                    changes.append(f"L{i+2}: removed blank line before lowercase '{after_code.split()[0]}'")
                    i += 2  # skip blank line
                    for m in end_re.finditer(code):
                        if m.group(1) in env_stack:
                            env_stack.remove(m.group(1))
                    continue
            elif nxt_code and not nxt_code.startswith("\\") and re.match(r"^[A-Z][a-z]", nxt_code):
                changes.append(f"L{i+2}: inserted blank line after \\end{{equation}} before uppercase sentence")
                out_lines.append(newline or "\n")

        for m in end_re.finditer(code):
            e = m.group(1)
            for idx in range(len(env_stack) - 1, -1, -1):
                if env_stack[idx] == e:
                    env_stack.pop(idx)
                    break
        i += 1

    return "".join(out_lines), changes


def fix_bib_content(text: str) -> tuple[str, list[str]]:
    """Rename 'doi' to 'xdoi' on published BibTeX entries that already have pages and are not Early Access."""
    changes: list[str] = []
    # Process entry by entry preserving exact formatting
    entry_re = re.compile(r"(@[A-Za-z]+\s*\{[^@]*)", re.DOTALL)

    def repl(match: re.Match) -> str:
        blk = match.group(1)
        low = blk.lower()
        if "early access" in low:
            return blk
        has_pages = re.search(r"^\s*pages\s*=", blk, re.M | re.I) is not None
        if not has_pages:
            return blk
        new_blk, cnt = re.subn(r"^(\s*)doi(\s*=)", r"\1xdoi\2", blk, flags=re.M | re.I)
        if cnt:
            km = re.match(r"@[A-Za-z]+\s*\{\s*([^,\s]+)", blk)
            key = km.group(1) if km else "entry"
            changes.append(f"bib:{key}: renamed 'doi' to 'xdoi'")
        return new_blk

    return entry_re.sub(repl, text), changes


def main() -> int:
    ap = argparse.ArgumentParser(description="Safely fix unambiguous IEEE micro-typography (dry-run by default).")
    ap.add_argument("--tex", type=Path, default=None, help="Path to .tex file")
    ap.add_argument("--bib", type=Path, default=None, help="Path to .bib file")
    ap.add_argument("--etal-style", choices=["italic", "roman"], default="italic")
    ap.add_argument("--apply", action="store_true", help="Write changes to disk (default is dry-run diff preview)")
    ap.add_argument("--json", action="store_true", help="Output JSON summary")
    args = ap.parse_args()

    if not args.tex and not args.bib:
        print("Provide at least --tex or --bib.", file=sys.stderr)
        return 2

    report = {"mode": "apply" if args.apply else "dry-run", "files": []}

    for kind, path in [("tex", args.tex), ("bib", args.bib)]:
        if not path:
            continue
        if not path.exists():
            print(f"File not found: {path}", file=sys.stderr)
            return 2
        orig = path.read_text(encoding="utf-8", errors="replace")
        fixed, chg = fix_tex_content(orig, etal_style=args.etal_style) if kind == "tex" else fix_bib_content(orig)
        diff = "".join(difflib.unified_diff(
            orig.splitlines(keepends=True),
            fixed.splitlines(keepends=True),
            fromfile=f"a/{path.name}",
            tofile=f"b/{path.name}",
            n=1,
        ))
        if args.apply and fixed != orig:
            path.write_text(fixed, encoding="utf-8")
        report["files"].append({
            "file": str(path),
            "changes_count": len(chg),
            "changes": chg,
            "diff": diff,
        })

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"[fix_ieee_micro] mode={report['mode']}")
        for item in report["files"]:
            print(f"  {item['file']}: {item['changes_count']} mechanical fix(es)")
            for c in item["changes"]:
                print(f"    - {c}")
            if item["diff"] and not args.apply:
                print(item["diff"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
