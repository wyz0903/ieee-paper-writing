"""Shared lightweight LaTeX parsing helpers for IEEE paper checking scripts."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator


@dataclass
class TexLine:
    file: Path
    line_no: int
    raw: str
    code: str  # raw with unescaped % comments stripped


INPUT_RE = re.compile(r"\\(?:input|include)\s*\{([^}]+)\}")


def strip_comment(line: str) -> str:
    """Strip unescaped LaTeX % comments while preserving \\%."""
    out = []
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if ch == "\\" and i + 1 < n:
            out.append(ch)
            out.append(line[i + 1])
            i += 2
            continue
        if ch == "%":
            break
        out.append(ch)
        i += 1
    return "".join(out)


def load_tex_lines(main_tex: Path, seen: set[Path] | None = None) -> list[TexLine]:
    """Load main_tex and recursively expand \\input{} / \\include{} in reading order."""
    main_tex = main_tex.resolve()
    if seen is None:
        seen = set()
    if main_tex in seen or not main_tex.exists():
        return []
    seen.add(main_tex)

    lines: list[TexLine] = []
    base_dir = main_tex.parent
    raw_lines = main_tex.read_text(encoding="utf-8", errors="replace").splitlines()
    for idx, raw in enumerate(raw_lines, start=1):
        code = strip_comment(raw)
        lines.append(TexLine(file=main_tex, line_no=idx, raw=raw, code=code))
        for m in INPUT_RE.finditer(code):
            rel = m.group(1).strip()
            cand = (base_dir / rel)
            if cand.suffix == "":
                cand = cand.with_suffix(".tex")
            if cand.exists():
                lines.extend(load_tex_lines(cand, seen))
    return lines


def strip_inline_math(text: str) -> str:
    """Replace $...$ and \\(...\\) inline math with a neutral placeholder."""
    text = re.sub(r"\\\(.*?\\\)", " MATH ", text)
    # Match single-dollar inline math without crossing $$
    text = re.sub(r"(?<!\\)(?<!\$)\$(?!\$).*?(?<!\\)\$", " MATH ", text)
    return text


def iter_body_lines(lines: list[TexLine]) -> Iterator[tuple[TexLine, list[str], str]]:
    """
    Yield (TexLine, env_stack, current_section_title) for lines inside \\begin{document}..
    \\end{document} (or all lines if no \\begin{document} is present, e.g. standalone section files).
    """
    has_doc = any(r"\begin{document}" in ln.code for ln in lines)
    in_doc = not has_doc
    env_stack: list[str] = []
    current_section = ""

    begin_re = re.compile(r"\\begin\{([^}]+)\}")
    end_re = re.compile(r"\\end\{([^}]+)\}")
    sec_re = re.compile(r"\\section\*?\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}")

    for ln in lines:
        c = ln.code
        if not in_doc:
            if r"\begin{document}" in c:
                in_doc = True
            continue
        if r"\end{document}" in c:
            break

        ms = sec_re.search(c)
        if ms:
            current_section = ms.group(1).strip()

        # Track environments beginning on this line before yielding if full-line begin
        begins = [m.group(1) for m in begin_re.finditer(c)]
        ends = [m.group(1) for m in end_re.finditer(c)]

        for b in begins:
            if b != "document":
                env_stack.append(b)

        yield ln, list(env_stack), current_section

        for e in ends:
            if e in env_stack:
                # pop last matching env
                for i in range(len(env_stack) - 1, -1, -1):
                    if env_stack[i] == e:
                        env_stack.pop(i)
                        break


def extract_braced_arg(text: str, start_brace: int) -> tuple[str, int]:
    """Given index of '{', return (inner_content, end_index_inclusive)."""
    if start_brace >= len(text) or text[start_brace] != "{":
        return "", start_brace
    depth = 0
    i = start_brace
    while i < len(text):
        ch = text[i]
        if ch == "\\" and i + 1 < len(text):
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start_brace + 1 : i], i
        i += 1
    return text[start_brace + 1 :], len(text) - 1


def rel_loc(path: Path, cwd: Path | None = None) -> str:
    try:
        base = cwd or Path.cwd()
        return str(path.resolve().relative_to(base.resolve())).replace("\\", "/")
    except Exception:
        return path.name
