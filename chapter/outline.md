# Counterfactual Faithfulness of LLM Explanations in Context-Aware Activity Recognition: When Can an Ambient Assisted Living Agent Be Trusted to Act?

Quang-Vinh Dang, British University Vietnam, Hung Yen, Vietnam (vinh.dq4@buv.edu.vn, ORCID 0000-0002-3877-8024)

Target: Elsevier, *Context-Aware Human Activity Recognition and Behavioural Intelligence* (Intelligent Data-Centric Systems), Chapter 11 (alternative 18). About 9,000–10,000 words (no explicit limit from the editors); template pending.

Status: skeleton only. No result may be written into this file until it exists in `results/`.

## Abstract (write last, about 200 words)

## 1. Introduction (about 900 words)
- From activity recognition to agents that explain and act in ambient assisted living.
- Problem: fluent explanations that do not reflect what drove the prediction; consequences when the agent alerts a caregiver or escalates.
- Contributions: (i) a counterfactual faithfulness protocol for explanations over ambient sensor windows, framed as an evaluation protocol, not a new method; (ii) a pilot on CASAS Aruba with sanity checks; (iii) a graduated authority ladder linking measured faithfulness to permitted actions, with an analysis under EU and Vietnamese law.

## 2. Causal and counterfactual explainability for context-aware activity recognition (about 1,100 words)
- Interventions vs observations (Pearl); counterfactual explanations (Wachter et al., 2017 — VERIFY).
- Faithfulness vs plausibility (Jacovi and Goldberg, 2020 — VERIFY); ERASER sufficiency and comprehensiveness (DeYoung et al., 2020 — VERIFY); unfaithful chain-of-thought (Turpin et al., 2023; Lanham et al., 2023 — VERIFY).
- What is specific to sensor streams: sparse, asynchronous, redundant evidence; no tokens with fixed meaning; time of day as latent evidence.

## 3. LLM explanations over sensor streams and their failure modes (about 1.5 pages)
- Zero-shot LLM HAR and sensor-to-text serialisation (citations to verify from `docs/project_spec.md` §10).
- Documented invented correlations (arXiv 2503.16622 — VERIFY) and unreliable cause attribution (SmartBench — VERIFY).

## 4. A counterfactual faithfulness protocol (about 1,600 words)
4.1 Notation (from `docs/design.md` §1): window `W`, output `(y, C, r, c, a)`, `C_valid`, `U`, intervention `I`, change indicator.
4.2 Interventions (table from `docs/design.md` §2).
4.3 Metrics: CS, UI, F_mean, F_diff (primary), per-intervention contrasts, SUFF, COMP, citation validity, hallucinated evidence.
4.4 Sanity checks: planted evidence; known-dependence tree baseline; determinism.
4.5 Validity threats (from `docs/design.md` §8).
Figure 1: protocol diagram.

## 5. Pilot study on CASAS Aruba (about 1,800 words)
5.1 Data and windows (counts from `data/processed/`).
5.2 Models, prompts, decoding (from `configs/models.yaml` and cached records).
5.3 Sanity-check results.
5.4 Main results: Table 3 (metrics by model × prompt condition with 95% CIs); Figures 4–6 (change rates, accuracy vs F_diff, F_diff vs threshold).
5.5 Failure analysis with examples (`results/tables/failure_examples.md`).
5.6 Hypotheses H1–H4: supported / not supported, as preregistered.

## 6. From faithfulness to permitted action (about 1,700 words)
6.1 Authority ladder (Figure 3); thresholds A and B derived from the pilot and an explicit false-alarm vs miss cost; illustrative only.
6.2 EU: GDPR Article 22 and special-category data; AI Act high-risk obligations (human oversight, transparency, record-keeping); possible medical-device overlap — all VERIFY against primary sources, dated.
6.3 Vietnam: personal data protection law and implementing rules; digital technology / AI legislation; Civil Code liability — VERIFY what is in force on the date of writing.
6.4 Questions: standard of proof for a model inference; meaningful consent with cognitive decline; allocation of responsibility for false alarms and missed events; whether measured faithfulness changes that allocation. Legal analysis, not legal advice.

## 7. Limitations and open directions (about 600 words)
- Necessary but not sufficient: a label change under intervention shows the cited events matter to the model, not that the rationale is its mechanism.
- Single home, single resident, annotation noise; uncertain sensor-location mapping; discrete-label metrics; API model drift.
- Future work (one sentence): a context graph could supply the evidence set against which explanations are checked.

## References (verified only)
