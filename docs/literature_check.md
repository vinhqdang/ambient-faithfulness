# Reference check (first pass, 2026-12-20)

Method: every arXiv ID from the project spec (§10) was resolved through the arXiv API (title, authors, first-version date, journal reference). For the two papers whose claims the chapter leans on, the claim was checked against the full text or abstract. This pass confirms that the references exist and who wrote them. Venue details for preprints must be re-checked before submission, because some may since have been published.

## Corrections to the spec

| Item | Spec says | Found | Action |
|---|---|---|---|
| arXiv 2507.21964 | listed under "Civitarese et al." | Dhekane, S. G., & Ploetz, T. (2025). *Thou Shalt Not Prompt: Zero-Shot Human Activity Recognition in Smart Homes via Language Modeling of Sensor Data.* | Cite as Dhekane and Ploetz. |
| arXiv 2503.16622 | "Reports LLMs inventing correlations to justify predictions" | Fiori, Civitarese, Choudhary & Bettini (2025). §5.2 says an LLM *might* invent correlations between sensor data to justify a prediction, and that fully fabricated explanations were *not observed* in their experiments. The main risk they document is over-reliance: convincing explanations for wrong predictions (§5.1). | Cite as a risk the authors raise, plus their over-reliance finding. Do not say they measured invented correlations. |
| arXiv 2603.06636 (SmartBench) | "unreliable on anomaly detection and cause attribution" | Zou et al. (2026). The abstract supports poor anomaly detection (e.g. 66.1% on context-independent and 57.8% on context-dependent anomaly categories for the best model reported there). Explanations are a stated requirement, but the abstract does not report a cause-attribution result. | Check the full text before claiming anything about cause attribution. |
| Wachter, Mittelstadt & Russell | 2017 | arXiv 1711.00399 (2017); published in *Harvard Journal of Law & Technology*, 2018 | Cite the 2018 journal version; check the volume and pages (expected 31(2)). |
| arXiv 2605.18763 | "WAG" | Lu, Abbasian & Rahmani (2026), *Query-Conditioned Graph Retrieval for Contextualized LLM Reasoning in Personalized Wearable Data*; the method is named Wearable As Graph (WAG). | Out of scope; at most one sentence. |
| arXiv 2512.03101 (ALARM) | LLM-based monitoring lacks UQ | Zhang et al. (2025): multimodal LLM *visual* anomaly detection with UQ, evaluated on smart-home benchmark data and wound images. | Describe it as visual anomaly detection. |

## Confirmed to exist (authors and first-version year)

- 2605.02841 TRACE — Shi, …, Plötz (2026). Smart-home HAR with contextual reasoning.
- 2608.00200 TRACE-TS — Rastogi, Kumar, Chen, Bedi, Li & Salim (2026). Wearable HAR; reasoning traces with evidence provenance from classifier attributions. Read the full text before describing it further.
- 2605.27016 — Agnimo, Korba, Blangero, Chesneau & Alahari (2026). 46 uncertainty estimators; the association with hallucination "varies widely and is often weak" (abstract).
- 2410.10624 SensorLLM — Li et al. (2024); EMNLP 2025 per the spec, venue not yet checked.
- 2506.09108 SensorLM — Zhang et al. (2025).
- 2508.04038 ZARA — Li et al. (2025).
- 2512.08984 RAG-HAR — Sivaroopan et al. (2025).
- 2407.01238 — Civitarese et al. (2024). LLMs as zero-shot ADL recognisers.
- 2403.06586 ContextGPT — Arrotta et al. (2024).
- 2502.17999 GNN-XAR — Fiori et al.; MobiQuitous 2024, LNICST vol. 634, Springer (2026).
- 2501.04974 SensorQA — Reichman et al. (2025).
- 2604.02711 — Bian et al. (2026). Survey: foundation models for sensor-based HAR.
- 2407.07196 — Ferrara (2024). *Sensors* 24(15), 5045.
- 2508.12213 — Cai et al. (2025). Survey: generalisable HAR. 2604.10172 — Cai et al. (2026). *Wearable AI in the Era of Large Sensor Models.*
- 2602.23709 EgoGraph — Sun et al. (2026). Out of scope.
- Jacovi & Goldberg, arXiv 2004.03685, ACL 2020. DeYoung et al., ERASER, arXiv 1911.03429, ACL 2020. Turpin et al., arXiv 2305.04388, NeurIPS 2023. Lanham et al., arXiv 2307.13702 (2023).

## Not yet checked

HARGPT (Ji et al., 2024); LLaSA; Haresamudram et al., IMWUT 2025; Pearl, *Causality* (2nd ed., 2009); the CASAS dataset citation (Cook, Zenodo, doi 10.5281/zenodo.17180309, CC-BY-4.0, is confirmed; also check the original Aruba publication the CASAS site asks users to cite).
