# Mathematical Notation and Theoretical Analysis

Applies **Axiom 1 (Cognitive Economy)**, **Axiom 3 (Scientific Argumentation)**, and **Axiom 5 (Mechanize Syntax)** to equations, symbols, and proofs.

## 1. Notation and Equation Economy

- **Essential equations only:** Retain only the equations and symbols strictly needed to specify the method unambiguously. Remove rarely reused intermediate variables, textbook derivations, and verbose algebraic expansions.
- **Prose over symbol clutter:** If a feature concatenation, standard forward pass, or routine loss term is never referenced by symbol later, describe it in concise prose instead of introducing throwaway symbols.
- **Limit loss terms:** Avoid enumerating many separate loss terms in a total training objective, which signals ad-hoc design. Group related terms cleanly.
- **Restrict calligraphic letters (`MATHCAL_OVERUSE` radar):** Reserve `\mathcal{...}` for standard conventions such as Gaussian distributions (`\mathcal{N}`). Use regular letters for ordinary sets, spaces, and matrices.
- **Avoid exotic operators:**
  - Prefer intuitive component forms over fractional negative matrix powers (such as $R_y^{-1/2}$).
  - Prefer standard `+`, `-`, and `\max(x, 0)` over custom operators (`\oplus`, `\ominus`, `[x]_+`).
  - Prevent summation or loop dummy indices (`j`, `t`) from colliding with core state or signal variables.
- **Explain unfamiliar notation first:** Before introducing unusual English mathematical terms (such as `closed-form`) or non-standard notation, briefly explain their meaning and prevalence in the field to the author.

## 2. Reader-Friendly Equation Presentation

- **Optimize for clarity and low cognitive load:** Organize symbol definitions and equations in the order that guides the reader most naturally and minimizes mental overhead.
- **Keep display equations uncluttered:** Place auxiliary index sets (such as $i \in \{x, y, \theta\}$) inside the `where` clause below the equation whenever putting them inline crowds the formula.
- **Cross-check symbol alignment:** Verify that every symbol in Methodology matches the exact notation in figures, tables, algorithms, and captions.

## 3. Equation Punctuation and LaTeX Hard Gates (Script-Checked)

- Treat every display equation as grammatically part of its enclosing sentence, ending with a comma or period as syntax requires.
- **Before an equation (`EQ_PRECEDING_COLON`):** Never place a colon after `is`, `given by`, `expressed as`, or `defined as`. Use a colon only after a complete grammatical sentence introducing a condition or list.
- **After an equation (`EQ_AFTER_UPPER_NO_BLANK` / `EQ_AFTER_WHERE_BLANK`):**
  - If followed by lowercase variable definitions (`where ...` or `with ...`), leave **no blank line** after `\end{equation}` so the continuation stays flush left.
  - If followed by a new capitalized sentence or paragraph, insert **one blank line** after `\end{equation}` to produce proper indentation.
- **Environments (`EQ_NONUMBER`):** Use `equation` for numbered display equations and `equation*` for unnumbered equations. Never combine `equation` with `\nonumber` or `\notag` (triggers `hyperref` duplicate anchor warnings).

## 4. Theoretical Analysis Strategy

- **Pure derivation only:** Derive theoretical results strictly from stated assumptions and mathematical relations. Never treat specific empirical numbers as derivation premises; numeric values may appear only as brief illustrative remarks.
- **Motivation and engineering meaning:** Open theoretical analysis by explaining why the property matters for the system and what physical or engineering guarantee the result provides.
- **Match theoretical form to system class (Axiom 4):**
  - **Pure analytical systems:** Provide rigorous stability or convergence proofs cleanly structured (using an Appendix only when proofs are genuinely lengthy and accepted by target-venue norms).
  - **Learning-in-the-loop engineering papers:** Do not force bloated `Proposition / Lemma / Theorem` chains plus long Appendices onto black-box deep-learning components, which invites strict control-theory attacks. Follow published target-venue papers: integrate single-step properties where relevant and include a concise, non-defensive analysis/properties subsection (named naturally for the paper) stating key boundedness or performance guarantees.
- **Strict scope matching:** Label local or practical boundedness accurately; state assumptions and operating boundaries plainly without defensive hedging.
