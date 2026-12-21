# First-Principles Axioms and De-AI Language Standards

Run `python scripts/lint_ieee_tex.py <file.tex>` and `python scripts/check_terminology.py --tex <file.tex> --profile project-writing-profile.md` after every text edit. Fix all `ERROR` findings and review every `WARNING` alert (including `FIRST_PERSON_REVIEW`) before delivering a draft.

## 1. Axiom 2 in Prose: Subject-Focus Principle

Place the primary technical object, mechanism, phenomenon, or claim in the sentence subject slot. Avoid wasting the opening position on author actions, figure/table containers, vague pointers, or personified method labels.

- **Third-person and passive voice by default (`FIRST_PERSON_REVIEW` script radar):** When describing methods, algorithms, models, architectures, procedures, or performance, keep the technical object as the subject (passive voice is preferred whenever what is proposed matters more than the act of proposing it). Restrained first-person (`we`, `our`) is acceptable only when the sentence's semantic focus is attributing authorial contributions or core claims, regardless of whether the literal word `contribution` appears.
  - Bad (author action foregrounded): `We normalize the residuals and we test the model across seven settings.`
  - Good (technical object foregrounded): `Residuals are normalized before classification, and the model is evaluated across seven settings.`
  - Bad (contains `contribution`, yet describes an algorithm step): `We compute the contribution of each loss term at every iteration.`
  - Good: `The contribution of each loss term is computed at every iteration.`
  - Acceptable (semantic focus is authorial contribution): `In this article, we bridge online attack diagnosis and state recovery in one unified framework.`
- **Content over container (`FORBIDDEN_OPENER_FIG_TABLE` hard error):** Never start a sentence with `Fig.`, `Figure`, or `Table`. Make the depicted system, trend, or result the subject.
  - Bad: `Fig. 1 shows the architecture, and Table II reports the accuracy.`
  - Good: `The system architecture is illustrated in Fig. 1, and accuracy across seven settings is summarized in Table II.`
- **Explicit entities over empty pointers (`FORBIDDEN_OPENER_DEMONSTRATIVE` hard error):** Never start a sentence with bare demonstratives (`This`, `They`, `That`, `Such`, `These`) or weak causal `Because` (especially in paragraph-final sentences). Replace with an explicit noun subject, passive voice, or clause reordering.
  - Bad: `Because residuals shift after recovery, fixed thresholds fail. This degrades tracking stability.`
  - Good: `Fixed thresholds fail when recovery shifts the residual distribution, and the resulting misclassification degrades tracking stability.`
- **Researchers or mechanisms over method-name subjects:** Avoid starting consecutive sentences with `MethodA achieves ...`, `TCN extracts ...`, or `ProposedNet updates ...`. Use researchers (`Author \emph{et al.} [n]`), technical mechanisms, or `The proposed framework ...`.
- **Opener variety (`CONSECUTIVE_THE_OPENER` radar):** Avoid three or more consecutive sentences starting with `The ...`.

## 2. Axiom 3 in Prose: Restraint and Ban on Defensive Writing

- **Restrained claims:** Match claims strictly to proven scope (never write local practical boundedness as global asymptotic stability). Avoid grand unsupported phrases such as `established taxonomies`; use `Following prior studies, ...`.
- **Ban defensive disclaimers and strawman contrasts (`DEFENSIVE_PHRASE` hard error):** Never write `Note that ...`, `It is worth noting that ...`, `It should be noted that ...`, `No claim is made ...`, `Our insight is ...`, `our previous work`, or `X is A, rather than B` to preempt imagined objections. State operating assumptions directly in definitions or problem setup. If a sentence risks misunderstanding without a disclaimer, rewrite the earlier sentence to remove the ambiguity.
  - Bad: `Note that no claim is made regarding global stability across arbitrary actuators.`
  - Good: `Under Assumption 1, the tracking error remains practically bounded within the admissible input set.`

## 3. Punctuation Hard Gates (Script-Checked)

| Mark | Rule | Exception |
| :--- | :--- | :--- |
| Em-dash (`---`, `—`) | Banned in prose (`EM_DASH`) | Compound hyphenation only (`encoder--decoder`, `Runge--Kutta`) |
| Semicolon (`;`) | Banned in body prose (`SEMICOLON`); split into clear sentences | Compact multi-clause figure captions when venue-standard |
| Colon (`:`) | Banned for inline explanation or after `is`/`given by`/`defined as` (`EXPLANATORY_COLON`) | Formal contribution list lead-in (`as follows:`); complete-sentence list/condition intro |
| Double quotes (`"..."`, ``` ``...'' ```) | Banned for casual emphasis or scare quotes (`DOUBLE_QUOTES`) | Direct verbatim quotations only |
| Parentheses `(...)` | Banned for inline explanatory asides (`PAREN_ASIDE`) | First acronym definitions, math expressions, citations, units, subfigure/subtable labels |

## 4. Axiom 1 in Prose: De-AI Cadence, Headings, Terminology, and Tense

- **AI template phrasing (`AI_CLICHE` radar):** Replace `suffers from` with context-fit verbs (`experiences`, `is subject to`, `exhibits`). Avoid calling ordinary algebraic updates `closed-form`. Limit overused adverbs (`explicitly`, `significantly`, `effectively`, `seamlessly`) and buzzwords (`delve`, `leverage`, `crucial`, `pivotal`, `paramount`, `meticulous`, `holistic`, `tapestry`).
- **Transition stacking (`AI_TRANSITION_CLUSTER` radar):** Avoid piling up mechanical additive transitions (`Furthermore`, `Moreover`, `Additionally`, `In addition`) within the same paragraph.
- **Natural information cadence:** Do not over-compress every sentence into uniformly dense noun stacks. Alternate crisp framing sentences with technical sentences so readers follow the logic effortlessly.
- **Concise noun-phrase headings (`AI_SECTION_TITLE` radar):** Prefer short, summarizing noun phrases as section titles. Avoid redundant `XX and XX` dual headings (`Experimental Setup and Dataset` -> `Experimental Setup`, `Simulation Experiments and Results` -> `Simulation Experiments`) and bloated AI phrases (`Online Execution Workflow` -> `System Workflow`).
- **Zero terminology drift (`check_terminology.py`):** Maintain one canonical term per concept across Abstract, body, figures, tables, and captions. Record canonical terms and forbidden synonyms in `project-writing-profile.md`. When an earlier term is flawed, fix it at its first occurrence and propagate forward rather than keeping the bad term to match later text.
- **Exact domain vocabulary and open examples:** Use standard domain terms (for example, `trajectory tracking` rather than `path following` when the task is tracking; distinguish related terms such as `detection` vs `diagnosis` consistently without lecturing). Prefer `such as` over `including` for 2 to 3 illustrative examples; avoid exhaustive lists.
- **Avoid repetitive proper nouns:** Introduce hardware or platform models once in Experimental Setup, then refer to `the platform` or `the physical system` in nearby sentences.
- **Tense discipline:** Use present tense for general truths, equations, and system properties; use simple past tense for completed experimental procedures, data collection, and setup actions (never future tense).
- **Preserve author voice:** When polishing an approved draft, make targeted surgical refinements rather than discarding the author's original structure and flow.
