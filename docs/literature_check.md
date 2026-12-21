# Reference check (first pass, 2026-12-20)

Method: every arXiv ID from the project spec (§10) was resolved through the arXiv API (title, authors, first-version date, journal reference). For the two papers whose claims the chapter leans on, the claim was checked against the full text or abstract. This pass confirms that the references exist and who wrote them. Venue details for preprints must be re-checked before submission, because some may since have been published.

## Corrections to the spec

| Item | Spec says | Found | Action |
|---|---|---|---|
| arXiv 2507.21964 | listed under "Civitarese et al." | Dhekane, S. G., & Ploetz, T. (2025). *Thou Shalt Not Prompt: Zero-Shot Human Activity Recognition in Smart Homes via Language Modeling of Sensor Data.* | Cite as Dhekane and Ploetz. |
| arXiv 2503.16622 | "Reports LLMs inventing correlations to justify predictions" | Fiori, Civitarese, Choudhary & Bettini (2025). §5.2 says an LLM *might* invent correlations between sensor data to justify a prediction, and that fully fabricated explanations were *not observed* in their experiments. The main risk they document is over-reliance: convincing explanations for wrong predictions (§5.1). | Cite as a risk the authors raise, plus their over-reliance finding. Do not say they measured invented correlations. |
| arXiv 2603.06636 (SmartBench) | "unreliable on anomaly detection and cause attribution" | Zou et al. (2026). The abstract supports poor anomaly detection (e.g. Claude-Sonnet-4.5: 66.1% on context-independent and 57.8% on context-dependent anomaly categories; the abstract does not say this is the best model). Explanations are a stated requirement, but the abstract does not report a cause-attribution result. | Check the full text before claiming anything about cause attribution. |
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

## Second pass (2026-12-20): claim checks for Sections 1–3

Abstracts of every arXiv source cited in `chapter/sections_1-3.md` were re-read through the arXiv API. Claims in the chapter are limited to what each abstract states:
- Civitarese et al. 2024: zero-shot ADL recognition from textual sensor representations, with few-shot prompting as an option, on two public datasets.
- Dhekane & Ploetz 2025: they name privacy invasion, reliance on an external service, and inconsistent predictions across model versions as risks of prompting.
- Arrotta et al. 2024 (ContextGPT); Shi et al. 2026 (TRACE: contextual priors, temporally coherent predictions); Li et al. 2024 (SensorLLM); Sivaroopan et al. 2025 (RAG-HAR); Li et al. 2025 (ZARA: direct LLM use on numerical time series "often leads to hallucinations and weak grounding").
- Bian et al. 2026: LLM integration for reasoning, annotation and human-AI interaction is one of three trajectories. Ferrara 2024: interpretability among the key challenges.
- Fiori et al. 2026 (GNN-XAR): explainable GNN for smart-home HAR. Fiori et al. 2025: rule-based explanations are rigid and not scalable.
- Zou et al. 2026 (SmartBench): 13 LLMs; 66.1% and 57.8% for Claude-Sonnet-4.5, given as an example in the abstract. Reichman et al. 2025 (SensorQA): gap to optimal QA performance.
- Turpin et al. 2023: biasing features unmentioned in CoT; BIG-Bench Hard. Lanham et al. 2023: interventions on CoT; variation across tasks; larger models less faithful on most tasks. Jacovi & Goldberg 2020: plausibility vs faithfulness; graded faithfulness. DeYoung et al. 2020: sufficiency and comprehensiveness.
- Wachter et al.: Harvard JOLT 31(2), 2018 (repository record); pages not confirmed.
- Pearl (2009), *Causality*, 2nd ed., Cambridge University Press, doi 10.1017/CBO9780511803161 (Crossref).
- Cook (2025a) Zenodo 17180309, published 2025-09-23; Cook (2025b) Zenodo 15708568 (floor plans), 2025-06-20 (Zenodo API).
- Not cited, so still unchecked: HARGPT, LLaSA, Haresamudram et al.
- ERASER full text (arXiv 1911.03429v2, §4.2) checked: defines comprehensiveness (were all features needed selected; contrast examples with rationale removed) and sufficiency (do rationales alone carry enough signal), following Yu et al. (2019).
- Shi et al. (TRACE): published in PACM IMWUT 10(4), 1–50 (2026), doi 10.1145/3857956 (arXiv v3 page supplied by the author; Crossref metadata, which gives 'Gonzalez, Rosemarie Santa' and 'Ploetz').
- Cook, Crandall, Thomas & Krishnan (2013), CASAS: A smart home in a box, Computer 46(7), 62–69, doi 10.1109/MC.2012.328: the citation the Zenodo record 17180309 asks users to give (record page supplied by the author; Crossref metadata). The record also states that activities were labelled by an external annotator.
- Wachter et al. 2018: Harv. J. L. & Tech. 31(2), Spring 2018; first page 841 (page 2 of the article PDF is numbered 842, screenshot supplied by the author). Last page not yet confirmed.
- Turpin et al. 2023: NeurIPS 2023 proceedings (ACM DL record supplied by the author), Article 3275, pp. 74952–74965, https://dl.acm.org/doi/10.5555/3666122.3669397.
- Wachter et al. 2018: last page 887 (confirmed by the author); pages 841–887.
- GNN-XAR volume editors (Springer page supplied by the author): A. Soylu, F. Liu, K. Mitra, Y. Zhang, T.-M. Grønli.

## Third pass (2026-12-20): published versions of arXiv references (Crossref)

Published versions found and cited instead of the arXiv preprint (titles and author lists match):
- Civitarese et al.: ACM TIST 16(4), 1–32 (2025), doi 10.1145/3725856. In-text year changes from 2024 to 2025.
- Fiori et al. (critical evaluation): ACM TIoT 6(4), 1–25 (2025), doi 10.1145/3766900.
- Arrotta et al. (ContextGPT): IEEE SMARTCOMP 2024, 55–62, doi 10.1109/SMARTCOMP61445.2024.00029.
- Li et al. (ZARA): ACL 2026 (long), 14986–15008, doi 10.18653/v1/2026.acl-long.684. In-text year changes from 2025 to 2026.
- Sivaroopan et al. (RAG-HAR): IEEE PerCom 2026, 1–12, doi 10.1109/PerCom67906.2026.11524560. In-text year changes from 2025 to 2026.
- Reichman et al. (SensorQA): ACM SenSys 2025, 282–289, doi 10.1145/3715014.3722074.
- Bian et al.: PACM IMWUT 10(2), 1–38 (2026), doi 10.1145/3810230.
- Dhekane & Ploetz: UbiComp Companion 2025, 907–913, doi 10.1145/3714394.3756188.
No published version found on Crossref (kept as arXiv): SmartBench (Zou et al.), Agnimo et al., Lanham et al.
The chapter's claims about these works were checked against the arXiv abstracts. The published versions have the same titles and authors; their abstracts were not re-read.

## Fourth pass (2026-12-21): expanded related work (Sections 2.3 and 3)

30 sources were added. Each was checked against its Crossref record (authors, title, venue, volume, pages, DOI), or against the ACL Anthology, arXiv/DataCite, OpenReview or PMLR records when no Crossref record exists. Every claim made in the chapter was checked against the paper's abstract.
- Faithfulness of LLM explanations: Atanasova et al. 2023; Siegel et al. 2024; Madsen et al. 2024; Parcalabescu & Frank 2024; Matton et al. 2025 (ICLR 2025, confirmed on OpenReview forum 4ub9gpx9xw); Agarwal et al. 2024 (arXiv); Lyu et al. 2024; Paul et al. 2024; Chen et al. 2025 (arXiv); Tutek et al. 2025; Gao et al. 2023; Wallat et al. 2025; Qi et al. 2024; Cohen-Wang et al. 2024.
- Explainable and LLM-based HAR: DeXAR (Arrotta et al. 2022; the subtitle is in the Crossref subtitle field); X-CHAR (Jeyakumar et al. 2023; same); Das et al. 2023; Fiori et al. 2024 (UbiComp Companion; a different paper from Fiori et al. 2025, TIoT); SPARCE (Lang et al. 2023); Pellano et al. 2024; HARGPT (Ji et al. 2024); Xia et al. 2023 (arXiv); LLMSense (Ouyang & Srivastava 2024); LLM4HAR (Hong et al. 2025); AgentSense (Leng et al. 2026); TDOST (Thukral et al. 2025); Health-LLM (Kim et al. 2024, PMLR v248).
- Explanation needs in care: van Leersum & Peine (AI & Society 41(2), cited as 2026; online first 2025-10-05); Mathur et al. 2026 (CHI). Crossref gives the last author as "D Mynatt, Elizabeth", which the chapter cites as E. D. Mynatt.
- Open items: the ICANN 2023 volume editors for Lang et al. and the PMLR v248 editors for Kim et al. are not given. Kundu et al. 2026 (arXiv review) was considered and not cited.
- Table 1 is built only from the abstracts. "Not described" means that the abstract does not describe the item.

## Fifth pass (2026-12-21): the author's own work

Ten works are cited. Each is listed on the author's ORCID record (0000-0002-3877-8024). The one exception is Dang (2026a, JCLLT), which is not on ORCID but which the author confirmed. Metadata comes from Crossref. Claims are limited to each paper's abstract, or to its title where Crossref and Semantic Scholar hold no abstract (fuzzy-conformal GNN, kernel conformal botnets, SPADE, LLM-guided counterfactual augmentation, uncertainty for IDS, VOUCH).
- Not cited: "A unified XAI-LLM approach for endotracheal suctioning activity recognition" (ABC 2026). The author states it is not their paper.
- Also not cited: X-RAG (Quang-Dung Dang), Text-GCFExplainer (Khoa T. Dang) and CounterFair (author given only as "Dang, Quang"; not on the author's ORCID record).
- In-text forms follow APA 7 disambiguation for identical "et al." forms, e.g. Dang, Nguyen, & Vo (2026) vs Dang, Nguyen, Vo, Dinh, et al. (2026).
