# ieee-paper-writing

A cross-agent skill (Antigravity, Claude Code, Codex) for writing, restructuring, polishing, auditing, and reviewing English IEEE Transactions and conference manuscripts in LaTeX.

Built around **six first-principles axioms**, **six progressive-disclosure operating modes**, target-venue calibration templates, and **nine deterministic Python 3 standard-library verification scripts** (zero external dependencies).

## Structure

- [`ieee-paper-writing/SKILL.md`](./ieee-paper-writing/SKILL.md) — Entry point with the six axioms, six-mode router, workflow gates, and non-IEEE partial-adaptation rules
- `ieee-paper-writing/references/` — Six modular manuals loaded on demand:
  - `01-axioms-and-de-ai.md` — Subject-Focus Principle, punctuation and opener bans, de-AI rhythm, terminology discipline
  - `02-storyline-and-sections.md` — Coarse-to-fine storyline, one-topic paragraphs, section-by-section blueprint
  - `03-math-and-theory.md` — Notation economy, cognitive-load ordering, equation syntax, theory calibration
  - `04-figures-tables-and-algos.md` — Mechanism-over-telemetry experiments, baselines and ablations, IEEE tables, figures, algorithms
  - `05-references-and-latex.md` — IEEE BibTeX standards, in-text citations, micro-typography, pure-TeX orphan tuning
  - `06-review-and-workflow.md` — Blind local mock reviews, triaging external/AI feedback, human-AI approval loop
- `ieee-paper-writing/templates/` — `project-writing-profile.md` and `venue-style-card.md`
- `ieee-paper-writing/scripts/` — Nine Python 3 stdlib scripts (`run_all_checks.py`, `lint_ieee_tex.py`, `check_tables_and_figures.py`, `check_number_consistency.py`, `check_terminology.py`, `check_ieee_bib.py`, `verify_bilingual_sync.py`, `compile_check.py`, `fix_ieee_micro.py`)
- `ieee-paper-writing/evals/` — Positive/negative LaTeX & BibTeX fixtures, sample profile, and 12 evaluation cases

## Installation

### Option 1: Download the `.skill` archive (recommended)

Download `ieee-paper-writing.skill` from [GitHub Releases](https://github.com/wyz0903/ieee-paper-writing/releases) and extract it into your agent's skills directory (the archive contains the top-level `ieee-paper-writing/` folder):

- **Antigravity**: `~/.gemini/config/skills/`
- **Claude Code**: `~/.claude/skills/`
- **Codex**: `~/.codex/skills/`
- **Shared agents directory**: `~/.agents/skills/`

### Option 2: Install from this repository

**Windows (PowerShell):**

```powershell
# Copy into Antigravity, Claude Code, and Codex skill directories
powershell -ExecutionPolicy Bypass -File .\scripts\install_skill.ps1 -Target all

# Or link via directory junction so repository updates apply immediately
powershell -ExecutionPolicy Bypass -File .\scripts\install_skill.ps1 -Target all -Mode junction
```

**macOS / Linux (Bash):**

```bash
# Copy into Antigravity, Claude Code, and Codex skill directories
bash ./scripts/install_skill.sh --target all

# Or symlink so repository updates apply immediately
bash ./scripts/install_skill.sh --target all --mode symlink
```

## Deterministic Verification Scripts

All verification scripts require only Python 3 (standard library) and support `--json`. Beyond LaTeX (`.tex`/`.ltx`), `run_all_checks.py`, `lint_ieee_tex.py`, `check_tables_and_figures.py`, `check_number_consistency.py`, and `check_terminology.py` natively support Markdown (`.md`/`.qmd`/`.rmd`), plain text (`.txt`/`.rst`/`.org`/`.adoc` or `--stdin`), Word (`.docx`), OpenDocument (`.odt`), HTML (`.html`), and RTF (`.rtf`). For unsupported formats (such as `.pdf` or legacy `.doc`), extract plain text or convert to `.txt`/`.md`/`.tex` and pass the file or pipe via `--stdin`.

```bash
# Full publication audit (auto-loads project-writing-profile.md when present)
python ieee-paper-writing/scripts/run_all_checks.py \
  --tex path/to/main.tex \
  --bib path/to/references.bib \
  --profile path/to/project-writing-profile.md

# Audit non-LaTeX drafts (.md, .txt, .docx, .odt, .html, .rtf) or piped plain text
python ieee-paper-writing/scripts/run_all_checks.py --input path/to/draft.docx --profile path/to/project-writing-profile.md
python ieee-paper-writing/scripts/lint_ieee_tex.py --stdin < path/to/draft.txt

# Preview safe mechanical micro-fixes before applying (--dry-run by default)
python ieee-paper-writing/scripts/fix_ieee_micro.py \
  --tex path/to/main.tex \
  --bib path/to/references.bib
```

Works directly alongside [PaperMaster](https://github.com/wyz0903/PaperMaster) (literature search & citation grounding) and [ReviseMaster](https://github.com/wyz0903/ReviseMaster) (PDF annotation & side-by-side LaTeX review).

## License

[MIT](./LICENSE)
