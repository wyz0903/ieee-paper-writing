# Figures, Tables, and Algorithm Pseudocode

Applies **Axiom 1 (Cognitive Economy)**, **Axiom 2 (Weight Alignment)**, and **Axiom 5 (Mechanize Syntax)**. Run `python scripts/check_tables_and_figures.py <file.tex>` and `python scripts/check_number_consistency.py <file.tex>` after editing tables, figures, or algorithms.

## 1. Table Standards (Partially Script-Checked)

- **Strict float ordering (`FLOAT_ORDER_MISMATCH` / `UNCITED_FLOAT`):** Table and figure appearance order must strictly match first citation order in the text. Never float a table or figure before its section, and cite every float in prose.
- **Single-rule three-line IEEE style (`TABLE_DOUBLE_RULE`):** Prefer single-rule IEEE three-line tables (`\toprule`, `\midrule`, `\bottomrule` or single `\hline`) over double rules (`\hline\hline`) for result tables.
- **Precision and highlighting (`TABLE_DECIMAL_INCONSISTENCY`):**
  - Keep identical decimal places within every numeric column (for example, all two decimals).
  - Bold the best value in each column (bold all tied best values). Do not unconditionally bold the proposed method's entire row. Optional conference override: underline second-best values when configured in `project-writing-profile.md`.
  - Place metric direction arrows (`\uparrow` / `\downarrow`) consistently in headers.
  - Center numeric data cells and vertically center multi-line headers.
- **Qualitative and summary tables:** Keep column headers concise and readable, ensure entries correspond cleanly with the terminology, analysis, and claims in the rest of the paper, and use vertical centering (`array` package `m{...}` columns) whenever multi-line rows benefit visually.
- **Zero caption-body duplication and numeric parity (`check_number_consistency.py`):** Captions explain only how to read the table; keep analytical conclusions in the body text. Sync every body and appendix number whenever table data updates.

## 2. Figure Standards

- **Content and alignment:**
  - Align 100% of module names, acronyms, and math symbols with the latest `.tex` text; remove deleted or undefined symbols from figures.
  - Omit embedded titles or caption sentences inside figure image files; put titles only in LaTeX `\caption{}`.
  - Match span to density (Axiom 2): reserve double-column (`figure*`) figures for high-density system architectures or multi-panel comparisons.
- **Architecture and mechanism diagrams:**
  - Enforce strict bounding-box alignment across parallel or stacked blocks, uniform container shapes per hierarchy level, uniform arrow heads, shortest non-crossing connectors, and balanced margins without dead whitespace.
  - Use `Times New Roman` throughout with 1 to 2 (at most 3) font-size tiers: equal hierarchy uses equal font size.
  - Encode semantics with color: identical concepts share a color, closely related modules share a hue family, sequential steps use tonal progression, and distinct stages use contrasting hues. Avoid muddy default palettes.
  - Render math formulas via LaTeX onto transparent backgrounds at locked aspect ratio before embedding in slides or vector diagrams. Reuse repeated symbol elements rather than redrawing them.
  - Keep diagrams abstract and uncluttered rather than hand-drawn or overloaded with intermediate tensor annotations. When using PPT, keep text in native editable text boxes rather than rasterized image-model text.
- **Quantitative plots:**
  - Export vector PDF/EPS or high-resolution plots (`>= 1200 dpi`).
  - Use dual encoding (color plus line style) for IEEE readability in grayscale print.
  - For shared-axis multi-column grids, label the y-axis only on the leftmost column.
  - Place zoomed insets in quiet corner regions, never over central curves.

## 3. Algorithm Pseudocode (Script-Checked)

- Model layout after published papers in `venue-style-card.md`.
- Use `algorithm` + `algorithmic` (redefining `\algorithmicrequire` / `\algorithmicensure` to `Input:` / `Output:`) to preserve clean hanging indentation in narrow IEEE two-column layouts.
- Keep title concise (`Workflow of ...`), compress `Input:` and `Output:` to one line of core symbols each (`ALGO_VERBOSE_IO`), fit each step onto one line when possible, and cite equations with IEEE `Eq.` / `Eqs.` notation (`ALGO_EQ_REF_STYLE`).
- Keep surrounding body text high-level so prose and pseudocode complement rather than repeat each other.
