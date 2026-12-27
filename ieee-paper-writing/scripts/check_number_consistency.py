#!/usr/bin/env python3
"""Cross-audit numeric values reported in prose against values present in LaTeX or extracted tables."""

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
class Finding:
    severity: str
    rule: str
    file: str
    line: int
    message: str
    excerpt: str = ""


SKIP_PROSE_ENVS = {
    "equation", "equation*", "align", "align*", "gather", "gather*", "tabular", "tabularx",
    "algorithm", "algorithmic", "verbatim", "lstlisting", "thebibliography", "frontmatter", "heading",
}
# Match percentage numbers (e.g. 92.35\% or 92.35%) or decimal values with >=2 decimals (likely metric results)
PROSE_METRIC_RE = re.compile(r"(?<![A-Za-z0-9_.\\])(\d+\.\d+)\s*(?:\\?%|~?(?:mm|cm|m|ms|s|dB|deg|rad)\b)")
TABLE_NUM_RE = re.compile(r"(?<![A-Za-z0-9_.])(-?\d+\.\d+)(?![A-Za-z0-9_.])")


def check_number_consistency(
    tex_path: Path | None,
    *,
    text: str | None = None,
    fmt: str = "auto",
) -> tuple[list[Finding], dict, str]:
    lines, doc_format = load_document_lines(tex_path, text=text, fmt=fmt)
    is_tex = doc_format == "tex"
    stream = list(iter_document_lines(lines, doc_format))

    # 1. Extract all decimal numbers from all tabular environments (LaTeX tabular or Markdown/extracted pipe tables)
    exact_table_nums: set[str] = set()
    table_floats: list[float] = []
    col_deltas: set[float] = set()

    in_tab = False
    tab_cols: dict[int, list[float]] = {}

    def flush_table():
        for vals in tab_cols.values():
            for i in range(len(vals)):
                for j in range(i + 1, len(vals)):
                    col_deltas.add(round(abs(vals[i] - vals[j]), 4))
        tab_cols.clear()

    if is_tex:
        for ln, env_stack, _ in stream:
            code = ln.code
            if re.search(r"\\begin\{tabular\*?\}", code):
                in_tab = True
                tab_cols.clear()
                continue
            if in_tab:
                if r"\end{tabular" in code:
                    flush_table()
                    in_tab = False
                    continue
                if "&" in code:
                    cells = re.sub(r"\\\\.*$", "", code).split("&")
                    for ci, cell in enumerate(cells):
                        for m in TABLE_NUM_RE.finditer(cell):
                            num_s = m.group(1).lstrip("-")
                            exact_table_nums.add(num_s)
                            val = abs(float(num_s))
                            table_floats.append(val)
                            tab_cols.setdefault(ci, []).append(val)
    else:
        for ln, env_stack, _ in stream:
            if "tabular" in env_stack:
                in_tab = True
                cells = [c.strip() for c in ln.code.strip().strip("|").split("|")]
                if all(set(c.replace(" ", "")) <= {"-", ":"} for c in cells if c):
                    continue
                for ci, cell in enumerate(cells):
                    for m in TABLE_NUM_RE.finditer(cell):
                        num_s = m.group(1).lstrip("-")
                        exact_table_nums.add(num_s)
                        val = abs(float(num_s))
                        table_floats.append(val)
                        tab_cols.setdefault(ci, []).append(val)
            elif in_tab:
                flush_table()
                in_tab = False
        if in_tab:
            flush_table()

    findings: list[Finding] = []
    if not exact_table_nums:
        return findings, {"table_numbers_indexed": 0, "prose_numbers_checked": 0}, doc_format

    checked = 0
    # 2. Audit result-bearing sections (Abstract, Experiments/Results, Conclusion)
    for ln, env_stack, sec in stream:
        code = ln.code
        if any(e in SKIP_PROSE_ENVS for e in env_stack):
            continue
        in_abstract = "abstract" in env_stack
        sec_l = sec.lower()
        is_result_sec = in_abstract or any(k in sec_l for k in ("experiment", "result", "evaluat", "ablation", "compar", "conclu"))
        if not is_result_sec:
            continue
        if is_tex and (r"\caption" in code or code.strip().startswith(("\\section", "\\subsection", "\\label"))):
            continue

        # Ignore setup-only lines clearly defining hardware/hyperparameter specs (Hz, learning rate, batch, speed limits)
        if re.search(r"\b(?:learning\s+rate|batch\s+size|sampling|frequency|limit|bound|horizon|velocity|speed|dimension|weight|radius|diameter)\b", code, re.I):
            continue

        prose = strip_inline_math(code) if is_tex else strip_markdown_for_prose(code)
        fstr = rel_loc(ln.file)
        for m in PROSE_METRIC_RE.finditer(prose):
            num_s = m.group(1)
            val = float(num_s)
            checked += 1
            if num_s in exact_table_nums:
                continue
            if any(abs(val - d) < 0.015 for d in col_deltas):
                continue
            close_match = next((ts for ts in exact_table_nums if abs(float(ts) - val) < 0.051 and ts != num_s), None)
            if close_match:
                findings.append(Finding(
                    "WARNING", "ROUNDING_MISMATCH", fstr, ln.line_no,
                    f"Prose value '{num_s}' differs slightly from table value '{close_match}'; verify precision alignment.",
                    code.strip()[:100],
                ))
            else:
                findings.append(Finding(
                    "WARNING", "UNMATCHED_PROSE_NUMBER", fstr, ln.line_no,
                    f"Result value '{m.group(0).strip()}' in prose does not match any indexed table entry (or column delta); verify text-table consistency.",
                    code.strip()[:100],
                ))

    return findings, {"table_numbers_indexed": len(exact_table_nums), "prose_numbers_checked": checked}, doc_format


def main() -> int:
    ap = argparse.ArgumentParser(description="Cross-audit numeric results in prose against tables (LaTeX, Markdown, DOCX, ODT, HTML).")
    ap.add_argument("input_file", nargs="?", type=Path, default=None, help="Path to input file or '-' for stdin")
    ap.add_argument("--stdin", action="store_true", help="Read text from standard input")
    ap.add_argument("--format", dest="fmt", choices=FORMAT_CHOICES, default="auto", help="Override input format detection")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero on warnings")
    args = ap.parse_args()

    use_stdin = args.stdin or args.input_file is None or str(args.input_file) == "-"
    raw_text: str | None = None
    in_path: Path | None = None
    if use_stdin:
        if sys.stdin.isatty() and args.input_file is None and not args.stdin:
            print("No input file specified (pass a file path or --stdin).", file=sys.stderr)
            return 2
        raw_text = sys.stdin.read()
    else:
        in_path = args.input_file
        if not in_path.exists():
            print(f"File not found: {in_path}", file=sys.stderr)
            return 2

    try:
        findings, stats, doc_format = check_number_consistency(in_path, text=raw_text, fmt=args.fmt)
    except UnsupportedFormatError as exc:
        if args.json:
            print(json.dumps({"tool": "check_number_consistency", "error": str(exc)}, ensure_ascii=False, indent=2))
        else:
            print(f"[check_number_consistency] ERROR: {exc}", file=sys.stderr)
        return 2

    label = "<stdin>" if in_path is None else str(in_path)
    if args.json:
        print(json.dumps({
            "tool": "check_number_consistency",
            "file": label,
            "format": doc_format,
            "stats": stats,
            "errors": 0,
            "warnings": len(findings),
            "findings": [asdict(f) for f in findings],
        }, ensure_ascii=False, indent=2))
    else:
        print(f"[check_number_consistency] {label} ({doc_format}): {stats['table_numbers_indexed']} table vals, {stats['prose_numbers_checked']} prose vals checked, {len(findings)} WARNING(s)")
        for f in findings:
            print(f"  {f.severity:7s} [{f.rule}] {f.file}:{f.line} - {f.message}")
            if f.excerpt:
                print(f"          > {f.excerpt}")

    return 1 if (args.strict and findings) else 0


if __name__ == "__main__":
    sys.exit(main())
