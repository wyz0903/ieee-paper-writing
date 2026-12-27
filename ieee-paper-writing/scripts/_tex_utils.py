"""Shared lightweight LaTeX and multi-format document helpers for IEEE paper checking scripts."""

from __future__ import annotations

import html as html_mod
import re
import sys
import zipfile
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterator
from xml.etree import ElementTree as ET

# Ensure UTF-8 stdio on Windows consoles (avoids GBK crashes when reading stdin or printing Unicode/JSON)
for _stream in (sys.stdin, sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


@dataclass
class TexLine:
    file: Path
    line_no: int
    raw: str
    code: str  # raw with LaTeX % comments stripped (for tex) or normalized text (for non-tex)


class UnsupportedFormatError(ValueError):
    """Raised when an input file is a binary or unsupported document format."""


INPUT_RE = re.compile(r"\\(?:input|include)\s*\{([^}]+)\}")

FORMAT_CHOICES = ("auto", "tex", "markdown", "plain", "docx", "odt", "html", "rtf")

EXT_TO_FORMAT = {
    ".tex": "tex",
    ".ltx": "tex",
    ".md": "markdown",
    ".markdown": "markdown",
    ".qmd": "markdown",
    ".rmd": "markdown",
    ".txt": "plain",
    ".text": "plain",
    ".rst": "plain",
    ".org": "plain",
    ".adoc": "plain",
    ".asciidoc": "plain",
    ".docx": "docx",
    ".odt": "odt",
    ".html": "html",
    ".htm": "html",
    ".xhtml": "html",
    ".rtf": "rtf",
}

UNSUPPORTED_BINARY_EXTS = {
    ".pdf", ".doc", ".pages", ".ppt", ".pptx", ".xls", ".xlsx", ".epub",
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tiff", ".zip", ".7z", ".rar",
}

PLAIN_HEADING_RE = re.compile(
    r"^\s*(?:(?:[IVX]+|\d+(?:\.\d+)*)\.?\s+)?"
    r"(Abstract|Introduction|Related\s+Work|Background|Methodology|Method|Proposed\s+Method|"
    r"Experiments?|Experimental\s+Setup|Experimental\s+Results|Results?|Evaluation|Ablation\s+Study|"
    r"Discussion|Limitations?|Conclusion|Conclusions|References|Appendix)\s*$",
    re.IGNORECASE,
)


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


def detect_format(path: Path | None, fmt: str = "auto") -> str:
    """Detect input document format or raise UnsupportedFormatError with actionable fallback advice."""
    if fmt and fmt != "auto":
        return fmt
    if path is None or str(path) == "-":
        return "plain"
    ext = path.suffix.lower()
    if ext in EXT_TO_FORMAT:
        return EXT_TO_FORMAT[ext]
    if ext in UNSUPPORTED_BINARY_EXTS:
        raise UnsupportedFormatError(
            f"Unsupported format '{ext}' for '{path.name}'. "
            "Extract plain text or convert to .txt, .md, .docx, or .tex, or pipe extracted text via --stdin."
        )
    if path.exists() and path.is_file():
        sample = path.read_bytes()[:4096]
        if b"\x00" in sample:
            raise UnsupportedFormatError(
                f"Binary file '{path.name}' is not directly supported. "
                "Extract plain text or convert to .txt, .md, .docx, or .tex, or pipe extracted text via --stdin."
            )
    return "plain"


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
            cand = base_dir / rel
            if cand.suffix == "":
                cand = cand.with_suffix(".tex")
            if cand.exists():
                lines.extend(load_tex_lines(cand, seen))
    return lines


def _format_pipe_table(rows: list[list[str]]) -> list[str]:
    if not rows:
        return []
    width = max(len(r) for r in rows)
    out: list[str] = []
    for idx, row in enumerate(rows):
        padded = [re.sub(r"\s+", " ", c).strip().replace("|", "/") for c in row] + [""] * (width - len(row))
        out.append("| " + " | ".join(padded) + " |")
        if idx == 0:
            out.append("| " + " | ".join(["---"] * width) + " |")
    return out


def _extract_docx_text(path: Path) -> list[str]:
    """Extract headings, paragraphs, and pipe tables from a .docx file using Python stdlib only."""
    w_ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    try:
        with zipfile.ZipFile(path, "r") as zf:
            xml_bytes = zf.read("word/document.xml")
    except Exception as exc:
        raise UnsupportedFormatError(f"Failed to read .docx archive '{path.name}': {exc}") from exc

    root = ET.fromstring(xml_bytes)
    body = root.find(f"{w_ns}body")
    if body is None:
        return []

    def para_text(p_el: ET.Element) -> str:
        parts: list[str] = []
        for el in p_el.iter():
            if el.tag == f"{w_ns}t" and el.text:
                parts.append(el.text)
            elif el.tag == f"{w_ns}tab":
                parts.append(" ")
            elif el.tag == f"{w_ns}br":
                parts.append("\n")
        return "".join(parts).strip()

    def heading_level(p_el: ET.Element) -> int:
        ppr = p_el.find(f"{w_ns}pPr")
        if ppr is None:
            return 0
        pstyle = ppr.find(f"{w_ns}pStyle")
        if pstyle is None:
            return 0
        val = (pstyle.attrib.get(f"{w_ns}val") or "").strip()
        m = re.match(r"^(?:Heading|标题)\s*([1-6])$", val, re.IGNORECASE)
        if m:
            return int(m.group(1))
        if val.lower() == "title":
            return 1
        return 0

    out: list[str] = []
    for child in body:
        if child.tag == f"{w_ns}p":
            txt = para_text(child)
            if not txt:
                continue
            lvl = heading_level(child)
            if lvl > 0:
                out.append(f"{'#' * lvl} {txt}")
            else:
                out.extend(txt.splitlines())
            out.append("")
        elif child.tag == f"{w_ns}tbl":
            rows: list[list[str]] = []
            for tr in child.findall(f"{w_ns}tr"):
                cells: list[str] = []
                for tc in tr.findall(f"{w_ns}tc"):
                    c_txt = " ".join(para_text(p) for p in tc.findall(f"{w_ns}p") if para_text(p))
                    cells.append(c_txt)
                if any(cells):
                    rows.append(cells)
            if rows:
                out.extend(_format_pipe_table(rows))
                out.append("")
    return out


def _extract_odt_text(path: Path) -> list[str]:
    """Extract headings, paragraphs, and pipe tables from an .odt file using Python stdlib only."""
    office_ns = "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}"
    text_ns = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
    table_ns = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
    try:
        with zipfile.ZipFile(path, "r") as zf:
            xml_bytes = zf.read("content.xml")
    except Exception as exc:
        raise UnsupportedFormatError(f"Failed to read .odt archive '{path.name}': {exc}") from exc

    root = ET.fromstring(xml_bytes)
    text_body = root.find(f".//{office_ns}text")
    if text_body is None:
        return []

    def el_text(el: ET.Element) -> str:
        return re.sub(r"\s+", " ", "".join(el.itertext())).strip()

    out: list[str] = []
    for child in text_body:
        if child.tag == f"{text_ns}h":
            txt = el_text(child)
            if txt:
                raw_lvl = child.attrib.get(f"{text_ns}outline-level", "1")
                lvl = min(6, max(1, int(raw_lvl))) if raw_lvl.isdigit() else 1
                out.append(f"{'#' * lvl} {txt}")
                out.append("")
        elif child.tag == f"{text_ns}p":
            txt = el_text(child)
            if txt:
                out.append(txt)
                out.append("")
        elif child.tag == f"{table_ns}table":
            rows: list[list[str]] = []
            for tr in child.findall(f".//{table_ns}table-row"):
                cells = [el_text(tc) for tc in tr.findall(f"{table_ns}table-cell")]
                if any(cells):
                    rows.append(cells)
            if rows:
                out.extend(_format_pipe_table(rows))
                out.append("")
    return out


class _HtmlDocExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.lines: list[str] = []
        self._skip_depth = 0
        self._heading_level = 0
        self._buf: list[str] = []
        self._in_table = False
        self._table_rows: list[list[str]] = []
        self._cur_row: list[str] = []
        self._in_cell = False

    def _flush_buf(self, prefix: str = "") -> None:
        txt = re.sub(r"\s+", " ", "".join(self._buf)).strip()
        self._buf.clear()
        if txt:
            self.lines.append(f"{prefix}{txt}")
            self.lines.append("")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in ("script", "style", "head", "noscript"):
            self._skip_depth += 1
            return
        if self._skip_depth > 0:
            return
        if t in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._flush_buf()
            self._heading_level = int(t[1])
        elif t == "table":
            self._flush_buf()
            self._in_table = True
            self._table_rows = []
        elif t == "tr" and self._in_table:
            self._cur_row = []
        elif t in ("td", "th") and self._in_table:
            self._in_cell = True
            self._buf.clear()
        elif t in ("p", "li", "blockquote", "pre"):
            self._flush_buf()
        elif t == "br":
            self._buf.append("\n")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("script", "style", "head", "noscript"):
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if self._skip_depth > 0:
            return
        if t in ("h1", "h2", "h3", "h4", "h5", "h6"):
            lvl = self._heading_level or int(t[1])
            self._heading_level = 0
            self._flush_buf(f"{'#' * lvl} ")
        elif t in ("td", "th") and self._in_cell:
            cell_txt = re.sub(r"\s+", " ", "".join(self._buf)).strip()
            self._buf.clear()
            self._cur_row.append(cell_txt)
            self._in_cell = False
        elif t == "tr" and self._in_table:
            if any(self._cur_row):
                self._table_rows.append(self._cur_row)
            self._cur_row = []
        elif t == "table" and self._in_table:
            self._in_table = False
            if self._table_rows:
                self.lines.extend(_format_pipe_table(self._table_rows))
                self.lines.append("")
            self._table_rows = []
        elif t in ("p", "li", "blockquote", "pre", "div"):
            if not self._in_table:
                self._flush_buf()

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            self._buf.append(html_mod.unescape(data))


def _extract_html_text(path: Path) -> list[str]:
    raw = path.read_text(encoding="utf-8", errors="replace")
    parser = _HtmlDocExtractor()
    parser.feed(raw)
    parser._flush_buf()
    return parser.lines


def _extract_rtf_text(path: Path) -> list[str]:
    """Lightweight stdlib RTF-to-plain-text extractor."""
    raw = path.read_text(encoding="latin-1", errors="replace")
    skip_destinations = {
        "fonttbl", "colortbl", "stylesheet", "info", "pict", "object",
        "header", "footer", "headerl", "headerr", "footerl", "footerr",
        "listtable", "listoverridetable", "revtbl", "rsidtbl", "generator",
    }
    out: list[str] = []
    stack: list[bool] = []
    ignorable = False
    i = 0
    n = len(raw)

    while i < n:
        ch = raw[i]
        if ch == "{":
            stack.append(ignorable)
            i += 1
            if i + 1 < n and raw[i : i + 2] == r"\*":
                ignorable = True
                i += 2
            continue
        if ch == "}":
            ignorable = stack.pop() if stack else False
            i += 1
            continue
        if ch == "\\":
            i += 1
            if i >= n:
                break
            nxt = raw[i]
            if nxt in ("\\", "{", "}"):
                if not ignorable:
                    out.append(nxt)
                i += 1
            elif nxt == "'":
                hex_s = raw[i + 1 : i + 3]
                if len(hex_s) == 2 and all(c in "0123456789abcdefABCDEF" for c in hex_s):
                    if not ignorable:
                        out.append(bytes([int(hex_s, 16)]).decode("cp1252", errors="replace"))
                    i += 3
                else:
                    i += 1
            elif nxt == "~":
                if not ignorable:
                    out.append(" ")
                i += 1
            elif nxt == "\n" or nxt == "\r":
                if not ignorable:
                    out.append("\n")
                i += 1
            elif nxt.isalpha():
                m = re.match(r"([a-zA-Z]+)(-?\d+)? ?", raw[i:])
                if m:
                    word, param = m.group(1), m.group(2)
                    i += m.end()
                    if word in skip_destinations:
                        ignorable = True
                    elif not ignorable:
                        if word in ("par", "line"):
                            out.append("\n")
                        elif word == "tab":
                            out.append(" ")
                        elif word == "emdash":
                            out.append("—")
                        elif word == "endash":
                            out.append("--")
                        elif word == "u" and param is not None:
                            codepoint = int(param)
                            if codepoint < 0:
                                codepoint += 65536
                            out.append(chr(codepoint))
                            if i < n and raw[i] not in ("\\", "{", "}"):
                                i += 1
                else:
                    i += 1
            else:
                i += 1
            continue
        if ch not in ("\r", "\n") and not ignorable:
            out.append(ch)
        i += 1

    text = "".join(out)
    return text.splitlines()


def load_document_lines(
    path: Path | None = None,
    *,
    text: str | None = None,
    fmt: str = "auto",
) -> tuple[list[TexLine], str]:
    """Load any supported text/document format (or stdin text) into TexLine records."""
    doc_format = detect_format(path, fmt)
    vpath = path.resolve() if (path is not None and str(path) != "-") else Path("<stdin>")

    if doc_format == "tex":
        if text is not None:
            lines = [
                TexLine(file=vpath, line_no=idx, raw=raw, code=strip_comment(raw))
                for idx, raw in enumerate(text.splitlines(), start=1)
            ]
            return lines, "tex"
        assert path is not None
        return load_tex_lines(path), "tex"

    if text is not None:
        raw_lines = text.splitlines()
    else:
        assert path is not None
        if doc_format == "docx":
            raw_lines = _extract_docx_text(path)
        elif doc_format == "odt":
            raw_lines = _extract_odt_text(path)
        elif doc_format == "html":
            raw_lines = _extract_html_text(path)
        elif doc_format == "rtf":
            raw_lines = _extract_rtf_text(path)
        else:
            raw_lines = path.read_text(encoding="utf-8", errors="replace").splitlines()

    lines = [
        TexLine(file=vpath, line_no=idx, raw=raw, code=raw)
        for idx, raw in enumerate(raw_lines, start=1)
    ]
    return lines, doc_format


def strip_inline_math(text: str) -> str:
    """Replace $...$ and \\(...\\) inline math with a neutral placeholder."""
    text = re.sub(r"\\\(.*?\\\)", " MATH ", text)
    # Match single-dollar inline math without crossing $$
    text = re.sub(r"(?<!\\)(?<!\$)\$(?!\$).*?(?<!\\)\$", " MATH ", text)
    return text


def strip_markdown_for_prose(line: str) -> str:
    """Clean Markdown / plain-text markup while keeping visible prose intact."""
    s = strip_inline_math(line)
    # Strip fenced inline code spans
    s = re.sub(r"`[^`]+`", " CODE ", s)
    # Strip images ![alt](url)
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", s)
    # Convert links [label](url) -> label
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    # Strip bare URLs so colons in https:// do not trigger EXPLANATORY_COLON
    s = re.sub(r"https?://\S+", " ", s)
    # Strip leading blockquote markers and Markdown bullet/numbered markers
    s = re.sub(r"^\s*(?:>\s*)+", "", s)
    s = re.sub(r"^\s*[-*+]\s+", "", s)
    # Unwrap bold/italic emphasis
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"__([^_]+)__", r"\1", s)
    s = re.sub(r"(?<!\w)\*([^*]+)\*(?!\w)", r"\1", s)
    s = re.sub(r"(?<!\w)_([^_]+)_(?!\w)", r"\1", s)
    return s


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

        begins = [m.group(1) for m in begin_re.finditer(c)]
        ends = [m.group(1) for m in end_re.finditer(c)]

        for b in begins:
            if b != "document":
                env_stack.append(b)

        yield ln, list(env_stack), current_section

        for e in ends:
            if e in env_stack:
                for i in range(len(env_stack) - 1, -1, -1):
                    if env_stack[i] == e:
                        env_stack.pop(i)
                        break


def iter_document_lines(
    lines: list[TexLine],
    doc_format: str,
) -> Iterator[tuple[TexLine, list[str], str]]:
    """Yield (TexLine, env_stack, current_section_title) for both LaTeX and non-TeX documents."""
    if doc_format == "tex":
        yield from iter_body_lines(lines)
        return

    current_section = ""
    in_abstract = False
    in_frontmatter = False
    in_fence = False
    fence_marker = ""
    in_math_block = False

    md_heading_re = re.compile(r"^\s*(#{1,6})\s+(.+?)\s*#*\s*$")

    for idx, ln in enumerate(lines):
        s = ln.code.strip()

        # YAML frontmatter at top of Markdown
        if idx == 0 and doc_format == "markdown" and s == "---":
            in_frontmatter = True
            yield ln, ["frontmatter"], current_section
            continue
        if in_frontmatter:
            yield ln, ["frontmatter"], current_section
            if s in ("---", "..."):
                in_frontmatter = False
            continue

        # Fenced code blocks (``` or ~~~)
        fm = re.match(r"^(`{3,}|~{3,})", s)
        if fm:
            if not in_fence:
                in_fence = True
                fence_marker = fm.group(1)[0]
                yield ln, ["verbatim"], current_section
                continue
            elif s.startswith(fence_marker * 3):
                in_fence = False
                fence_marker = ""
                yield ln, ["verbatim"], current_section
                continue
        if in_fence:
            yield ln, ["verbatim"], current_section
            continue

        # Display math blocks $$ ... $$
        if s == "$$":
            in_math_block = not in_math_block
            yield ln, ["equation"], current_section
            continue
        if in_math_block:
            yield ln, ["equation"], current_section
            continue

        # Markdown / extracted headings (# .. ######)
        mh = md_heading_re.match(ln.code)
        if mh:
            title = mh.group(2).strip()
            current_section = title
            in_abstract = "abstract" in title.lower()
            yield ln, ["heading"], current_section
            continue

        # Plain-text standalone section headers
        if doc_format in ("plain", "rtf") and PLAIN_HEADING_RE.match(s):
            current_section = s
            in_abstract = "abstract" in s.lower()
            yield ln, ["heading"], current_section
            continue

        # Pipe tables (Markdown or extracted from docx/odt/html)
        if s.startswith("|") and s.count("|") >= 2:
            yield ln, ["tabular"], current_section
            continue

        env_stack = ["abstract"] if in_abstract else []
        yield ln, env_stack, current_section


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
    if str(path) == "<stdin>":
        return "<stdin>"
    try:
        base = cwd or Path.cwd()
        return str(path.resolve().relative_to(base.resolve())).replace("\\", "/")
    except Exception:
        return path.name
