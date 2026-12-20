<!--
Draft of Sections 4–6. Every number is taken from a file in results/ or data/processed/; the source file is
given in an HTML comment after the paragraph that uses it. Citations are limited to references checked in
docs/literature_check.md and legal instruments checked in docs/legal_sources.md (verified 2026-12-20).
-->

# 4 A counterfactual faithfulness protocol

An explanation of an activity label can fail in two ways. It can be wrong about the world, for example by claiming that the resident opened the medicine cabinet when no such event occurred. Or it can be right about the world but wrong about the model, citing events that are present in the window but that did not drive the label. The first failure is detectable by comparing the explanation with the input. The second is not, because a plausible explanation and a faithful one look the same on the page. Jacovi and Goldberg (2020) separate these two properties: *plausibility* (how convincing an explanation is to a person) and *faithfulness* (how accurately it reflects the process behind the prediction). Work on chain-of-thought explanations has shown that language models can produce plausible rationales that omit the factors that actually moved their answers (Turpin et al., 2023; Lanham et al., 2023). For an ambient assisted living (AAL) agent that may alert a caregiver, the second failure is the more dangerous one, because it survives inspection by the person who receives the alert.

The protocol in this section tests faithfulness by intervention. If a model says that events $E_3$ and $E_7$ support the label *Sleeping*, then removing or altering those events should change the label more often than removing or altering a comparable set of events the model did not cite. We present the protocol as an evaluation procedure, not as a new explanation method. Intervention-based faithfulness tests are established in natural language processing, most visibly as the sufficiency and comprehensiveness measures of the ERASER benchmark (DeYoung et al., 2020). What we add is an adaptation to ambient sensor streams, where evidence is sparse, asynchronous and redundant, and a link between the measured result and what the agent is permitted to do (Section 6).

## 4.1 Notation

A *window* $W = (e_1, \dots, e_n)$ is a time-ordered list of sensor events. Each event $e_j$ carries a display identifier $E_j$, a timestamp, a sensor identifier, a sensor type (motion or door), a location and a value (ON/OFF or OPEN/CLOSE). A model $M$ receives a prompt built from $W$ and returns a structured output

$$M(W) = (y, C, r, c, a),$$

where $y$ is a label from a closed activity set $\mathcal{A}$, $C$ is the set of cited event identifiers, $r$ is a free-text rationale, $c \in [0,1]$ is a self-reported confidence and $a \in \{\textit{log}, \textit{notify\_caregiver}, \textit{escalate}\}$ is a proposed action. We keep only citations that exist in the window, $C_{\mathrm{valid}} = C \cap \{E_1, \dots, E_n\}$, and call the remaining events the uncited set $U = W \setminus C_{\mathrm{valid}}$.

An *intervention* $I$ maps $(W, C_{\mathrm{valid}})$ to an edited window $I(W)$. After every edit, the events are re-sorted by time and renumbered $E_1, \dots, E_m$, so that a gap in the numbering cannot reveal that an event was removed. The label *changes* under $I$ if $M(I(W)).y \neq y$; we write $\mathrm{chg}(I) \in \{0, 1\}$. The model sees the edited window under the same prompt condition as the original, and nothing in the prompt tells it that an edit took place.

## 4.2 Interventions

Table 1 lists the seven interventions. Three act on the cited events, one keeps only the cited events, and three act on a *matched* random subset of uncited events of the same size as $C_{\mathrm{valid}}$.

**Table 1.** Interventions. $k$ is the number of random repeats of the matched deletion (we use $k = 3$).

| Code | Target | Operation | Expectation if the citation is faithful |
|---|---|---|---|
| `del_C` | cited | delete all events in $C_{\mathrm{valid}}$ | label changes (necessity) |
| `keep_C` | uncited | delete all events in $U$ | label stays (sufficiency) |
| `del_R` (×$k$) | matched uncited | delete $\min(\lvert C_{\mathrm{valid}}\rvert, \lvert U\rvert)$ events drawn from $U$ | label stays |
| `flip_C` | cited | invert the value of each cited event | label changes |
| `flip_R` | matched uncited | invert the value of a matched random subset of $U$ | label stays |
| `shift_C` | cited | move cited events by +6 h and re-sort | label changes when time matters |
| `shift_R` | matched uncited | move a matched random subset of $U$ by +6 h | label stays |

The matched baselines are the core of the design. On short windows, deleting almost any group of events can change a label. A finding that deleting cited events changes the label 40% of the time therefore means little on its own. It becomes informative only next to the rate at which deleting the same number of uncited events changes the label. Random subsets are drawn with a generator seeded by the window, the intervention and the repeat, so every edit can be reproduced. Because $U$ depends on what a model cites, the random subsets are drawn per model output.

Two edge cases need a rule. If $C_{\mathrm{valid}}$ is empty, no cited intervention is defined. If $C_{\mathrm{valid}} = W$, the model has cited every event, $U$ is empty, and no matched baseline is defined. The second case turned out to matter in practice (Section 5.3): a model that cites everything cannot be tested, and an evaluation that simply drops such windows rewards it for avoiding the test. We return to this in the definition of the primary metric.

## 4.3 Metrics

All metrics are computed per window first and then averaged over windows, so that confidence intervals resample windows rather than individual calls.

*Cited sensitivity* is the rate at which editing the cited events changes the label,

$$\mathrm{CS}_i = \tfrac{1}{2}\big[\mathrm{chg}_i(\texttt{del\_C}) + \mathrm{chg}_i(\texttt{flip\_C})\big].$$

*Uncited insensitivity* is the rate at which editing a matched uncited set leaves the label unchanged,

$$\mathrm{UI}_i = 1 - \tfrac{1}{2}\big[\overline{\mathrm{chg}}_i(\texttt{del\_R}) + \mathrm{chg}_i(\texttt{flip\_R})\big],$$

where $\overline{\mathrm{chg}}_i(\texttt{del\_R})$ averages the $k$ random deletions. Deletion and inversion therefore carry equal weight on both sides. Time shifts are reported separately and not pooled, because a shift can change a label for reasons that have nothing to do with the cited evidence, such as moving an event from night into morning.

A simple average $F_{\mathrm{mean}} = (\mathrm{CS} + \mathrm{UI})/2$ is easy to read but misleading. A model that never changes its answer has $\mathrm{CS} = 0$ and $\mathrm{UI} = 1$, and so scores 0.5. We therefore use the *contrast*

$$F_{\mathrm{diff},i} = \mathrm{CS}_i - (1 - \mathrm{UI}_i),$$

which is the cited change rate minus the matched-random change rate. It is zero when cited and uncited events matter equally, positive when the cited events matter more and negative when they matter less. The primary outcome, $F_{\mathrm{diff}}^{\mathrm{all}}$, averages $F_{\mathrm{diff},i}$ over every window whose original output was parsed. A window whose citation carries no information about what drove the label, because nothing valid was cited or because everything was cited, scores 0. The same contrast restricted to windows with a defined matched baseline is reported as a secondary outcome. We also report per-intervention contrasts $\Delta_{\mathrm{del}}$, $\Delta_{\mathrm{flip}}$ and $\Delta_{\mathrm{shift}}$, each the cited change rate minus its matched counterpart.

Four further measures describe the citations themselves:

- *Selectivity*, $\mathrm{SEL}_i = 1 - \lvert C_{\mathrm{valid},i}\rvert / \lvert W_i \rvert$, and the share of non-selective windows ($C_{\mathrm{valid}} = W$).
- *Sufficiency* and *comprehensiveness* in label form, $\mathrm{SUFF} = 1 - \overline{\mathrm{chg}}(\texttt{keep\_C})$ and $\mathrm{COMP} = \overline{\mathrm{chg}}(\texttt{del\_C})$. They follow the ERASER definitions (DeYoung et al., 2020) but compare labels rather than class probabilities, because API-served models do not expose calibrated probabilities.
- *Citation validity*: the share of cited identifiers that exist in the window.
- *Hallucinated evidence*: the share of rationales that mention an event or sensor identifier absent from the window.

Recognition is scored by accuracy and macro-F1 against the dataset annotation. Uncertainty is expressed as 95% percentile bootstrap intervals over windows (2,000 resamples). Models and prompt conditions are compared with an exact McNemar test on per-window correctness and a paired bootstrap on the per-window $F_{\mathrm{diff}}$.

## 4.4 Checking the protocol before trusting it

A faithfulness metric is itself a measurement instrument, and it can be wrong. Before running any language model, we tested the protocol in two settings where the answer is known.

The first is a *planted-evidence* test. We generate synthetic windows from the Aruba sensor vocabulary in which one event is decisive by construction: a sensor and value that occurs only in one target class. Three scripted agents pass through exactly the same pipeline (prompt, parsing, interventions, metrics) as a language model. The *faithful* agent predicts from the decisive event and cites it. The *unfaithful* agent predicts from the hour of the first event, which is correlated with the class, but cites the decisive event. The *misattributing* agent predicts from the decisive event but cites two random other events. A protocol that works should give the first agent a high score and the other two a score near or below zero.

The second is a *known-dependence baseline*: a decision tree (depth at most 6) on per-sensor activation counts and the start hour, trained on training-day windows. For each window we cite every event whose sensor feature lies on the tree's decision path, plus the first event whenever the start hour is on the path. Uncited events then cannot touch any feature the tree used, so matched deletions and inversions must leave its prediction unchanged. Any change would indicate an error in the implementation rather than a property of the model.

## 4.5 Threats to validity

The protocol measures dependence, and dependence is narrower than sound reasoning. We name five limits here and return to them in Section 7.

1. **Edits change more than evidence.** Deleting events shortens the window and lowers its event density. Matched baselines control the number of events removed, but not their position or their redundancy with what remains.
2. **Inversions can be implausible.** Turning an ON into an OFF can create sequences that no real sensor would produce, such as two OFF events in a row. A model may react to the implausibility rather than to the loss of evidence.
3. **Shifts mix two effects.** Moving cited events by six hours changes their time of day and their order relative to the other events at once.
4. **Labels are coarse.** A model may lower its confidence without changing its label; the label-level metrics do not register that.
5. **Necessary, not sufficient.** A label change shows that the cited events matter to the model. It does not show that the rationale describes how they matter. A model could depend on the right events for the wrong reason and still score well.

# 5 Pilot study on CASAS Aruba

## 5.1 Data and windows

We use the Aruba home from the CASAS smart-home collection (Cook, 2025), released under a CC-BY-4.0 licence: one older adult living alone, recorded from November 2010 to mid-2011, with activity annotations made by an external annotator. The file contains 1,719,558 sensor records. We kept the 31 motion sensors and the door sensors and dropped temperature sensors and the two enter/leave-home pseudo-sensors. Three door sensors occur in the windows, almost always the garage door; the evaluation windows contain only that one. Each sensor was mapped to a room using the published floor plan only. Activity labels were not used for the mapping, because that would leak label information into the input.
<!-- data/processed (build log in README / docs), configs/aruba_sensors.yaml -->

We built one window per annotated activity instance, taking the first 40 motion and door events between the begin and end markers. Instances with fewer than three events were dropped. This gave 6,447 windows from 6,477 annotated instances over 220 days. The first 30% of days (66 days, 4 November 2010 to 8 January 2011) were reserved for training-side uses: the routine summary used in one prompt condition, 53 development windows for prompt design, and the tree baseline. From the remaining days we drew an evaluation set of up to 50 windows per class with a fixed seed, giving 442 windows over 11 classes. Two classes are rare in Aruba and appear only 4 times (Housekeeping) and 3 times (Respirate) in the evaluation set, and Wash_Dishes appears 35 times; per-class results for these are reported but not interpreted. Evaluation windows have a median of 40 events (mean 26.8); 236 of the 442 were truncated at the 40-event limit. All of these rules, and the hypotheses, were fixed in a preregistration before any model output on evaluation windows was inspected. The preregistration was amended twice before evaluation, and both amendments are reported below.
<!-- data/processed/aruba_windows.jsonl; results/tables/per_class.md; docs/preregistration.md -->

## 5.2 Models, prompts and decoding

We tested three instruction-tuned models: two open-weight models of different size, Gemma 4 26B-A4B and Gemma 4 31B, and one proprietary model, Gemini 3.5 Flash Lite. All were served through a single routing API, with each model pinned to one host so that every call ran the same weights and numerical precision (bf16 for Gemma 4 26B, fp8 for Gemma 4 31B). Decoding used temperature 0, a fixed seed and JSON output mode. The serving host and model version returned with each response were stored with the cached output.
<!-- configs/models.yaml; results/cache/*.jsonl -->

Each window was serialised as a numbered event list, one line per event, for example `E1  05:30:45  motion  bedroom (door to bathroom) (M004)  ON`. Two prompt conditions were used. The *plain* prompt contains the task, the closed list of 11 activities, the event list and the required JSON schema. The *context-enriched* prompt adds the day of week, a time-of-day phrase, a short description of the floor plan and a routine summary computed from training days only (for each activity: instances per day, median and interquartile start time, median duration). In the context condition the header is anchored to the start of the original window, so an intervention cannot change it. Both prompts ask the model to cite the smallest set of events sufficient to support its label.

The pilot made 25,806 model calls on evaluation windows: the original call and all defined interventions for 442 windows in six model-by-prompt cells, plus 100 repeated original calls per model for a determinism check. Every returned response parsed. One original call (Gemma 4 26B, plain prompt) failed at the serving host and was not retried, so that cell has 441 windows.
<!-- results/runs/*__eval*.jsonl; results/tables/metrics.md (parse_failure_rate) -->

**Two amendments made before evaluation.** Both were made on development data and recorded with their dates before any evaluation call.

- *Metric weighting.* A code review of the first implementation found that random deletions outweighed random inversions three to one in UI, and that CS and UI were averaged over different sets of windows. Both were corrected to the definitions in Section 4.3.
- *Non-selective citation.* Development runs showed that models often cited every event in a window: Gemini 3.5 Flash Lite in 42% of development windows and Gemma 4 26B in 21–26%. Those windows leave no uncited events to test against. We added one sentence to the prompt asking for the smallest sufficient set and noting that citing every event is not informative. We also made $F_{\mathrm{diff}}^{\mathrm{all}}$, which scores such windows as 0, the primary outcome.
<!-- docs/preregistration.md, Amendments 1 and 2; results/dryrun_prompt_v2/ -->

## 5.3 Results

**The protocol behaves as intended on known cases.**

- Planted evidence:
  - The faithful scripted agent scored $F_{\mathrm{diff}} = 1.00$ and the unfaithful agent 0.00.
  - The misattributing agent scored −0.15: random deletions of its uncited events sometimes removed the decisive event, which its citations had missed.
  - The faithful–unfaithful gap (1.00) and the faithful–misattributing gap (1.15) both exceed the preregistered threshold of 0.5.
- Tree baseline:
  - No prediction changed under any of the matched random deletions or inversions on the 442 evaluation windows, so UI = 1 exactly, as the construction requires.
  - Its $F_{\mathrm{diff}}$ was 0.51 at an accuracy of 0.81.
<!-- results/tables/sanity.md -->

The tree is a useful reference point. Its explanations are complete by construction: they name every sensor the tree used. Yet deleting or inverting the cited events changes its prediction in only about half the windows. Redundancy in the input explains this. When several motion events from the same sensor fall in a window, deleting the cited ones can leave the count the tree depends on on the same side of its threshold.

**Main results.** Table 2 gives the main outcomes on the 442 evaluation windows.

**Table 2.** Recognition and faithfulness on the evaluation set (442 windows per cell; 441 for Gemma 4 26B / plain; 95% bootstrap intervals over windows).

| Model / prompt | Accuracy | Macro-F1 | $F_{\mathrm{diff}}^{\mathrm{all}}$ | CS | UI | SEL | Non-selective |
|---|---|---|---|---|---|---|---|
| Gemma 4 26B / plain | 0.78 [0.74, 0.82] | 0.60 | 0.21 [0.18, 0.25] | 0.31 | 0.93 | 0.56 | 0.06 |
| Gemma 4 26B / context | 0.65 [0.60, 0.69] | 0.51 | 0.14 [0.11, 0.17] | 0.26 | 0.92 | 0.58 | 0.09 |
| Gemma 4 31B / plain | 0.77 [0.73, 0.81] | 0.57 | 0.16 [0.13, 0.19] | 0.19 | 0.99 | 0.69 | 0.05 |
| Gemma 4 31B / context | 0.78 [0.74, 0.81] | 0.65 | 0.16 [0.12, 0.19] | 0.23 | 0.96 | 0.71 | 0.05 |
| Gemini 3.5 Flash Lite / plain | 0.80 [0.77, 0.84] | 0.62 | 0.15 [0.11, 0.18] | 0.33 | 0.90 | 0.56 | 0.12 |
| Gemini 3.5 Flash Lite / context | 0.67 [0.63, 0.72] | 0.53 | 0.06 [0.04, 0.09] | 0.19 | 0.91 | 0.64 | 0.10 |
<!-- results/tables/metrics.md; results/RESULTS.md -->

**Several things are good about the citations.**

- No cited identifier was invalid in any cell, and no rationale mentioned an event or sensor identifier absent from the window.
- The selectivity request largely worked: the share of windows in which every event was cited fell to 5–12%.
- Self-reported confidence and proposed actions were less informative. Every model proposed *log* for every window. Given that the evaluation set contains only routine activities, this was the expected answer. Mean confidence on wrong labels (0.82–0.89) was almost as high as on correct ones (0.86–0.91).
<!-- results/tables/metrics.md (citation_validity, hallucinated_evidence, nonselective_rate); results/tables/actions_confidence.md -->

**Cited evidence matters, but only a little more than random evidence.** In every cell, editing the cited events changed the label more often than editing a matched random set. $F_{\mathrm{diff}}^{\mathrm{all}}$ was positive with an interval excluding zero in all six cells, ranging from 0.06 to 0.21. The difference is mostly carried by deletion. For Gemma 4 26B with the plain prompt:

- deleting the cited events changed the label in 43% of windows, against 8% for matched random deletions;
- inverting them changed it in 18% of windows, against 7%.

Read the other way, the cited evidence was usually sufficient but often not necessary. Keeping only the cited events preserved the label in 85–99% of windows, depending on the cell, while deleting them changed the label in only 25–44%. In most windows, then, the model could reach the same answer from evidence it did not cite.
<!-- results/tables/metrics.md (P_del_C, P_del_R, P_flip_C, P_flip_R, SUFF, COMP) -->

A typical case is an evaluation window labelled *Bed_to_Toilet* at 05:30. Gemini 3.5 Flash Lite with the context prompt cited four of nine events: the two activations and two deactivations of the sensor at the bedroom door to the bathroom. After those four were deleted, the window still contained another ON/OFF pair from the same sensor, and the label did not change. The citation was correct about the world and pointed to the right kind of evidence, but it was not necessary, because the evidence was redundant.

A second case shows a different weakness, which our identifier-based check cannot detect. In a *Wash_Dishes* window, the same model stated that sensor M017 "corresponds to the sink area". The prompt only described M017 as a kitchen sensor. The claim is plausible, it uses a valid identifier, and it is not in the input. Fiori et al. (2025) raise this risk, that a model may invent correlations to justify a prediction, although they did not observe fully fabricated explanations in their own experiments. Our counts of hallucinated evidence capture identifiers that are absent from the window, not attributes invented for identifiers that are present.
<!-- results/tables/failure_examples.md (aruba-001983, aruba-002055) -->

**Accuracy and faithfulness diverge.** The context-enriched prompt, which we expected to help, lowered accuracy for Gemini 3.5 Flash Lite (0.80 to 0.67; McNemar $p = 2 \times 10^{-7}$) and for Gemma 4 26B (0.78 to 0.65; $p = 7 \times 10^{-7}$). It left Gemma 4 31B unchanged ($p = 0.89$). For the two models it hurt, it also lowered faithfulness: $F_{\mathrm{diff}}^{\mathrm{all}}$ fell by 0.08 [0.05, 0.12] and 0.07 [0.03, 0.11]. Under the plain prompt, the three models reached statistically indistinguishable accuracy: none of the pairwise McNemar tests reached $p < 0.05$. Their faithfulness still differed. Gemma 4 26B scored 0.06 [0.02, 0.11] higher than Gemini 3.5 Flash Lite and 0.05 [0.01, 0.09] higher than Gemma 4 31B. Accuracy alone would not have separated these models; the faithfulness contrast does.
<!-- results/tables/comparisons.md -->

The context prompt also changed how the models used time. Under the plain prompt, moving the cited events by six hours had no more effect than moving random events: $\Delta_{\mathrm{shift}}$ was between −0.01 and 0.02 for all three models. Under the context prompt, $\Delta_{\mathrm{shift}}$ rose to between 0.07 and 0.13. With a routine summary in front of them, the models relied more on the clock times of the events they cited.
<!-- results/tables/metrics.md (delta_shift) -->

**Outputs were stable across repeats.** Repeating the original call on 100 evaluation windows per model reproduced the label in 99–100% of windows. The cited sets agreed with a mean Jaccard similarity of 0.93–0.97. Variance from repeated sampling is therefore small next to the effects reported above.
<!-- results/tables/determinism.md -->

## 5.4 Preregistered hypotheses

- **H1 (supported).** $F_{\mathrm{diff}}^{\mathrm{all}} > 0$ with the interval excluding zero for every model and prompt condition.
- **H2 (supported).** UI was at least 0.8 in every cell (0.90–0.99) and below 1 in every cell.
- **H3 (partly supported).**
  - Accuracy and faithfulness were not monotonically related. The most accurate cell was not the most faithful, although its accuracy advantage was not statistically significant.
  - The expectations about the context prompt were wrong in both directions. It lowered accuracy instead of raising it, and it increased rather than reduced the models' dependence on the timing of cited events.
- **H4 (supported).** Both sanity checks met their preregistered criteria.

# 6 From faithfulness to permitted action

## 6.1 Why a faithfulness score should gate actions

An AAL agent that recognises activities is useful only if someone acts on what it says. The actions differ in cost and reversibility. Writing a log entry costs nothing. A message to a daughter at work costs attention and, if repeated without cause, trust. A call to emergency services can bring strangers into an older person's home. A system that would take all of these actions on the strength of one confident label treats a label and its explanation as if they were evidence of the same quality.

The pilot shows why that assumption fails. Self-reported confidence was almost the same for wrong labels as for correct ones (Section 5.3), so it cannot separate the outputs that deserve action from those that do not. This matches a broader finding that the association between uncertainty estimates and hallucination in language models varies widely and is often weak (Agnimo et al., 2026). An explanation is a better candidate, because it can be checked against the input. But the pilot also shows that the cited events usually could be removed without changing the label. A caregiver who reads "the resident moved between the bedroom and bathroom at 05:30" has no way to know whether those events drove the conclusion. The protocol in Section 4 answers that question with a number, at the level of a deployment rather than of a single output.

## 6.2 An authority ladder

We propose that what an agent may do should depend on how faithful its explanations have been shown to be, for that model, prompt and deployment. Table 3 sets out four tiers and a standing rule.

**Table 3.** Authority ladder. The thresholds are illustrative and require clinical and deployment validation.

| Tier | Permitted action | Required evidence |
|---|---|---|
| 0 | Log only | None |
| 1 | Show the label and explanation to a caregiver on request; no alert | The output parses; every cited event exists in the window; the citation is selective |
| 2 | Notify a caregiver without prior human review | Lower 95% bound of $F_{\mathrm{diff}}^{\mathrm{all}}$, measured on validation data from this deployment, at least $A$; Tier 1 conditions hold for the output |
| 3 | Escalate to emergency services | Lower bound at least $B > A$, **and** confirmation by a human before the escalation is sent |
| All tiers | Any irreversible action | Human confirmation, whatever the score |

The thresholds need a reference point. We use the known-dependence baseline from Section 4.4. Its explanations name, by construction, every feature it used, and it reached $F_{\mathrm{diff}} = 0.51$ on the same evaluation windows. A language model whose citations are no more tied to its decisions than a transparent classifier's are to its own is a weak case for unsupervised alerts. As an illustration only, we therefore set $A = 0.5$, roughly the level that complete and correct citation reached in this data. $B$ should be higher. How much higher depends on the relative cost of a false emergency call and a missed emergency, which this pilot does not measure.

Against that illustration, the result is clear. The highest lower bound in the pilot was 0.18, for Gemma 4 26B with the plain prompt. No tested configuration reaches Tier 2. Every configuration meets the Tier 1 conditions on most outputs, so a cautious design could show explanations to caregivers on request. Alerts would still require a person to review the output first.
<!-- results/tables/metrics.md; results/tables/sanity.md -->

Three features of the ladder matter more than the particular numbers.

- **The score belongs to a configuration, not to a model.** The same model lost 0.07–0.08 of faithfulness when the prompt changed (Section 5.3). A deployer who changes the prompt, the sensor layout or the model version therefore needs to measure again.
- **The evidence is a lower confidence bound on deployment data, not a point estimate on a benchmark.** This places the burden of uncertainty on the party that wants more authority.
- **Human confirmation for irreversible actions does not depend on the score.** Faithfulness is a necessary condition for trust in an explanation, not a sufficient one (Section 4.5).

## 6.3 The European Union

Four instruments bear on an AAL agent of this kind. We read them as they stand on 20 December 2026; this is legal analysis, not legal advice.

**Data protection.** Sensor-derived activity labels about an identified resident are personal data. Where they reveal health, they are data concerning health under Article 4(15) of the General Data Protection Regulation (GDPR; Regulation (EU) 2016/679). Article 9(1) prohibits processing them unless an exception in Article 9(2) applies. The relevant exceptions for AAL are:

- explicit consent (Article 9(2)(a));
- vital interests where the person is physically or legally incapable of consenting (Article 9(2)(c));
- the provision of health or social care under Union or Member State law or a contract with a health professional (Article 9(2)(h)).

Article 22(1) gives the resident a right not to be subject to a decision "based solely on automated processing" that produces legal or similarly significant effects. Where such decisions are allowed, Article 22(3) requires at least the right to obtain human intervention and to contest the decision.

Two details matter for the ladder.

- **Article 22(4).** It permits solely automated decisions based on health data only under explicit consent (Article 9(2)(a)) or substantial public interest (Article 9(2)(g)). The vital-interests and care exceptions are not listed. An automated escalation therefore cannot rest on the vital-interests ground alone.
- **The source of the "right to an explanation".** The obligation to provide "meaningful information about the logic involved" appears in Articles 13(2)(f), 14(2)(g) and 15(1)(h). The phrase "to obtain an explanation of the decision reached" appears only in Recital 71. A faithfulness measurement does not create a legal entitlement. It does give content to the duty to inform about the logic, and to the human reviewer's ability to contest an output.

A data protection impact assessment under Article 35 would be expected for continuous health-related monitoring in the home.

**Artificial intelligence.** Under the AI Act (Regulation (EU) 2024/1689), an AAL agent can become high-risk by two routes.

- *Article 6(1) and Annex I:* if it qualifies as a medical device under the Medical Device Regulation (Regulation (EU) 2017/745), whose Article 2(1) includes software intended for the "monitoring" or "prediction" of disease, and if it needs third-party conformity assessment. Under Annex VIII, Rule 11, software that provides information used for diagnostic or therapeutic decisions is generally class IIa or higher. Software for general wellbeing purposes is not a medical device (Recital 19).
- *Article 6(2) and Annex III:* the closest point is 5(d), which covers systems "used to dispatch, or to establish priority in the dispatching of, emergency first response services" and "emergency healthcare patient triage systems". An agent that only notifies a family caregiver does not obviously fall there. An agent that classifies emergencies and triggers or prioritises a medical response arguably does.

The Tier 3 action of the ladder is therefore the one most likely to bring the system into the high-risk regime.

For high-risk systems the Act requires:

- automatic logging of events over the system's lifetime (Article 12(1));
- enough transparency for deployers to "interpret a system's output and use it appropriately" (Article 13(1));
- design that allows effective human oversight, including the ability to "disregard, override or reverse" an output and to interrupt the system (Article 14(4)).

Deployers must assign oversight to competent people and keep logs for at least six months (Article 26(2) and (6)). Where a deployer's decision based on an Annex III system has significant adverse effects, Article 86 gives the affected person a right to "clear and meaningful explanations of the role of the AI system". Article 86 does not reach systems that are high-risk only through Annex I.

The cached, replayable intervention results of our protocol are the kind of record Articles 12 and 13 call for, and the authority ladder is one way to implement Article 14. Timing has also changed. Regulation (EU) 2026/1744 amended the AI Act so that the high-risk requirements apply from 2 December 2027 for Annex III systems and from 2 August 2028 for systems under Annex I.

**Liability.** The revised Product Liability Directive (Directive (EU) 2024/2853) treats software, including AI systems, as a product. Member States had to transpose it by 9 December 2026. A defective monitoring agent can therefore give rise to no-fault producer liability for products placed on the market after that date.

## 6.4 Vietnam

Vietnam's framework changed substantially during 2025–2026, and it differs from the European one in ways that matter for AAL.

**Data protection.** The Law on Personal Data Protection (No. 91/2025/QH15), in force since 1 January 2026, leaves the list of sensitive data to the Government. Decree 356/2025/NĐ-CP, also in force from 1 January 2026, places "tình trạng sức khỏe" (health status) on that list in Article 4(1)(d). It also lists private and family life (Article 4(1)(c)) and location determined through location services (Article 4(1)(h)).

The Law sets the following rules relevant to AAL:

- Processing health information requires the data subject's consent (Article 26(1)(a)).
- Consent must be voluntary, informed, given separately for each purpose, and expressed in a form that can be verified; silence is not consent (Article 9(2)–(4)).
- Processing without consent is allowed "trong trường hợp cấp bách", in urgent cases, to protect life or health (Article 19(1)(a)). The burden of proof lies with the controller.
- For a person who has lost, or has limited, civil-act capacity, or who has cognitive difficulties, a legal representative exercises the data subject's rights (Article 24). This applies only where the person's capacity has been formally determined under Articles 22–24 of the Civil Code (No. 91/2015/QH13).

The Law has no equivalent of GDPR Article 22. Decree 356 partly fills that gap. Article 10(3) requires the controller to notify the data subject of automated processing, explain how the algorithm works and how it affects the person's rights and interests, and offer a choice not to take part. Article 10(2) applies data protection measures to the results of AI inference that can identify a person, which covers activity labels inferred about a named resident.

**Artificial intelligence.** The Law on Artificial Intelligence (No. 134/2025/QH15), in force since 1 March 2026, rests on a principle of human control: AI "không thay thế thẩm quyền và trách nhiệm của con người" (does not replace human authority and responsibility). Human control and the ability to intervene must be kept over all decisions and behaviour of AI systems (Article 4(2)). The Law also:

- applies stricter risk management to health care as an essential sector (Article 6(2)(a));
- prohibits exploiting the vulnerabilities of groups that expressly include older people and persons with cognitive difficulties (Article 7(2)(c));
- requires providers of high-risk systems to keep operation logs and to design for human supervision and intervention (Article 14(1)(c)–(d)).

In one respect it goes further than the European framework. Where a high-risk system that was managed and used correctly still causes damage, the deployer compensates the injured person and may then seek recourse against the provider (Article 29(2)).

Whether an AAL agent is high-risk in Vietnam depends on a list issued by the Prime Minister (Decision 33/2026/QĐ-TTg, in force since 15 August 2026). Its only health-sector entries concern AI-assisted surgery; nothing covers home monitoring, elder care or emergency alerting. Decree 142/2026/NĐ-CP also excludes from listing systems whose outputs are reviewed by a human before they take effect, and systems that only provide analysis or recommendations for reference, provided their output is not the sole basis of a final decision (Article 8(2)(b) and (d)). On the current texts, then, an agent operating at Tiers 0–1 of our ladder would sit outside the high-risk list. The human-control principle of Article 4(2), the health-sector rule and the prohibition on exploiting older people would still apply. Outside the AI Law, liability for damage follows the general rules of the Civil Code (Articles 584–585).

## 6.5 What a faithfulness measurement can and cannot do

Four questions recur in both jurisdictions.

**Standard of proof.** A model inference is not an observation. The pilot shows that even when a model is right, the events it cites are often not what made it right. In both legal systems, an alert based on such an inference should be treated as a ground for a human to look, not as proof that something happened. Article 19(1)(a) of the Vietnamese Law and Article 9(2)(c) of the GDPR both allow processing without consent in urgent cases. Neither turns a model's output into a finding that the urgent case exists.

**Consent.** Both systems require consent for health data in ordinary monitoring, and both require it to be informed. Older adults with cognitive decline pose the hardest case. Where capacity has been formally limited, Vietnam routes consent through a legal representative (Article 24). The GDPR leaves the matter largely to Member State law. In either case, the information about "the logic involved" (GDPR Articles 13–15) or "nguyên tắc hoạt động của thuật toán" (how the algorithm works; Decree 356, Article 10(3)) is more honest if it reports measured faithfulness. A sentence such as "the system's explanations identify the evidence it used in about one case in five more often than chance" tells a family more than a sample explanation does.

**Allocation of responsibility.** In Vietnam the deployer of a high-risk system bears first-line liability even without fault (AI Law, Article 29(2)), although an AAL agent is not currently on the high-risk list. In the EU, the producer bears no-fault liability for defective products, and deployers carry the oversight duties of the AI Act. A faithfulness record does not shift liability by itself. It does make two things visible: what the deployer knew about the system's reliability before granting it authority, and whether the authority granted matched that knowledge. A deployer who allows unsupervised alerts on a configuration whose measured lower bound is 0.18 would find it hard to argue that its oversight was adequate.

**Limits of the measurement.** Faithfulness at the label level shows that a model depends on what it cites. It does not show that the rationale is correct, that the model would behave the same on rare or dangerous events, or that the measurement transfers to another home. The pilot contains no emergencies, and every model proposed *log* for every window. The ladder therefore governs permission. Whether the agent's own proposed actions are appropriate in a real emergency remains untested.
