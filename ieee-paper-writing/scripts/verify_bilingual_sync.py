#!/usr/bin/env python3
"""Verify structural parity between authoritative English .tex and Chinese Markdown mirror."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from _tex_utils import iter_body_lines, load_tex_lines


def analyze_tex(tex_path: Path) -> dict:
    lines = load_tex_lines(tex_path)
    sec_re = re.compile(r"\\section\*?\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}")
    sub_re = re.compile(r"\\subsection\*?\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}")

    sections: list[str] = []
    subsections: list[str] = []
    eq_count = 0
    fig_count = 0
    tab_count = 0
    algo_count = 0

    for ln, _, _ in iter_body_lines(lines):
        c = ln.code
        ms = sec_re.search(c)
        if ms:
            sections.append(ms.group(1).strip())
        msub = sub_re.search(c)
        if msub:
            subsections.append(msub.group(1).strip())
        if re.search(r"\\begin\{equation\}", c):
            eq_count += 1
        if re.search(r"\\begin\{figure\*?\}", c):
            fig_count += 1
        if re.search(r"\\begin\{table\*?\}", c):
            tab_count += 1
        if re.search(r"\\begin\{algorithm\*?\}", c):
            algo_count += 1

    return {
        "sections": sections,
        "subsections": subsections,
        "section_count": len(sections),
        "subsection_count": len(subsections),
        "numbered_equations": eq_count,
        "figures": fig_count,
        "tables": tab_count,
        "algorithms": algo_count,
    }


def analyze_zh_md(md_path: Path) -> dict:
    text = md_path.read_text(encoding="utf-8", errors="replace")
    sections: list[str] = []
    subsections: list[str] = []
    in_code = False

    for line in text.splitlines():
        s = line.strip()
        if s.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if s.startswith("## ") and not any(k in s for k in ("摘要", "Abstract", "关键词", "Keywords", "参考文献", "References", "基金资助", "致谢", "Acknowledgment")):
            sections.append(s[3:].strip())
        elif s.startswith("### "):
            subsections.append(s[4:].strip())

    # Count numbered equations (\tag{n} or $$ blocks)
    tags = re.findall(r"\\tag\{(\d+)\}", text)
    display_blocks = re.findall(r"\$\$.*?\$\$", text, re.DOTALL)
    eq_count = len(set(tags)) if tags else len(display_blocks)

    # Count distinct figure / table / algorithm numbers referenced as captions/headers/blockquotes
    figs = set(re.findall(r"(?:^|\n)\s*(?:>\s*)?(?:\*\*|!\[|###?\s*)?\s*(?:图|Fig\.)\s*(\d+)", text))
    tabs = set(re.findall(r"(?:^|\n)\s*(?:>\s*)?(?:\*\*|###?\s*)?\s*(?:表|Table)\s*([IVX]+|\d+)", text))
    algos = set(re.findall(r"(?:^|\n)\s*(?:>\s*)?(?:\*\*|###?\s*)?\s*(?:算法|Algorithm)\s*(\d+)", text))

    return {
        "sections": sections,
        "subsections": subsections,
        "section_count": len(sections),
        "subsection_count": len(subsections),
        "numbered_equations": eq_count,
        "figures": len(figs),
        "tables": len(tabs),
        "algorithms": len(algos),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify structural sync between English .tex and Chinese .md mirror.")
    ap.add_argument("--tex", type=Path, required=True, help="Path to English main .tex")
    ap.add_argument("--zh", type=Path, required=True, help="Path to Chinese Markdown mirror")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    args = ap.parse_args()

    if not args.tex.exists() or not args.zh.exists():
        print("Input file missing.", file=sys.stderr)
        return 2

    en = analyze_tex(args.tex)
    zh = analyze_zh_md(args.zh)

    mismatches = []
    for k in ["section_count", "subsection_count", "numbered_equations", "figures", "tables", "algorithms"]:
        if en[k] != zh[k]:
            mismatches.append({"metric": k, "en_tex": en[k], "zh_md": zh[k]})

    if args.json:
        print(json.dumps({
            "tool": "verify_bilingual_sync",
            "tex": str(args.tex),
            "zh": str(args.zh),
            "in_sync": len(mismatches) == 0,
            "mismatches": mismatches,
            "en": en,
            "zh_summary": zh,
        }, ensure_ascii=False, indent=2))
    else:
        status = "IN SYNC" if not mismatches else f"{len(mismatches)} MISMATCH(ES)"
        print(f"[verify_bilingual_sync] {status}")
        for k in ["section_count", "subsection_count", "numbered_equations", "figures", "tables", "algorithms"]:
            mark = "OK" if en[k] == zh[k] else "DIFF"
            print(f"  {mark:4s} {k:20s}: EN={en[k]} | ZH={zh[k]}")

    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
