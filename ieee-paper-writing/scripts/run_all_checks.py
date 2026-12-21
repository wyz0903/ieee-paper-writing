#!/usr/bin/env python3
"""Unified runner for all deterministic IEEE manuscript verification scripts (profile-aware)."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def detect_bib(tex_path: Path) -> Path | None:
    text = tex_path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"\\bibliography\{([^}]+)\}", text)
    if not m:
        return None
    for item in m.group(1).split(","):
        name = item.strip()
        if not name:
            continue
        stem_low = Path(name).stem.lower()
        if stem_low in ("ieeeabrv", "ieeefull"):
            continue
        cand = tex_path.parent / (name if name.endswith(".bib") else f"{name}.bib")
        if cand.exists():
            return cand
    return None


def detect_profile(tex_path: Path) -> Path | None:
    for parent in [tex_path.parent, tex_path.parent.parent]:
        cand = parent / "project-writing-profile.md"
        if cand.exists():
            return cand
    return None


def parse_profile_overrides(profile_path: Path) -> dict[str, str]:
    """Parse '- `key`: `value`' override bullets from project-writing-profile.md."""
    overrides: dict[str, str] = {}
    if not profile_path or not profile_path.exists():
        return overrides
    for line in profile_path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^\s*-\s*`([a-z0-9_]+)`\s*:\s*`([^`]*)`", line.strip())
        if m:
            overrides[m.group(1)] = m.group(2).strip()
    return overrides


def invoke_json(cmd: list[str]) -> tuple[int, dict]:
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    try:
        data = json.loads(proc.stdout)
    except Exception:
        data = {"raw_stdout": proc.stdout, "raw_stderr": proc.stderr}
    return proc.returncode, data


def main() -> int:
    ap = argparse.ArgumentParser(description="Run all IEEE paper writing verification scripts.")
    ap.add_argument("--tex", type=Path, required=True, help="Path to main .tex file")
    ap.add_argument("--bib", type=Path, default=None, help="Path to .bib file (auto-detected if omitted)")
    ap.add_argument("--zh", type=Path, default=None, help="Path to companion Chinese .md mirror")
    ap.add_argument("--profile", type=Path, default=None, help="Path to project-writing-profile.md (auto-detected if omitted)")
    ap.add_argument("--allow-first-person", action="store_true")
    ap.add_argument("--strict-third-person", action="store_true")
    ap.add_argument("--etal-style", choices=["italic", "roman"], default=None)
    ap.add_argument("--self-authors", type=str, default=None)
    ap.add_argument("--require-abrv", action="store_true", help="Enforce standard IEEE abbreviations in BibTeX")
    ap.add_argument("--skip-ieee-bib", action="store_true", help="Skip IEEE-specific BibTeX audit (for non-IEEE citation standards)")
    ap.add_argument("--max-intro-words", type=int, default=None)
    ap.add_argument("--no-compile", action="store_true", help="Skip LaTeX compilation step")
    ap.add_argument("--fast-compile", action="store_true", help="Single pdflatex pass")
    ap.add_argument("--strict", action="store_true", help="Treat warnings as failures")
    ap.add_argument("--json", action="store_true", help="Output combined JSON report")
    args = ap.parse_args()

    scripts_dir = Path(__file__).resolve().parent
    py = sys.executable
    tex_path = args.tex.resolve()
    bib_path = args.bib.resolve() if args.bib else detect_bib(tex_path)
    profile_path = args.profile.resolve() if args.profile else detect_profile(tex_path)
    ov = parse_profile_overrides(profile_path) if profile_path else {}

    # Resolve effective config (CLI flags override profile defaults)
    doc_type = ov.get("document_type", "ieee").lower() or "ieee"
    fp_policy = ov.get("first_person_policy", "review").lower()
    allow_fp = args.allow_first_person or (fp_policy == "allow")
    strict_fp = args.strict_third_person or (fp_policy == "strict")
    etal_style = args.etal_style or ov.get("etal_style", "italic")
    require_abrv = args.require_abrv or (ov.get("require_ieee_abrv", "false").lower() == "true")
    skip_ieee_bib = args.skip_ieee_bib or (ov.get("skip_ieee_bib_rules", "false").lower() == "true")
    self_authors = args.self_authors if args.self_authors is not None else ov.get("self_citation_authors", "")
    max_intro = args.max_intro_words or (int(ov["max_intro_paragraph_words"]) if ov.get("max_intro_paragraph_words", "").isdigit() else 150)

    results = {}
    overall_rc = 0

    # 1. lint_ieee_tex.py
    cmd = [py, str(scripts_dir / "lint_ieee_tex.py"), str(tex_path), "--etal-style", etal_style, "--max-intro-words", str(max_intro), "--json"]
    if allow_fp:
        cmd.append("--allow-first-person")
    if strict_fp:
        cmd.append("--strict-third-person")
    if args.strict:
        cmd.append("--strict")
    rc, data = invoke_json(cmd)
    results["lint_ieee_tex"] = {"exit_code": rc, **data}
    if rc != 0:
        overall_rc = 1

    # 2. check_tables_and_figures.py
    cmd = [py, str(scripts_dir / "check_tables_and_figures.py"), str(tex_path), "--json"]
    if args.strict:
        cmd.append("--strict")
    rc, data = invoke_json(cmd)
    results["check_tables_and_figures"] = {"exit_code": rc, **data}
    if rc != 0:
        overall_rc = 1

    # 3. check_number_consistency.py
    cmd = [py, str(scripts_dir / "check_number_consistency.py"), str(tex_path), "--json"]
    if args.strict:
        cmd.append("--strict")
    rc, data = invoke_json(cmd)
    results["check_number_consistency"] = {"exit_code": rc, **data}
    if rc != 0:
        overall_rc = 1

    # 4. check_terminology.py (when profile exists)
    if profile_path and profile_path.exists():
        cmd = [py, str(scripts_dir / "check_terminology.py"), "--tex", str(tex_path), "--profile", str(profile_path), "--json"]
        rc, data = invoke_json(cmd)
        results["check_terminology"] = {"exit_code": rc, **data}
        if rc != 0:
            overall_rc = 1

    # 5. check_ieee_bib.py
    if bib_path and bib_path.exists():
        if skip_ieee_bib:
            results["check_ieee_bib"] = {"exit_code": 0, "skipped": True, "reason": "skip_ieee_bib_rules enabled"}
        else:
            cmd = [py, str(scripts_dir / "check_ieee_bib.py"), "--bib", str(bib_path), "--tex", str(tex_path), "--json"]
            if self_authors:
                cmd.extend(["--self-authors", self_authors])
            if require_abrv:
                cmd.append("--require-abrv")
            if args.strict:
                cmd.append("--strict")
            rc, data = invoke_json(cmd)
            results["check_ieee_bib"] = {"exit_code": rc, **data}
            if rc != 0:
                overall_rc = 1

    # 6. verify_bilingual_sync.py
    if args.zh and args.zh.exists():
        cmd = [py, str(scripts_dir / "verify_bilingual_sync.py"), "--tex", str(tex_path), "--zh", str(args.zh.resolve()), "--json"]
        rc, data = invoke_json(cmd)
        results["verify_bilingual_sync"] = {"exit_code": rc, **data}
        if rc != 0:
            overall_rc = 1

    # 7. compile_check.py
    if not args.no_compile:
        cmd = [py, str(scripts_dir / "compile_check.py"), str(tex_path), "--json"]
        if args.fast_compile:
            cmd.append("--fast")
        if args.strict:
            cmd.append("--strict")
        rc, data = invoke_json(cmd)
        results["compile_check"] = {"exit_code": rc, **data}
        if rc != 0:
            overall_rc = 1

    if args.json:
        print(json.dumps({
            "overall_pass": overall_rc == 0,
            "document_type": doc_type,
            "profile_used": str(profile_path) if profile_path else None,
            "checks": results,
        }, ensure_ascii=False, indent=2))
    else:
        meta_parts = []
        if doc_type != "ieee":
            meta_parts.append(f"type: {doc_type}")
        if profile_path:
            meta_parts.append(f"profile: {profile_path.name}")
        meta_note = f" ({', '.join(meta_parts)})" if meta_parts else ""
        print(f"=== IEEE Skill v2 Verification: {'PASS' if overall_rc == 0 else 'FAIL'}{meta_note} ===")
        for name, res in results.items():
            if res.get("skipped"):
                print(f"  [SKIP] {name:26s}: {res.get('reason', 'skipped')}")
                continue
            status = "PASS" if res.get("exit_code") == 0 else "FAIL"
            if name in ("lint_ieee_tex", "check_tables_and_figures", "check_ieee_bib", "check_terminology", "check_number_consistency"):
                print(f"  [{status}] {name:26s}: {res.get('errors', 0)} error(s), {res.get('warnings', 0)} warning(s)")
                for f in res.get("findings", [])[:12]:
                    loc = f"{f.get('file', f.get('key', ''))}:{f.get('line', '')}".rstrip(":")
                    print(f"         {f['severity']:7s} [{f['rule']}] {loc} - {f['message']}")
            elif name == "verify_bilingual_sync":
                mm = res.get("mismatches", [])
                print(f"  [{status}] {name:26s}: {len(mm)} mismatch(es)")
                for m in mm:
                    print(f"         DIFF {m['metric']}: EN={m['en_tex']} vs ZH={m['zh_md']}")
            elif name == "compile_check":
                print(
                    f"  [{status}] {name:26s}: {res.get('error_count', '?')} error(s), "
                    f"{res.get('warning_count', '?')} warning(s), {res.get('overfull_count', '?')} overfull"
                )
    return overall_rc


if __name__ == "__main__":
    sys.exit(main())
