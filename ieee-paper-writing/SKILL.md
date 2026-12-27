---
name: ieee-paper-writing
description: >-
  Write, restructure, polish, audit, and review English IEEE Transactions and
  conference manuscripts in LaTeX. Use when drafting or revising abstracts,
  introductions, related work, methodology, theoretical analysis, experiments,
  figures, tables, algorithms, or references, when removing AI-flavored prose,
  when running pre-submission LaTeX, BibTeX, terminology, and number-consistency
  checks, or when conducting blind mock reviews and rebuttals. Also applies in
  strict partial-adaptation mode when the user explicitly requests this skill
  for non-IEEE technical writing (mathematical modeling papers, lab reports,
  theses, or Chinese academic drafts).
---

# IEEE Paper Writing (v2)

Write and revise English academic manuscripts to published IEEE Transactions standards. Reason from six first-principles axioms, calibrate dynamically to target-venue papers, and enforce mechanical rules through deterministic scripts.

## Six First-Principles Axioms

1. **Cognitive Economy:** Minimize reader mental effort per bit of technical information. Keep one topic per paragraph, prune unused symbols and setup trivia, and align text, figures, and tables.
2. **Subject-Focus and Weight Alignment:** Put the primary technical object, mechanism, or claim in the subject slot; allocate subsections, page budget, and figure span strictly by novelty weight.
3. **Scientific Argumentation, Not Lab Reporting or Self-Defense:** Write forward-flowing arguments (problem -> gap -> design -> evidence). Reject patch-thinking, early lab-report hedging, and defensive disclaimers.
4. **Empirical Venue Calibration:** Ground conventions in 5 to 10 recently published papers from the target IEEE venue (recorded in `venue-style-card.md`) rather than static generic habits.
5. **Mechanize Syntax, Reason Semantics:** Delegate 100% decidable syntax, BibTeX, terminology, and numeric checks to `scripts/`; reserve LLM judgment for semantic decisions such as `FIRST_PERSON_REVIEW`.
6. **Author Sovereignty and Surgical Edits:** Propose substantive changes in English and Chinese before editing `.tex`, touch only approved locations, and verify every edit via scripts and compilation.

## Operating Modes (Progressive Disclosure)

Route each request to one mode and read only the manuals required for that mode.

| Mode | Trigger | Read First | Run Scripts |
| :--- | :--- | :--- | :--- |
| **1. Bootstrap and Venue Calibration** | New paper, IEEE template migration, venue style survey | [02-storyline-and-sections.md](./references/02-storyline-and-sections.md), [06-review-and-workflow.md](./references/06-review-and-workflow.md), [project-writing-profile.md](./templates/project-writing-profile.md), [venue-style-card.md](./templates/venue-style-card.md) | `compile_check.py` |
| **2. Storyline and Restructuring** | Reordering sections, fixing paragraph roles, resolving logic gaps | [01-axioms-and-de-ai.md](./references/01-axioms-and-de-ai.md), [02-storyline-and-sections.md](./references/02-storyline-and-sections.md) | `lint_ieee_tex.py` |
| **3. Line Polish and Annotation Edits** | Removing AI prose, applying advisor or reviewer annotations | [01-axioms-and-de-ai.md](./references/01-axioms-and-de-ai.md), [06-review-and-workflow.md](./references/06-review-and-workflow.md) | `run_all_checks.py` |
| **4. Math, Figures, Tables, and Algorithms** | Pruning equations, shaping theory, auditing figures/tables/pseudocode | [03-math-and-theory.md](./references/03-math-and-theory.md), [04-figures-tables-and-algos.md](./references/04-figures-tables-and-algos.md) | `lint_ieee_tex.py`, `check_tables_and_figures.py`, `check_number_consistency.py` |
| **5. Pre-Submission Publication Audit** | Final check, BibTeX cleanup, micro-fixes, orphan tuning | [05-references-and-latex.md](./references/05-references-and-latex.md) | `fix_ieee_micro.py --dry-run`, `run_all_checks.py` |
| **6. Mock Review and Rebuttal** | Blind local review, triaging external/AI reviews, Response Letter | [06-review-and-workflow.md](./references/06-review-and-workflow.md) | None (read-only) |

## Non-Negotiable Workflow Gates

1. **Propose before editing:** Present rationale plus before/after English and Chinese drafts in chat and wait for explicit approval before editing `.tex` (exceptions: explicit direct authorization or pure layout/sync fixes).
2. **Strict edit scope:** Modify only approved targets, preserve approved prose, never sneak in unapproved transitions (`as detailed in Section ...`), and never narrow scope on your own.
3. **Benchmark before major rewrites:** Study 5 to 10 published papers from the target venue and fill `venue-style-card.md` (query `papermaster` first if available).
4. **English `.tex` single source of truth:** After every applied edit, sync the companion Chinese Markdown mirror if present, run `run_all_checks.py`, fix all `ERROR` findings, recompile PDF, and return clickable links to both files.
5. **Never fabricate numbers or guess code:** Use `/` placeholders for pending table cells, verify settings against the companion code repo, and ask when facts are uncertain.

## Non-IEEE Adaptation (Default-Strict)

Default mode is strict IEEE (`document_type: ieee`). Relax IEEE-only rules **only** when the user explicitly requests a non-IEEE genre (such as a mathematical modeling paper, lab report, thesis, or Chinese draft) or sets `document_type` in `project-writing-profile.md`:

- **Layer 1 (Always Enforced, Never Relaxed):** Cognitive economy (one topic per paragraph), Subject-Focus Principle, de-AI restraint (no defensive disclaimers, AI cliches, or transition clusters; English prose still bans em-dashes, semicolons, explanatory colons, and parenthetical asides), notation economy, mechanism-over-telemetry analysis, zero fabrication (`/` placeholders), terminology/numeric/table consistency, propose-before-editing, and strict edit scope.
- **Layer 2 (Overrideable Only When Conflicting With Target Genre/Template):** IEEE-specific section phrasing (`... is proposed in this article.`, roadmap close, 150-word Intro cap, 0 citations in Conclusion, ~40 references, anti-lab-report framing), IEEE BibTeX rules (`@IEEEtranBSTCTL`, `xdoi`, IEEE abbreviations/months/`Art. no.`), `IEEEproof`, and LaTeX-only rules (`~`, `\emph{et al.}`, `\end{equation}`, `pdflatex`) on non-LaTeX drafts (or English lexical regexes on Chinese-only prose).
- **Explicit-Waiver Gate:** Never silently skip rules. Before drafting or editing in non-IEEE mode, state in 2 to 3 lines which Layer 2 items are waived for the target genre; all unmentioned rules stay active. See Section 7 of [06-review-and-workflow.md](./references/06-review-and-workflow.md) for the genre matrix.

## Deterministic Verification Scripts

All scripts use Python 3 standard library only and support `--json`. When `--profile` is passed, `run_all_checks.py` automatically loads project overrides and canonical terminology from `project-writing-profile.md`.

- **Supported input formats:** LaTeX (`.tex`, `.ltx`), Markdown (`.md`, `.markdown`, `.qmd`, `.rmd`), plain text (`.txt`, `.rst`, `.org`, `.adoc`, or piped `--stdin`), Word (`.docx`), OpenDocument (`.odt`), HTML (`.html`, `.htm`), and RTF (`.rtf`). Non-LaTeX inputs automatically run prose/de-AI lint, table decimal checks, prose-to-table numeric checks, and terminology checks while skipping LaTeX-only steps (`check_ieee_bib`, `compile_check`).
- **Unsupported-format fallback (mandatory):** When reviewing or polishing an unsupported format (such as `.pdf`, legacy `.doc`, `.pages`, `.pptx`, or pasted chat text), do **not** skip deterministic checks. Extract plain text or convert to `.txt`, `.md`, `.docx`, or `.tex` (or pipe the extracted text directly via `--stdin`) and run `run_all_checks.py` / `lint_ieee_tex.py` / `check_terminology.py` on the extracted text.

```bash
# Unified publication check on LaTeX, Markdown, plain text, DOCX, ODT, HTML, or RTF
python scripts/run_all_checks.py --tex manuscript/main.tex --profile project-writing-profile.md --zh manuscript_zh.md
python scripts/run_all_checks.py --input draft.docx --profile project-writing-profile.md

# Check unformatted plain text or extracted snippets via stdin
python scripts/lint_ieee_tex.py --stdin < draft.txt
python scripts/run_all_checks.py --stdin --format markdown --profile project-writing-profile.md < draft.md

# Preview safe mechanical micro-fixes for LaTeX/BibTeX (units ~, ordinals, et al., equation blanks, published doi->xdoi)
python scripts/fix_ieee_micro.py --tex manuscript/main.tex --bib manuscript/references.bib --dry-run

# Individual targeted scripts
python scripts/lint_ieee_tex.py manuscript/main.tex
python scripts/check_tables_and_figures.py manuscript/main.tex
python scripts/check_ieee_bib.py --tex manuscript/main.tex --bib manuscript/references.bib
python scripts/check_terminology.py --input manuscript/main.tex --profile project-writing-profile.md
python scripts/check_number_consistency.py manuscript/main.tex
python scripts/verify_bilingual_sync.py --tex manuscript/main.tex --zh manuscript_zh.md
python scripts/compile_check.py manuscript/main.tex
```
