#!/usr/bin/env python3
"""Deterministic checker for tables, figures, float ordering, and algorithms in LaTeX and general documents."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path

from _tex_utils import (
    FORMAT_CHOICES,
    UnsupportedFormatError,
    iter_document_lines,
    load_document_lines,
    rel_loc,
)


@dataclass
class Finding:
    severity: str  # ERROR | WARNING
    rule: str
    file: str
    line: int
    message: str
    excerpt: str = ""


LABEL_RE = re.compile(r"\\label\{([^}]+)\}")
REF_RE = re.compile(r"\\(?:ref|autoref|Cref|cref)\{([^}]+)\}")
NUM_DEC_RE = re.compile(r"^(?:\\textbf\{|\\underline\{|\*\*|__)?\s*-?\d+\.(\d+)\s*(?:\}|\*\*|__)?(?:~?[a-zA-Z%]+)?$")


def check_tables_and_figures(
    tex_path: Path | None,
    *,
    text: str | None = None,
    fmt: str = "auto",
) -> tuple[list[Finding], str]:
    lines, doc_format = load_document_lines(tex_path, text=text, fmt=fmt)
    is_tex = doc_format == "tex"
    stream = list(iter_document_lines(lines, doc_format))
    findings: list[Finding] = []

    if not is_tex:
        # Check decimal precision consistency per column for Markdown / DOCX / ODT / HTML pipe tables
        cur_rows: list[tuple[str, int, str]] = []

        def analyze_pipe_table(rows: list[tuple[str, int, str]]):
            if not rows:
                return
            col_decimals: dict[int, set[int]] = defaultdict(set)
            col_first_loc: dict[int, tuple[str, int]] = {}
            data_row_idx = 0
            for rf, rl, rc in rows:
                cells = [c.strip() for c in rc.strip().strip("|").split("|")]
                if all(set(c.replace(" ", "")) <= {"-", ":"} for c in cells if c):
                    continue
                if data_row_idx > 0:
                    for ci, cell in enumerate(cells):
                        m = NUM_DEC_RE.match(cell)
                        if m:
                            col_decimals[ci].add(len(m.group(1)))
                            col_first_loc.setdefault(ci, (rf, rl))
                data_row_idx += 1
            for ci, decs in sorted(col_decimals.items()):
                if len(decs) > 1:
                    rf, rl = col_first_loc[ci]
                    findings.append(Finding(
                        "ERROR", "TABLE_DECIMAL_INCONSISTENCY", rf, rl,
                        f"Inconsistent decimal places {sorted(decs)} in table column {ci+1}; unify precision per column.",
                        "",
                    ))

        for ln, env_stack, _ in stream:
            if "tabular" in env_stack:
                cur_rows.append((rel_loc(ln.file), ln.line_no, ln.code))
            elif cur_rows:
                analyze_pipe_table(cur_rows)
                cur_rows = []
        if cur_rows:
            analyze_pipe_table(cur_rows)
        return findings, doc_format

    # 1. Track figure and table label definition order vs first citation order
    fig_defs: list[tuple[str, str, int]] = []
    tab_defs: list[tuple[str, str, int]] = []
    fig_refs: list[str] = []
    tab_refs: list[str] = []
    all_refs_order: list[str] = []

    # Collect environments for detailed inspection
    cur_tabular: list[tuple[str, int, str]] = []
    cur_tabular_spec = ""
    cur_algo: list[tuple[str, int, str]] = []
    in_tab_env = False
    in_algo_env = False

    def analyze_tabular(rows: list[tuple[str, int, str]], spec: str):
        if not rows:
            return
        f0, l0, _ = rows[0]
        joined = "\n".join(r[2] for r in rows)
        # Double horizontal rules
        for rf, rl, rc in rows:
            if r"\hline\hline" in rc.replace(" ", ""):
                findings.append(Finding(
                    "WARNING", "TABLE_DOUBLE_RULE", rf, rl,
                    "Prefer single-rule IEEE three-line table over double '\\hline\\hline' for result tables.",
                    rc.strip()[:90],
                ))

        # Parse data rows (ignore header rules/multicolumn header lines)
        col_decimals: dict[int, set[int]] = defaultdict(set)
        col_first_loc: dict[int, tuple[str, int]] = {}
        data_row_idx = 0

        for rf, rl, rc in rows:
            s = rc.strip()
            if not s or s.startswith(("\\toprule", "\\midrule", "\\bottomrule", "\\hline", "\\cline", "\\cmidrule")):
                continue
            if "&" not in s:
                continue
            # Strip trailing \\
            s_clean = re.sub(r"\\\\.*$", "", s).strip()
            cells = [c.strip() for c in s_clean.split("&")]

            # Skip obvious header row (row 0 or contains \multicolumn)
            if data_row_idx > 0 and r"\multicolumn" not in s:
                for ci, cell in enumerate(cells):
                    m = NUM_DEC_RE.match(cell)
                    if m:
                        col_decimals[ci].add(len(m.group(1)))
                        col_first_loc.setdefault(ci, (rf, rl))
            data_row_idx += 1

        # Flag decimal precision inconsistency within any numeric column
        for ci, decs in sorted(col_decimals.items()):
            if len(decs) > 1:
                rf, rl = col_first_loc[ci]
                findings.append(Finding(
                    "ERROR", "TABLE_DECIMAL_INCONSISTENCY", rf, rl,
                    f"Inconsistent decimal places {sorted(decs)} in table column {ci+1}; unify precision per column.",
                    "",
                ))

    def analyze_algorithm(rows: list[tuple[str, int, str]]):
        if not rows:
            return
        for rf, rl, rc in rows:
            if re.search(r"\b[Ee]quations?\b", rc):
                findings.append(Finding(
                    "WARNING", "ALGO_EQ_REF_STYLE", rf, rl,
                    "Use IEEE 'Eq.' / 'Eqs.' instead of 'Equation(s)' inside algorithm pseudocode.",
                    rc.strip()[:90],
                ))
            if re.search(r"\\(?:REQUIRE|ENSURE|Require|Ensure)\b", rc) and len(rc.strip()) > 110:
                findings.append(Finding(
                    "WARNING", "ALGO_VERBOSE_IO", rf, rl,
                    "Keep algorithm Input:/Output: lines compact (core symbols only, ideally one line).",
                    rc.strip()[:100],
                ))

    for ln, env_stack, sec in stream:
        code = ln.code
        fstr = rel_loc(ln.file)

        # Record labels inside figure/table floats
        in_fig = "figure" in env_stack or "figure*" in env_stack
        in_tab = "table" in env_stack or "table*" in env_stack
        for m in LABEL_RE.finditer(code):
            lbl = m.group(1).strip()
            if in_fig:
                fig_defs.append((lbl, fstr, ln.line_no))
            elif in_tab:
                tab_defs.append((lbl, fstr, ln.line_no))

        # Record references outside captions/tables
        for m in REF_RE.finditer(code):
            for key in m.group(1).split(","):
                k = key.strip()
                if k and k not in all_refs_order:
                    all_refs_order.append(k)

        # Collect tabular blocks
        mtab = re.search(r"\\begin\{tabular\*?\}(?:\{[^}]*\})?\{([^}]*)\}", code)
        if mtab:
            in_tab_env = True
            cur_tabular = []
            cur_tabular_spec = mtab.group(1)
            continue
        if in_tab_env:
            if r"\end{tabular" in code:
                analyze_tabular(cur_tabular, cur_tabular_spec)
                in_tab_env = False
                cur_tabular = []
            else:
                cur_tabular.append((fstr, ln.line_no, code))

        # Collect algorithm blocks
        if r"\begin{algorithm" in code:
            in_algo_env = True
            cur_algo = []
        elif in_algo_env:
            if r"\end{algorithm" in code and r"\end{algorithmic}" not in code:
                analyze_algorithm(cur_algo)
                in_algo_env = False
                cur_algo = []
            else:
                cur_algo.append((fstr, ln.line_no, code))

    # Compare float definition order vs first citation order
    fig_def_keys = [x[0] for x in fig_defs]
    tab_def_keys = [x[0] for x in tab_defs]
    fig_refs = [k for k in all_refs_order if k in fig_def_keys]
    tab_refs = [k for k in all_refs_order if k in tab_def_keys]

    def check_order(kind: str, defs: list[tuple[str, str, int]], refs: list[str]):
        cited_defs = [x for x in defs if x[0] in refs]
        def_order = [x[0] for x in cited_defs]
        if def_order != refs:
            f0, l0 = (cited_defs[0][1], cited_defs[0][2]) if cited_defs else (rel_loc(tex_path), 1)
            findings.append(Finding(
                "ERROR", "FLOAT_ORDER_MISMATCH", f0, l0,
                f"{kind} appearance order {def_order} does not match first citation order {refs}.",
                "",
            ))
        uncited = [x for x in defs if x[0] not in refs]
        for lbl, f, l in uncited:
            findings.append(Finding(
                "WARNING", "UNCITED_FLOAT", f, l,
                f"{kind} '\\label{{{lbl}}}' is never referenced in the manuscript.",
                "",
            ))

    check_order("Figure", fig_defs, fig_refs)
    check_order("Table", tab_defs, tab_refs)

    return findings, doc_format


def main() -> int:
    ap = argparse.ArgumentParser(description="Check tables, figures, float ordering, and algorithms (LaTeX, Markdown, DOCX, ODT, HTML).")
    ap.add_argument("input_file", nargs="?", type=Path, default=None, help="Path to input file or '-' for stdin")
    ap.add_argument("--stdin", action="store_true", help="Read text from standard input")
    ap.add_argument("--format", dest="fmt", choices=FORMAT_CHOICES, default="auto", help="Override input format detection")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero on warnings too")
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
        findings, doc_format = check_tables_and_figures(in_path, text=raw_text, fmt=args.fmt)
    except UnsupportedFormatError as exc:
        if args.json:
            print(json.dumps({"tool": "check_tables_and_figures", "error": str(exc)}, ensure_ascii=False, indent=2))
        else:
            print(f"[check_tables_and_figures] ERROR: {exc}", file=sys.stderr)
        return 2

    errs = [f for f in findings if f.severity == "ERROR"]
    warns = [f for f in findings if f.severity == "WARNING"]
    label = "<stdin>" if in_path is None else str(in_path)

    if args.json:
        print(json.dumps({
            "tool": "check_tables_and_figures",
            "file": label,
            "format": doc_format,
            "errors": len(errs),
            "warnings": len(warns),
            "findings": [asdict(f) for f in findings],
        }, ensure_ascii=False, indent=2))
    else:
        print(f"[check_tables_and_figures] {label} ({doc_format}): {len(errs)} ERROR(s), {len(warns)} WARNING(s)")
        for f in findings:
            print(f"  {f.severity:7s} [{f.rule}] {f.file}:{f.line} - {f.message}")
            if f.excerpt:
                print(f"          > {f.excerpt}")

    if errs or (args.strict and warns):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
