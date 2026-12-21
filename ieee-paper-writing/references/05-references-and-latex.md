# References, BibTeX, and LaTeX Publication Engineering

Applies **Axiom 4 (Venue Calibration)** and **Axiom 5 (Mechanize Syntax)**. Run `python scripts/check_ieee_bib.py`, `python scripts/fix_ieee_micro.py --dry-run`, and `python scripts/compile_check.py` before submission.

## 1. IEEE Bibliography Standards (Script-Checked)

- **Target scale and recency:** Calibrate total reference count against `venue-style-card.md` (around 40 tightly relevant references for IEEE Transactions, including recent papers from the past 1 to 2 years in the target venue).
- **Published versions over preprints (`ARXIV_PREPRINT`):** Replace `arXiv` preprints with peer-reviewed journal or conference versions unless a seminal preprint remains unpublished.
- **DOI discipline (`PUBLISHED_HAS_DOI` / `EARLY_ACCESS_MISSING_DOI`):**
  - Strip printed `doi` from formally published entries that already have volume/issue/page or article-number metadata (preserve the URL in `xdoi` via `fix_ieee_micro.py`).
  - Keep `doi` only on `Early Access` articles lacking page numbers.
- **Dates and pagination (`IEEE_ISSUE_MISSING_MONTH` / `ART_NO_FORMAT`):**
  - Include standard abbreviated `month` (`Jan.`, `Feb.`, ..., `Dec.`) for issue-numbered IEEE journals (`Mon. YYYY`). Continuous-volume and non-IEEE journals follow target-venue conventions.
  - Use `Art. no.` rather than `p.` for electronic article numbers. Omit redundant conference article numbers when target-venue examples omit them.
- **Author truncation (`BSTCTL_MISSING_ETAL`):** Configure `@IEEEtranBSTCTL` with `CTLuse_forced_etal = "yes"` and `CTLmax_names_forced_etal = "6"` so references with more than six authors abbreviate automatically to `First Author et al.` per IEEE style.
- **Venue abbreviations (`--require-abrv`):** When abbreviating journal or conference names, use standard IEEE abbreviations consistently (`IEEE Trans. Ind. Electron.`, `IEEE Trans. Robot.`, `IEEE Trans. Autom. Control`). If the target venue uses full titles, keep full titles consistently instead of inventing ad-hoc abbreviations.
- **No non-domain `[Online]` padding (`ONLINE_ENTRY`):** Do not cite out-of-domain `[Online]` web pages or datasets merely for conceptual definitions; cite peer-reviewed domain literature instead.
- **Self-citation discipline (`SELF_CITATION_RATIO`):** Keep group self-citations restrained and necessary. Never write `our previous work`; cite by author surname directly.
- **Clean insertion into approved prose:** When adding references to already approved paragraphs, insert citation keys into existing claims rather than appending artificial filler sentences. Drop any candidate paper that does not fit naturally.
- **Zero citations in Conclusion (`CITE_IN_CONCLUSION`) and key integrity (`MISSING_BIB_KEY` / `UNUSED_BIB_KEY`):** Verify every cited key exists in `.bib` and no dead uncited entries remain.

## 2. In-Text Citation and IEEE Micro-Typography (Script-Checked)

- **Author citations (`ET_AL_STYLE` / `ET_AL_MISSING_CITE`):** One or two authors list all surnames (`Smith [1]`, `Smith and Lee [2]`); three or more authors use `FirstAuthor \emph{et al.} [3]` (override via `--etal-style roman` only if template requires). Always attach `\cite{...}` immediately after `et al.`. Order numbering strictly by first appearance (`IEEEtran.bst`).
- **Acronyms (`ACRONYM_UNEXPANDED`):** Define each technical acronym once in the Abstract and once at first use in the Body as `Full Name (ACR)`, then use only `ACR`. Figures and tables must not introduce undefined acronyms. Standard units and IEEE-exempt abbreviations follow the IEEE Editorial Style Manual.
- **Ordinals (`ORDINAL_FORMAT`):** Write `$k$th`, `$i$th`, `$n$th` without hyphens or superscripts (never `k-th` or `$k^{th}$`).
- **Numbers and units (`UNIT_NBSP`):** Separate numeric values and units with a non-breaking space `~` (`0.09~s`, `1.84~mm`, `20~Hz`, `0.50~rad/s`).
- **Inline numbered sub-headings (`RUNIN_HEADING_COLON`):** End run-in numbered titles (`1) Diagnosis Comparison.`) with a period, not a colon.

## 3. LaTeX Engineering and Layout Hygiene

- **Template fidelity:** Follow the official target IEEE template's document class, section hierarchy, font sizes, and spacing without unauthorized layout hacks.
- **Clean submission package:** Remove unused macros, obsolete packages, commented-out draft blocks, red placeholder markings, and helper generation scripts before packaging. Keep internal checklists in an external memo file.
- **Defer layout tuning:** Do not fix page breaks or widows/orphans while text or figures are still changing. Run layout tuning once content freezes.
- **Pure TeX orphan elimination:** Fix single-word trailing lines (widows/orphans) via TeX typography rather than rewriting approved prose:
  - Load `\usepackage{microtype}`, set `\clubpenalty=10000` and `\widowpenalty=10000`.
  - Apply local `\looseness=-1` on offending paragraphs. Inside `IEEEproof`, place `\looseness=-1` inside the final paragraph without wrapping it in `{\looseness=-1\par}` so the QED square does not drop onto a new line.
- **Compact float spacing:** Inspect vertical gaps below tables and figures; avoid large dead gaps or float pileups in Appendices.
- **Zero-warning build gate (`compile_check.py`):** Final submission builds must pass with **0 Errors, 0 LaTeX/BibTeX Warnings, 0 Undefined References/Citations, and 0 Overfull `\hbox` warnings**.
