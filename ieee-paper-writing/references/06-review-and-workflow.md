# Mock Review, Rebuttal, and Human-AI Collaboration Workflow

Applies **Axiom 4 (Empirical Venue Calibration)** and **Axiom 6 (Author Sovereignty and Surgical Edits)**.

## 1. Blind Local Mock Review Rules

When asked for a mock review of a local PDF or LaTeX draft:

1. **Strict local blind mode:** Do not search the web or inspect external repos. Evaluate only the provided manuscript and supplementary material.
2. **Domain-expert standard, zero AI nitpicking:**
   - Do **not** penalize boundaries the authors already state transparently in limitations or future work (such as public paired-data shortages).
   - Do **not** demand first-principles justification for standard, widely adopted off-the-shelf building blocks that are not claimed as core contributions.
   - Do **not** apply social-science statistical standards to compact engineering user studies or demand pure-math attribution proofs from empirical ablations.
   - Distinguish fair-comparison protocol constraints from method flaws: judge whether the proposed method outperforms baselines under matched settings rather than inventing artificial internal-reference complaints.
3. **Structured review output:**
   - **Summary (2 to 3 sentences):** Accurate restatement of problem, method, and main claim.
   - **Strengths (3 to 4 bullets):** Concrete technical and empirical merits.
   - **Major Concerns (ranked by impact):** Genuine gaps in technical soundness, theory-experiment alignment, baseline fairness, ablation decoupling, or missing evidence that could cause rejection.
   - **Minor Issues and Presentation:** Notation mismatches, figure/table errors, unclear claims, citation/formatting defects.
   - **Actionable Revision Priority:** Group fixes into `P0` (must fix before submission), `P1` (high-value improvement), and `P2` (polish).

## 2. Triaging External or Third-Party AI Reviews

When the author pastes feedback from a colleague, advisor, peer reviewer, or another AI model:

1. **Never adopt blindly or copy third-party AI prose verbatim.** Filter every comment by four criteria: technical validity, storyline alignment, page budget, and the author's style standards.
2. **Classify every point before proposing edits:**
   - **Adopt:** Valid technical gap, factual/numerical inconsistency, genuine ambiguity, or clear presentation flaw.
   - **Adapt / Partial Adopt:** Valid underlying concern, but the suggested fix is bloated, defensive, or off-tone; propose a tighter, non-defensive revision.
   - **Push Back / Defer:** Misreading, nitpick on an acknowledged boundary, or out-of-scope demand.
3. **Protect core contributions:** Never downgrade or dilute main claims without explicit author approval.
4. **Cross-check numbers first:** Whenever a review flags a mismatch between tables, text, and Appendix, verify against raw experiment logs or code before proposing any prose change.

## 3. Rebuttal and Response Letter Drafting

- Confirm all revision decisions with the author before editing `.tex` files or finalizing the Response Letter.
- Structure each item cleanly: **Reviewer Comment (quoted concisely) -> Response (direct, respectful, evidence-backed) -> Manuscript Revision (exact section/table/page location and concise summary of change)**.
- Keep tone objective and collegial: avoid sycophantic filler and avoid combative phrasing. Verify 100% numeric consistency across Response Letter, main text, tables, and Appendix.

## 4. Approval Gate and Surgical Edit Scope

- **Propose before editing:** For any substantive text edit, structural change, new sentence, or rewritten paragraph, present the proposal in chat first and wait for explicit approval (`OK`, `apply`, `update`) before editing `.tex`.
- **Proposal format:** (1) Brief rationale (1 to 2 sentences), (2) Before and after **English** text, (3) Matching **Chinese** translation.
- **Direct-edit exceptions:** Explicit author authorization (`apply directly`), purely mechanical layout/sync tasks within an approved plan, or confirmed typographical/numerical errata (still preview any accompanying analysis rewrite).
- **Strict edit scope:** Touch only requested/approved locations; preserve approved wording; never insert unapproved transitions (`as detailed in Section ...`), unsolicited disclaimers, or scope narrowing. Treat author sample paragraphs as logical blueprints and rewrite them in idiomatic academic English. When merging co-author edits, display a clear three-way EN/ZH comparison (original, co-author, proposed merged).

## 5. Mandatory Post-Edit Delivery Loop and Phased Order

After every applied edit to `.tex` or `.bib`:
1. **Sync Chinese mirror** (if maintained) so sections, equations, tables, figures, and reference numbers stay 1:1 aligned.
2. **Run automated suite:** Execute `python scripts/run_all_checks.py --tex <main.tex> --profile project-writing-profile.md` (with `--zh` if present); fix every `ERROR` and review `WARNING` alerts (`FIRST_PERSON_REVIEW`, terminology drift, numeric mismatches).
3. **Compile PDF:** Run `scripts/compile_check.py` to confirm clean build.
4. **Git commit/push:** If `git_auto_push: true` in the project profile, commit verified rounds cleanly and push (report concrete causes if blocked).
5. **Deliver links:** Return clickable links to both the updated English PDF and the Chinese Markdown mirror.

**Phased revision order:** (1) Content and Storyline -> (2) Figures and Tables -> (3) Language Polish, Terminology, and References -> (4) Final Layout and Pure TeX Orphan Tuning.

## 6. Project Profile and Venue Style Card Maintenance

- Maintain `project-writing-profile.md` (or `agent.md`) concisely in the manuscript root: record confirmed project overrides, canonical terminology, locked sections, companion code repo path, and dated decisions without pre-locking unapproved scientific claims.
- Maintain `venue-style-card.md` from Mode 1 benchmarking so every section rewrite calibrates to real target-venue norms.
- Track multi-round edit queues in an external checklist (Chinese preferred if the author uses Chinese); never leave red temporary memos inside the submission `.tex`.

## 7. Non-IEEE Genre Adaptation Matrix

Apply only when the user explicitly specifies a non-IEEE genre or sets `document_type` in `project-writing-profile.md`. Layer 1 core rules (structure clarity, Subject-Focus, de-AI prose, mechanism analysis, zero fabrication, table/number/term consistency, approval gate) remain active; list waived Layer 2 items explicitly before editing.

| Target Genre (`document_type`) | Layer 2 Items Allowed to Override | Still Strictly Enforced |
| :--- | :--- | :--- |
| **Mathematical Modeling (`modeling_contest`)** | Contest section flow (problem restatement, assumptions, modeling/solving, sensitivity, strengths/weaknesses); restrained `we/our` in English contests; reference count and IEEE BibTeX format. | De-AI prose, clean notation economy, mechanism/sensitivity analysis, table/number/term consistency, zero fabrication. |
| **Lab / Experiment Report (`lab_report`)** | Standard report flow (objective, principles, procedure, results, discussion); required hardware/parameter logs; omit literature-review Introduction rules and anti-lab-report framing. | Mechanism analysis over raw number dumping, uniform table decimals, figure/number parity, zero fabrication, surgical edits. |
| **Thesis / Dissertation (`thesis`)** | Chapter hierarchy, full literature review, textbook background derivations, standalone limitations/future-work chapter, university template and citation standard (such as GB/T 7714). | Coarse-to-fine storyline, one topic per paragraph, de-AI restraint, notation economy, terminology/number/table consistency. |
| **Other Venue / Non-LaTeX / Chinese Draft (`other_venue`)** | Target venue template and citation style; LaTeX-only checks (`~`, `\emph{et al.}`, `check_ieee_bib`, `compile_check`) on non-LaTeX files; English lexical regexes on Chinese-only prose. | All Layer 1 writing axioms, multi-format script checks (convert or extract unsupported formats such as `.pdf`/`.doc` to plain text or pipe via `--stdin`), terminology checks, zero fabrication, and propose-before-editing gate. |
