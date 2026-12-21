# Project spec: Elsevier book chapter on counterfactual faithfulness of LLM explanations in ambient assisted living

Project brief. It covers the context, the scientific idea, the experiment, the legal section, the writing rules and the schedule. Anything marked **VERIFY** came from memory or from a secondary source and must be checked before it goes into the chapter.

---

## 0. One-paragraph summary

We write a chapter for the Elsevier edited volume *Context-Aware Human Activity Recognition and Behavioural Intelligence* (series: Intelligent Data-Centric Systems). The chapter asks when an LLM-based activity-recognition agent can justifiably be allowed to act (alert a caregiver, escalate) in ambient assisted living (AAL). Our technical contribution is a **counterfactual faithfulness protocol**: for every explanation that cites sensor events as evidence, we intervene on the cited and uncited events and measure whether the conclusion changes accordingly. We run a small pilot on CASAS smart-home data. Our second contribution is a **graduated authority ladder** that ties measured faithfulness to permitted actions, with a short analysis of the evidentiary, consent and accountability questions under EU and Vietnamese regulation.

## 1. Status and deadlines

| Date | Milestone |
|---|---|
| 2026-12-25 | Confirm chapter preference to the editors (email already drafted: Chapter 11, alternative Chapter 18) |
| before 2026-12-28 | Editors finalise chapter allocation |
| 2027-02-14 | Full chapter due |
| 2027-06 | Revised chapter due |

Acceptance is in principle only. Final publication depends on review of the full manuscript and on Elsevier requirements.

**Editors:** Dr. Ghanapriya Singh (NIT Kurukshetra), Dr. Vishwanath Bijalwan (Amity University Punjab), Dr. Duc Tan Tran (Phenikaa University, Hanoi).

**Author:** Quang-Vinh Dang, British University Vietnam (sole author unless co-authors are added).

## 2. Chapter slot and title

The editors' table of contents has 21 chapters in five parts. The relevant ones:

- **11 Causal and Counterfactual Explainability** (primary choice, Part III)
- **18 Fairness, Privacy and Responsible AI** (alternative, Part V)
- Neighbours that may overlap with us: 10 (LLM-based reasoning), 16 (Uncertainty and Robustness), 20 (Long-horizon routines and behavioural anomalies)

**Working title:** *Counterfactual Faithfulness of LLM Explanations in Context-Aware Activity Recognition: When Can an Ambient Assisted Living Agent Be Trusted to Act?*

If the editors move us to Chapter 18, we shift the weight toward accountability and the authority ladder and keep the faithfulness protocol as the empirical base.

## 3. Why this idea (and what we are not claiming)

1. **Fluent but wrong explanations.** LLMs explain activity predictions convincingly yet can invent correlations with sensor data. This is already documented (arXiv 2503.16622; SmartBench), but nobody has turned it into a measurable, intervention-based protocol for ambient sensor streams that is linked to what the agent is allowed to do.
2. **Responsibility for agent actions.** If the system concludes "abnormal behaviour" and notifies family or emergency services, the model's inference differs from evidence. That raises standards of proof, consent of the monitored person and allocation of liability. Few HAR papers address it.

Honest scope limits, which must appear in the chapter:

- Counterfactual faithfulness is **not new in NLP**. The novelty is applying it to ambient sensor data and connecting it to permitted actions. Call it an *evaluation protocol*, not a new method.
- A model changing its answer when we edit the input is **necessary but not sufficient** evidence of sound reasoning. The limitations section must say this.
- The concept-drift idea ("normal behaviour changes over time") was rejected. Do not add it.

## 4. Research questions

- **RQ1.** Do LLM explanations over ambient sensor windows cite the events that actually drive their conclusions? (cited-evidence sensitivity)
- **RQ2.** Do uncited events leave the conclusion unchanged? (uncited-evidence insensitivity)
- **RQ3.** Do recognition accuracy and faithfulness diverge across models and prompt types (plain vs context-enriched)? The most valuable possible finding is high accuracy with low faithfulness.
- **RQ4.** What faithfulness levels would justify which action tiers, and what does regulation require for each?

Hypotheses are stated before running (see `docs/preregistration.md`), so we can report them honestly whichever way they come out.

## 5. Experimental design (pilot study)

See `docs/design.md` for the frozen, implementation-level version of this section.

### 5.1 Data
CASAS smart-home datasets; Aruba first, Milan as optional extension. One window per annotated activity instance; 300–600 windows stratified over classes; separate development split. Sensor IDs mapped to human-readable locations from the published floor plan, original IDs kept.

### 5.2 Input representation
Numbered event list (`E1 06:42:10 motion kitchen ON`). Two prompt conditions: **plain** and **context-enriched** (time of day, day of week, floor-plan description, routine summary computed from training days only).

### 5.3 Output format
```json
{"label": "...", "cited_event_ids": ["E3","E7"], "rationale": "...", "confidence": 0.0, "proposed_action": "log | notify_caregiver | escalate"}
```
Reject and retry on malformed output; report the retry/failure rate.

### 5.4 Interventions
Delete cited; keep only cited; delete matched random uncited; flip cited values; shift cited timestamps; repeated random uncited deletion for a null distribution. Always use matched random baselines.

### 5.5 Metrics
Accuracy / macro-F1; cited sensitivity (CS); uncited insensitivity (UI); F = (CS+UI)/2 and the alternative CS − (1 − UI); ERASER-style sufficiency and comprehensiveness; citation validity and hallucinated evidence; parse/retry rate; bootstrap 95% CIs; McNemar / paired bootstrap; windows per class.

### 5.6 Sanity checks (first)
Planted-evidence test; known-dependence baseline (tree model); determinism / repeat-run variance.

### 5.7 Models
2–3 open-weight instruction models and 1 proprietary API model; record IDs, dates, decoding parameters, prompts, seeds. Check cost before the full run.

### 5.8 If time is short
One dataset, two or three models, one prompt-condition difference. Never weaken the sanity checks. Never state that results "show" something the data does not support.

## 7. Chapter outline (target about 9,000–10,000 words; the editors set no explicit limit)

1. Introduction
2. Causal and counterfactual explainability for context-aware activity recognition
3. LLM explanations over sensor streams and their failure modes (about 1.5 pages)
4. A counterfactual faithfulness protocol
5. Pilot study on CASAS
6. From faithfulness to permitted action (authority ladder; EU and Vietnamese law)
7. Limitations and open directions

Figures: protocol diagram, accuracy-vs-faithfulness plot, authority-ladder diagram. One table of metrics by model and prompt condition.

## 8. Authority ladder and legal section

| Tier | Permitted action | Required evidence level |
|---|---|---|
| 0 | Log only | none |
| 1 | Show explanation to caregiver, no alert | explanation parses and cites valid events |
| 2 | Notify caregiver | faithfulness above threshold A on validation data for this deployment |
| 3 | Escalate / contact emergency services | threshold B plus human confirmation |
| Always | Any irreversible action | human confirmation regardless of score |

Thresholds A and B come from the pilot and a stated cost of false alarms vs misses; illustrative only. Legal provisions (GDPR Art. 22 and special-category data; AI Act high-risk obligations; medical-device overlap; Vietnamese personal data protection law, digital-technology/AI legislation, Civil Code liability) must be **verified against primary sources** and dated. Frame as legal analysis, not legal advice.

## 9. Writing rules

First-person plural; concise academic English, Elsevier style; only real numbers; formal definitions; verified citations only; short background.

## 10. Literature starting points

Unverified list (many 2026 arXiv preprints). Verify each before citing: arXiv 2503.16622; SmartBench 2603.06636; ALARM 2512.03101; Agnimo et al. 2605.27016; TRACE 2605.02841; TRACE-TS 2608.00200; SensorLLM 2410.10624; HARGPT; LLaSA; SensorLM 2506.09108; ZARA 2508.04038; RAG-HAR 2512.08984; Civitarese et al. 2407.01238, 2507.21964; ContextGPT 2403.06586; GNN-XAR 2502.17999; SensorQA 2501.04974; Bian et al. 2604.02711; Ferrara 2407.07196; Haresamudram et al. IMWUT 2025; Cai et al. 2508.12213, 2604.10172; Jacovi & Goldberg 2020; DeYoung et al. 2020 (ERASER); Turpin et al. 2023; Lanham et al. 2023; Wachter, Mittelstadt & Russell 2017; Pearl, *Causality*. Context-graph / GraphRAG work is out of scope (one sentence of future work at most).

## 11. Known risks

Overlap with chapters 10, 16, 20; being scooped (re-search arXiv before submission); weak or null results; legal currency; LLM output variance and API drift; dataset licence and privacy.

## 12–13. Work plan and definition of done

Work plan to 2027-02-14 as agreed. Done means: chapter in the editors' template; pilot reproducible from the README; every number traceable to `results/`; every citation verified; legal provisions checked and dated; limitations state the necessary-but-not-sufficient caveat.

## 14. Open items for the author

1. Single author or co-authors?
2. Which CASAS dataset first (Aruba or Milan)?
3. Which models and API budget are available?
4. Does the editors' final allocation keep Chapter 11?
5. Template instructions from the editors? (Word count: no explicit limit as far as the author knows; aim for about 9,000–10,000 words.)
