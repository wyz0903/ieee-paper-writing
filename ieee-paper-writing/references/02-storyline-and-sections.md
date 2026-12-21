# Storyline, Section Playbooks, and Experimental Narrative

Applies **Axiom 1 (Cognitive Economy)**, **Axiom 2 (Weight Alignment)**, **Axiom 3 (Scientific Argumentation)**, and **Axiom 4 (Empirical Venue Calibration)** across every section of an IEEE manuscript.

## 1. Coarse-to-Fine, Then Fine-to-Coarse Method

1. **Claim-only storyline first:** Before rewriting an Introduction or full draft, strip citations, numbers, and implementation details to inspect the bare claim chain (background -> importance -> gap -> motivation -> method idea -> contributions).
2. **Paragraph roles second:** Enforce one topic per paragraph and one paragraph per topic. Never preview a later paragraph or repeat an earlier one. Keep adjacent paragraphs balanced in length (`INTRO_PARA_LENGTH`, `PARA_LENGTH_IMBALANCE`).
3. **Sentence craft third:** Refine syntax, cadence, and terminology only after paragraph roles are locked.
4. **Forward alignment last:** After changing any core claim or term, propagate updates forward across Abstract, Introduction, Methodology, Experiments, and Conclusion.

## 2. Narrative Mindset

- **No early lab-report evidence-thinking:** Before all experiments finish, write Abstract, Introduction, and Methodology as a complete research paper blueprint rather than a tentative progress report. Calibrate claims once final results arrive.
- **No patch-thinking:** Present only the clean final design. Never write debugging detours, intermediate fixes, or ad-hoc chat topics into manuscript prose.
- **Causal transitions:** Connect paragraphs through semantic causality rather than mechanical signposts (`The first step is...`, `Next, we discuss...`, `To address this problem,`).

## 3. Section-by-Section Playbooks

### Title
- Anchor the core task and distinctive technical contribution rather than a minor component.
- Avoid an isolated generic `Framework` without technical modifiers; structured colon titles (`From X to Y: A ... Framework for ...`) work well when two stages define the main narrative.
- Cross-check naming conventions against the 5 to 10 papers in `venue-style-card.md`.

### Abstract
- Balance five elements: brief problem context, importance, core idea at an abstract level, method overview, and primary conclusion.
- Keep background concise without stripping it away entirely.
- Do not pile up raw experimental numbers, isolated percentages, or defensive caveats; do not copy Introduction sentences verbatim.
- Abstract secondary details into higher-level domain terms to avoid over-compressed prose.
- When experiments are validated qualitatively while final numbers remain pending, write accurate qualitative conclusions without placeholder tags (`TBD`).

### Introduction
- **Short venue-anchored opening:** Keep the first sentence short and naturally anchor the target venue's domain (for example, industrial electronics for IEEE TIE) in passing rather than spending a separate paragraph.
- **Literature review paragraphs:** Keep cited works as the body, summarized in one concise sentence each. Frame mainstream practice in half a clause, cover diverse technical paradigms (avoid homogeneous listing), and close by clearly exposing a genuine limitation that directly motivates the proposed method and its advantages.
- **Fair critique:** Ground limitations in real technical challenges, never by accusing prior works of omitting our specific technique. Never quietly narrow concept scope mid-paragraph.
- **Length and integration:** Target under 150 words per paragraph (`--max-intro-words`). Integrate reasoning and cited examples smoothly instead of splitting a paragraph into pure theory followed by pure citations.
- **Concentrated gap:** Consolidate the research gap cleanly instead of repeating the same gap across consecutive paragraphs; if consecutive paragraphs address gaps, step down in analytical depth.
- **Method overview and contributions:** State authorship clearly (`... is proposed in this article.`). Keep the overview high-level (aligned with Methodology modules) and distinct from the bulleted contributions. Attach the lead-in (`The main contributions of this article are as follows:`) directly to the end of the overview paragraph without starting a new paragraph.
- **Contribution bullets and closing:** Keep bullets balanced in length; state concrete results for theoretical contributions (`proves that ...` rather than vague `analyzes ...`). Do not report specific experimental numbers at the end of the Introduction. Close with `The remainder of this article is organized as follows.`

### Related Work (When Separate from Introduction)
- Integrate literature into the paper's storyline to support Introduction claims and motivate Methodology choices.
- Group by paradigm, state what each paradigm solves, and identify its limitation under the target problem. State the original domain explicitly when citing cross-domain works.

### Methodology
- **Overview first:** Open with a brief architectural overview referencing the main system figure without mechanically repeating the end of the Introduction.
- **General Problem Formulation:** Define the general system/problem class without naming specific experimental hardware models.
- **Novelty-weighted hierarchy (Axiom 2):** Allocate subsections to core innovations. Do not give standard off-the-shelf backbones or standard controllers standalone subsections or textbook derivations; summarize them briefly or integrate them into the overall workflow.
- **Object-grounded motivation:** Derive module design motivation from fundamental properties of the research object and core problem rather than scattered minor anecdotes.
- **Classical lineage:** When adapting a classic framework (such as recursive predict-correct estimation), acknowledge the lineage in one brief clause with a citation.
- **Abstraction boundary:** Omit code-level implementation details (index guards, angle-wrapping calls, hardcoded window lengths, training hyperparameters). Defer hyperparameters and platform specs to Experiments.
- **Clean subsection merges:** When merging subsections, rewrite transitions and paragraph flow rather than merely deleting headings.

### Experiments (Mechanism Analysis Over Lab Reporting)
- **Mechanism analysis over setup trivia:** Compress non-essential hardware dimensions, redundant unit conversions (do not state sampling period after giving `20~Hz`), obvious train/test split clichés, and minor training trivia (max epochs, early-stopping patience). Spend page budget explaining why quantitative trends occur and how they validate the method's design.
- **Flat, decoupled organization:** Keep sibling experiments parallel (for example, `Experimental Setup`, `Simulation Experiments`, `Real-World Experiments`). Open each experimental subsection with a short motivation sentence stating what question the experiment answers. Put setup details in one paragraph and quantitative/mechanism analysis in the next paragraph (one experiment, one analysis paragraph).
- **Grounded scenarios and honest reporting:** Cite published peer-reviewed references to justify experimental scenarios, evaluation settings, or synthetic benchmarks. Report ties and weaker metrics honestly, immediately followed by causal mechanism analysis. Never fabricate missing numbers; use `/` placeholders for pending cells.
- **Baseline discipline:** Strictly separate external published SOTA baselines (comparison study) from internal variants (ablation study); never mix internal variants into external comparisons. Select at least 3 authoritative baselines (at least 2 recent) verified from original papers, preserve their original algorithms faithfully with minimal necessary I/O adaptations, introduce all baselines in one compact paragraph (`The comparative study incorporates ...`) stating exact adaptations concretely (never write vaguely `was adapted`), and refer to baselines by method name in Experiments.
- **Ablation discipline:** Ensure ablated variables are information-decoupled (removing an input must not leave it inside a derived feature), keep metrics aligned with module responsibilities, and do not repeat table variant configs sentence-by-sentence in prose.
- **Familiar metrics:** State which standard metrics (Precision, Recall, F1-score, Accuracy, RMSE) evaluate which quantity without textbook formulas. Never merely recite table numbers in prose.

### Conclusion and Appendix
- **Conclusion:** Zero citations in Conclusion (`CITE_IN_CONCLUSION`). Echo Abstract and Introduction in restrained tone without colons or weak phrasing (`will provide evidence`). Pitch any limitations or future work (whether inside Conclusion or in a dedicated subsection) at the same conceptual level as the core contribution.
- **Self-contained main text:** Never offload essential analysis to an Appendix. Keep Appendices optional and ordered strictly by first main-text citation.
