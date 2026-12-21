# Project Writing Profile

Copy this template to your manuscript root as `project-writing-profile.md`. Scripts (`run_all_checks.py` and `check_terminology.py`) parse the `Script Overrides` bullets and the `Canonical Terminology` table directly. Keep entries concise and dated.

## 1. Manuscript Metadata

- `document_type`: `ieee` (options: `ieee`, `modeling_contest`, `lab_report`, `thesis`, `other_venue`)
- `target_venue`: `IEEE Transactions on Industrial Electronics (IEEE TIE)`
- `english_main_tex`: `manuscript/main.tex`
- `bib_file`: `manuscript/references.bib`
- `chinese_mirror_md`: `manuscript_zh.md`
- `companion_code_repo`: ``
- `git_auto_push`: `false`

## 2. Script Overrides

- `first_person_policy`: `review`
- `etal_style`: `italic`
- `require_ieee_abrv`: `false`
- `skip_ieee_bib_rules`: `false`
- `table_second_best_underline`: `false`
- `self_citation_authors`: ``
- `max_intro_paragraph_words`: `150`
- `target_reference_count`: `40`

## 3. Locked Sections and Scope

- **Approved / Preserve-First Sections:** (list sections that should only receive surgical edits)
- **Active Revision Focus:** (current target section or round)
- **Pending Experimental Placeholders (`/`):** (list tables or figures awaiting final runs)

## 4. Canonical Terminology and Acronyms

| Concept | Canonical English Term | Acronym (First Use) | Forbidden Drift / Synonyms |
| :--- | :--- | :--- | :--- |
| Example task | trajectory tracking | none | path following, route tracking |
| Example system | wheeled mobile robot | WMR | autonomous car, ground car |

## 5. Dated Project Decisions

- `YYYY-MM-DD`: (Record concrete project-level writing decisions confirmed by the author.)
