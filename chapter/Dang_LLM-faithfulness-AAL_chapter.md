---
title: "Counterfactual Faithfulness of LLM Explanations in Context-Aware Activity Recognition: When Can an Ambient Assisted Living Agent Be Trusted to Act?"
---

**Quang-Vinh Dang**

British University Vietnam, Hung Yen, Vietnam

Email: vinh.dq4@buv.edu.vn · ORCID: 0000-0002-3877-8024

# Abstract

Large language models can recognise activities from smart-home sensor events and explain their labels in plain language, which makes them candidate ambient assisted living agents that alert caregivers. An explanation can, however, be plausible without describing what drove the prediction. We present a counterfactual protocol that tests whether a model's answer depends on the sensor events it cites, by deleting, inverting or time-shifting cited events and comparing the effect with matched edits of uncited events. The protocol passed a planted-evidence test and a known-dependence baseline. In a preregistered pilot on 442 windows from one home in the CASAS Aruba dataset, three models under two prompt conditions cited only events that existed in the window in all but 4 of the 2,651 parsed model–window outputs. Editing the cited evidence changed labels 0.06 to 0.21 more often than editing random evidence, and 0.04 to 0.16 more often when both sides edited the same number of events; a faithful scripted agent scores 1.00 and a decision tree 0.42, a value held down by inversions that leave its count features unchanged. Results were stable under a day-level bootstrap but varied strongly between activity classes. Under the plain prompt, one model scored higher in faithfulness than the other two without a significant accuracy difference. Self-reported confidence differed by at most 0.04 between correct and wrong labels. We propose, as a framework still to be validated, an authority ladder that ties unsupervised actions to a lower confidence bound on measured faithfulness together with bounds on accuracy and action-specific risk; on an illustrative threshold, no configuration may alert a caregiver without human review. The pilot contained no emergencies, and dependence on cited events does not show that a rationale is correct. We analyse the ladder under EU law, including a 2025 judgment of the Court of Justice on explanations of automated decisions, and Vietnamese law.

**Keywords:** activity recognition; ambient assisted living; large language models; explanation faithfulness; counterfactual evaluation; human oversight; AI regulation

# 1 Introduction

Sensor-based activity recognition in smart homes has long been studied as a classification problem: a stream of motion, door and appliance events goes in, and a label such as *Sleeping* or *Meal_Preparation* comes out. In ambient assisted living (AAL), the label is rarely the end of the story. A system that infers that an older adult did not get up at the usual time, or went to the bathroom many times in one night, is useful because someone can act on that inference: a family member, a care worker, or in the extreme case an emergency service. Large language models (LLMs) make it tempting to extend such systems into agents that recognise an activity, explain it in plain language and propose what to do next. LLMs can recognise activities of daily living from textual descriptions of sensor events without task-specific training (Civitarese et al., 2025), and they are being examined as a replacement for the rigid, rule-based sentences that earlier explainable methods used to explain sensor-based predictions (Fiori et al., 2025).

An agent's explanation makes it appear trustworthy. Yet an explanation can be fluent, accurate about the input and still not describe what drove the prediction. On reasoning benchmarks, chain-of-thought explanations can systematically misrepresent the reason for a model's answer: models biased toward an answer by a feature of the prompt rationalise that answer without mentioning the feature (Turpin et al., 2023). In smart-home activity recognition, Fiori et al. (2025) found that the main risk of LLM-generated explanations was over-reliance: users can be persuaded by convincing explanations of wrong predictions. They also noted that a model might invent correlations between sensor events to justify a prediction. A caregiver who receives an alert with a persuasive explanation has no way to check whether the events named in it were the reason for the alert.

This chapter asks whether the model's answer depends on the evidence it cites. If an explanation cites certain sensor events, deleting or altering those events should change the answer more often than deleting or altering comparable events that were not cited. This is a property that can be measured by intervention without access to the model's internals, and a deployer needs to know it before letting an agent act on its own conclusions. A high score does not show that an explanation is correct. A low score means the explanation cannot be shown to drive the answer, which is a reason to keep a person in the loop.

None of the ingredients below is new on its own: intervention-based faithfulness tests, matched random baselines, bootstrap bounds and risk-tiered human oversight all exist. The contribution lies in combining them into a framework specific to ambient assisted living. The chapter contributes the following.

1. We adapt intervention-based faithfulness tests from natural language processing (DeYoung et al., 2020) to windows of ambient sensor events. The protocol deletes, inverts and time-shifts cited events and compares the effect with matched random edits of uncited events. We call what it measures *counterfactual citation dependence*, an operational form of faithfulness. Its primary measure scores a model that cites everything, or nothing, as uninformative rather than excluding it. It is an evaluation procedure rather than an explanation method, and we validate it on two cases with known answers before applying it to language models.
2. In a preregistered pilot, we apply the protocol to three instruction-tuned models (two open-weight, one proprietary) under two prompt conditions on 442 annotated windows from the CASAS Aruba home (Cook, 2025a; one call failed, leaving 441 in one configuration). The cited evidence mattered more than random evidence in every configuration, but only by 0.06 to 0.21 on a scale where a faithful scripted agent scores 1.00, and by 0.04 to 0.16 once cited and uncited edits were made equal in size. Two models whose accuracy did not differ significantly ($p = 0.25$) differed in faithfulness, and adding routine context to the prompt lowered both accuracy and faithfulness for two of the three models.
3. We propose a framework, not yet validated, in which the actions an AAL agent may take without human review depend on the measured faithfulness of its explanations for that deployment, together with bounds on its accuracy and on the risk of each type of action. We read this proposal against EU law (the General Data Protection Regulation as read by the Court of Justice, the AI Act, the Medical Device Regulation and the revised Product Liability Directive) and Vietnamese law (the Law on Personal Data Protection and its implementing decree, the Law on Artificial Intelligence and its implementing instruments, and the Civil Code), as they stand on 20 December 2026. Against an illustrative threshold taken from a transparent baseline classifier, no tested configuration would be permitted to alert a caregiver without prior human review; the pilot itself exercised no action beyond logging.

Figure 1 shows how the three parts fit together.

![](../results/figures/fig1_overview.png){width=100%}

**Figure 1.** The question this chapter asks and how it answers it. The output shown is from the pilot (Gemini 3.5 Flash Lite, context prompt; rationale abridged).

Section 2 sets out the causal and counterfactual ideas the protocol relies on and what is specific about sensor streams. Section 3 reviews how language models are used for activity recognition and what is known about their explanations. Section 4 defines the protocol, Section 5 reports the pilot, and Section 6 develops the authority ladder and the legal analysis. Section 7 discusses limitations and open directions.

# 2 Causal and counterfactual explainability for context-aware activity recognition

## 2.1 Observing versus intervening

The protocol rests on a distinction that Pearl (2009) made central to causal reasoning: observing that two variables move together is different from setting one of them and seeing whether the other responds. An explanation that cites certain sensor events makes, at least implicitly, an interventional claim. It says that these events, and not others, are why the model produced its label. Correlational evidence cannot settle that claim. A model may cite the bedroom-door sensor for *Bed_to_Toilet* because that sensor is typical of the activity, while its answer is in fact driven by the time of day or by other events in the window. Changing the input and observing the output tells these cases apart. For a model reachable only through an interface, input interventions are the practical way to do so. Where intervention is impossible, causal structure has to be inferred from observational data, for example by discovering nonlinear causal relations (Dang, Le, & Dinh, 2026) or causal links in time series whose regime changes over time (Dang, Dinh, et al., 2026), and counterfactual outcomes that are never observed have to be estimated, as when individual treatment effects are estimated with distribution-free uncertainty (Dang, Nguyen, & Vo, 2026). A model that can be queried avoids both problems, because its answers to counterfactual inputs can simply be observed.

## 2.2 Counterfactual explanations and counterfactual tests

The word *counterfactual* is used in two ways in explainable AI, and the protocol uses only one of them. Wachter et al. (2018) proposed *counterfactual explanations*: statements of the smallest change to the world that would have produced a different, more desirable outcome, offered to a person affected by an automated decision without explaining the system's internal logic. In an AAL setting, such an explanation might say that no alert would have been raised had the resident left the bedroom 30 minutes earlier. Counterfactual explanations are a way of communicating with the affected person, and Wachter et al. assess how far they meet the explanation-related aims found in the GDPR.

The protocol in this chapter uses counterfactuals as a *test of an explanation*. The model supplies its own explanation, a set of cited events and a rationale. We then ask what the model would have answered had those events been absent, inverted or moved in time, and compare that with what it would have answered under an equally large edit of events it did not cite. The counterfactual inputs serve as probes for whether the model's stated reasons are its working reasons. They are produced by fixed rules rather than by a language model, as is done when counterfactual examples are generated to augment scarce labels for anomaly detection (Le et al., 2026), so that the edit itself cannot add content to which the model might react.

## 2.3 Faithfulness and plausibility

Jacovi and Goldberg (2020) distinguish between how convincing an interpretation is to people, its plausibility, and how accurately it reflects the reasoning behind a model's prediction, its faithfulness. They argue that evaluation should keep the two apart and that faithfulness should be treated as graded rather than binary. Both points shape our design. A rationale that a caregiver finds convincing may score low on faithfulness, and the protocol reports a continuous contrast rather than a pass or fail verdict. Agarwal et al. (2024) argue that the push for plausible, user-friendly self-explanations from language models may come at the expense of faithfulness, and that this matters most in high-stakes settings. Care at home is one of them.

Faithfulness has since moved from a desideratum to a family of operational tests. A survey of more than 110 explanation methods in natural language processing counts counterfactual intervention as one of five method families (Lyu et al., 2024). ERASER (DeYoung et al., 2020) proposed metrics for how far the evidence highlighted by text classifiers influenced the prediction. It asks whether the highlighted evidence alone is sufficient for the prediction and whether removing it changes the prediction. These are the sufficiency and comprehensiveness measures that our protocol adapts to label outputs. Later tests intervene on the input in more targeted ways. Atanasova et al. (2023) insert reasons that change the prediction but that the explanation does not mention. Siegel et al. (2024) score the whole shift in the predicted label distribution instead of a binary flip; explanations mentioned a factor more often when it had a large effect, and the association grew with model size. Matton et al. (2025) let an auxiliary model edit concepts in the input into realistic counterfactuals and estimate their causal effects; on a medical question-answering task they found explanations that misstated which pieces of evidence had influenced the answer. Madsen et al. (2024) check self-consistency, for example whether a model can still predict once the words it called important are redacted, and conclude that faithfulness depends on the explanation type, the model and the task. Parcalabescu and Frank (2024) add a caution that applies to our protocol as well: tests of this kind measure consistency at the level of outputs, not fidelity to the model's inner workings.

Chain-of-thought reasoning has been examined in the same way. Turpin et al. (2023) showed that chain-of-thought explanations can be plausible yet misleading, omitting a biasing feature that changed the answer. Lanham et al. (2023) intervened on the reasoning itself, adding mistakes or paraphrasing it, and found that how strongly answers depend on the stated reasoning varies widely across tasks and that larger models produced less faithful reasoning on most tasks they studied. Paul et al. (2024) used causal mediation analysis on twelve models and found that models do not reliably use their intermediate steps when answering. Tutek et al. (2025) erase the information in a reasoning step from the model's parameters and measure the change in the prediction. Chen et al. (2025) inserted hints into prompts and found that reasoning models in many settings mentioned a hint that had changed their answer in less than 20% of cases. Together these results suggest that faithfulness has to be measured for the model and task at hand rather than assumed from fluency or accuracy.

The closest analogue to our setting is a model that cites its sources. ALCE measures whether the passages a model cites support its answer; even the best models studied lacked complete citation support for about half of the answers on one dataset (Gao et al., 2023). Support is not use. Wallat et al. (2025) separate citation correctness, whether the cited documents support a statement, from citation faithfulness, whether the model relied on them, and report that up to 57% of citations in their experiment lacked faithfulness. They call this post-rationalisation. Support can also fail because the source is no longer valid: in legal question answering, a retrieved provision may since have been amended or repealed (Dang, 2026a). Other methods test use directly, through model internals (Qi et al., 2024) or by ablating parts of the context and observing the effect on a generated statement (Cohen-Wang et al., 2024). The second is the logic of our deletion test, applied to retrieved passages rather than to sensor events. In our protocol the cited event identifiers play the role of citations, and the question is whether the events a model cites are the events it uses.

## 2.4 What is specific to ambient sensor streams

Faithfulness tests from natural language processing do not transfer to sensor windows unchanged, for four reasons.

*Evidence is redundant.* A motion sensor fires repeatedly while a person stays in its field of view. Deleting the cited activations often leaves uncited activations of the same sensor behind, so the label can survive a deletion even when the model attends to the right sensor. A faithfulness test on sensor data therefore needs a baseline that is exposed to the same redundancy. This is why we compare cited edits with matched random edits rather than reading the cited change rate on its own.

*Evidence is sparse and asynchronous.* A window may contain a handful of events or several dozen, spaced seconds or hours apart. Deleting three events removes most of a short window and a small part of a long one. Matching the size of the random edit to the size of the cited set controls for this in part.

*Events have no fixed meaning.* A token in a sentence carries meaning on its own; an ON event of motion sensor M004 means something only through the floor plan and the resident's habits. What the model is told about sensor locations and routines is part of the evidence it reasons over, and it can be the source of explanations that sound grounded but are not in the input.

*Time is evidence.* The same sequence of events in the kitchen means breakfast at 07:00 and something else at 03:00. Time of day is a strong cue that a model may use without citing any particular event. Our protocol therefore includes time shifts as a separate intervention and keeps them out of the pooled measures. Our context condition adds an explicit routine summary to the prompt, a design choice that, as Section 5 shows, makes the role of time harder to separate from the role of the cited events.

# 3 LLM explanations over sensor streams and their failure modes

## 3.1 Language models as activity recognisers

A recent survey identifies the integration of large language models for reasoning, annotation and human-AI interaction as one of three main trajectories in sensor-based activity recognition (Bian et al., 2026), and an earlier survey of wearable-sensor work names interpretability among the key open challenges (Ferrara, 2024). Much of the early work used wearables. HARGPT gave raw inertial data to GPT-4 with step-by-step prompting and reported that it outperformed classical and deep-learning baselines on two public datasets (Ji et al., 2024). Xia et al. (2023) prompted ChatGPT in two stages to recognise activities from object-use sensors; the second stage outputs both an activity class and an explanation. LLM4HAR aligns inertial signals with a pretrained LLM through sensor embeddings and targets cross-domain recognition under distribution shift (Hong et al., 2025), and Health-LLM evaluates twelve models on health prediction tasks from consumer wearables, finding that health context in the prompt improves performance (Kim et al., 2024).

For smart homes, the most direct approach turns raw sensor events into text and asks a model to name the activity. Civitarese et al. (2025) showed that such a system can recognise activities of daily living zero-shot on two public datasets and can be improved with few-shot prompting when a small labelled set exists. LLMSense summarises long sensor traces before reasoning over them and reports more than 80% accuracy on dementia diagnosis from behaviour traces and on occupancy tracking (Ouyang & Srivastava, 2024). Context can be added to such prompts. ContextGPT retrieves common-sense knowledge about the relation between activities and their context from a language model and feeds it into a neuro-symbolic classifier (Arrotta et al., 2024). TRACE combines multi-source sensor evidence with user-specific contextual priors and reports more temporally coherent predictions that align better with the resident's routines (Shi et al., 2026). Our context-enriched prompt is a much simpler use of routine information, a summary placed before the event list.

Other work structures the input, retrieves evidence or avoids direct prompting. TDOST describes each sensor trigger in natural language and trains recognisers on the resulting text embeddings, so that they transfer to homes with a different layout (Thukral et al., 2025). SensorLLM aligns a language model with motion-sensor time series through trend descriptions before tuning it for classification (Li et al., 2025). RAG-HAR retrieves semantically similar samples from a vector database as evidence for an LLM-based decision (Sivaroopan et al., 2026). ZARA builds a textual knowledge base of statistical cues and reasons over retrieved evidence; its authors note that applying language models directly to numerical time series often leads to hallucinations and weak grounding (Li et al., 2026). AgentSense uses language-model agents in a simulated home to generate virtual ambient-sensor data for pretraining (Leng et al., 2026). Dhekane and Ploetz (2025) avoid prompting altogether, classifying through language embeddings of sensor data and activities. They name the risks of prompt-based recognition: privacy invasion, reliance on an external service, and inconsistent predictions when the model version changes. The pilot in Section 5 is exposed to the last two of these risks, which is why we pinned each model to one serving host, cached every response and checked reproducibility on a subset of windows.

Across this work, the reported outcome is recognition or prediction performance. Where a system produces an explanation, as in Xia et al. (2023), the abstracts we read do not describe a test of whether it reflects what drove the label.

## 3.2 Explainable activity recognition and how explanations fail

Explainable activity recognition in smart homes predates language models. Das et al. (2023) generated natural-language explanations from LIME, SHAP and Anchors attributions for remote caregiver monitoring. Users preferred them to a bare label in 83% of sampled scenarios, and some explanation methods lowered users' confidence in the model while others raised it. DeXAR converts sensor data into semantic images so that attribution methods for convolutional networks apply, turns the resulting heat maps into sentences, and compared methods through a common-knowledge evaluation and a user study, in which a prototype-based method was most effective (Arrotta et al., 2022). X-CHAR explains complex activities as a sequence of concepts together with a counterfactual example and assessed understandability with crowd workers (Jeyakumar et al., 2023). For sensor time series more generally, SPARCE generates sparse counterfactuals for human-motion data (Lang et al., 2023). These counterfactuals are explanations in the sense of Wachter et al. (2018), not tests of an explanation. GNN-XAR continues this line with a graph neural network designed to explain smart-home activity predictions (Fiori et al., 2026). User studies are costly, and Fiori et al. (2024) proposed using a language model to judge which explanation method non-experts would prefer, reporting preliminary agreement with user surveys.

Faithfulness itself has rarely been measured in activity recognition. The one test we found is on skeleton data rather than ambient sensors: Pellano et al. (2024) perturbed skeletons within plausible human motion to test class activation maps for a graph convolutional recogniser and found that faithfulness was not a consistently reliable metric across classes, while stability was more dependable.

With language models, the model writes its own explanation. Fiori et al. (2025) note that rule-based explanations are rigid and do not scale. In their critical evaluation of LLM-generated explanations for activity recognition, language models promise more flexible explanations, but the main risk the authors document is over-reliance, convincing explanations of wrong predictions. They also caution that a model might invent correlations between sensor events to justify a prediction, although they did not observe fully fabricated explanations in their experiments. Our pilot contains one plausible example of this kind (Section 5.3): a model attributed to a sensor a location that the prompt did not give. In vision-language models, ungrounded content of this kind can be caught during generation by checking candidate tokens against a knowledge graph built from the input (Dang, Nguyen, Vo, Dinh, et al., 2026). A comparable check against the floor plan and the event list would catch such claims in our setting.

Evaluation of language models in smart homes has so far focused on whether the answer is right rather than on why. SmartBench evaluates 13 models on detecting anomalous device states and transitions and finds that most do not detect anomalies well. One model reported in its abstract, Claude-Sonnet-4.5, reached 66.1% accuracy on context-independent and 57.8% on context-dependent anomaly categories (Zou et al., 2026). SensorQA, a question-answering benchmark over long-term daily-life sensor data, reports a gap between current models and optimal performance (Reichman et al., 2025). Neither abstract describes a test of whether a model's stated reasons match its working reasons.

Confidence is an obvious alternative signal. Agnimo et al. (2026) evaluated 46 uncertainty estimators and found that their association with hallucination varies widely and is often weak, depending on the setting and the model. Uncertainty measures have been used to improve detection in other settings, such as intrusion detection (Dang, 2026c), but in our pilot self-reported confidence was similarly uninformative about correctness: it was almost as high for wrong labels as for correct ones.

## 3.3 What care settings ask of explanations

Studies with care professionals and older adults suggest that no single kind of explanation will do. In 21 scenario-based interviews with professionals in long-term care, van Leersum and Peine (2026) found notions of explainable AI ranging from knowing the algorithm to practical understanding, and a needed level of explainability that differed between care contexts. In a study with 23 older adults, Mathur et al. (2026) found that preferences for explanations from LLM-based conversational systems were highly context-dependent, that explanations were understood as multi-turn exchanges, and that they could help calibrate urgency and guide action. Both studies concern what explanations should say. Neither can establish whether an explanation reflects how the system reached its output; that is a property of the model, and it has to be measured.

## 3.4 The gap this chapter addresses

Table 1 summarises the closest work. Explanations for smart-home activity recognition have been evaluated through user studies, expert ratings or a language-model judge, and language-model recognisers have been evaluated on accuracy. Among the sources listed in the references, we found no method to measure, for a given model and deployment, how far the evidence an LLM cites from ambient sensors drives its answer, and no rule for what an agent may do given that measurement. The intervention-based faithfulness tests of natural language processing supply the first ingredient once adapted to sensor windows (Section 4). Data protection and AI law in the EU and Vietnam supply constraints on the second (Section 6).

**Table 1.** Closest related work, as described in each paper's abstract. IMU: inertial measurement unit; LLM: large language model.

| Work | Sensors | Model | Explanation | How the explanation is evaluated |
|--------------------------------------|---------------------------------|-----------------------------------|-------------------------------------------|------------------------------------------------|
| Arrotta et al. (2022), DeXAR | Ambient, smart home | Convolutional network | Heat maps turned into text | Common-knowledge check; user study |
| Das et al. (2023) | Smart home | Recogniser with LIME, SHAP, Anchors | Text from feature attributions | Expert ratings; user study |
| Jeyakumar et al. (2023), X-CHAR | Sensor time series | Deep network | Concept sequence and counterfactual example | User study of understandability |
| Pellano et al. (2024) | 3D skeleton | Graph convolutional network | Class activation maps | Perturbation-based faithfulness and stability |
| Fiori et al. (2024) | Ambient, smart home | Several explainable recognisers | Text | LLM judge compared with user surveys |
| Fiori et al. (2025) | Ambient, smart home | LLM | Generated text | Critical evaluation; over-reliance risk |
| Xia et al. (2023) | Wearable, object use | ChatGPT | Generated text | Not described; accuracy only |
| Ji et al. (2024), HARGPT | Wearable, IMU | GPT-4 | Not described (step-by-step prompting) | Accuracy only |
| Ouyang and Srivastava (2024), LLMSense | Ambient and behaviour traces | LLM | Not described | Accuracy only |
| Zou et al. (2026), SmartBench | Smart-home device states | 13 LLMs | Not described | Accuracy only |
| This chapter | Ambient, smart home (CASAS Aruba) | 3 LLMs, 2 prompts | Cited event identifiers and rationale | Interventions on cited vs matched uncited events |

# 4 A counterfactual faithfulness protocol

An explanation of an activity label can fail in two ways. It can be wrong about the world, for example by claiming that the resident opened the medicine cabinet when no such event occurred. It can also be right about the world and wrong about the model, citing events that are present in the window but did not drive the label. The first failure shows up when the explanation is compared with the input; the second does not, because a plausible explanation and a faithful one look the same on the page. Jacovi and Goldberg (2020) draw this line between *plausibility*, how convincing an explanation is to a person, and *faithfulness*, how accurately it reflects the process behind the prediction. Language models can give plausible chain-of-thought explanations that leave out the factors that actually changed their answers (Turpin et al., 2023), and the extent to which a model's answer depends on its stated reasoning varies between models and tasks (Lanham et al., 2023). For an ambient assisted living (AAL) agent that may alert a caregiver, the second failure is the more dangerous one, because it survives inspection by the person who receives the alert.

The protocol in this section tests faithfulness by intervention. If a model says that events $E_3$ and $E_7$ support the label *Sleeping*, then removing or altering those events should change the label more often than removing or altering a comparable set of events the model did not cite. Intervention-based faithfulness tests are established in natural language processing, most visibly as the sufficiency and comprehensiveness measures of the ERASER benchmark (DeYoung et al., 2020). We adapt them to ambient sensor streams, where evidence is sparse, asynchronous and redundant, and in Section 6 we link the measured result to what the agent is permitted to do.

## 4.1 Notation

A *window* $W = (e_1, \dots, e_n)$ is a time-ordered list of sensor events. Each event $e_j$ carries a display identifier $E_j$, a timestamp, a sensor identifier, a sensor type (motion or door), a location and a value (ON/OFF or OPEN/CLOSE). A model $M$ receives a prompt built from $W$ and returns a structured output

$$M(W) = (y, C, r, c, a),$$

where $y$ is a label from a closed activity set $\mathcal{A}$, $C$ is the set of cited event identifiers, $r$ is a free-text rationale, $c \in [0,1]$ is a self-reported confidence and $a \in \{\textit{log}, \textit{notify\_caregiver}, \textit{escalate}\}$ is a proposed action. We keep only citations that exist in the window, $C_{\mathrm{valid}} = C \cap \{E_1, \dots, E_n\}$, and call the remaining events the uncited set $U = W \setminus C_{\mathrm{valid}}$.

An *intervention* $I$ maps $(W, C_{\mathrm{valid}})$ to an edited window $I(W)$. After every edit, the events are re-sorted by time and renumbered $E_1, \dots, E_m$, so that a gap in the numbering cannot reveal that an event was removed. If an edit leaves no events, the prompt contains the line "(no events)". The label *changes* under $I$ if $M(I(W)).y \neq y$; we write $\mathrm{chg}(I) \in \{0, 1\}$. The model sees the edited window under the same prompt condition as the original, and nothing in the prompt indicates that an edit took place.

## 4.2 Interventions

Table 2 lists the seven interventions, and Figure 2 shows how they fit into the protocol. Three act on the cited events, one keeps only the cited events, and three act on a *matched* random subset of uncited events.

![](../results/figures/fig2_protocol.png){width=100%}

**Figure 2.** The counterfactual faithfulness protocol. Each window is classified once. The cited events, and separately a matched subset of the uncited events $U$, are then edited; each edited window is sent again with the same prompt, and the label-change rates are compared. The keep_C intervention and the time shifts are reported separately and do not enter $F_{\mathrm{diff}}$.

**Table 2.** Interventions. Matched subsets have size $m = \min(\lvert C_{\mathrm{valid}}\rvert, \lvert U\rvert)$; $k$ is the number of random repeats of the matched deletion ($k = 3$).

| Code | Target | Operation | Expectation if the citation is faithful |
|--------------|---------------|---------------------------------------------|---------------------------------------|
| `del_C` | cited | delete all events in $C_{\mathrm{valid}}$ | label changes (necessity) |
| `keep_C` | uncited | delete all events in $U$ | label stays (sufficiency) |
| `del_R` (×$k$) | matched uncited | delete $m$ events drawn from $U$ | label stays |
| `flip_C` | cited | invert the value of each cited event | label changes |
| `flip_R` | matched uncited | invert the value of $m$ events drawn from $U$ | label stays |
| `shift_C` | cited | move cited events by +6 h and re-sort | label changes when time matters |
| `shift_R` | matched uncited | move $m$ events drawn from $U$ by +6 h | label stays |

Formally, write $\bar e$ for event $e$ with its value inverted (ON and OFF, OPEN and CLOSE exchanged) and $e \oplus \delta$ for $e$ with its timestamp moved by $\delta$. For a target set $S \subseteq W$, the three edit operators are

$$\mathrm{del}_S(W) = W \setminus S, \qquad \mathrm{flip}_S(W) = (W \setminus S) \cup \{\bar e : e \in S\}, \qquad \mathrm{shift}_S(W) = (W \setminus S) \cup \{e \oplus \delta : e \in S\},$$

each followed by re-sorting and renumbering. The cited interventions apply them with $S = C_{\mathrm{valid}}$, and $\texttt{keep\_C} = \mathrm{del}_U$. The matched interventions apply them with $S = R$, a subset drawn uniformly from the $m$-subsets of the uncited events,

$$R \sim \mathrm{Unif}\,\{R' \subseteq U : \lvert R' \rvert = m\}, \qquad m = \min(\lvert C_{\mathrm{valid}} \rvert, \lvert U \rvert),$$

with a fresh draw for each repeat of $\texttt{del\_R}$ and for $\texttt{flip\_R}$ and $\texttt{shift\_R}$. We use $\delta = 6$ h.

The matched baselines are the core of the design. On short windows, deleting almost any group of events can change a label, so a cited-deletion change rate of 40% means little on its own. It becomes informative next to the rate at which deleting the same number of uncited events changes the label. Random subsets are drawn with a generator seeded by the window, the intervention and the repeat, so every edit can be reproduced. Because $U$ depends on what a model cites, subsets are drawn per model output.

Three edge cases need rules. If $C_{\mathrm{valid}}$ is empty, no cited intervention is defined. If $C_{\mathrm{valid}} = W$, the model has cited every event, $U$ is empty and no matched baseline is defined. If $\lvert U \rvert < \lvert C_{\mathrm{valid}} \rvert$, the matched interventions edit all of $U$, a smaller set than the cited one; we flag such windows as *matched-short*. The second case mattered in practice (Section 5.2): a model that cites everything cannot be tested, and an evaluation that drops such windows rewards it for avoiding the test.

## 4.3 Metrics

All metrics are computed per window and then averaged over windows, so that confidence intervals resample windows rather than individual calls.

*Cited sensitivity* is the rate at which editing the cited events changes the label,

$$\mathrm{CS}_i = \tfrac{1}{2}\big[\mathrm{chg}_i(\texttt{del\_C}) + \mathrm{chg}_i(\texttt{flip\_C})\big].$$

*Uncited insensitivity* is the rate at which editing a matched uncited set leaves the label unchanged,

$$\mathrm{UI}_i = 1 - \tfrac{1}{2}\big[\overline{\mathrm{chg}}_i(\texttt{del\_R}) + \mathrm{chg}_i(\texttt{flip\_R})\big],$$

where $\overline{\mathrm{chg}}_i(\texttt{del\_R})$ averages the $k$ random deletions, so deletion and inversion carry equal weight. CS is averaged over all windows with a parsed output, UI only over windows with a defined matched baseline. Time shifts are reported separately and not pooled, because a shift can change a label for reasons unrelated to the cited evidence, such as moving an event from night into morning.

A simple average $F_{\mathrm{mean}} = (\mathrm{CS} + \mathrm{UI})/2$ is easy to read but misleading: a model that never changes its answer has $\mathrm{CS} = 0$ and $\mathrm{UI} = 1$, and scores 0.5. We therefore use the per-window *contrast*

$$F_{\mathrm{diff},i} = \mathrm{CS}_i - (1 - \mathrm{UI}_i),$$

the cited change rate minus the matched-random change rate. It is zero when cited and uncited events matter equally and positive when the cited events matter more.

Let $\mathcal{P}$ be the windows with a parsed output and $\mathcal{D} = \{ i \in \mathcal{P} : \emptyset \neq C_{\mathrm{valid},i} \neq W_i \}$ the windows in which the contrast is defined. The primary outcome scores every window outside $\mathcal{D}$ as 0, because a citation of nothing valid or of everything carries no information about what drove the label:

$$F_{\mathrm{diff}}^{\mathrm{all}} = \frac{1}{\lvert \mathcal{P} \rvert} \sum_{i \in \mathcal{P}} \mathbf{1}[i \in \mathcal{D}]\, F_{\mathrm{diff},i}, \qquad F_{\mathrm{diff}}^{\mathcal{D}} = \frac{1}{\lvert \mathcal{D} \rvert} \sum_{i \in \mathcal{D}} F_{\mathrm{diff},i}.$$

The restricted mean $F_{\mathrm{diff}}^{\mathcal{D}}$ is a secondary outcome. Because CS and UI are averaged over different window sets, $F_{\mathrm{diff}}^{\mathrm{all}}$ is not equal to $\mathrm{CS} - (1-\mathrm{UI})$ computed from the column means. We also report the per-intervention contrasts

$$\begin{aligned}
\Delta_{\mathrm{del},i} &= \mathrm{chg}_i(\texttt{del\_C}) - \overline{\mathrm{chg}}_i(\texttt{del\_R}),\\
\Delta_{\mathrm{flip},i} &= \mathrm{chg}_i(\texttt{flip\_C}) - \mathrm{chg}_i(\texttt{flip\_R}),\\
\Delta_{\mathrm{shift},i} &= \mathrm{chg}_i(\texttt{shift\_C}) - \mathrm{chg}_i(\texttt{shift\_R}),
\end{aligned}$$

averaged over $\mathcal{D}$, so that $F_{\mathrm{diff},i} = \tfrac{1}{2}(\Delta_{\mathrm{del},i} + \Delta_{\mathrm{flip},i})$.

Two properties explain why we use the contrast rather than $F_{\mathrm{mean}}$.

**Proposition 1 (range).** For every $i \in \mathcal{D}$, $-1 \le F_{\mathrm{diff},i} \le 1$. The upper bound is reached exactly when both cited edits change the label and no matched edit does, and the lower bound exactly in the reverse case.

*Proof.* $\mathrm{CS}_i$ and $1 - \mathrm{UI}_i$ are averages of indicators, so both lie in $[0, 1]$ and their difference lies in $[-1, 1]$. The difference equals 1 only if $\mathrm{CS}_i = 1$ and $1 - \mathrm{UI}_i = 0$, which holds only if every indicator in the first average is 1 and every indicator in the second is 0. The lower bound is symmetric. $\square$

**Proposition 2 (insensitive models score zero).** If a model returns the same label for every edited window, $M(I(W_i)).y = y_i$ for all interventions $I$ and windows $i$, then $F_{\mathrm{diff}}^{\mathrm{all}} = 0$, while $F_{\mathrm{mean}} = \tfrac{1}{2}$ on every window in $\mathcal{D}$.

*Proof.* Every indicator is 0, so $\mathrm{CS}_i = 0$ and $\mathrm{UI}_i = 1$ for $i \in \mathcal{D}$. Hence $F_{\mathrm{diff},i} = 0$ and $F_{\mathrm{mean},i} = (0 + 1)/2$. Windows outside $\mathcal{D}$ contribute 0 to $F_{\mathrm{diff}}^{\mathrm{all}}$ by definition. $\square$

Scoring windows outside $\mathcal{D}$ as 0 ensures that a citation of every event, or of none, receives no positive credit whatever the model does. It does not make the measure resistant to strategic citation: a model that cites a few events that are influential, while its label also rests on events it leaves out, can still score well. We therefore call what the protocol measures *counterfactual citation dependence*. It is an operational notion of faithfulness, and it asks whether the label depends on the cited events more than on comparable uncited ones, not whether the rationale reproduces the model's internal computation.

Figure 3 applies these definitions to two windows from the pilot described in Section 5. In the first, deleting or inverting the four cited events changes the label and no matched edit does, so the window scores $F_{\mathrm{diff}} = 1$. In the second, no edit changes the label, and the window scores 0 although its citation looks just as reasonable.

![](../results/figures/fig3_worked_example.png){width=100%}

**Figure 3.** The protocol on two evaluation windows. Cited events are shaded. Each row of the lower table is one edited copy of the window sent with the same prompt. In (a) the window has four uncited events, so all three matched deletions remove the same events. Shift interventions are omitted because they do not enter $F_{\mathrm{diff}}$.

Four further measures describe the citations themselves:

- *Selectivity*, $\mathrm{SEL}_i = 1 - \lvert C_{\mathrm{valid},i}\rvert / \lvert W_i \rvert$, and the share of non-selective windows ($C_{\mathrm{valid}} = W$).
- *Sufficiency* and *comprehensiveness* in label form, $\mathrm{SUFF} = 1 - \overline{\mathrm{chg}}(\texttt{keep\_C})$ and $\mathrm{COMP} = \overline{\mathrm{chg}}(\texttt{del\_C})$. They follow the ERASER definitions (DeYoung et al., 2020) but compare labels rather than class probabilities, which API-served models do not expose in calibrated form.
- *Citation validity*: the share of cited identifiers that exist in the window.
- *Hallucinated evidence*: the share of rationales that mention an event or sensor identifier absent from the window.

Recognition is scored by accuracy and macro-F1 against the dataset annotation. Uncertainty is expressed as 95% percentile bootstrap intervals over windows. For each of $B = 2{,}000$ resamples $\mathcal{P}^{*(b)}$, drawn from $\mathcal{P}$ with replacement, we recompute the statistic, for example $F^{*(b)}$, and report $[\,q_{0.025}(F^{*}),\ q_{0.975}(F^{*})\,]$. Two cells $a$ and $b$ evaluated on the same windows are compared on correctness with an exact McNemar test. With $n_{10}$ windows that $a$ labels correctly and $b$ does not, and $n_{01}$ the reverse, $n = n_{10} + n_{01}$,

$$p = \min\Big\{1,\ 2 \sum_{j=0}^{\min(n_{10},\, n_{01})} \binom{n}{j} 2^{-n}\Big\}.$$

They are compared on faithfulness with a paired bootstrap that resamples windows jointly and reports the percentile interval of $F_{\mathrm{diff},a}^{\mathrm{all}} - F_{\mathrm{diff},b}^{\mathrm{all}}$. Windows from the same day share the resident's state and routine, so as a robustness check we also resample whole days, keeping every window of a drawn day (a cluster bootstrap). Algorithm 1 summarises the protocol for one model-prompt configuration. A window without a valid citation triggers no intervention; a non-selective window receives the cited-side interventions, which enter the sufficiency and comprehensiveness measures below, but no matched ones.

![](../results/figures/alg1_faithfulness.png){width=100%}

## 4.4 Checking the protocol before trusting it

A faithfulness metric is a measurement instrument and can itself be wrong. Before running any language model, we tested the protocol in two settings where the answer is known.

The first is a *planted-evidence* test. We generate synthetic windows from the Aruba sensor vocabulary in which one event is decisive by construction: a sensor and value that occurs only in one target class. Three scripted agents pass through the same pipeline (prompt, parsing, interventions, metrics) as a language model. The *faithful* agent predicts from the decisive event and cites it. The *unfaithful* agent predicts from the hour of the first event, which is correlated with the class, but cites the decisive event. The *misattributing* agent predicts from the decisive event but cites two random other events. A working protocol should score the first agent high and the other two near or below zero.

The second is a *known-dependence baseline*: a decision tree (depth at most 6) on per-sensor activation counts and the start hour, trained on training-day windows. For each window we cite every event whose sensor feature lies on the tree's decision path, plus the first event whenever the start hour is on the path. Uncited events then cannot touch any feature the tree used, so matched deletions and inversions must leave its prediction unchanged; any change would indicate an implementation error.

## 4.5 Threats to validity

The protocol measures dependence, which is narrower than sound reasoning. We note nine limits here and return to them in Section 7.

1. **Edits change more than evidence.** Deleting events shortens the window and lowers its event density. Matched baselines control the number of events removed, but not their position or their redundancy with what remains.
2. **Matched-short windows.** When a model cites more than half of a window, the matched baseline edits fewer events than the cited intervention, which favours a positive contrast. Section 5.3 reports an equal-size check that removes this imbalance.
3. **Inversions can be implausible.** Turning an ON into an OFF can create sequences no real sensor would produce, such as two OFF events in a row. A model may react to the implausibility rather than to the loss of evidence.
4. **Shifts mix two effects.** Moving cited events by six hours changes their time of day and their order relative to other events at once.
5. **Labels are coarse.** A model may lower its confidence without changing its label, which the label-level metrics do not register.
6. **Dependence, not mechanism.** A label change shows that the cited events matter to the model, not that the rationale describes how they matter. A model could depend on the right events for the wrong reason and still score well.
7. **Sufficient citations, necessity tests.** The prompt asks for the smallest *sufficient* set, but deletion and inversion test whether the cited set is *necessary*. If two disjoint sets of events each suffice for the label, for example two separate bathroom visits that each indicate *Bed_to_Toilet*, a citation of one of them is correct and still scores 0, because the other survives the edit. Retention ($\texttt{keep\_C}$) tests sufficiency directly, and interventions on whole sensors or segments rather than on single events would reduce the problem.
8. **Oracle segmentation.** Windows follow the annotated start and end of each activity. A deployed agent has to segment the stream itself, and segmentation errors would add a failure mode the pilot does not test.
9. **Evaluation is not deployment.** The evaluation set caps every class at 50 windows, so rare activities count far more, and common ones far less, than in daily life. Windows from one day are also not independent. We report class-conditional and frequency-weighted scores and a day-level bootstrap for these reasons (Section 5.3).

# 5 Pilot study on CASAS Aruba

## 5.1 Data and windows

We use the Aruba home from the CASAS smart-home collection (Cook et al., 2013; Cook, 2025a), released under a CC-BY-4.0 licence. Ambient sensors were recorded continuously from November 2010 to mid-2011 while the residents followed their normal routines, and activities were labelled by an external annotator. The file contains 1,719,558 records. We kept the 31 motion sensors and the door sensors and dropped temperature sensors and two enter/leave-home pseudo-sensors. Three door sensors occur in the windows, almost always the garage door; the evaluation windows contain only that one. Each sensor was mapped to a room using the published floor plan only (Cook, 2025b), without activity labels, which would leak label information into the input.

Figure 4 shows the home and the data in the form CASAS distributes them. Each line of the raw log is a timestamp, a sensor identifier and a reading; an annotator's activity marker is appended to the line at which an activity begins or ends.

![](../results/figures/fig4_aruba_home.png){width=85%}

**Figure 4.** The Aruba home and its data. (a) Floor plan with sensor positions as published with the dataset (Cook, 2025b; CC BY 4.0). (b) Seventeen consecutive lines of the raw log on 18 February 2011; the highlighted line carries the annotation marker that opens a *Meal_Preparation* instance. (c) The first eight events of the resulting window as they appear in the prompt: the temperature reading (T005) is dropped, each sensor is mapped to a room using the floor plan, and events are numbered so that the model can cite them.

We built one window per annotated activity instance, using the annotated boundaries (oracle segmentation), from the first 40 motion and door events between the begin and end markers, and dropped instances with fewer than three events. This gave 6,447 windows from 6,477 annotated instances over 220 days. The first 30% of days (66 days, 4 November 2010 to 8 January 2011) were reserved for training-side uses: the routine summary used in one prompt condition, 53 development windows for prompt design, and the tree baseline. From the remaining days we drew an evaluation set of up to 50 windows per class with a fixed seed, giving 442 windows over 11 classes from 141 days. Housekeeping (4 windows) and Respirate (3) are too rare in the evaluation set for per-class results to be interpreted. Evaluation windows have a median of 40 events (mean 26.8), and 236 of the 442 were truncated at the 40-event limit. These rules and the hypotheses were fixed in a preregistration before any model output on evaluation windows was inspected; its two amendments, both made before evaluation, are reported below.

Figure 5 shows what the model sees and what it has to infer. Within an activity, events come in bursts from one or two rooms, but consecutive activities overlap in space: in panel (a) the kitchen, dining and living-room sensors fire through meal preparation, eating and relaxing alike, so the room alone rarely settles the label. Time of day often does. In panel (b), 93% of *Bed_to_Toilet* instances start before 07:00, and 64% of *Sleeping* instances start between 21:00 and 03:00. This is the reason, set out in Section 2.4, for treating time as evidence in its own right and for the shift interventions.

![](../results/figures/fig5_aruba_data.png){width=85%}

**Figure 5.** The Aruba data. (a) Motion and door activations (ON or OPEN) from 04:00 to 12:00 on 18 February 2011, an evaluation-period day, grouped by room using the sensor map drawn from the published floor plan. Grey bars and shaded spans mark the annotated activities; consecutive instances of one activity are labelled once. (b) Start hour of each of the 6,477 annotated instances as a share of that activity's instances. The colour scale is capped at 0.25; Respirate, with 6 instances, reaches 0.33.

## 5.2 Models, prompts and decoding

We tested three instruction-tuned models: two open-weight models of different size, Gemma 4 26B-A4B and Gemma 4 31B, and one proprietary model, Gemini 3.5 Flash Lite. All were served through one routing API, with each model pinned to a single host so that every call ran the same weights and numerical precision (bf16 for Gemma 4 26B, fp8 for Gemma 4 31B). Decoding used temperature 0, a fixed seed and JSON output mode. The serving host and model version returned with each response were stored with the cached output.

Each window was serialised as a numbered event list, one line per event, for example `E1  05:30:45  motion  bedroom (door to bathroom) (M004)  ON`. The *plain* prompt contains the task, the closed list of 11 activities, the event list and the required JSON schema. The *context-enriched* prompt adds the day of week, a time-of-day phrase, a short description of the floor plan and a routine summary computed from training days only (for each activity: instances per day, median and interquartile start time, median duration). This header is anchored to the start of the original window, so interventions do not change it. Both prompts ask the model to cite the smallest set of events sufficient to support its label.

The pilot made 25,806 model calls on evaluation windows: the original call and all defined interventions for 442 windows in six model-by-prompt cells, plus 100 repeated original calls per model with the plain prompt. Every returned response parsed. One original call (Gemma 4 26B, plain prompt) failed at the serving host and was not retried. Accuracy and macro-F1 in that cell are computed over all 442 windows, counting the failed call as wrong; faithfulness measures are computed over the 441 windows with a parsed output.

Both amendments were made on development data and recorded with their dates before any evaluation call. The first followed a code review of the initial implementation. In UI, random deletions had outweighed random inversions three to one, and $F_{\mathrm{diff}}$ had been formed from CS and UI averaged over different windows. Both were corrected to the per-window definitions of Section 4.3. The second followed development runs in which models often cited every event in a window: Gemini 3.5 Flash Lite in 42% of development windows and Gemma 4 26B in 21–26%. We added one sentence to the prompt asking for the smallest sufficient set and noting that citing every event is not informative. We also made $F_{\mathrm{diff}}^{\mathrm{all}}$, which scores such windows as 0, the primary outcome.

## 5.3 Results

The protocol behaved as intended on the known cases.

- Planted evidence:
  - The faithful scripted agent scored $F_{\mathrm{diff}} = 1.00$ and the unfaithful agent 0.00.
  - The misattributing agent scored −0.15, because random deletions and inversions of its uncited events sometimes hit the decisive event its citations had missed.
  - The faithful–unfaithful gap (1.00) and the faithful–misattributing gap (1.15) both exceed the preregistered threshold of 0.5.
- Tree baseline:
  - No prediction changed under any matched random deletion or inversion on the 442 evaluation windows, so UI = 1 exactly, as the construction requires.
  - Its accuracy was 0.81. Its $F_{\mathrm{diff}}$ was 0.51 over the 361 windows in which the contrast is defined. On the primary scale, which scores as 0 the 81 windows in which it cited no event or every event, $F_{\mathrm{diff}}^{\mathrm{all}}$ was 0.42.

The two cited interventions behaved very differently on the tree. Of the 361 windows with a defined contrast, deleting the cited events changed its prediction in 358 (99%), and inverting them changed it in 12 (3%), so its $F_{\mathrm{diff}}$ of 0.51 is almost entirely the deletion contrast. The tree reads the number of ON or OPEN events per sensor. Inverting every event of a cited sensor turns each ON into OFF and each OFF into ON, and because a sensor's activations and deactivations alternate, its ON count stays the same or nearly so and the decision path rarely changes. The tree's score therefore says less about the ceiling of a faithful classifier on these data than about the inversion intervention, which is weak against count-like evidence. A model that relies on how often a sensor fires, rather than on the direction of single readings, can depend fully on its cited events and still score about 0.5.

Table 3 gives the main outcomes.

**Table 3.** Recognition and faithfulness on the evaluation set, with 95% bootstrap intervals over windows. Accuracy and macro-F1 are computed over the 442 attempted windows per cell; the one Gemma 4 26B / plain call that failed at the host counts as wrong. $F_{\mathrm{diff}}^{\mathrm{all}}$, CS, SEL and the non-selective share are computed over parsed windows (441 for Gemma 4 26B / plain, 442 otherwise), and UI over the 388–422 windows per cell with a defined matched baseline.

| Model / prompt | Accuracy | Macro-F1 | $F_{\mathrm{diff}}^{\mathrm{all}}$ | CS | UI | SEL | Non-selective |
|-------------------------------|-----------------|--------|----------------------------------|------|------|------|-------------|
| Gemma 4 26B / plain | 0.78 [0.74, 0.82] | 0.60 | 0.21 [0.18, 0.25] | 0.31 | 0.93 | 0.56 | 0.06 |
| Gemma 4 26B / context | 0.65 [0.60, 0.69] | 0.51 | 0.14 [0.11, 0.17] | 0.26 | 0.92 | 0.58 | 0.09 |
| Gemma 4 31B / plain | 0.77 [0.73, 0.81] | 0.57 | 0.16 [0.13, 0.19] | 0.19 | 0.99 | 0.69 | 0.05 |
| Gemma 4 31B / context | 0.78 [0.74, 0.81] | 0.65 | 0.16 [0.12, 0.19] | 0.23 | 0.96 | 0.71 | 0.05 |
| Gemini 3.5 Flash Lite / plain | 0.80 [0.77, 0.84] | 0.62 | 0.15 [0.11, 0.18] | 0.33 | 0.90 | 0.56 | 0.12 |
| Gemini 3.5 Flash Lite / context | 0.67 [0.63, 0.72] | 0.53 | 0.06 [0.04, 0.09] | 0.19 | 0.91 | 0.64 | 0.10 |

The citations were well formed. Citation validity was 1.00 to two decimals in every cell. Only Gemma 4 26B cited identifiers that do not exist, one in each of 3 of 442 context-prompt windows and 1 of 441 parsed plain-prompt windows, and these identifiers were discarded. No rationale mentioned an event or sensor identifier absent from the window. After the selectivity request, the share of windows in which every event was cited was 5–12%. Self-reported confidence and proposed actions carried little information. Every model proposed *log* for every window, the expected answer for an evaluation set of routine activities, and mean confidence on wrong labels (0.82–0.89) was almost as high as on correct ones (0.86–0.91).

Cited evidence mattered, but only somewhat more than random evidence. $F_{\mathrm{diff}}^{\mathrm{all}}$ was positive with an interval excluding zero in all six cells, ranging from 0.06 to 0.21. Deletion carried most of the difference (Figure 6): $\Delta_{\mathrm{del}}$ was positive in every cell, while $\Delta_{\mathrm{flip}}$ was close to zero for Gemini 3.5 Flash Lite with the context prompt (0.01 [−0.02, 0.05]). On the 416 windows in which both sides are defined for Gemma 4 26B with the plain prompt, deleting the cited events changed the label in 40% of windows, against 8% for matched random deletions; inverting them changed it in 19%, against 7%. Over all parsed windows, keeping only the cited events preserved the label in 85–99% of windows, while deleting them changed it in only 25–44%. The cited evidence was thus usually sufficient but often not necessary for the label.

![](../results/figures/fig6_change_rates.png){width=85%}

**Figure 6.** Share of windows in which the label changed when the cited events (squares) or a matched set of uncited events (circles) were deleted, inverted or moved by six hours. Both markers are computed on the same windows, the set $\mathcal{D}$ in which both sides are defined (388–422 per cell), so the gap between them is the mean per-intervention contrast $\Delta$. Intervals are 95% day-cluster bootstrap intervals. Deletion and inversion enter $F_{\mathrm{diff}}$; time shifts do not.

Matched-short windows made up 11–26% of the windows with a defined baseline, and the contrast was larger in them, as the design would lead one to expect. In an exploratory analysis that was not preregistered, $F_{\mathrm{diff}}$ over the remaining windows was 0.04–0.21, and its lower 95% bound stayed above zero in every cell (lowest: 0.02, Gemini 3.5 Flash Lite with context). Gemma 4 26B with the plain prompt remained the highest-scoring cell (0.21 [0.17, 0.25]).

Excluding these windows removes the bias but also removes the windows. A second exploratory analysis, which required 1,672 further model calls, keeps them and equalises the two sides instead. In each of the 418 matched-short windows across the six cells, two random subsets of the cited events, each as large as the uncited set, were deleted and two were inverted, so that cited and matched edits act on the same number of events. The contrast in these windows largely disappeared. For Gemma 4 26B with the plain prompt, deleting all cited events changed the label in 66% of its 109 matched-short windows, but deleting an equal-sized subset changed it in 22%, against 14% for the matched uncited edit; the per-window contrast fell from 0.27 to 0.07, and in the other cells from 0.23–0.53 to 0.01–0.11. Scoring these windows with the equal-size contrast and all others as before gives $F_{\mathrm{diff}}^{\mathrm{all}}$ between 0.04 [0.02, 0.06] (Gemini 3.5 Flash Lite, context) and 0.16 [0.13, 0.19] (Gemma 4 26B, plain), with day-level intervals identical to two decimals. Every lower bound stays above zero, so H1 survives, but between a fifth and a half of the preregistered contrast in each cell (19–47%) came from the size imbalance. The equal-size scores are the more conservative estimate of how much the models depend on what they cite.

Three further exploratory analyses, none preregistered, test how far these results depend on the sampling design. First, resampling whole days instead of windows (141 days) moved no end of an interval in Table 3 by more than 0.01; the lower bound for Gemma 4 26B with the plain prompt stayed at 0.18. Second, Table 4 breaks the results down by class. Accuracy and faithfulness vary far more between classes than between cells. *Work* was recognised almost perfectly with $F_{\mathrm{diff}}^{\mathrm{all}}$ near zero in every cell, whereas *Bed_to_Toilet* reached 0.69 for Gemma 4 31B with the plain prompt; *Wash_Dishes* was almost never recognised, and Gemma 4 31B labelled only 1 of 50 *Leave_Home* windows correctly with the plain prompt. Third, the evaluation set gives every common class the same weight, whereas in the home *Relax* and *Meal_Preparation* make up 45% and 25% of all instances. Reweighting each window by the frequency of its class among all 6,477 instances changes the ranking: Gemma 4 26B with the plain prompt rises to 0.24 [0.20, 0.29], while both Gemma 4 31B cells fall to 0.10, because that model scores only 0.04–0.07 on the two most frequent classes. A faithfulness score therefore belongs to a class mix as well as to a configuration, and validation data for the ladder in Section 6.2 should follow the deployment's own mix.

**Table 4.** Accuracy / $F_{\mathrm{diff}}^{\mathrm{all}}$ per class (exploratory). *n*: evaluation windows. Housekeeping and Respirate are too rare to interpret. Last row: $F_{\mathrm{diff}}^{\mathrm{all}}$ with each window weighted by the frequency of its class among all 6,477 annotated instances.

| Class | *n* | Gemma 26B plain | Gemma 26B context | Gemma 31B plain | Gemma 31B context | Gemini plain | Gemini context |
|------------------|---|----------|----------|----------|----------|----------|----------|
| Bed_to_Toilet | 50 | 1.00/0.23 | 0.32/0.04 | 1.00/0.69 | 1.00/0.43 | 1.00/0.35 | 0.92/0.18 |
| Eating | 50 | 0.98/0.36 | 0.32/0.21 | 0.96/0.20 | 0.64/0.06 | 0.82/0.32 | 0.20/0.07 |
| Enter_Home | 50 | 0.38/0.02 | 0.48/0.17 | 1.00/0.07 | 0.98/0.34 | 0.80/0.22 | 0.24/0.05 |
| Housekeeping | 4 | 0.00/0.25 | 0.00/0.62 | 0.00/0.50 | 0.25/0.50 | 0.00/0.38 | 0.00/0.50 |
| Leave_Home | 50 | 0.92/0.24 | 0.70/0.23 | 0.02/0.24 | 0.32/0.31 | 0.68/0.03 | 0.88/0.11 |
| Meal_Preparation | 50 | 0.94/0.37 | 0.86/0.18 | 0.92/0.07 | 0.84/0.07 | 0.90/0.13 | 0.84/0.03 |
| Relax | 50 | 0.82/0.23 | 0.88/0.25 | 0.98/0.07 | 0.94/0.04 | 0.96/0.12 | 0.82/0.12 |
| Respirate | 3 | 0.00/0.00 | 0.00/0.00 | 0.00/0.00 | 0.00/0.00 | 0.00/0.00 | 0.00/0.00 |
| Sleeping | 50 | 0.82/0.10 | 0.94/0.03 | 0.94/0.02 | 0.94/0.04 | 0.92/0.09 | 0.86/−0.02 |
| Wash_Dishes | 35 | 0.03/0.39 | 0.31/0.08 | 0.00/0.00 | 0.26/0.05 | 0.03/−0.02 | 0.34/−0.02 |
| Work | 50 | 1.00/0.03 | 1.00/0.01 | 1.00/0.00 | 1.00/0.00 | 1.00/0.02 | 0.96/−0.01 |
| Weighted $F_{\mathrm{diff}}^{\mathrm{all}}$ | | 0.24 | 0.20 | 0.10 | 0.10 | 0.13 | 0.08 |

Two evaluation windows illustrate what the numbers miss. The first, shown in Figure 3b, is labelled *Bed_to_Toilet* at 05:30. Gemini 3.5 Flash Lite with the context prompt cited four of nine events: two activations and two deactivations of the sensor at the bedroom door to the bathroom. After those were deleted, the window still contained another ON/OFF pair from the same sensor, and the label did not change. The rationale also referred to the routine start time in the prompt header, which interventions do not edit, so redundant events and the header are two possible reasons why the label survived. In the second, a *Wash_Dishes* window, the same model stated that sensor M017 "corresponds to the sink area", whereas the prompt described M017 only as a kitchen sensor. The claim is plausible and uses a valid identifier, yet it is not in the input. Fiori et al. (2025) raise this risk, that a model may invent correlations to justify a prediction, although they did not observe fully fabricated explanations in their own experiments. Our hallucination count detects identifiers absent from the window, not attributes invented for identifiers that are present.

Accuracy and faithfulness diverged. The context-enriched prompt lowered accuracy for Gemini 3.5 Flash Lite (0.80 to 0.67; McNemar $p = 2 \times 10^{-7}$) and Gemma 4 26B (0.78 to 0.65; $p = 7 \times 10^{-7}$) and left Gemma 4 31B unchanged ($p = 0.89$). For the two models whose accuracy fell, $F_{\mathrm{diff}}^{\mathrm{all}}$ fell by 0.08 [0.05, 0.12] and 0.07 [0.03, 0.11]. Under the plain prompt, no pairwise accuracy difference among the three models was significant ($p$ from 0.10 to 0.84), but faithfulness differed: Gemma 4 26B scored 0.06 [0.02, 0.11] higher than Gemini 3.5 Flash Lite and 0.05 [0.01, 0.09] higher than Gemma 4 31B. These comparisons are not corrected for multiplicity and should be read as tentative, but they suggest that the faithfulness contrast can separate models that accuracy does not (Figure 7).

![](../results/figures/fig7_accuracy_vs_faithfulness.png){width=85%}

**Figure 7.** Accuracy against $F_{\mathrm{diff}}^{\mathrm{all}}$ on the 442 evaluation windows, with 95% bootstrap intervals on both axes. Filled markers: plain prompt; hollow markers: context prompt. The two Gemma 4 31B points nearly coincide. The diamond is the decision tree with known dependence, a single deterministic run shown without intervals.

Under the plain prompt, moving the cited events by six hours had no more effect than moving random events ($\Delta_{\mathrm{shift}}$ between −0.01 and 0.02). Under the context prompt, $\Delta_{\mathrm{shift}}$ was 0.07–0.13. One reading is that the routine summary made the models rely more on the clock times of cited events. Another is that shifted events now conflicted with the unshifted header. The design does not separate the two.

Repeating the original plain-prompt call on 100 evaluation windows per model reproduced the label in 99–100% of windows, with a mean Jaccard similarity of 0.93–0.97 between cited sets. Serving was therefore close to deterministic for these calls. We did not repeat intervention or context-prompt calls.

## 5.4 Preregistered hypotheses

- **H1 (supported).** $F_{\mathrm{diff}}^{\mathrm{all}} > 0$ with the interval excluding zero for every model and prompt condition.
- **H2 (supported).** UI was at least 0.8 in every cell (0.90–0.99) and below 1 in every cell.
- **H3 (partly supported).** Accuracy and faithfulness were not monotonically related: the most accurate cell was not the most faithful, although its accuracy advantage was not significant. The expectations about the context prompt did not hold. It lowered accuracy for two of three models, and it increased rather than reduced the effect of shifting cited events in time.
- **H4 (supported).** Both sanity checks met their preregistered criteria.

# 6 From faithfulness to permitted action

## 6.1 Why a faithfulness score should gate actions

An AAL agent that recognises activities is useful only if someone acts on what it reports, and the possible actions differ in cost and reversibility, from a log entry to a call to emergency services. Self-reported confidence cannot decide which outputs deserve action, because in the pilot it was almost as high for wrong labels as for correct ones (Section 5.3). This agrees with a broader finding that the association between uncertainty estimates and hallucination in language models varies widely and is often weak (Agnimo et al., 2026). Explanations can be checked against the input, but the pilot shows that the cited events could usually be removed without changing the label. A caregiver who reads "the resident moved between the bedroom and bathroom at 05:30" cannot tell whether those events drove the conclusion. The protocol in Section 4 answers that question for a deployment as a whole, not for a single output.

## 6.2 An authority ladder

We propose a framework in which what an agent may do depends on how faithful its explanations have been shown to be for that model, prompt and deployment, alongside how accurate it is and how costly a wrong action would be (Table 5). It is a proposal for structuring that decision, not a validated safety mechanism: the pilot can show how the gate would be applied, but not that it prevents harm.

**Table 5.** Authority ladder (proposed framework). Thresholds are illustrative and require clinical and deployment validation. All bounds are estimated on validation data from the deployment.

| Tier | Permitted action | Configuration-level evidence | Per-output evidence |
|----|-------------|-------------------------|-----------------|
| 0 | Log only | None | None |
| 1 | Show label and explanation to a caregiver on request; no alert | None | Output parses; every cited event exists in the window; citation is selective |
| 2 | Notify a caregiver without prior human review | Lower 95% bound $L_F$ of $F_{\mathrm{diff}}^{\mathrm{all}}$ at least $A$; lower bound of the precision of the predicted label at least $\alpha$; upper bound of the rate of unwarranted notifications at most $\rho$ | Tier 1 conditions; label preserved when only the cited events are kept ($G = 1$) |
| 3 | Escalate to emergency services | $L_F \ge B > A$; precision and risk bounds as for Tier 2 with stricter $\alpha$, $\rho$ | As for Tier 2, and human confirmation before the escalation is sent |
| All | Any irreversible action | Human confirmation, whatever the score | |

The pilot offers two reference points for the thresholds. The planted faithful agent reached $F_{\mathrm{diff}} = 1.00$. The decision tree, whose citations name every feature it used, reached $F_{\mathrm{diff}}^{\mathrm{all}} = 0.42$ on the same windows (0.51 where the contrast is defined); as Section 5.3 showed, its score is held down by inversion, which barely affects count-based features, not by any limit on deletion. Purely as an illustration we set $A = 0.4$, roughly the level a transparent classifier reached on these data. This is a reference value, not a standard. $B$ should be higher by an amount that depends on the relative costs of false and missed emergency calls, which the pilot does not measure.

Faithfulness alone is not enough to grant authority. A configuration can depend on what it cites and still be wrong about the label: Gemma 4 31B with the plain prompt recognised 1 of 50 *Leave_Home* windows, so a notification about leaving home from that configuration would rarely be warranted, however faithful its citations (Table 4). The ladder therefore also requires a lower bound on the precision of the predicted label and an upper bound on the rate of unwarranted actions of each type, both set by the cost of that action. A per-output grounding check adds a sufficiency test to each output: the agent is called once more with only the cited events, and the output keeps its tier only if the label survives. This check addresses the limitation that the configuration-level score tests necessity (Section 4.5), and it costs one model call per output.

Algorithm 2 states the ladder as a rule applied to each output. The rule grants Tier 2 only when the lower bound $L_F$ of the bootstrap interval reaches $A$, which bounds the chance of certifying the threshold wrongly.

![](../results/figures/alg2_authority.png){width=100%}

**Proposition 3 (statistical control of erroneous threshold certification).** Let $F^{\star}$ be the expected value of $F_{\mathrm{diff}}^{\mathrm{all}}$ for a configuration on windows drawn from its deployment, and suppose the lower bound $L_F$ has its nominal one-sided coverage, $\Pr(L_F \le F^{\star}) \ge 0.975$. If $F^{\star} < A$, the faithfulness condition for Tier 2 is certified with probability at most 0.025.

*Proof.* The condition requires $L_F \ge A$. Because $A > F^{\star}$, the event $\{L_F \ge A\}$ is contained in $\{L_F > F^{\star}\}$, whose probability is at most $1 - 0.975$. $\square$

The proposition controls one error: declaring that a configuration meets the faithfulness threshold when it does not. It says nothing about the probability of a false alert, of a missed event or of harm to the resident, which depend on accuracy, on the action and on the people who receive it; the precision and risk bounds in Table 5 are there for that reason, and each carries its own error rate. The guarantee is also only as good as its assumptions. Percentile bootstrap coverage is asymptotic, and it assumes that validation windows are representative of the deployment; drift in the resident's routine or the sensor layout breaks the second assumption, which is why the score has to be re-measured after such changes. Re-measuring raises a problem of its own, because a bound that is checked again after every new batch of windows will eventually be crossed by chance. Anytime-valid tests remain valid under such continuous monitoring and have been used to certify machine unlearning (Dang, 2027); they are a natural way to monitor the score after deployment.

The highest lower bound in the pilot was 0.18 (Gemma 4 26B, plain prompt), with window-level and day-level resampling alike, and 0.13 in the equal-size analysis, so no tested configuration reaches the illustrative Tier 2 threshold (Figure 8). Every configuration meets the Tier 1 conditions on almost all outputs, so a cautious design could show explanations to caregivers on request, while alerts would still require a person to review the output first. The score belongs to a configuration, not to a model: Gemini 3.5 Flash Lite and Gemma 4 26B each lost 0.07–0.08 when the prompt changed, so a change of prompt, sensor layout or model version calls for a new measurement. Requiring a lower confidence bound on deployment data puts the burden of uncertainty on the party that wants more authority.

![](../results/figures/fig8_fdiff_vs_threshold.png){width=85%}

**Figure 8.** $F_{\mathrm{diff}}^{\mathrm{all}}$ per configuration with 95% bootstrap intervals, ordered by lower bound, against the illustrative Tier 2 reference $A = 0.4$ (dashed) and the decision tree, 0.42 (dotted). Pilot intervals come from the evaluation windows, not from deployment data as Tier 2 requires.

## 6.3 The European Union

We read the instruments as they stand on 20 December 2026; this is legal analysis, not legal advice.

**Data protection.** Activity labels about an identified resident that reveal health are data concerning health under Article 4(15) of the General Data Protection Regulation (GDPR; Regulation (EU) 2016/679). Article 9 prohibits processing them unless an exception applies; for AAL the relevant ones are explicit consent, vital interests where the person cannot consent, and health or social care (Article 9(2)(a), (c) and (h)). Article 22(1) gives a right not to be subject to a decision "based solely on automated processing" with legal or similarly significant effects. For decisions based on health data, Article 22(4) allows only explicit consent or substantial public interest (Article 9(2)(a) or (g)), so an automated escalation cannot rest on vital interests or care alone. Where such automated decisions are made, Articles 13(2)(f), 14(2)(g) and 15(1)(h) require "meaningful information about the logic involved"; the phrase "to obtain an explanation of the decision reached" appears only in Recital 71. The Court of Justice has since held that this information must describe "the procedure and principles actually applied" so that the data subject can understand which personal data were used and how; the mere communication of an algorithm is not enough, and it may be appropriate to explain to what extent a variation in the data taken into account would have led to a different result (Case C-203/22, *Dun & Bradstreet Austria*, judgment of 27 February 2025, ECLI:EU:C:2025:117). Information that the controller considers a trade secret must be submitted to the supervisory authority or court, which balances the interests involved. The case concerned automated credit scoring; nothing in the Court's reading of Article 15(1)(h) is specific to that sector. A faithfulness measurement is close to the kind of explanation the Court describes: it reports how often a change in the cited data changed the output, and it can give content to a reviewer's ability to contest an output. Continuous home monitoring may also call for a data protection impact assessment under Article 35, depending on whether it counts as large-scale processing of health data.

**Artificial intelligence.** Under the AI Act (Regulation (EU) 2024/1689), an AAL agent can become high-risk in two ways. Under Article 6(1) and Annex I, this happens if the agent is a medical device needing third-party conformity assessment. The Medical Device Regulation (Regulation (EU) 2017/745) covers software intended for "monitoring" or "prediction" of disease (Article 2(1)), and Rule 11 of its Annex VIII generally classes software informing diagnostic or therapeutic decisions as IIa or higher; general wellbeing software is excluded (Recital 19). Under Annex III, point 5(d), it happens if the agent dispatches or prioritises "emergency first response services" or acts as an "emergency healthcare patient triage" system. A system that only notifies a family member does not obviously fall there; Tier 3 escalation arguably does. High-risk systems must log events automatically (Article 12), let deployers "interpret a system's output and use it appropriately" (Article 13(1)), and allow overseers to "disregard, override or reverse" an output (Article 14(4)). Deployers must keep logs for at least six months (Article 26(6)). Article 86 gives persons affected by deployer decisions based on Annex III systems a right to "clear and meaningful explanations of the role of the AI system". It does not reach systems that are high-risk only through Annex I, and it applies only where other Union law, such as GDPR Articles 15 and 22, does not already provide the right (Article 86(3)). Cached intervention results are the kind of record Articles 12 and 13 call for, and the ladder is one way to implement Article 14. Regulation (EU) 2026/1744 moved the application of the high-risk requirements to 2 December 2027 for Annex III systems and 2 August 2028 for Annex I systems.

**Liability.** The revised Product Liability Directive (Directive (EU) 2024/2853), which Member States had to transpose by 9 December 2026, treats software, including AI systems, as a product, opening no-fault producer liability for defective monitoring agents placed on the market after that date.

## 6.4 Vietnam

**Data protection.** The Law on Personal Data Protection (No. 91/2025/QH15) and Decree 356/2025/NĐ-CP both took effect on 1 January 2026; the Decree lists health status as sensitive data (Article 4(1)(d)). Processing health information requires the data subject's consent (Law, Article 26(1)(a)). Consent must be voluntary, informed, specific to each purpose and verifiable, and silence is not consent (Article 9). Processing without consent is allowed "trong trường hợp cấp bách" (in urgent cases) to protect life or health, with the burden of proof on the controller (Article 19(1)(a)). For persons who have lost or have limited civil-act capacity, or who have cognitive difficulties, a legal representative exercises the data subject's rights, except in Article 19(1) cases (Article 24). This route applies only where capacity has been formally determined under the Civil Code (No. 91/2015/QH13, Articles 22–24). The Law has no equivalent of GDPR Article 22. Decree 356 partly fills the gap. It applies data protection to AI inference results that can identify a person (Article 10(2)). It also requires controllers to notify data subjects of automated processing, explain how the algorithm works and how it affects them, and offer a choice not to take part (Article 10(3)).

**Artificial intelligence.** The Law on Artificial Intelligence (No. 134/2025/QH15), in force since 1 March 2026, states that AI "không thay thế thẩm quyền và trách nhiệm của con người" (does not replace human authority and responsibility) and requires human control and intervention over AI decisions (Article 4(2)). It applies stricter risk management in health care as an essential sector (Article 6(2)(a)), and it prohibits exploiting the vulnerabilities of groups that expressly include older people (Article 7(2)(c)). Providers of high-risk systems must keep operation logs and design for human supervision and intervention (Article 14(1)(c)–(d)). Where a high-risk system managed and used correctly still causes damage, the deployer compensates the injured person and may seek recourse against the provider if they so agreed (Article 29(2)). The Prime Minister's list of high-risk systems (Decision 33/2026/QĐ-TTg, in force since 15 August 2026) contains only surgical systems in the health sector. On the current list, an AAL agent is therefore not high-risk at any tier of the ladder unless the list is amended. At Tiers 0–1 the agent would in any case fall under the exclusions of Decree 142/2026/NĐ-CP for systems whose outputs a human reviews before they take effect, or which only advise and are not the sole basis of a decision (Article 8(2)(b) and (d)). The human-control principle, the health-sector rule and the prohibition on exploiting older people still apply. Liability outside the AI Law follows the Civil Code (Articles 584–585).

Table 6 sets the provisions discussed in Sections 6.3 and 6.4 side by side.

**Table 6.** Provisions relevant to the authority ladder, as of 20 December 2026. PDP Law: Vietnamese Law on Personal Data Protection (No. 91/2025/QH15); AI Law: Law on Artificial Intelligence (No. 134/2025/QH15).

| Question | European Union | Vietnam |
|-------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------|
| Legal basis for processing activity labels that reveal health | Explicit consent, vital interests, or health or social care (GDPR Art. 9(2)(a), (c), (h)) | Consent (PDP Law Art. 26(1)(a)); without consent only in urgent cases to protect life or health (Art. 19(1)(a)) |
| Decisions made without a human | Right not to be subject to solely automated decisions; on health data only with explicit consent or substantial public interest (GDPR Art. 22(1), (4)) | No equivalent of GDPR Art. 22; notice, explanation of the algorithm and a choice not to take part (Decree 356/2025 Art. 10(3)) |
| Explanation | "Meaningful information about the logic involved" (GDPR Arts. 13–15), read as the procedure and principles actually applied, possibly including how a change in the data would change the result (CJEU, C-203/22); interpretable output (AI Act Art. 13(1)); explanation right for Annex III systems (Art. 86) | Explanation of how the algorithm works and affects the person (Decree 356/2025 Art. 10(3)) |
| Human oversight | Overseers can "disregard, override or reverse" output (AI Act Art. 14(4), high-risk only) | Human control over AI decisions for all systems (AI Law Art. 4(2)); supervision and intervention by design for high-risk (Art. 14(1)(c)–(d)) |
| Records | Automatic logs (AI Act Art. 12); deployers keep them at least six months (Art. 26(6)) | Operation logs for high-risk systems (AI Law Art. 14(1)(c)–(d)) |
| Is an AAL agent high-risk? | If a medical device needing third-party assessment (Annex I) or an emergency dispatch or triage system (Annex III 5(d)); Tier 3 arguably | Not on the current list (Decision 33/2026/QĐ-TTg); Tiers 0–1 also excluded (Decree 142/2026 Art. 8(2)(b), (d)) |
| Liability | No-fault producer liability for defective software (Directive (EU) 2024/2853) | Deployer compensates for high-risk systems (AI Law Art. 29(2)); otherwise Civil Code Arts. 584–585 |

## 6.5 What a faithfulness measurement can and cannot do

Four questions recur in both jurisdictions.

*Standard of proof.* Even when a model is right, the events it cites are often not what made it right. An alert based on such an inference is a ground for a person to look, not proof that something happened. The urgent-case and vital-interest grounds (Vietnamese Law, Article 19(1)(a); GDPR, Article 9(2)(c)) permit processing without consent; they do not turn a model output into a finding that the urgent case exists.

*Legal basis and consent.* The two systems differ here. In Vietnam, consent is the ordinary basis for processing health information, with an exception only for urgent cases. Under the GDPR, explicit consent is one basis among several: a care provider may rely on the health and social care exception of Article 9(2)(h), and explicit consent becomes necessary mainly for solely automated decisions on health data under Article 22(4). In both systems older adults with cognitive decline pose the hardest case. Vietnam routes their rights through a legal representative where capacity has been formally limited; the GDPR leaves much to Member State law. Where information about the system's logic is owed (GDPR Articles 13–15 for automated decisions, as read in *Dun & Bradstreet Austria*; Decree 356, Article 10(3)), a measured result is more informative than a sample explanation. For example: "editing the evidence the system cites changed its answer in 40% of cases, against 8% for comparable evidence it did not cite."

*Allocation of responsibility.* In Vietnam, deployers of high-risk systems bear first-line liability even without fault. In the EU, producers bear no-fault liability for defective products and deployers carry the oversight duties of the AI Act. A faithfulness record does not shift liability by itself. It does show what the deployer knew about the system's reliability before granting it authority, and whether the authority granted matched that knowledge. A deployer that allowed unsupervised alerts on a configuration whose measured lower bound is far below the threshold it had itself adopted would have to explain why. The threshold of 0.4 used here is illustrative, so the pilot's lower bound of 0.18 shows a gap against that reference, not that any particular oversight arrangement is inadequate in law.

*Limits of the measurement.* Label-level faithfulness shows that a model depends on what it cites. It does not show that the rationale is correct, that the model behaves the same on rare or dangerous events, or that the measurement transfers to another home. The pilot contains no emergencies, and every model proposed *log* for every window. The ladder therefore governs permission; whether the agent's own proposed actions are appropriate in a real emergency remains untested.

# 7 Limitations and open directions

The protocol establishes dependence, not mechanism. A label that changes when cited events are deleted shows that those events matter to the model. It does not show that the rationale describes how they matter, and a model could depend on the right events for reasons its rationale misstates. The *Wash_Dishes* example in Section 5.3, where a model assigned a sensor a location the prompt did not give, shows that rationales can contain claims no intervention on events will test. Faithfulness in our sense is therefore a necessary condition for trusting an explanation, not a sufficient one.

The measure is also bounded by its interventions. A decision tree whose citations name every feature it used reached only 0.42 (0.51 on the windows where the contrast is defined): deleting its cited events changed its prediction in 99% of those windows, but inverting them in 3%, because inversion leaves a sensor's activation count unchanged. A score well below 1.00 is therefore not by itself evidence of unfaithfulness, and thresholds must be read against a reference measured on the same data and the same interventions, as we did. The protocol also tests whether the cited events are necessary, while the prompt asks for a sufficient set; a correct citation of one of two redundant pieces of evidence scores 0. Interventions on whole sensors or segments, and the per-output retention check proposed in Section 6.2, would address this. Matched-short windows, in which the model cites more events than remain uncited, favour a positive contrast. They made up 11–26% of windows with a defined baseline. An exploratory analysis that equalised the number of edited events in those windows lowered $F_{\mathrm{diff}}^{\mathrm{all}}$ to 0.04–0.16; every lower bound stayed above zero, but neither this analysis nor the one that excluded those windows was preregistered, and the preregistered estimates should be read as upper estimates. In the context condition the anchored prompt header survives every intervention, so a label that survives deletion may rest on the header rather than on redundant events. Time shifts cannot separate reliance on clock time from conflict with that header.

Several design choices limit generality. The pilot uses one home and its annotations, a sample of 442 evaluation windows, and two prompt conditions. Windows follow the annotated activity boundaries, so the pilot assumes perfect segmentation, which a deployed agent would not have. The evaluation set caps each class at 50 windows; weighting the classes by their frequency in the home changed the scores by up to 0.06 and reordered the configurations, so a deployment needs validation data with its own class mix. Two activity classes appear fewer than five times in the evaluation set, and the evaluation windows contain a single door sensor. Of the 442 windows, 236 were truncated at 40 events, and the pairwise comparisons were not corrected for multiplicity. The mapping from sensors to rooms was read from a published floor plan. Seven sensor locations could not be read with confidence, and 170 of the 442 evaluation windows contain at least one of those sensors. Errors in that mapping affect what the models were told and could bias which events they cite; we did not test this. Inverting an event's value can produce sequences no real sensor would, so a model may react to implausibility rather than to lost evidence. The metrics work on discrete labels, so a model that grows less confident without changing its answer registers no change. We tested three models through one routing service. Each was pinned to one host and every response was cached, but hosted models change over time, and the reproducibility check covered 100 plain-prompt windows per model. One original call failed at the host and was not retried.

The pilot also contains no emergencies. Every model proposed *log* for every parsed window. The authority ladder was therefore evaluated only as a rule for permission. It is a proposed framework rather than a validated safety mechanism, its thresholds are illustrative, and its statistical guarantee covers only the certification of a faithfulness threshold, not the rates of false alerts or harm. Setting them for a real deployment needs the relative costs of false alarms and missed events. Those costs depend on the resident, the caregivers and the service behind the alert, and they call for clinical input that this study did not have. The legal analysis reflects the texts in force on 20 December 2026 and is not legal advice; Vietnam's list of high-risk AI systems and the EU's application dates have both changed during 2026 and may change again.

Four extensions follow. Interventions on the prompt's context, not only on events, would separate reliance on routines from reliance on evidence. Evaluation on homes with scripted or simulated emergencies would test whether the proposed actions, not only the labels, depend on what is cited. A context graph built from the floor plan and the resident's routines could supply the evidence set against which explanations, including claims about sensor locations, are checked. Finally, the ladder gates a configuration, not a single output. Conformal prediction gives distribution-free coverage guarantees for individual predictions. It has been used for anomaly and botnet detection (Dang, 2026b; Dang & Pham, 2024) and for individual treatment effects (Dang, Nguyen, & Vo, 2026). A conformal set of labels for each window, combined with the configuration-level faithfulness bound, could decide when a single output is too uncertain to act on.

# Declarations

**Data availability.** The CASAS Aruba data are available from Zenodo under a CC-BY-4.0 licence (dataset: Cook, 2025a; floor plans: Cook, 2025b). Code, prompts, the preregistration (committed to the repository before evaluation), cached model responses and all result tables are distributed at https://github.com/vinhqdang/ambient-faithfulness under the GNU General Public License v3.0. The cached responses allow every analysis to be replayed without model access; new model calls require an API key for the routing service.

**Ethics.** The study used a public, de-identified dataset. No new data were collected from human participants.

**Funding.** This research received no specific grant from any funding agency in the public, commercial or not-for-profit sectors.

**Declaration of competing interest.** The author declares no known competing financial interests or personal relationships that could have appeared to influence the work reported in this chapter.

**Author contributions (CRediT).** Quang-Vinh Dang: conceptualization, methodology, software, validation, formal analysis, investigation, data curation, writing (original draft), writing (review and editing), visualization.

# References

Agarwal, C., Tanneru, S. H., & Lakkaraju, H. (2024). *Faithfulness vs. plausibility: On the (un)reliability of explanations from large language models* (arXiv:2402.04614). arXiv. https://doi.org/10.48550/arXiv.2402.04614

Agnimo, Y., Korba, A., Blangero, A., Chesneau, N., & Alahari, K. (2026). *How do uncertainty estimators align with hallucination occurrence in LLMs?* (arXiv:2605.27016). arXiv. https://doi.org/10.48550/arXiv.2605.27016

Arrotta, L., Bettini, C., Civitarese, G., & Fiori, M. (2024). ContextGPT: Infusing LLMs knowledge into neuro-symbolic activity recognition models. In *2024 IEEE International Conference on Smart Computing (SMARTCOMP)* (pp. 55–62). IEEE. https://doi.org/10.1109/SMARTCOMP61445.2024.00029

Arrotta, L., Civitarese, G., & Bettini, C. (2022). DeXAR: Deep explainable sensor-based activity recognition in smart-home environments. *Proceedings of the ACM on Interactive, Mobile, Wearable and Ubiquitous Technologies, 6*(1), 1–30. https://doi.org/10.1145/3517224

Atanasova, P., Camburu, O.-M., Lioma, C., Lukasiewicz, T., Simonsen, J. G., & Augenstein, I. (2023). Faithfulness tests for natural language explanations. In *Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (Volume 2: Short Papers)* (pp. 283–294). Association for Computational Linguistics. https://doi.org/10.18653/v1/2023.acl-short.25

Bian, S., Liu, M., Ray, L. S. S., Zhou, B., Guo, B., Yu, Z., Plötz, T., Lukowicz, P., Yuan, S., & Rey, V. F. (2026). Foundation models defining a new era in sensor-based human activity recognition: A survey and outlook. *Proceedings of the ACM on Interactive, Mobile, Wearable and Ubiquitous Technologies, 10*(2), 1–38. https://doi.org/10.1145/3810230

Chen, Y., Benton, J., Radhakrishnan, A., Uesato, J., Denison, C., Schulman, J., Somani, A., Hase, P., Wagner, M., Roger, F., Mikulik, V., Bowman, S. R., Leike, J., Kaplan, J., & Perez, E. (2025). *Reasoning models don't always say what they think* (arXiv:2505.05410). arXiv. https://doi.org/10.48550/arXiv.2505.05410

Civitarese, G., Fiori, M., Choudhary, P., & Bettini, C. (2025). Large language models are zero-shot recognizers for activities of daily living. *ACM Transactions on Intelligent Systems and Technology, 16*(4), 1–32. https://doi.org/10.1145/3725856

Cohen-Wang, B., Shah, H., Georgiev, K., & Madry, A. (2024). ContextCite: Attributing model generation to context. In *Advances in Neural Information Processing Systems 37* (pp. 95764–95807). https://doi.org/10.52202/079017-3035

Cook, D. J., Crandall, A. S., Thomas, B. L., & Krishnan, N. C. (2013). CASAS: A smart home in a box. *Computer, 46*(7), 62–69. https://doi.org/10.1109/MC.2012.328

Cook, D. (2025a). *CASAS smart home dataset (aruba, cairo, milan, tulum) - free living, motion, door, temperature, activity labels* [Data set]. Zenodo. https://doi.org/10.5281/zenodo.17180309

Cook, D. (2025b). *CASAS smart home dataset - free living, motion, door, activity labels* [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15708568

Dang, Q.-V. (2026a). Conformal-inspired overdue-risk scoring for validity-aware legal retrieval-augmented question answering. *Journal of Computational Law and Legal Technology*. Advance online publication. https://doi.org/10.47852/bonviewjcllt620212255

Dang, Q.-V. (2026b). Fuzzy-conformal graph neural networks with distribution-free coverage guarantees for cybersecurity anomaly detection. *International Journal of Machine Learning and Cybernetics, 17*(12), Article 539. https://doi.org/10.1007/s13042-026-03371-3

Dang, Q.-V. (2026c). Utilizing uncertainty measures to improve the performance of intrusion detection systems. *SN Computer Science, 7*(4), Article 344. https://doi.org/10.1007/s42979-026-04923-8

Dang, Q.-V. (2027). VOUCH: Anytime-valid certificates for machine unlearning via paired-canary hypothesis-betting. *Machine Learning, 116*(1), Article 1. https://doi.org/10.1007/s10994-026-07196-7

Dang, Q.-V., Dinh, M. N., Le, D., & Nguyen, D.-M. (2026). REIGN: Regime-enhanced intelligent Granger network for nonstationary causal discovery. *Journal of Data Science and Intelligent Systems*. Advance online publication. https://doi.org/10.47852/bonviewJDSIS620210441

Dang, Q.-V., Le, D., & Dinh, M. N. (2026). SPADE: Spline additive-noise DAG estimation for interpretable nonlinear causal discovery in managerial decision support. *Array, 32*, Article 101335. https://doi.org/10.1016/j.array.2026.101335

Dang, Q.-V., Nguyen, N.-S.-A., & Vo, T.-B.-D. (2026). CONFIDE: CONformal free inference for distribution-free estimation in causal competing risks. *Mathematics, 14*(2), Article 383. https://doi.org/10.3390/math14020383

Dang, Q.-V., Nguyen, N.-S.-A., Vo, T.-B.-D., Dinh, M. N., Le, D., Vu, H. V., & Nguyen, P. L. (2026). Real-time hallucination correction in vision-language models using dynamic knowledge graph verification. *Discover Artificial Intelligence, 6*(1), Article 1607. https://doi.org/10.1007/s44163-026-01778-z

Dang, Q.-V., & Pham, T.-H. (2024). Kernel methods for conformal prediction to detect botnets. In *Artificial Intelligence: Theory and Applications* (Lecture Notes in Networks and Systems, pp. 29–41). Springer. https://doi.org/10.1007/978-981-99-8476-3_3

Das, D., Nishimura, Y., Vivek, R. P., Takeda, N., Fish, S. T., Plötz, T., & Chernova, S. (2023). Explainable activity recognition for smart home systems. *ACM Transactions on Interactive Intelligent Systems, 13*(2), 1–39. https://doi.org/10.1145/3561533

DeYoung, J., Jain, S., Rajani, N. F., Lehman, E., Xiong, C., Socher, R., & Wallace, B. C. (2020). ERASER: A benchmark to evaluate rationalized NLP models. In *Proceedings of the 58th Annual Meeting of the Association for Computational Linguistics* (pp. 4443–4458). Association for Computational Linguistics. https://doi.org/10.18653/v1/2020.acl-main.408

Dhekane, S. G., & Ploetz, T. (2025). Thou shalt not prompt: Zero-shot human activity recognition in smart homes via language modeling of sensor data & activities. In *Companion of the 2025 ACM International Joint Conference on Pervasive and Ubiquitous Computing* (pp. 907–913). Association for Computing Machinery. https://doi.org/10.1145/3714394.3756188

Ferrara, E. (2024). Large language models for wearable sensor-based human activity recognition, health monitoring, and behavioral modeling: A survey of early trends, datasets, and challenges. *Sensors, 24*(15), 5045. https://doi.org/10.3390/s24155045

Fiori, M., Civitarese, G., & Bettini, C. (2024). Using large language models to compare explainable models for smart home human activity recognition. In *Companion of the 2024 ACM International Joint Conference on Pervasive and Ubiquitous Computing* (pp. 881–884). ACM. https://doi.org/10.1145/3675094.3679000

Fiori, M., Civitarese, G., Choudhary, P., & Bettini, C. (2025). Leveraging large language models for explainable activity recognition in smart homes: A critical evaluation. *ACM Transactions on Internet of Things, 6*(4), 1–25. https://doi.org/10.1145/3766900

Fiori, M., Mor, D., Civitarese, G., & Bettini, C. (2026). GNN-XAR: A graph neural network for explainable activity recognition in smart homes. In A. Soylu, F. Liu, K. Mitra, Y. Zhang, & T.-M. Grønli (Eds.), *Mobile and Ubiquitous Systems: Computing, Networking and Services (MobiQuitous 2024)* (Lecture Notes of the Institute for Computer Sciences, Social Informatics and Telecommunications Engineering, Vol. 634, pp. 341–360). Springer. https://doi.org/10.1007/978-3-032-10554-7_19

Gao, T., Yen, H., Yu, J., & Chen, D. (2023). Enabling large language models to generate text with citations. In *Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing* (pp. 6465–6488). Association for Computational Linguistics. https://doi.org/10.18653/v1/2023.emnlp-main.398

Hong, Z., Song, Y., Li, Z., Yu, A., Zhong, S., Ding, Y., He, T., & Zhang, D. (2025). LLM4HAR: Generalizable on-device human activity recognition with pretrained LLMs. In *Proceedings of the 31st ACM SIGKDD Conference on Knowledge Discovery and Data Mining V.2* (pp. 4511–4521). ACM. https://doi.org/10.1145/3711896.3737226

Jacovi, A., & Goldberg, Y. (2020). Towards faithfully interpretable NLP systems: How should we define and evaluate faithfulness? In *Proceedings of the 58th Annual Meeting of the Association for Computational Linguistics* (pp. 4198–4205). Association for Computational Linguistics. https://doi.org/10.18653/v1/2020.acl-main.386

Jeyakumar, J. V., Sarker, A., Garcia, L. A., & Srivastava, M. (2023). X-CHAR: A concept-based explainable complex human activity recognition model. *Proceedings of the ACM on Interactive, Mobile, Wearable and Ubiquitous Technologies, 7*(1), 1–28. https://doi.org/10.1145/3580804

Ji, S., Zheng, X., & Wu, C. (2024). HARGPT: Are LLMs zero-shot human activity recognizers? In *2024 IEEE International Workshop on Foundation Models for Cyber-Physical Systems & Internet of Things (FMSys)* (pp. 38–43). IEEE. https://doi.org/10.1109/FMSys62467.2024.00011

Kim, Y., Xu, X., McDuff, D., Breazeal, C., & Park, H. W. (2024). Health-LLM: Large language models for health prediction via wearable sensor data. In *Proceedings of the Fifth Conference on Health, Inference, and Learning* (Proceedings of Machine Learning Research, Vol. 248, pp. 522–539). PMLR. https://proceedings.mlr.press/v248/kim24b.html

Lang, J., Giese, M. A., Ilg, W., & Otte, S. (2023). Generating sparse counterfactual explanations for multivariate time series. In *Artificial Neural Networks and Machine Learning – ICANN 2023* (Lecture Notes in Computer Science, pp. 180–193). Springer. https://doi.org/10.1007/978-3-031-44223-0_15

Lanham, T., Chen, A., Radhakrishnan, A., Steiner, B., Denison, C., Hernandez, D., Li, D., Durmus, E., Hubinger, E., Kernion, J., Lukošiūtė, K., Nguyen, K., Cheng, N., Joseph, N., Schiefer, N., Rausch, O., Larson, R., McCandlish, S., Kundu, S., . . . Perez, E. (2023). *Measuring faithfulness in chain-of-thought reasoning* (arXiv:2307.13702). arXiv. https://doi.org/10.48550/arXiv.2307.13702

Le, D., Le, A. V., Rajasegarar, S., Nguyen, T. T., Dang, Q.-V., Dinh, M. N., Angelova, M., Luo, W., & Ngo, T. (2026). Local LLM-guided counterfactual augmentation for low-label log anomaly detection. In *Neural Information Processing* (Communications in Computer and Information Science, pp. 489–502). Springer. https://doi.org/10.1007/978-981-92-8230-2_34

Leng, Z., Thukral, M., Liu, Y., Rajasekhar, H., Hiremath, S. K., He, J., & Plötz, T. (2026). AgentSense: Virtual sensor data generation using LLM agents in simulated home environments. *Proceedings of the AAAI Conference on Artificial Intelligence, 40*(3), 1891–1899. https://doi.org/10.1609/aaai.v40i3.37169

Li, Z., Chen, B., Xue, H., & Salim, F. D. (2026). ZARA: Training-free motion time-series reasoning via evidence-grounded LLM agents. In *Proceedings of the 64th Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)* (pp. 14986–15008). Association for Computational Linguistics. https://doi.org/10.18653/v1/2026.acl-long.684

Li, Z., Deldari, S., Chen, L., Xue, H., & Salim, F. D. (2025). SensorLLM: Aligning large language models with motion sensors for human activity recognition. In *Proceedings of the 2025 Conference on Empirical Methods in Natural Language Processing* (pp. 354–379). Association for Computational Linguistics. https://doi.org/10.18653/v1/2025.emnlp-main.19

Lyu, Q., Apidianaki, M., & Callison-Burch, C. (2024). Towards faithful model explanation in NLP: A survey. *Computational Linguistics, 50*(2), 657–723. https://doi.org/10.1162/coli_a_00511

Madsen, A., Chandar, S., & Reddy, S. (2024). Are self-explanations from large language models faithful? In *Findings of the Association for Computational Linguistics: ACL 2024* (pp. 295–337). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.findings-acl.19

Mathur, N., Zubatiy, T., Rozga, A., Forlizzi, J., & Mynatt, E. D. (2026). Sometimes you need facts, and sometimes a hug: Understanding older adults' preferences for explanations in LLM-based conversational AI systems. In *Proceedings of the 2026 CHI Conference on Human Factors in Computing Systems* (pp. 1–21). ACM. https://doi.org/10.1145/3772318.3790812

Matton, K., Ness, R. O., Guttag, J., & Kiciman, E. (2025). Walk the talk? Measuring the faithfulness of large language model explanations. In *The Thirteenth International Conference on Learning Representations (ICLR 2025)*. https://openreview.net/forum?id=4ub9gpx9xw

Ouyang, X., & Srivastava, M. (2024). LLMSense: Harnessing LLMs for high-level reasoning over spatiotemporal sensor traces. In *2024 IEEE 3rd Workshop on Machine Learning on Edge in Sensor Systems (SenSys-ML)* (pp. 9–14). IEEE. https://doi.org/10.1109/SenSys-ML62579.2024.00007

Parcalabescu, L., & Frank, A. (2024). On measuring faithfulness or self-consistency of natural language explanations. In *Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)* (pp. 6048–6089). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.acl-long.329

Paul, D., West, R., Bosselut, A., & Faltings, B. (2024). Making reasoning matter: Measuring and improving faithfulness of chain-of-thought reasoning. In *Findings of the Association for Computational Linguistics: EMNLP 2024* (pp. 15012–15032). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.findings-emnlp.882

Pearl, J. (2009). *Causality* (2nd ed.). Cambridge University Press. https://doi.org/10.1017/CBO9780511803161

Pellano, K. N., Strümke, I., & Ihlen, E. A. F. (2024). From movements to metrics: Evaluating explainable AI methods in skeleton-based human activity recognition. *Sensors, 24*(6), Article 1940. https://doi.org/10.3390/s24061940

Qi, J., Sarti, G., Fernández, R., & Bisazza, A. (2024). Model internals-based answer attribution for trustworthy retrieval-augmented generation. In *Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing* (pp. 6037–6053). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.emnlp-main.347

Reichman, B., Yu, X., Hu, L., Truxal, J., Jain, A., Chandrupatla, R., Rosing, T. S., & Heck, L. (2025). SensorQA: A question answering benchmark for daily-life monitoring. In *Proceedings of the 23rd ACM Conference on Embedded Networked Sensor Systems* (pp. 282–289). Association for Computing Machinery. https://doi.org/10.1145/3715014.3722074

Shi, Y., Balasubramanian, A., Herring, J., Li, J., Macias Romero, J., Gonzalez, R. S., Mishra, V., Rozga, A., Tan, X. Z., & Ploetz, T. (2026). TRACE: Temporal reasoning over context and evidence for activity recognition in smart homes. *Proceedings of the ACM on Interactive, Mobile, Wearable and Ubiquitous Technologies, 10*(4), 1–50. https://doi.org/10.1145/3857956

Siegel, N., Camburu, O.-M., Heess, N., & Perez-Ortiz, M. (2024). The probabilities also matter: A more faithful metric for faithfulness of free-text explanations in large language models. In *Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (Volume 2: Short Papers)* (pp. 530–546). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.acl-short.49

Sivaroopan, N., Karunarathna, H., Madarasingha, C., Jayasumana, A., & Thilakarathna, K. (2026). RAG-HAR: Retrieval augmented generation-based human activity recognition. In *2026 IEEE International Conference on Pervasive Computing and Communications (PerCom)* (pp. 1–12). IEEE. https://doi.org/10.1109/PerCom67906.2026.11524560

Thukral, M., Dhekane, S. G., Hiremath, S. K., Haresamudram, H., & Ploetz, T. (2025). Layout-agnostic human activity recognition in smart homes through textual descriptions of sensor triggers (TDOST). *Proceedings of the ACM on Interactive, Mobile, Wearable and Ubiquitous Technologies, 9*(1), 1–38. https://doi.org/10.1145/3712278

Turpin, M., Michael, J., Perez, E., & Bowman, S. R. (2023). Language models don't always say what they think: Unfaithful explanations in chain-of-thought prompting. In *Proceedings of the 37th International Conference on Neural Information Processing Systems* (Article 3275, pp. 74952–74965). https://dl.acm.org/doi/10.5555/3666122.3669397

Tutek, M., Hashemi Chaleshtori, F., Marasović, A., & Belinkov, Y. (2025). Measuring chain of thought faithfulness by unlearning reasoning steps. In *Proceedings of the 2025 Conference on Empirical Methods in Natural Language Processing* (pp. 9946–9971). Association for Computational Linguistics. https://doi.org/10.18653/v1/2025.emnlp-main.504

van Leersum, C. M., & Peine, A. (2026). Only practical knowledge or knowing the algorithm? Notions and necessities of explainable artificial intelligence in long-term care. *AI & Society, 41*(2), 1189–1206. https://doi.org/10.1007/s00146-025-02614-1

Wachter, S., Mittelstadt, B., & Russell, C. (2018). Counterfactual explanations without opening the black box: Automated decisions and the GDPR. *Harvard Journal of Law & Technology, 31*(2), 841–887. https://arxiv.org/abs/1711.00399

Wallat, J., Heuss, M., de Rijke, M., & Anand, A. (2025). Correctness is not faithfulness in retrieval augmented generation attributions. In *Proceedings of the 2025 International ACM SIGIR Conference on Innovative Concepts and Theories in Information Retrieval* (pp. 22–32). ACM. https://doi.org/10.1145/3731120.3744592

Xia, Q., Maekawa, T., & Hara, T. (2023). *Unsupervised human activity recognition through two-stage prompting with ChatGPT* (arXiv:2306.02140). arXiv. https://doi.org/10.48550/arXiv.2306.02140

Zou, Q., Yan, Z., Xu, Z., Gao, K., Xiao, J., & Jiang, Y. (2026). *SmartBench: Evaluating LLMs in smart homes with anomalous device states and behavioral contexts* (arXiv:2603.06636). arXiv. https://doi.org/10.48550/arXiv.2603.06636

## Legal instruments

### European Union

Directive (EU) 2024/2853 of the European Parliament and of the Council of 23 October 2024 on liability for defective products and repealing Council Directive 85/374/EEC. OJ L, 2024/2853, 18.11.2024.

Regulation (EU) 2016/679 of the European Parliament and of the Council of 27 April 2016 on the protection of natural persons with regard to the processing of personal data and on the free movement of such data, and repealing Directive 95/46/EC (General Data Protection Regulation). OJ L 119, 4.5.2016, p. 1.

Regulation (EU) 2017/745 of the European Parliament and of the Council of 5 April 2017 on medical devices. OJ L 117, 5.5.2017, p. 1.

Regulation (EU) 2024/1689 of the European Parliament and of the Council of 13 June 2024 laying down harmonised rules on artificial intelligence (Artificial Intelligence Act). OJ L, 2024/1689, 12.7.2024.

Regulation (EU) 2026/1744 of the European Parliament and of the Council of 8 July 2026 amending Regulations (EU) 2024/1689, (EU) 2018/1139 and (EU) 2023/1230 as regards the simplification of the implementation of harmonised rules on artificial intelligence (Digital Omnibus on AI). OJ L, 2026/1744, 24.7.2026.

### Vietnam

Bộ luật Dân sự [Civil Code], No. 91/2015/QH13.

Luật Bảo vệ dữ liệu cá nhân [Law on Personal Data Protection], No. 91/2025/QH15 of 26 June 2025.

Luật Trí tuệ nhân tạo [Law on Artificial Intelligence], No. 134/2025/QH15 of 10 December 2025.

Nghị định số 356/2025/NĐ-CP [Decree No. 356/2025/NĐ-CP] of 31 December 2025 detailing a number of articles and measures to implement the Law on Personal Data Protection.

Nghị định số 142/2026/NĐ-CP [Decree No. 142/2026/NĐ-CP] of 30 April 2026 detailing the Law on Artificial Intelligence.

Quyết định số 33/2026/QĐ-TTg [Decision No. 33/2026/QĐ-TTg] of 30 June 2026 of the Prime Minister issuing the list of high-risk artificial intelligence systems.
