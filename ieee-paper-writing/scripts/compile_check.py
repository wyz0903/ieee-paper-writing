#!/usr/bin/env python3
"""Compile LaTeX manuscript and audit log for 0 Error / 0 Warning / 0 Overfull hbox."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def run_cmd(cmd: list[str], cwd: Path) -> tuple[int, str]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, proc.stdout


def parse_log(log_path: Path, blg_path: Path | None, overfull_pt_threshold: float = 0.0) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    undefined: list[str] = []
    overfull: list[str] = []
    bib_issues: list[str] = []

    if log_path.exists():
        lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
        for i, line in enumerate(lines):
            if line.startswith("!") or re.match(r"^.+:\d+:\s", line):
                errors.append(line.strip())
            elif "LaTeX Warning:" in line or "Package " in line and "Warning:" in line:
                warnings.append(line.strip())
                if "undefined" in line.lower() or "multiply defined" in line.lower():
                    undefined.append(line.strip())
            elif line.startswith("Overfull \\hbox"):
                m = re.search(r"\(([0-9.]+)pt too wide\)", line)
                pt = float(m.group(1)) if m else 999.0
                if pt > overfull_pt_threshold:
                    overfull.append(line.strip())

    if blg_path and blg_path.exists():
        for line in blg_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith(("Warning--", "I found no ", "This is BibTeX")) and not line.startswith("This is BibTeX"):
                bib_issues.append(line.strip())
            elif "error message" in line.lower():
                bib_issues.append(line.strip())

    return {
        "errors": errors,
        "warnings": warnings,
        "undefined": undefined,
        "overfull_hbox": overfull,
        "bibtex_issues": bib_issues,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Compile IEEE LaTeX manuscript and check log cleanliness.")
    ap.add_argument("tex_file", type=Path, help="Path to main .tex file")
    ap.add_argument("--fast", action="store_true", help="Single pdflatex pass (skip bibtex)")
    ap.add_argument("--engine", choices=["pdflatex", "xelatex", "lualatex"], default="pdflatex")
    ap.add_argument("--overfull-threshold", type=float, default=0.0, help="Ignore Overfull hbox <= N pt")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero on any Warning or Overfull hbox")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    args = ap.parse_args()

    tex_path = args.tex_file.resolve()
    if not tex_path.exists():
        print(f"TeX file not found: {tex_path}", file=sys.stderr)
        return 2

    if shutil.which(args.engine) is None:
        msg = f"LaTeX engine '{args.engine}' not found in PATH."
        if args.json:
            print(json.dumps({"tool": "compile_check", "error": msg}))
        else:
            print(f"[compile_check] {msg}", file=sys.stderr)
        return 2

    cwd = tex_path.parent
    stem = tex_path.stem
    needs_bib = (not args.fast) and (r"\bibliography{" in tex_path.read_text(encoding="utf-8", errors="replace"))

    rc, _ = run_cmd([args.engine, "-interaction=nonstopmode", "-file-line-error", tex_path.name], cwd)
    if needs_bib and shutil.which("bibtex"):
        run_cmd(["bibtex", stem], cwd)
        run_cmd([args.engine, "-interaction=nonstopmode", "-file-line-error", tex_path.name], cwd)
        rc, _ = run_cmd([args.engine, "-interaction=nonstopmode", "-file-line-error", tex_path.name], cwd)

    log_path = cwd / f"{stem}.log"
    blg_path = cwd / f"{stem}.blg"
    parsed = parse_log(log_path, blg_path if needs_bib else None, args.overfull_threshold)
    pdf_path = cwd / f"{stem}.pdf"

    summary = {
        "tool": "compile_check",
        "tex": str(tex_path),
        "pdf": str(pdf_path) if pdf_path.exists() else None,
        "exit_code": rc,
        "error_count": len(parsed["errors"]),
        "warning_count": len(parsed["warnings"]),
        "undefined_count": len(parsed["undefined"]),
        "overfull_count": len(parsed["overfull_hbox"]),
        "bibtex_issue_count": len(parsed["bibtex_issues"]),
        "details": parsed,
    }

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(
            f"[compile_check] {tex_path.name}: "
            f"{summary['error_count']} Error(s), {summary['warning_count']} Warning(s), "
            f"{summary['overfull_count']} Overfull hbox, {summary['bibtex_issue_count']} BibTeX issue(s)"
        )
        for label, key in [("ERROR", "errors"), ("WARN", "warnings"), ("OVERFULL", "overfull_hbox"), ("BIBTEX", "bibtex_issues")]:
            for item in parsed[key][:25]:
                print(f"  {label:8s} {item}")

    if summary["error_count"] > 0 or rc != 0:
        return 1
    if args.strict and (summary["warning_count"] > 0 or summary["overfull_count"] > 0 or summary["bibtex_issue_count"] > 0):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
