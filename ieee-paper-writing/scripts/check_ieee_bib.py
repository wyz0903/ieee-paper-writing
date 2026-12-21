#!/usr/bin/env python3
"""Deterministic IEEE BibTeX and citation auditor."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from _tex_utils import load_tex_lines, rel_loc


@dataclass
class Finding:
    severity: str  # ERROR | WARNING
    rule: str
    key: str
    message: str


@dataclass
class BibEntry:
    entry_type: str
    key: str
    fields: dict[str, str]


CITE_RE = re.compile(r"\\cite[a-zA-Z]*\*?(?:\[[^\]]*\]){0,2}\{([^}]+)\}")
BSTCTL_CITE_RE = re.compile(r"\\bstctlcite\{([^}]+)\}")

FULL_IEEE_VENUES = [
    (re.compile(r"\bIEEE\s+Transactions\s+on\b", re.I), "Abbreviate 'IEEE Transactions on' to 'IEEE Trans.'"),
    (re.compile(r"\bIEEE/ASME\s+Transactions\s+on\b", re.I), "Abbreviate 'IEEE/ASME Transactions on' to 'IEEE/ASME Trans.'"),
    (re.compile(r"\bProceedings\s+of\s+the\s+IEEE", re.I), "Abbreviate 'Proceedings of the IEEE...' to 'Proc. IEEE...'"),
    (re.compile(r"\bInternational\s+Conference\s+on\b", re.I), "Abbreviate 'International Conference on' to 'Int. Conf.'"),
]


def parse_bib(bib_path: Path) -> list[BibEntry]:
    """Robustly parse BibTeX entries handling nested braces and quoted values."""
    text = bib_path.read_text(encoding="utf-8", errors="replace")
    entries: list[BibEntry] = []
    i = 0
    n = len(text)

    while i < n:
        at = text.find("@", i)
        if at == -1:
            break
        m = re.match(r"@([A-Za-z]+)\s*[\{\(]\s*([^,\s]+)\s*,", text[at:])
        if not m:
            i = at + 1
            continue
        etype = m.group(1).lower()
        key = m.group(2).strip()
        open_ch = "{" if "{" in m.group(0) else "("
        close_ch = "}" if open_ch == "{" else ")"
        pos = at + m.end()

        # Find matching closing delimiter for the whole entry
        depth = 1
        j = pos
        while j < n and depth > 0:
            if text[j] == open_ch:
                depth += 1
            elif text[j] == close_ch:
                depth -= 1
            j += 1
        body = text[pos : j - 1]
        i = j

        if etype in ("comment", "preamble", "string"):
            continue

        # Parse key = value pairs inside body
        fields: dict[str, str] = {}
        k = 0
        blen = len(body)
        while k < blen:
            fm = re.match(r"\s*([A-Za-z0-9_\-]+)\s*=\s*", body[k:])
            if not fm:
                k += 1
                continue
            fname = fm.group(1).lower()
            k += fm.end()
            if k >= blen:
                break
            if body[k] == "{":
                d = 1
                start = k + 1
                k += 1
                while k < blen and d > 0:
                    if body[k] == "{":
                        d += 1
                    elif body[k] == "}":
                        d -= 1
                    k += 1
                val = body[start : k - 1].strip()
            elif body[k] == '"':
                start = k + 1
                k += 1
                while k < blen:
                    if body[k] == '"' and body[k - 1] != "\\":
                        break
                    k += 1
                val = body[start:k].strip()
                k += 1
            else:
                start = k
                while k < blen and body[k] not in ",\n\r":
                    k += 1
                val = body[start:k].strip()
            fields[fname] = re.sub(r"\s+", " ", val)
            while k < blen and body[k] in " \t\r\n,":
                k += 1

        entries.append(BibEntry(entry_type=etype, key=key, fields=fields))
    return entries


def check_bib(
    bib_path: Path,
    tex_path: Path | None = None,
    self_authors: list[str] | None = None,
    max_self_ratio: float = 0.15,
    require_abrv: bool = False,
) -> tuple[list[Finding], dict]:
    entries = parse_bib(bib_path)
    findings: list[Finding] = []
    entry_map = {e.key: e for e in entries}

    # Check @IEEEtranBSTCTL
    bstctl_entries = [e for e in entries if e.entry_type == "ieeetranbstctl"]
    if not bstctl_entries:
        findings.append(Finding(
            "WARNING", "BSTCTL_MISSING_ETAL", "@IEEEtranBSTCTL",
            "Missing @IEEEtranBSTCTL entry for 6-author 'et al.' truncation (CTLuse_forced_etal='yes', CTLmax_names_forced_etal='6').",
        ))
    else:
        ctl = bstctl_entries[0].fields
        if ctl.get("ctluse_forced_etal", "").lower() != "yes" or ctl.get("ctlmax_names_forced_etal", "") != "6":
            findings.append(Finding(
                "WARNING", "BSTCTL_MISSING_ETAL", bstctl_entries[0].key,
                "Configure @IEEEtranBSTCTL with CTLuse_forced_etal='yes' and CTLmax_names_forced_etal='6' per IEEE style.",
            ))

    # Extract cited keys from .tex if provided
    cited_keys: list[str] = []
    if tex_path and tex_path.exists():
        lines = load_tex_lines(tex_path)
        for ln in lines:
            for m in CITE_RE.finditer(ln.code):
                for k in m.group(1).split(","):
                    ks = k.strip()
                    if ks and ks not in cited_keys:
                        cited_keys.append(ks)
            for m in BSTCTL_CITE_RE.finditer(ln.code):
                ks = m.group(1).strip()
                if ks and ks not in cited_keys:
                    cited_keys.append(ks)

        for k in cited_keys:
            if k not in entry_map:
                findings.append(Finding("ERROR", "MISSING_BIB_KEY", k, f"Citation key '{k}' is cited in TeX but missing from {bib_path.name}."))

        for e in entries:
            if e.entry_type == "ieeetranbstctl":
                continue
            if e.key not in cited_keys:
                findings.append(Finding("WARNING", "UNUSED_BIB_KEY", e.key, f"Entry '{e.key}' in {bib_path.name} is never cited in TeX."))

    # Inspect individual entries
    regular_entries = [e for e in entries if e.entry_type != "ieeetranbstctl"]
    self_hits: list[str] = []
    self_pats = [re.compile(rf"\b{re.escape(a.strip())}\b", re.I) for a in (self_authors or []) if a.strip()]

    for e in regular_entries:
        f = e.fields
        journal = f.get("journal", "") or f.get("booktitle", "")
        pages = f.get("pages", "")
        doi = f.get("doi", "")
        note = f.get("note", "") + " " + f.get("howpublished", "") + " " + journal
        is_early = "early access" in note.lower()
        is_ieee_journal = e.entry_type == "article" and "ieee" in journal.lower()

        # 1. Published entry with pages should not print DOI (use xdoi)
        if pages and not is_early and doi:
            findings.append(Finding(
                "ERROR", "PUBLISHED_HAS_DOI", e.key,
                "Published entry with pages has printed 'doi'; rename to 'xdoi' to keep metadata without cluttering IEEE references.",
            ))

        # 2. Early Access without DOI
        if is_early and not doi:
            findings.append(Finding(
                "WARNING", "EARLY_ACCESS_MISSING_DOI", e.key,
                "Early Access entry lacks 'doi'; retain DOI until volume/pages are assigned.",
            ))

        # 3. Issue-based IEEE journal missing month
        if is_ieee_journal and f.get("number") and not f.get("month") and not is_early:
            findings.append(Finding(
                "WARNING", "IEEE_ISSUE_MISSING_MONTH", e.key,
                "Issue-numbered IEEE journal entry is missing standard 'month' field (e.g., Jan., Feb., ...).",
            ))

        # 4. Article number format
        if re.search(r"\bp\.\s*[A-Za-z]?\d{4,}", pages) or re.search(r"\bArt\.no\.", pages):
            findings.append(Finding(
                "ERROR", "ART_NO_FORMAT", e.key,
                f"Use 'Art. no. ...' (with space) instead of '{pages}' for electronic article numbers.",
            ))

        # 5. Unabbreviated IEEE venue names (checked only when --require-abrv is enabled)
        if require_abrv:
            for pat, msg in FULL_IEEE_VENUES:
                if pat.search(journal):
                    findings.append(Finding("WARNING", "UNABBREVIATED_IEEE_VENUE", e.key, f"{msg} (found '{journal}')."))
                    break

        # 6. arXiv preprint reminder
        if "arxiv" in journal.lower() or "arxiv" in f.get("eprint", "").lower() or f.get("archiveprefix", "").lower() == "arxiv":
            findings.append(Finding(
                "WARNING", "ARXIV_PREPRINT", e.key,
                "Entry is an arXiv preprint; verify whether a peer-reviewed published version exists.",
            ))

        # 7. [Online] / @misc reminder
        if e.entry_type == "misc" or "[online]" in note.lower():
            findings.append(Finding(
                "WARNING", "ONLINE_ENTRY", e.key,
                "Online/@misc entry; ensure it is not substituting for peer-reviewed domain literature.",
            ))

        # 8. Self-citation check
        if self_pats:
            auth = f.get("author", "")
            if any(p.search(auth) for p in self_pats):
                self_hits.append(e.key)

    stats = {
        "total_bib_entries": len(regular_entries),
        "cited_keys_in_tex": len(cited_keys),
        "self_citations": len(self_hits),
        "self_citation_ratio": round(len(self_hits) / len(regular_entries), 3) if regular_entries else 0.0,
        "self_citation_keys": self_hits,
    }
    if self_pats and regular_entries and (len(self_hits) / len(regular_entries)) > max_self_ratio:
        findings.append(Finding(
            "WARNING", "SELF_CITATION_RATIO", "GLOBAL",
            f"Self-citation ratio is {len(self_hits)}/{len(regular_entries)} ({stats['self_citation_ratio']*100:.1f}% > {max_self_ratio*100:.0f}%): {', '.join(self_hits)}.",
        ))

    return findings, stats


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit IEEE BibTeX file and TeX citations.")
    ap.add_argument("--bib", type=Path, required=True, help="Path to .bib file")
    ap.add_argument("--tex", type=Path, default=None, help="Optional path to main .tex file")
    ap.add_argument("--self-authors", type=str, default="", help="Comma-separated group surnames to check self-citation ratio")
    ap.add_argument("--require-abrv", action="store_true", help="Warn on unabbreviated IEEE venue names when abbreviations are required")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero on warnings too")
    args = ap.parse_args()

    if not args.bib.exists():
        print(f"Bib file not found: {args.bib}", file=sys.stderr)
        return 2

    authors = [a.strip() for a in args.self_authors.split(",") if a.strip()]
    findings, stats = check_bib(args.bib, tex_path=args.tex, self_authors=authors, require_abrv=args.require_abrv)
    errs = [f for f in findings if f.severity == "ERROR"]
    warns = [f for f in findings if f.severity == "WARNING"]

    if args.json:
        print(json.dumps({
            "tool": "check_ieee_bib",
            "bib": str(args.bib),
            "tex": str(args.tex) if args.tex else None,
            "stats": stats,
            "errors": len(errs),
            "warnings": len(warns),
            "findings": [asdict(f) for f in findings],
        }, ensure_ascii=False, indent=2))
    else:
        print(f"[check_ieee_bib] {args.bib}: {stats['total_bib_entries']} entries | {len(errs)} ERROR(s), {len(warns)} WARNING(s)")
        for f in findings:
            print(f"  {f.severity:7s} [{f.rule}] {f.key} - {f.message}")

    if errs or (args.strict and warns):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
