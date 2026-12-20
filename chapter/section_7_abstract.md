<!--
Abstract, Section 7 and declarations. Numbers are repeated from Sections 4–6 and results/
(results/tables/metrics.md, sanity.md, comparisons.md, actions_confidence.md,
sensitivity_matched_short.md, uncertain_sensors.md).
-->

# Abstract

Large language models can recognise activities from smart-home sensor events and explain their labels in plain language. This makes them attractive as ambient assisted living agents that alert caregivers, but an explanation can be plausible without describing what drove the prediction. We present a counterfactual protocol that tests whether a model's answer depends on the sensor events it cites. Cited events are deleted, inverted or shifted in time, and the effect is compared with matched edits of events the model did not cite. The protocol passed a planted-evidence test and a known-dependence baseline. In a preregistered pilot on 442 windows from the CASAS Aruba home, three models (two open-weight, one proprietary) under two prompt conditions almost always cited events that existed. Yet editing the cited evidence changed labels only 0.06 to 0.21 more often than editing random evidence, against 1.00 for a faithful scripted agent and 0.51 for a decision tree. Models without a significant accuracy difference differed in faithfulness, and adding routine context lowered both accuracy and faithfulness for two models. Self-reported confidence did not separate correct from wrong labels. We propose an authority ladder that ties unsupervised actions to a lower confidence bound on measured faithfulness, under which, on illustrative thresholds, no tested configuration may alert a caregiver without human review. We analyse the ladder under EU and Vietnamese law.

**Keywords:** activity recognition; ambient assisted living; large language models; explanation faithfulness; counterfactual evaluation; human oversight; AI regulation

# 7 Limitations and open directions

The protocol establishes dependence, not mechanism. A label that changes when cited events are deleted shows that those events matter to the model. It does not show that the rationale describes how they matter, and a model could depend on the right events for reasons its rationale misstates. The *Wash_Dishes* example in Section 5.3, where a model assigned a sensor a location the prompt did not give, is a reminder that rationales can contain claims no intervention on events will test. Faithfulness in our sense is therefore a necessary condition for trusting an explanation, not a sufficient one.

The measure is also bounded by the data. Redundant sensor activations cap how often deleting cited events can change any classifier's output, which is one plausible reason why a decision tree whose citations name every feature it used reached only 0.51. A score well below 1.00 is therefore not by itself evidence of unfaithfulness, and thresholds must be read against a reference measured on the same data, as we did. Matched-short windows, in which the model cites more events than remain uncited, favour a positive contrast. They made up 11–26% of windows with a defined baseline, and an exploratory analysis without them left every cell's lower bound above zero, but the analysis was not preregistered. In the context condition the anchored prompt header survives every intervention, so a label that survives deletion may rest on the header rather than on redundant events. Time shifts cannot separate reliance on clock time from conflict with that header.

Several design choices limit generality. The pilot uses one home and its annotations, a sample of 442 evaluation windows, and two prompt conditions. Two activity classes appear fewer than five times in the evaluation set, and all door evidence there comes from a single sensor. The mapping from sensors to rooms was read from a published floor plan. Seven sensor locations could not be read with confidence, and 170 of the 442 evaluation windows contain at least one of those sensors. Errors in that mapping affect what the models were told, though not the comparison between cited and matched edits. The metrics work on discrete labels, so a model that grows less confident without changing its answer registers no change. We tested three models through one routing service. Each was pinned to one host and every response was cached, but hosted models change over time, and the reproducibility check covered 100 plain-prompt windows per model. One original call failed at the host and was not retried.

The pilot also contains no emergencies. Every model proposed *log* for every window. The authority ladder was therefore evaluated only as a rule for permission, and its thresholds are illustrative. Setting them for a real deployment needs the relative costs of false alarms and missed events. Those costs depend on the resident, the caregivers and the service behind the alert, and they call for clinical input that this study did not have. The legal analysis reflects the texts in force on 20 December 2026 and is not legal advice; Vietnam's list of high-risk AI systems and the EU's application dates have both changed during 2026 and may change again.

Three extensions follow directly. Interventions on the prompt's context, not only on events, would separate reliance on routines from reliance on evidence. Evaluation on homes with scripted or simulated emergencies would test whether the proposed actions, not only the labels, depend on what is cited. A context graph built from the floor plan and the resident's routines could supply the evidence set against which explanations, including claims about sensor locations, are checked.

# Declarations

**Data availability.** The CASAS Aruba data are available from Zenodo under a CC-BY-4.0 licence (Cook, 2025a, 2025b). Code, prompts, preregistration, cached model responses and all result tables are available at https://github.com/vinhqdang/ambient-faithfulness under the GNU General Public License v3.0.

**Ethics.** The study used a public, de-identified dataset. No new data were collected from human participants.

**Funding.** This research received no specific grant from any funding agency in the public, commercial or not-for-profit sectors.

**Conflict of interest.** The author declares no conflict of interest.

**Author contributions (CRediT).** Quang-Vinh Dang: conceptualization, methodology, software, validation, formal analysis, investigation, data curation, writing (original draft), writing (review and editing), visualization.
