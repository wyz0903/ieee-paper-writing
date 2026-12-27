#!/usr/bin/env python3
"""Deterministic prose, de-AI, equation, acronym, and IEEE micro-typography linter for LaTeX and general text."""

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
    extract_braced_arg,
    iter_document_lines,
    load_document_lines,
    rel_loc,
    strip_inline_math,
    strip_markdown_for_prose,
)


@dataclass
class Finding:
    severity: str  # ERROR | WARNING
    rule: str
    file: str
    line: int
    message: str
    excerpt: str = ""


SKIP_PROSE_ENVS = {
    "equation", "equation*", "align", "align*", "gather", "gather*", "multline", "multline*",
    "eqnarray", "eqnarray*", "IEEEeqnarray", "IEEEeqnarray*", "tabular", "tabularx", "array",
    "algorithm", "algorithmic", "verbatim", "lstlisting", "minted", "tikzpicture", "thebibliography",
    "IEEEkeywords", "IEEEbiography", "IEEEbiographynophoto", "frontmatter",
}
DISPLAY_EQ_ENVS = {"equation", "equation*", "align", "align*", "gather", "gather*", "IEEEeqnarray", "IEEEeqnarray*"}

STANDARD_EXEMPT_ACRONYMS = {
    "IEEE", "PDF", "RGB", "GPU", "CPU", "RAM", "ROM", "USB", "HTML", "HTTP", "HTTPS", "URL", "API",
    "ID", "IO", "DC", "AC", "LED", "LCD", "2D", "3D", "4D", "OS", "PC", "AI", "ML", "DL", "UI",
    "UX", "FPS", "DPI", "CSV", "JSON", "XML", "YAML", "SQL", "TCP", "UDP", "IP", "LAN", "WAN",
    "GPS", "IMU", "LIDAR", "RADAR", "ROS", "ROS2", "CAD", "CNN", "RNN", "MLP", "LSTM", "GRU",
    "GAN", "VAE", "MSE", "MAE", "PSNR", "SSIM", "LPIPS", "FOV", "DOF", "RGBD", "SOTA", "VRAM",
    "CUDA", "RAM", "SSD", "HDD", "II", "III", "IV", "VI", "VII", "VIII", "IX", "XI", "XII",
    "EQ", "FIG", "TAB", "SEC", "APP", "ET", "AL", "USA", "UK", "EU", "CN", "MIT", "ETH", "CMU",
    "CVPR", "ICCV", "ECCV", "ICRA", "IROS", "TRO", "TIE", "TAC", "RAL", "TPAMI", "TIP", "TNNLS",
    "NEURIPS", "ICML", "ICLR", "AAAI", "IJCAI", "CORL", "RSS",
}

UNITS_RE = re.compile(
    r"(?<![A-Za-z\\])(\d+(?:\.\d+)?)\s+(s|ms|us|ns|Hz|kHz|MHz|GHz|mm|cm|m|km|m/s|rad/s|rad|deg|dB|V|mV|A|mA|W|mW|N|Nm|kg|g|min|h|fps|dpi)\b"
)
FIRST_PERSON_RE = re.compile(r"\b(we|our|us|ours|ourselves)\b", re.IGNORECASE)
DEFENSIVE_PATTERNS = [
    (re.compile(r"\bNote\s+that\b", re.IGNORECASE), "Defensive opener 'Note that'"),
    (re.compile(r"\bIt\s+is\s+(?:worth\s+noting|important\s+to\s+note|notable)\s+that\b", re.IGNORECASE), "Defensive filler 'It is worth/important to note that'"),
    (re.compile(r"\bIt\s+should\s+be\s+noted\s+that\b", re.IGNORECASE), "Defensive filler 'It should be noted that'"),
    (re.compile(r"\bNo\s+claim\s+is\s+made\b", re.IGNORECASE), "Defensive disclaimer 'No claim is made'"),
    (re.compile(r"\bOur\s+(?:insight|idea|intuition)\s+is\b", re.IGNORECASE), "Stiff meta-narrative opener"),
    (re.compile(r"\b(?:our|my)\s+previous\s+work\b", re.IGNORECASE), "Non-objective self-reference ('our previous work'); cite author surname instead"),
]
AI_CLICHE_PATTERNS = [
    (re.compile(r"\bsuffers?\s+from\b", re.IGNORECASE), "AI template phrase 'suffers from'; prefer 'experiences' or 'is subject to'"),
    (re.compile(r"\bclosed-form\b", re.IGNORECASE), "Check whether 'closed-form' is truly needed instead of plain algebraic wording"),
    (re.compile(r"\bdelves?\s+into\b", re.IGNORECASE), "AI buzzword 'delve into'"),
    (re.compile(r"\b(?:seamlessly|seamless)\b", re.IGNORECASE), "AI buzzword 'seamless(ly)'"),
    (re.compile(r"\b(?:pivotal|paramount|tapestry|meticulous|meticulously|holistic)\b", re.IGNORECASE), "AI buzzword"),
    (re.compile(r"\bleverages?\b", re.IGNORECASE), "AI cliché 'leverage'; prefer 'use', 'adopt', or 'exploit'"),
    (re.compile(r"\bexplicitly\b", re.IGNORECASE), "Overused AI adverb 'explicitly'; verify necessity"),
]
FORBIDDEN_FIG_TAB_OPENER_RE = re.compile(r"(?:^|[.!?]\s+)(Fig\.|Figure|Table)\s+\S+")
FORBIDDEN_DEMONSTRATIVE_OPENER_RE = re.compile(r"(?:^|[.!?]\s+)(This|They|That|Such|These|Because)\b")
ORDINAL_BAD_RE = re.compile(r"(?:\b[ijkntm]-th\b|\$[ijkntm]\^\{?\\?(?:text|mathrm)?\{?th\}?\}?\$)")
PLAIN_ET_AL_RE = re.compile(r"(?<!\\emph\{)(?<!\\textit\{)(?<!\\it\s)\bet\s+al\.")
ITALIC_ET_AL_RE = re.compile(r"\\(?:emph|textit)\{et\s+al\.\}")
ET_AL_MISSING_CITE_RE = re.compile(r"(?:et\s+al\.\}|et\s+al\.(?!\}))(?!\s*(?:~|\\,)?\\cite|\s*\[\d)")
RUNIN_COLON_RE = re.compile(r"^\s*(?:\\(?:textit|textbf|emph)\{)?\d+\)\s+[^:}]{2,60}:")
EQ_COLON_PRE_RE = re.compile(r"\b(?:is|are|given\s+by|defined\s+as|expressed\s+as|written\s+as|computed\s+as|modeled\s+as|formulated\s+as)\s*:\s*$", re.IGNORECASE)
MATHCAL_RE = re.compile(r"\\mathcal\{([^}]+)\}")
SEC_CMD_RE = re.compile(r"\\((?:sub){0,2}section)\*?\s*(?:\[[^\]]*\])?\s*\{")


def strip_latex_commands_for_prose(line: str) -> str:
    """Clean a prose line for lexical checks while keeping text content inside formatting commands."""
    s = strip_inline_math(line)
    # Remove labels, refs, cites, urls, paths, graphics, vspace, etc.
    s = re.sub(r"\\(?:label|ref|eqref|autoref|Cref|cref|cite|citep|citet|url|href|includegraphics|bibliographystyle|bibliography|IEEEPARstart)\*?(?:\[[^\]]*\])?\{[^}]*\}(?:\{[^}]*\})?", " ", s)
    # Remove simple commands without text args
    s = re.sub(r"\\(?:noindent|centering|hfill|newline|par|smallskip|medskip|bigskip|looseness=-?\d+)\b", " ", s)
    # Unwrap formatting commands like \emph{...}, \textbf{...}, \textit{...}, \textrm{...}
    for _ in range(3):
        s = re.sub(r"\\(?:emph|textbf|textit|textrm|texttt|text)\{([^{}]*)\}", r"\1", s)
    return s


def is_whitelisted_paren(inner: str, before: str) -> bool:
    """Return True if '(inner)' is an allowed academic parenthesis (acronym def, math, sublabel, citation, range)."""
    t = inner.strip()
    if not t:
        return True
    # Subfigure/subtable label like (a), (b), (a)-(c), (i), (ii)
    if re.fullmatch(r"[a-zA-Z0-9]{1,3}(?:--?[a-zA-Z0-9]{1,3})?", t):
        return True
    # Acronym definition: uppercase letters/digits/hyphens/plurals e.g. WMRs, RMSE, LMPC, 3-DoF
    if re.fullmatch(r"[A-Z0-9][A-Za-z0-9\-/]{1,12}s?", t):
        return True
    # Pure math placeholder or numbers/units (including \%, %, mm, rad/s, etc.)
    if "MATH" in t or t in (r"\%", "%") or re.fullmatch(r"[0-9.,~%\-+/\s×x\\]+(?:[a-zA-Z/]+)?", t):
        return True
    # Years or citation refs
    if re.fullmatch(r"(?:19|20)\d{2}[a-z]?", t):
        return True
    # Eq./Fig./Table/Section ref inside parens
    if re.match(r"^(?:Eqs?\.|Figs?\.|Tables?|Sections?|Sec\.|see\s+)", t, re.IGNORECASE):
        return True
    return False


def lint_tex(
    tex_path: Path | None,
    *,
    text: str | None = None,
    fmt: str = "auto",
    allow_first_person: bool = False,
    strict_third_person: bool = False,
    etal_style: str = "italic",
    max_intro_words: int = 150,
) -> tuple[list[Finding], str]:
    lines, doc_format = load_document_lines(tex_path, text=text, fmt=fmt)
    is_tex = doc_format == "tex"
    findings: list[Finding] = []
    body_stream = list(iter_document_lines(lines, doc_format))

    # Track paragraph buffers for paragraph-level checks (intro length, imbalance, consecutive The, AI transitions)
    para_lines: list[tuple[str, int, str, str]] = []  # (file_str, line_no, clean_prose, section)
    prev_intro_para: tuple[str, int, int] | None = None  # (file_str, line_no, word_count)
    ai_trans_re = re.compile(r"(?:^|[.!?]\s+)(Furthermore|Moreover|Additionally|In addition),?\b")

    # Track acronyms separately for abstract and body
    abs_defined: set[str] = set()
    body_defined: set[str] = set()
    abs_used: dict[str, tuple[str, int]] = {}
    body_used: dict[str, tuple[str, int]] = {}

    def flush_para():
        nonlocal prev_intro_para
        if not para_lines:
            return
        full_text = " ".join(p[2] for p in para_lines).strip()
        if not full_text:
            para_lines.clear()
            return
        f0, l0, _, sec = para_lines[0]
        words = re.findall(r"\b[A-Za-z0-9\-]+\b", full_text)
        # 1. Check Introduction paragraph length and adjacent balance
        if "intro" in sec.lower():
            if len(words) > max_intro_words:
                findings.append(Finding(
                    "WARNING", "INTRO_PARA_LENGTH", f0, l0,
                    f"Introduction paragraph has {len(words)} words (target <= {max_intro_words}); consider tightening or balancing.",
                    full_text[:100],
                ))
            if prev_intro_para is not None and len(words) >= 30 and prev_intro_para[2] >= 30:
                hi, lo = max(len(words), prev_intro_para[2]), min(len(words), prev_intro_para[2])
                if hi >= 110 and (hi / lo) >= 2.5:
                    findings.append(Finding(
                        "WARNING", "PARA_LENGTH_IMBALANCE", f0, l0,
                        f"Adjacent Introduction paragraphs are imbalanced ({prev_intro_para[2]} vs {len(words)} words); consider balancing paragraph scope.",
                        full_text[:90],
                    ))
            prev_intro_para = (f0, l0, len(words))
        else:
            prev_intro_para = None
        # 2. Check AI additive transition stacking (>=2 in same paragraph)
        trans_hits = ai_trans_re.findall(full_text)
        if len(trans_hits) >= 2:
            findings.append(Finding(
                "WARNING", "AI_TRANSITION_CLUSTER", f0, l0,
                f"Repeated AI additive transitions in one paragraph ({', '.join(trans_hits)}); connect sentences via causal logic.",
                full_text[:90],
            ))
        # 3. Check 3+ consecutive sentences starting with "The "
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", full_text) if s.strip()]
        run = 0
        for s in sents:
            if s.startswith("The "):
                run += 1
                if run == 3:
                    findings.append(Finding(
                        "WARNING", "CONSECUTIVE_THE_OPENER", f0, l0,
                        "Three or more consecutive sentences start with 'The '; vary sentence structure.",
                        s[:90],
                    ))
                    break
            else:
                run = 0
        para_lines.clear()

    # Pre-scan equation boundaries and nonumber
    skip_brace_depth = 0
    for idx, (ln, env_stack, sec) in enumerate(body_stream):
        code = ln.code
        fstr = rel_loc(ln.file)
        in_skip_env = any(e in SKIP_PROSE_ENVS for e in env_stack)
        in_display_eq = any(e in DISPLAY_EQ_ENVS for e in env_stack)
        in_caption = is_tex and (r"\caption" in code)
        in_abstract = "abstract" in env_stack

        # Non-TeX heading line (Markdown #, extracted docx/odt/html heading, or plain heading)
        if not is_tex and "heading" in env_stack:
            flush_para()
            title_txt = re.sub(r"^\s*#{1,6}\s+", "", code).strip()
            if re.search(r"\band\b", title_txt) and not re.search(r"(?:Acknowledgment|Discussion|Conclusion|Limitation|Strength|Weakness|Result)", title_txt, re.I):
                findings.append(Finding(
                    "WARNING", "AI_SECTION_TITLE", fstr, ln.line_no,
                    f"Check dual 'XX and XX' section title '{title_txt}'; prefer concise engineering-native headings.",
                    code.strip()[:100],
                ))
            if re.match(r"^Online\s+Execution\s+Workflow\b", title_txt, re.I):
                findings.append(Finding(
                    "WARNING", "AI_SECTION_TITLE", fstr, ln.line_no,
                    f"AI-flavored section title '{title_txt}'; prefer a concise summarizing noun phrase.",
                    code.strip()[:100],
                ))
            continue

        if is_tex:
            # Skip multi-line frontmatter commands like \author{...}, \title{...}, \thanks{...}, \markboth{...}
            if skip_brace_depth > 0:
                for ch in code:
                    if ch == "{":
                        skip_brace_depth += 1
                    elif ch == "}":
                        skip_brace_depth = max(0, skip_brace_depth - 1)
                continue
            if re.match(r"^\s*\\(?:author|title|thanks|markboth)\s*(?:\[[^\]]*\])?\s*\{", code):
                depth = 0
                for ch in code:
                    if ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth = max(0, depth - 1)
                skip_brace_depth = depth
                continue

            # --- Check equation environment rules ---
            if r"\begin{equation}" in code or ("equation" in env_stack and not code.strip().startswith(r"\end{")):
                if r"\nonumber" in code or r"\notag" in code:
                    findings.append(Finding(
                        "ERROR", "EQ_NONUMBER", fstr, ln.line_no,
                        "Use 'equation*' instead of 'equation' with \\nonumber/\\notag to avoid hyperref duplicate anchor warnings.",
                        code.strip()[:100],
                    ))

            if r"\begin{equation" in code and idx > 0:
                j = idx - 1
                while j >= 0 and not body_stream[j][0].code.strip():
                    j -= 1
                if j >= 0:
                    prev_ln = body_stream[j][0]
                    if EQ_COLON_PRE_RE.search(prev_ln.code):
                        findings.append(Finding(
                            "ERROR", "EQ_PRECEDING_COLON", rel_loc(prev_ln.file), prev_ln.line_no,
                            "Remove colon before display equation after 'is/given by/defined as'.",
                            prev_ln.code.strip()[-80:],
                        ))

            if r"\end{equation" in code:
                if idx + 1 < len(body_stream):
                    nxt = body_stream[idx + 1][0]
                    nxt_s = nxt.code.strip()
                    if nxt_s == "":
                        k = idx + 2
                        while k < len(body_stream) and not body_stream[k][0].code.strip():
                            k += 1
                        if k < len(body_stream):
                            after_ln = body_stream[k][0]
                            after_s = after_ln.code.strip()
                            if re.match(r"^(?:\\noindent\s*)?(where|with)\b", after_s):
                                findings.append(Finding(
                                    "ERROR", "EQ_AFTER_WHERE_BLANK", rel_loc(after_ln.file), after_ln.line_no,
                                    "Remove blank line between \\end{equation} and lowercase 'where/with' continuation.",
                                    after_s[:90],
                                ))
                    else:
                        if not nxt_s.startswith("\\") and re.match(r"^[A-Z][a-z]", nxt_s):
                            findings.append(Finding(
                                "ERROR", "EQ_AFTER_UPPER_NO_BLANK", rel_loc(nxt.file), nxt.line_no,
                                "Insert a blank line after \\end{equation} before a new capitalized sentence to restore paragraph indentation.",
                                nxt_s[:90],
                            ))

            # --- Check \mathcal overuse (everywhere in body) ---
            for m in MATHCAL_RE.finditer(code):
                sym = m.group(1).strip()
                if sym != "N":
                    findings.append(Finding(
                        "WARNING", "MATHCAL_OVERUSE", fstr, ln.line_no,
                        f"Avoid unnecessary calligraphic letter '\\mathcal{{{sym}}}' unless standard convention (e.g. \\mathcal{{N}}).",
                        code.strip()[:100],
                    ))

            # --- Check citations in Conclusion ---
            if "conclu" in sec.lower() and re.search(r"\\cite[pt]?\s*\{", code):
                findings.append(Finding(
                    "ERROR", "CITE_IN_CONCLUSION", fstr, ln.line_no,
                    "Citations are forbidden in the Conclusion section.",
                    code.strip()[:100],
                ))

            # --- Check Section Title anti-AI patterns ---
            msec = SEC_CMD_RE.search(code)
            if msec:
                flush_para()
                brace_idx = msec.end() - 1
                title_txt, _ = extract_braced_arg(code, brace_idx)
                if re.search(r"\band\b", title_txt) and not re.search(r"(?:Acknowledgment|Discussion)", title_txt, re.I):
                    findings.append(Finding(
                        "WARNING", "AI_SECTION_TITLE", fstr, ln.line_no,
                        f"Check dual 'XX and XX' section title '{title_txt}'; prefer concise engineering-native headings.",
                        code.strip()[:100],
                    ))
                if re.match(r"^Online\s+Execution\s+Workflow\b", title_txt, re.I):
                    findings.append(Finding(
                        "WARNING", "AI_SECTION_TITLE", fstr, ln.line_no,
                        f"AI-flavored section title '{title_txt}'; prefer a concise summarizing noun phrase.",
                        code.strip()[:100],
                    ))
                continue

        # Blank line or structural command breaks paragraph
        stripped = code.strip()
        if not stripped or in_skip_env or in_display_eq or (is_tex and stripped.startswith(("\\begin{", "\\end{", "\\item", "\\caption", "\\label", "\\centering", "\\includegraphics"))):
            flush_para()

        if in_skip_env or in_display_eq:
            continue

        # Ignore pure LaTeX commands or Markdown horizontal rules
        if not stripped:
            continue
        if is_tex and stripped.startswith(("\\title", "\\author", "\\thanks", "\\markboth", "\\maketitle", "\\IEEEpeerreviewmaketitle", "\\bibliographystyle", "\\bibliography", "\\bstctlcite", "\\appendices", "\\appendix", "\\vspace", "\\hspace", "\\newpage", "\\clearpage")):
            continue
        if not is_tex and re.fullmatch(r"[-*_]{3,}", stripped):
            flush_para()
            continue

        # --- IEEE micro-typography on raw code (prose lines) ---
        if is_tex:
            # 1. et al. style and citation check
            if etal_style == "italic":
                if PLAIN_ET_AL_RE.search(code):
                    findings.append(Finding(
                        "ERROR", "ET_AL_STYLE", fstr, ln.line_no,
                        "Italicize 'et al.' as '\\emph{et al.}' per IEEE style.",
                        stripped[:100],
                    ))
            elif etal_style == "roman":
                if ITALIC_ET_AL_RE.search(code):
                    findings.append(Finding(
                        "ERROR", "ET_AL_STYLE", fstr, ln.line_no,
                        "Use roman 'et al.' per configured project style.",
                        stripped[:100],
                    ))
            if "et al." in code and ET_AL_MISSING_CITE_RE.search(code):
                nxt_cite = (idx + 1 < len(body_stream) and body_stream[idx + 1][0].code.strip().startswith(("\\cite", "~\\cite")))
                if not nxt_cite:
                    findings.append(Finding(
                        "WARNING", "ET_AL_MISSING_CITE", fstr, ln.line_no,
                        "Attach bracketed citation '\\cite{...}' immediately after 'et al.'.",
                        stripped[:100],
                    ))

            # 2. Ordinals
            if ORDINAL_BAD_RE.search(code):
                findings.append(Finding(
                    "ERROR", "ORDINAL_FORMAT", fstr, ln.line_no,
                    "Use IEEE ordinal format '$k$th' (no hyphen or superscript).",
                    stripped[:100],
                ))

            # 3. Non-breaking space before units
            for m in UNITS_RE.finditer(strip_latex_commands_for_prose(code)):
                findings.append(Finding(
                    "ERROR", "UNIT_NBSP", fstr, ln.line_no,
                    f"Use non-breaking space '~' between number and unit: '{m.group(1)}~{m.group(2)}'.",
                    stripped[:100],
                ))
        else:
            # In plain/Markdown text, still flag hyphenated index ordinals like "k-th"
            if re.search(r"\b[ijkntm]-th\b", code):
                findings.append(Finding(
                    "ERROR", "ORDINAL_FORMAT", fstr, ln.line_no,
                    "Avoid hyphenated ordinal (e.g., 'k-th'); use 'kth' or '$k$th'.",
                    stripped[:100],
                ))

        # 4. Inline numbered sub-heading ending in colon
        if RUNIN_COLON_RE.search(code):
            findings.append(Finding(
                "ERROR", "RUNIN_HEADING_COLON", fstr, ln.line_no,
                "End inline numbered sub-headings (e.g. '1) Title.') with a period, not a colon.",
                stripped[:100],
            ))

        # --- Prose lexical & punctuation checks ---
        prose = strip_latex_commands_for_prose(code) if is_tex else strip_markdown_for_prose(code)
        prose_clean = re.sub(r"\s+", " ", prose).strip()
        if not prose_clean:
            continue

        # Record for paragraph check (exclude captions and itemize items for intro para word count)
        if not in_caption and "itemize" not in env_stack and "enumerate" not in env_stack and not in_abstract:
            para_lines.append((fstr, ln.line_no, prose_clean, sec))

        # Acronym definitions & usage tracking
        target_def = abs_defined if in_abstract else body_defined
        target_use = abs_used if in_abstract else body_used
        for m in re.finditer(r"[A-Za-z][A-Za-z\-\s]{3,}\(([A-Z][A-Z0-9]{1,8})s?\)", prose_clean):
            target_def.add(m.group(1))
        for m in re.finditer(r"\b([A-Z]{2,8})s?\b", prose_clean):
            acr = m.group(1)
            if acr not in STANDARD_EXEMPT_ACRONYMS and acr not in target_def and acr not in target_use:
                if acr not in ("MATH", "CODE"):
                    target_use[acr] = (fstr, ln.line_no)

        # 5. First-person pronouns (script flags every occurrence for semantic Subject-Focus review; --strict-third-person upgrades to ERROR)
        if not allow_first_person:
            m = FIRST_PERSON_RE.search(prose_clean)
            if m:
                sev = "ERROR" if strict_third_person else "WARNING"
                findings.append(Finding(
                    sev, "FIRST_PERSON_REVIEW", fstr, ln.line_no,
                    f"First-person '{m.group(1)}' found; keep only if the sentence's semantic focus is authorial contribution, otherwise rewrite in third-person/passive voice to foreground the technical object.",
                    stripped[:100],
                ))

        # 6. Em-dash
        if "---" in prose_clean or "—" in prose_clean:
            findings.append(Finding(
                "ERROR", "EM_DASH", fstr, ln.line_no,
                "Ban em-dashes ('---' / '—') in body prose.",
                stripped[:100],
            ))

        # 7. Semicolon (allow in captions only if needed, error in body prose)
        if ";" in prose_clean and not in_caption:
            findings.append(Finding(
                "ERROR", "SEMICOLON", fstr, ln.line_no,
                "Avoid semicolons in body prose; split into clear sentences.",
                stripped[:100],
            ))

        # 8. Explanatory colon
        if ":" in prose_clean and not in_caption:
            # Allow formal contribution lead-in ("as follows:") or explicit list intro ending line
            if not re.search(r"\bas\s+follows\s*:", prose_clean, re.I) and not RUNIN_COLON_RE.search(code):
                # Ignore time ratios or colons inside URLs already stripped
                findings.append(Finding(
                    "ERROR", "EXPLANATORY_COLON", fstr, ln.line_no,
                    "Avoid explanatory colons in body prose; rephrase with natural sentence flow.",
                    stripped[:100],
                ))

        # 9. Double quotes
        if (is_tex and ("``" in code or "''" in code)) or '"' in prose_clean or "“" in prose_clean or "”" in prose_clean:
            findings.append(Finding(
                "ERROR", "DOUBLE_QUOTES", fstr, ln.line_no,
                "Avoid double quotes in ordinary prose.",
                stripped[:100],
            ))

        # 10. Parenthetical asides
        for m in re.finditer(r"\(([^()]+)\)", prose_clean):
            inner = m.group(1)
            before = prose_clean[: m.start()]
            if not is_whitelisted_paren(inner, before):
                findings.append(Finding(
                    "WARNING", "PAREN_ASIDE", fstr, ln.line_no,
                    f"Avoid parenthetical aside '({inner[:50]})' in body prose; fold into the sentence.",
                    stripped[:100],
                ))

        # 11. Forbidden openers: Fig./Figure/Table
        m = FORBIDDEN_FIG_TAB_OPENER_RE.search(prose_clean)
        if m and not in_caption:
            findings.append(Finding(
                "ERROR", "FORBIDDEN_OPENER_FIG_TABLE", fstr, ln.line_no,
                f"Never start a sentence with '{m.group(1)}'; make the technical content the subject.",
                stripped[:100],
            ))

        # 12. Forbidden openers: This/They/That/Such/These/Because
        m = FORBIDDEN_DEMONSTRATIVE_OPENER_RE.search(prose_clean)
        if m and not in_caption:
            findings.append(Finding(
                "ERROR", "FORBIDDEN_OPENER_DEMONSTRATIVE", fstr, ln.line_no,
                f"Avoid starting a sentence with '{m.group(1)}'; use an explicit noun subject or reorder clauses.",
                stripped[:100],
            ))

        # 13. Defensive phrasing
        for pat, msg in DEFENSIVE_PATTERNS:
            if pat.search(prose_clean):
                findings.append(Finding("ERROR", "DEFENSIVE_PHRASE", fstr, ln.line_no, msg, stripped[:100]))

        # 14. AI cliches
        for pat, msg in AI_CLICHE_PATTERNS:
            if pat.search(prose_clean):
                findings.append(Finding("WARNING", "AI_CLICHE", fstr, ln.line_no, msg, stripped[:100]))

    flush_para()

    # Report unexpanded acronyms
    for scope_name, used_map, def_set in [("Abstract", abs_used, abs_defined), ("Body", body_used, body_defined)]:
        for acr, (fstr, lno) in sorted(used_map.items()):
            if acr not in def_set:
                findings.append(Finding(
                    "WARNING", "ACRONYM_UNEXPANDED", fstr, lno,
                    f"Acronym '{acr}' used in {scope_name} without 'Full Name ({acr})' definition in {scope_name}.",
                    "",
                ))

    return findings, doc_format


def main() -> int:
    ap = argparse.ArgumentParser(description="Lint LaTeX, Markdown, plain text, DOCX, ODT, HTML, or RTF against style and de-AI rules.")
    ap.add_argument("input_file", nargs="?", type=Path, default=None, help="Path to input file (.tex, .md, .txt, .docx, .odt, .html, .rtf) or '-' for stdin")
    ap.add_argument("--stdin", action="store_true", help="Read text from standard input")
    ap.add_argument("--format", dest="fmt", choices=FORMAT_CHOICES, default="auto", help="Override input format detection")
    ap.add_argument("--allow-first-person", action="store_true", help="Silence all first-person review alerts")
    ap.add_argument("--strict-third-person", action="store_true", help="Treat every first-person pronoun as a hard ERROR")
    ap.add_argument("--etal-style", choices=["italic", "roman"], default="italic", help="Required style for et al. (LaTeX mode)")
    ap.add_argument("--max-intro-words", type=int, default=150, help="Word threshold for Introduction paragraphs")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero on warnings as well as errors")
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
        findings, doc_format = lint_tex(
            in_path,
            text=raw_text,
            fmt=args.fmt,
            allow_first_person=args.allow_first_person,
            strict_third_person=args.strict_third_person,
            etal_style=args.etal_style,
            max_intro_words=args.max_intro_words,
        )
    except UnsupportedFormatError as exc:
        if args.json:
            print(json.dumps({"tool": "lint_ieee_tex", "error": str(exc)}, ensure_ascii=False, indent=2))
        else:
            print(f"[lint_ieee_tex] ERROR: {exc}", file=sys.stderr)
        return 2

    errs = [f for f in findings if f.severity == "ERROR"]
    warns = [f for f in findings if f.severity == "WARNING"]
    label = "<stdin>" if in_path is None else str(in_path)

    if args.json:
        print(json.dumps({
            "tool": "lint_ieee_tex",
            "file": label,
            "format": doc_format,
            "errors": len(errs),
            "warnings": len(warns),
            "findings": [asdict(f) for f in findings],
        }, ensure_ascii=False, indent=2))
    else:
        print(f"[lint_ieee_tex] {label} ({doc_format}): {len(errs)} ERROR(s), {len(warns)} WARNING(s)")
        for f in findings:
            print(f"  {f.severity:7s} [{f.rule}] {f.file}:{f.line} - {f.message}")
            if f.excerpt:
                print(f"          > {f.excerpt}")

    if errs or (args.strict and warns):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
