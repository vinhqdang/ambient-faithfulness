# Legal sources for Section 6 (verified 2026-12-20)

Source verification for the legal-analysis section on LLM-based activity-recognition agents in
ambient assisted living (AAL): home-sensor monitoring of an older adult, activity / anomaly
inference, natural-language explanation, caregiver notification and escalation to emergency
services. This note records what the texts say. It is not legal advice and does not assess
whether any particular system complies.

## Method

- Accessed 2026-12-20. Each instrument was downloaded from an official publisher and read in full
  text. Article numbers, dates and wording below come from those downloads.
  - **EU:** the Publications Office of the EU (Cellar, `publications.europa.eu/resource/celex/<CELEX>`)
    serves the Official Journal (OJ) HTML for each CELEX number. EUR-Lex itself
    (`eur-lex.europa.eu`) returned a bot challenge (HTTP 202, empty body) and could not be read.
    The URLs given below are the stable ELI/EUR-Lex identifiers of the same OJ texts.
  - **EU amendments:** checked with the Publications Office SPARQL endpoint
    (`publications.europa.eu/webapi/rdf/sparql`, property `cdm:resource_legal_amends_resource_legal`).
  - **Vietnam:** the Official Gazette (*Công báo*, `congbao.chinhphu.vn`, operated by the Government
    Office). Each document was found through the Gazette's search API and downloaded from
    `congbaocdn.chinhphu.vn` as a signed PDF or DOC/DOCX.
  - **Portals that blocked access:** thuvienphapluat.vn (HTTP 403), vbpl.vn (HTTP 403),
    vbpl.moj.gov.vn (proxy 502) and datafiles.chinhphu.vn (403).
- EU texts are the original OJ versions, not consolidated versions. Later amendments were checked
  separately and are reported under "Status / caveats".
- Short quotations are kept to 25 words or fewer. Everything else is paraphrase.
- Anything taken from a non-official site is labelled **[SECONDARY]**.

---

## EU 1. General Data Protection Regulation

**Citation.** Regulation (EU) 2016/679 of the European Parliament and of the Council of 27 April 2016
on the protection of natural persons with regard to the processing of personal data and on the
free movement of such data, and repealing Directive 95/46/EC (General Data Protection Regulation).
OJ L 119, 4.5.2016, p. 1.

**Dates.**
- Adopted 27 April 2016.
- Entry into force: twentieth day after publication (Art. 99(1)), i.e. 24 May 2016.
- Applies from 25 May 2018 (Art. 99(2)).

**Source read.** OJ text via Cellar, CELEX 32016R0679 (ELI: http://data.europa.eu/eli/reg/2016/679/oj;
https://eur-lex.europa.eu/eli/reg/2016/679/oj).

**Verified provisions.**

- **Art. 4(15), data concerning health.** Personal data related to a person's physical or mental
  health, including the provision of health care services, "which reveal information about his or
  her health status".
  - Recital 35 widens this to information on "disease, disability, disease risk … or the
    physiological or biomedical state … independent of its source". That supports treating inferred
    activity or health states derived from sensor data as health data. This is an interpretive
    point, not a holding.
- **Art. 9(1), special categories.** Processing of data concerning health (and biometric data used
  to uniquely identify a person) is prohibited unless an Art. 9(2) exception applies. The exceptions
  most relevant to AAL:
  - **9(2)(a) explicit consent:** consent "for one or more specified purposes", unless Union or
    Member State law says the prohibition cannot be lifted by consent.
  - **9(2)(c) vital interests:** processing necessary to protect the vital interests of the data
    subject or another person "where the data subject is physically or legally incapable of giving
    consent". This is relevant to emergency escalation, but limited to that incapacity condition.
  - **9(2)(h) health or social care:** processing necessary for medical diagnosis or the provision
    of health or social care, on the basis of Union or Member State law or a contract with a health
    professional, subject to the professional-secrecy conditions in 9(3).
  - **9(4):** Member States may keep or add further conditions for health data.
- **Art. 22, automated individual decision-making including profiling.**
  - **22(1):** the data subject has the right not to be subject to a decision "based solely on
    automated processing, including profiling", which produces legal effects or similarly
    significantly affects them.
  - **22(2) exceptions:** (a) the decision is necessary for a contract; (b) it is authorised by Union
    or Member State law with suitable safeguards; (c) it is based on explicit consent.
  - **22(3):** in cases (a) and (c) the controller must implement safeguards, at least "the right to
    obtain human intervention … to express his or her point of view and to contest the decision".
  - **22(4):** decisions under 22(2) must not be based on special-category data (such as health
    data) unless Art. 9(2)(a) (explicit consent) or 9(2)(g) (substantial public interest) applies and
    suitable safeguards are in place. Art. 9(2)(c) (vital interests) and 9(2)(h) (care) are **not**
    listed in 22(4).
- **Arts. 13(2)(f), 14(2)(g) and 15(1)(h).** These use identical wording. Where Art. 22(1) and (4)
  automated decision-making exists, the controller must give "meaningful information about the
  logic involved, as well as the significance and the envisaged consequences of such processing".
  - Art. 13(2)(f) applies at collection.
  - Art. 14(2)(g) applies where data are not obtained from the data subject.
  - Art. 15(1)(h) is part of the right of access.
- **Recital 71.** Safeguards for Art. 22 processing should include "specific information to the data
  subject and the right to obtain human intervention, to express his or her point of view, to obtain
  an explanation of the decision reached after such assessment and to challenge the decision".
  - The recital also calls for appropriate mathematical or statistical procedures for profiling and
    measures that minimise errors.
  - It states that automated decision-making based on special categories "should be allowed only
    under specific conditions".
  - Note that the "explanation" wording appears only in the recital, not in Art. 22(3).
- **Art. 35, data protection impact assessment (DPIA).**
  - **35(1):** a DPIA is required before processing that is "likely to result in a high risk", in
    particular when using new technologies.
  - **35(3)** names three cases where a DPIA is in particular required:
    - (a) systematic and extensive automated evaluation, including profiling, on which decisions
      with legal or similarly significant effects are based;
    - (b) large-scale processing of special categories;
    - (c) large-scale systematic monitoring of publicly accessible areas.
  - **35(7):** sets the minimum content of a DPIA.
  - **35(4):** supervisory authorities publish lists of operations that require a DPIA.
  - Whether a home-monitoring deployment is "large scale" depends on the deployment. This is
    interpretive.

**Status / caveats.**
- **No amending act in force.** As of 2026-12-20, the Publications Office SPARQL query returned no
  act that amends Regulation 2016/679.
- **Data-protection part of the Digital Omnibus not adopted.** The Commission's November 2025
  "Digital Omnibus" proposal included GDPR amendments, reported to cover Art. 4, Art. 9 (incidental
  special-category data in AI datasets) and Art. 22. As far as could be established it had **not**
  been adopted by 2026-12-20; the latest material found refers to Council working documents of
  mid-2026. **[SECONDARY]** for all details of that proposal and its negotiating status.
- Re-check before publication.

---

## EU 2. Artificial Intelligence Act

**Citation.** Regulation (EU) 2024/1689 of the European Parliament and of the Council of 13 June 2024
laying down harmonised rules on artificial intelligence … (Artificial Intelligence Act).
OJ L, 2024/1689, 12.7.2024.

**Dates.**
- Adopted 13 June 2024.
- Entry into force: twentieth day after publication (Art. 113, first paragraph), i.e. 1 August 2024.
- Application dates under the original Art. 113:
  - general application 2 August 2026;
  - Chapters I–II from 2 February 2025;
  - Chapter III Section 4, Chapter V, Chapter VII, Chapter XII and Art. 78 from 2 August 2025;
  - Art. 6(1) and the corresponding obligations from 2 August 2027.
- The amended dates are given under "Status / caveats".

**Sources read.**
- OJ text via Cellar, CELEX 32024R1689 (ELI: http://data.europa.eu/eli/reg/2024/1689/oj).
- Amending act: Regulation (EU) 2026/1744 via Cellar, CELEX 32026R1744
  (ELI: http://data.europa.eu/eli/reg/2026/1744/oj).

**Verified provisions.**

- **Art. 6(1), high-risk through Annex I.** An AI system is high-risk if both conditions hold:
  - (a) it is a safety component of a product, or is itself a product, covered by the Union
    harmonisation legislation in Annex I; and
  - (b) that product must undergo third-party conformity assessment under that legislation.
  - Annex I Section A includes Regulation (EU) 2017/745 on medical devices and Regulation (EU)
    2017/746 on in vitro diagnostic devices.
  - **Consequence for AAL:** an AAL monitoring agent that qualifies as a medical device of class IIa
    or higher (which needs a notified body; see EU 3) would be high-risk under Art. 6(1). A purely
    wellbeing or lifestyle system would not take this route. This is interpretive.
- **Art. 6(2)–(3), high-risk through Annex III.** Annex III systems are high-risk.
  - **6(3) derogation:** an Annex III system is not high-risk if it poses no significant risk,
    including by not materially influencing decision outcomes. This requires one of four conditions:
    a narrow procedural task, improving a completed human activity, detecting deviations from prior
    decision patterns without replacing human assessment, or a preparatory task.
  - The derogation never applies where the system "performs profiling of natural persons".
  - **6(4):** a provider relying on the derogation must document its assessment and register under
    Art. 49(2).
- **Annex III points that may be relevant.** These are interpretive matches; none is AAL-specific.
  - **Point 5(d)** (exact wording): "AI systems intended to evaluate and classify emergency calls by
    natural persons or to be used to dispatch, or to establish priority in the dispatching of,
    emergency first response services, including by police, firefighters and medical aid, as well as
    of emergency healthcare patient triage systems."
    - An agent that only notifies a caregiver does not obviously fall here.
    - An agent that classifies an emergency and dispatches or prioritises emergency medical response
      arguably does.
  - **Point 5(a):** systems used by or on behalf of public authorities to evaluate eligibility for
    essential public assistance benefits and services, including healthcare services. This applies
    only if, for example, a public care service uses the outputs to grant or withdraw care.
  - **Point 1(c):** "AI systems intended to be used for emotion recognition", meaning the inference
    of emotions or intentions from biometric data (Art. 3(39)).
    - Recital 18 excludes physical states "such as pain or fatigue".
    - Recital 18 also excludes mere detection of readily apparent movements unless used to infer
      emotions.
    - Activity recognition alone is therefore not emotion recognition.
- **Art. 9, risk management.** A documented risk-management system for high-risk AI, run as a
  continuous iterative process over the lifecycle. It identifies and evaluates risks to health,
  safety and fundamental rights under intended use and reasonably foreseeable misuse.
- **Art. 12, record-keeping.**
  - **12(1):** high-risk systems "shall technically allow for the automatic recording of events
    (logs) over the lifetime of the system".
  - **12(2):** logs must support identifying risk situations, post-market monitoring (Art. 72) and
    deployer monitoring (Art. 26(5)).
- **Art. 13, transparency to deployers.**
  - **13(1):** operation must be "sufficiently transparent to enable deployers to interpret a
    system's output and use it appropriately".
  - **13(2)–(3):** systems must come with instructions for use covering, among other things,
    characteristics, capabilities and performance limitations.
  - The obligation runs to **deployers**, not to the monitored person.
- **Art. 14, human oversight.**
  - **14(1):** systems must be designed so they can be "effectively overseen by natural persons"
    during use.
  - **14(4):** overseers must be enabled to:
    - (a) understand capacities and limitations and detect anomalies;
    - (b) remain aware of automation bias;
    - (c) correctly interpret output;
    - (d) disregard, override or reverse output;
    - (e) interrupt the system ("stop" button or similar).
- **Art. 26, deployer obligations.**
  - **26(1):** use the system in line with its instructions.
  - **26(2):** assign human oversight to competent, trained persons with authority.
  - **26(4):** ensure input data are relevant and sufficiently representative, where the deployer
    controls them.
  - **26(5):** monitor operation, inform providers and authorities of risks and serious incidents,
    and suspend use where needed.
  - **26(6):** keep logs under the deployer's control for at least six months, unless other law
    provides otherwise.
  - **26(9):** use Art. 13 information when carrying out a GDPR Art. 35 DPIA.
  - **26(11):** deployers of **Annex III** systems that make or assist decisions about natural
    persons must inform those persons that they are subject to the system.
- **Art. 27, fundamental rights impact assessment (FRIA).** Required only from public-law bodies,
  private entities providing public services, and deployers of Annex III points 5(b) and (c). It is
  not required for 5(d) deployers as such, unless they are public bodies or provide public services.
- **Art. 50, transparency for certain AI systems.**
  - **50(1):** providers must ensure that systems "intended to interact directly with natural
    persons" inform them that they are interacting with an AI system, unless this is obvious. This
    is relevant to a conversational AAL agent.
  - **50(3):** deployers of emotion-recognition or biometric-categorisation systems must inform the
    persons exposed.
  - **50(2):** sets machine-readable marking for synthetic content.
- **Art. 86, right to explanation of individual decision-making.**
  - **86(1):** a person affected by a deployer decision based on the output of a high-risk system
    **listed in Annex III** (except point 2), with legal or similarly significant adverse effects on
    health, safety or fundamental rights, may obtain "clear and meaningful explanations of the role
    of the AI system in the decision-making procedure and the main elements of the decision taken".
  - **86(3):** the right applies only where Union law does not otherwise provide it, for example
    under GDPR Art. 15(1)(h)/22.
  - **Note:** Art. 86 does **not** cover systems that are high-risk only through Art. 6(1)/Annex I,
    such as medical-device AI.
- **Art. 4, AI literacy.** In the original text, providers and deployers must ensure a sufficient
  level of AI literacy of their staff. This was replaced by the Omnibus; see below.

**Status / caveats: Digital Omnibus on AI (adopted).**

- **The act.** Regulation (EU) 2026/1744 of the European Parliament and of the Council of 8 July 2026
  amending Regulations (EU) 2024/1689, (EU) 2018/1139 and (EU) 2023/1230 as regards the simplification
  of the implementation of harmonised rules on artificial intelligence (Digital Omnibus on AI).
  - Published in OJ L, 2026/1744, 24.7.2026.
  - Enters into force on the third day after publication (its Art. 4), i.e. 27 July 2026.
  - It is in force as of 2026-12-20.
- **New Art. 113 third paragraph, point (c).** Chapter III Sections 1–3 (classification,
  requirements including Arts. 9–15, and provider/deployer obligations including Art. 26), except
  Art. 6(5), apply from:
  - **2 December 2027** for high-risk systems under Art. 6(2) and Annex III;
  - **2 August 2028** for high-risk systems under Art. 6(1) and Annex I, which covers medical-device
    AI.
- **What still applies from 2 August 2026.**
  - The general application date remains 2 August 2026, so Art. 50 and Chapter IX (including
    Art. 86) are not deferred by this amendment.
  - New Art. 111(4) gives generative-AI providers whose systems were placed on the market before
    2 August 2026 until 2 December 2026 to comply with Art. 50(2).
  - New prohibitions (Art. 5(1)(ba), (bb), 5(1a), 5(1b)) apply from 2 December 2026.
  - **Interpretive point:** Art. 86 refers to Annex III high-risk systems, whose classification and
    requirements only apply from 2 December 2027. Its practical effect before that date is unclear.
    This is not resolved in the text read.
- **Other changes relevant here.**
  - **Art. 4 replaced.** Providers and deployers must now "take measures to support the
    development of AI literacy", with no guaranteed level.
  - **New Art. 4a.** A legal basis for processing special-category data for bias detection and
    correction, with safeguards.
  - **New Art. 6(1a)–(1c).**
    - AI used solely for non-safety user assistance, performance optimisation, convenience and
      similar purposes is not a "safety component".
    - Paragraph (1b) restores safety-component status where failure "would endanger health and
      safety".
    - Paragraph (1c) narrows when third-party assessment counts under 6(1)(b).
  - Annex I Section A point 1 (the Machinery Directive) was deleted. The MDR entry is unaffected.
- **Earlier proposal superseded.** The Commission's November 2025 proposal had linked the high-risk
  dates to the availability of standards. Secondary sources report that this mechanism was dropped
  in favour of fixed dates **[SECONDARY]**. The adopted text above uses fixed dates.

---

## EU 3. Medical Device Regulation

**Citation.** Regulation (EU) 2017/745 of the European Parliament and of the Council of 5 April 2017 on
medical devices, amending Directive 2001/83/EC, Regulation (EC) No 178/2002 and Regulation (EC)
No 1223/2009 and repealing Council Directives 90/385/EEC and 93/42/EEC. OJ L 117, 5.5.2017, p. 1.

**Dates.**
- Adopted 5 April 2017.
- Entry into force: twentieth day after publication (Art. 123(1)).
- Original date of application: 26 May 2020 (Art. 123(2)).
- The date of application was postponed to 26 May 2021 by Regulation (EU) 2020/561. That amending
  act was identified via SPARQL but not re-read; the 2021 date is well established.

**Source read.** OJ text via Cellar, CELEX 32017R0745 (ELI: http://data.europa.eu/eli/reg/2017/745/oj).

**Verified provisions.**

- **Art. 2(1), "medical device".** Covers any instrument, apparatus, … "software" … intended by the
  manufacturer for specific medical purposes. Those purposes include:
  - "diagnosis, prevention, monitoring, prediction, prognosis, treatment or alleviation of disease";
  - "diagnosis, monitoring, treatment, alleviation of, or compensation for, an injury or disability".
  - Qualification turns on the manufacturer's **intended purpose**.
  - **Recital 19:** software for general purposes, "even when used in a healthcare setting", or
    software "intended for life-style and well-being purposes" is not a medical device.
- **Annex VIII, Section 6.3, Rule 11 (software).**
  - Software that provides information "used to take decisions with diagnosis or therapeutic
    purposes" is class IIa. It is class III if such decisions may cause death or irreversible
    deterioration of health, and class IIb if they may cause serious deterioration or surgical
    intervention.
  - Software "intended to monitor physiological processes" is class IIa. It is class IIb if it
    monitors vital physiological parameters whose variations could result in "immediate danger to
    the patient".
  - All other software is class I.
  - **Link to the AI Act:** classes IIa, IIb and III require notified-body involvement, which
    satisfies AI Act Art. 6(1)(b). Class I generally does not (subject to exceptions not examined
    here).

**Status / caveats.**
- Amendments found via SPARQL do not touch Art. 2(1) or Rule 11:
  - 2020/561 (dates);
  - 2023/607 (transition);
  - 2024/1860;
  - Commission delegated acts 2025/1920 (UDI for spectacles), 2026/1359 and 2026/1451 (exemption
    lists for implantable devices);
  - 2025/2457 (agency tasks).
- A Commission proposal for a targeted MDR/IVDR revision (December 2025) was **not verified**.
- Whether an AAL activity-recognition agent is a medical device is a fact-specific
  intended-purpose question.

---

## EU 4. Product Liability Directive

**Citation.** Directive (EU) 2024/2853 of the European Parliament and of the Council of 23 October 2024
on liability for defective products and repealing Council Directive 85/374/EEC. OJ L, 2024/2853,
18.11.2024.

**Dates.**
- Adopted 23 October 2024.
- Entry into force: twentieth day after publication (Art. 23).
- Transposition deadline 9 December 2026 (Art. 22(1)).
- Applies to products placed on the market or put into service after 9 December 2026 (Art. 2(1)).
- Directive 85/374/EEC is repealed with effect from 9 December 2026 but continues to apply to
  earlier products (Art. 21).

**Source read.** OJ text via Cellar, CELEX 32024L2853 (ELI: http://data.europa.eu/eli/dir/2024/2853/oj).

**Verified provisions.**
- **Art. 4(1).** "Product" includes "software". Recital 13 names "AI systems" and says software is a
  product "irrespective of the mode of its supply or usage".
- **Art. 7(1)–(2).** A product is defective if it does not provide the safety a person is entitled to
  expect or that Union or national law requires. Relevant circumstances include:
  - (c) the effect of any ability to continue to learn after market placement;
  - (e) the manufacturer's continuing control;
  - (f) safety-relevant cybersecurity requirements.
- **Art. 10.** Rebuttable presumptions of defectiveness and/or causation:
  - where the defendant fails to disclose evidence;
  - where mandatory safety requirements are not complied with;
  - where there is an obvious malfunction;
  - (10(4)) where technical or scientific complexity causes excessive difficulty and defectiveness
    is likely.
- **Art. 11.** Exemptions, including the development-risk defence in 11(1)(e).

**Status / caveats.**
- The national transposition status of individual Member States as of 2026-12-20 was not checked.
- Today (2026-12-20) is after the transposition deadline.

---

## Vietnam 5. Law on Personal Data Protection and implementing decree

### 5a. Law on Personal Data Protection

**Citation.** Luật Bảo vệ dữ liệu cá nhân (Law on Personal Data Protection), No. 91/2025/QH15,
National Assembly of Vietnam, 15th legislature, 9th session.

**Dates.**
- Adopted 26 June 2025, signed by National Assembly Chairman Trần Thanh Mẫn.
- Effective 1 January 2026 (Art. 38(1)).
- Published in Official Gazette (Công báo) No. 971+972 dated 24-7-2025.
- The Law has 5 chapters and 39 articles.

**Source read.** https://congbaocdn.chinhphu.vn/CongBaoCP/VanBan/2025/6/45578/57730-1-2025971-97291-2025-qh15.pdf
(PDF), with the DOC version at the same path (`…57731-1-2025971-97291-2025-qh15.doc`).

**Verified provisions.**

- **Art. 2(1)–(3), definitions.**
  - Personal data comprises *basic* and *sensitive* personal data.
  - **Sensitive personal data** is data tied to privacy which, if infringed, directly affects
    legitimate rights and interests. The Law defines it by reference to a list "thuộc danh mục do
    Chính phủ ban hành" (on the list issued by the Government).
  - The Law itself does **not** list health data. The list is in Decree 356/2025/NĐ-CP (see 5b; verified against the signed Decree).
- **Art. 4(1), data-subject rights.** The rights to:
  - be informed;
  - consent, refuse or withdraw consent;
  - access and rectify;
  - request provision, deletion or restriction, and object;
  - complain, sue and claim damages.
- **Art. 9, consent.**
  - **9(2):** consent is valid only if voluntary and informed about the data types and purpose, the
    controller, and the data subject's rights and obligations.
  - **9(3):** consent must be expressed in a clear, specific form that can be printed or copied in
    writing, including electronically or in a verifiable format.
  - **9(4):** consent must be given per purpose, must not be conditioned on other purposes, and
    "Sự im lặng hoặc không phản hồi không được coi là sự đồng ý" (silence or non-response is not
    consent).
- **Art. 10.** Right to withdraw consent or restrict processing, subject to Art. 19.
- **Art. 19(1), processing without consent.** Includes:
  - (a) protecting the life, health, honour or legitimate interests of the data subject or others
    "trong trường hợp cấp bách" (in urgent cases), with the burden of proof on the controller or
    processor. This is relevant to emergency escalation.
  - (d) performance of an agreement with the data subject;
  - (đ) other cases provided by law.
  - **19(2):** requires supervision mechanisms when consent is not used.
- **Art. 21, impact assessment.** The controller prepares a personal-data processing impact
  assessment dossier and sends it to the specialised data-protection authority within 60 days of
  first processing. It is updated under Art. 22.
- **Art. 24, persons who have lost or have limited civil-act capacity, or have cognitive
  difficulties.**
  - For these persons (as for children), the legal representative ("người đại diện theo pháp luật")
    exercises the data subject's rights on their behalf, except in Art. 19(1) cases.
  - Processing must stop if the person who consented withdraws.
  - This is directly relevant to older adults with dementia, but **only** where capacity has been
    formally limited or lost under the Civil Code (Arts. 22–24 CC; see Vietnam 7).
- **Art. 26, health information.**
  - **26(1)(a):** collecting and processing personal data in health information requires the data
    subject's consent, except in Art. 19(1) cases.
  - **26(2):** health-sector actors may not provide personal data to third-party healthcare or
    health/life-insurance providers without the data subject's written request.
  - **26(3):** developers of health applications must fully comply with the Law.
- **Art. 30, big data and AI.**
  - Personal data in AI environments must be processed for the proper purpose and limited to what
    is necessary.
  - Systems must integrate appropriate security, authentication and access control.
  - **30(4):** "Việc xử lý dữ liệu cá nhân bằng trí tuệ nhân tạo phải thực hiện phân loại theo mức độ
    rủi ro" (AI processing of personal data must be classified by risk level).
  - **30(6):** delegates details to the Government.
- **Art. 8.** Administrative fines and criminal liability:
  - the maximum fine for buying or selling personal data is 10 times the revenue obtained;
  - the maximum fine for cross-border transfer violations is 5% of the prior year's revenue;
  - the maximum fine for other violations is VND 3 billion;
  - individuals face half the organisational maximum.
- **No GDPR Art. 22 equivalent.** The Law contains no general right not to be subject to solely
  automated decisions. A search of the full text for automated processing ("tự động") found none.
- **Art. 38(2)–(3).** Small and start-up enterprises may opt out of Arts. 21–22 for 5 years, and
  household and micro businesses are exempt. **Neither** exemption covers entities that directly
  process sensitive personal data.
- **Art. 39, transition.** Consents and impact-assessment dossiers made under Decree 13/2023/NĐ-CP
  before 1 January 2026 remain valid.

**Status / caveats.**
- The Law does not itself expressly repeal Decree 13/2023/NĐ-CP; see 5b.
- No amending law was found in the Gazette as of 2026-12-20.

### 5b. Decree 356/2025/NĐ-CP (implementing decree)

**Citation.** Nghị định số 356/2025/NĐ-CP quy định chi tiết một số điều và biện pháp thi hành Luật
Bảo vệ dữ liệu cá nhân (Decree detailing a number of articles and measures to implement the Law on
Personal Data Protection).

**Source — PRIMARY.** Signed PDF of the Decree as published on the Government Electronic Information Portal (signed by Cổng Thông tin điện tử Chính phủ, Văn phòng Chính phủ, 05.01.2026; signed for the Government by Deputy Prime Minister Nguyễn Hòa Bình). The author downloaded it from the Government website; it was checked page by page on 2026-12-20. It is a scanned document with 37 pages of body text followed by forms (Mẫu số), 71 PDF pages in total.

- **Dates.** Dated Hà Nội, 31 December 2025 (p. 1). Effective 1 January 2026 (Art. 42(1), p. 36).
- **Art. 4(1), sensitive personal data (pp. 2–3).** The list includes:
  - (c) private life, personal and family secrets;
  - (d) "Tình trạng sức khỏe" (health status);
  - (đ) biometric and genetic data;
  - (h) location of the individual determined through location services;
  - (l) data tracking behaviour and the use of telecommunications, social network, online and other cyberspace services.
- **Art. 4(2).** When processing sensitive data, organisations must set access-restriction rules, processing procedures and security measures.
- **Art. 10, "Bảo vệ dữ liệu cá nhân trong hệ thống trí tuệ nhân tạo, vũ trụ ảo" (pp. 10–11).**
  - Clause 1. Personal data may be used to research and develop self-learning algorithms, AI systems and other automated systems, subject to personal data protection rules.
  - Clause 2. Data resulting from AI inference must receive personal data protection measures if it can be used to identify, or help identify, a specific person.
  - Clause 3. The controller (or controller-processor) must:
    - notify the data subject of automated processing of personal data;
    - explain how the algorithm works and its effect on the data subject's lawful rights and interests;
    - offer the data subject options not to take part ("quyền không tham gia").
  - Clause 5(b). Organisations must set up supervision of AI systems on two levels: supervision by competent state authorities, and accountability of controllers to data subjects.
  - Clause 5(đ). Compliance with personal data protection rules must be assessed once a year.
  - Clause 6. Data subjects have the right to correct, anonymise and delete identification profiles, including where a platform stores behavioural history.
- **Art. 41 (p. 36).** Small and start-up enterprises may opt out of PDPL Arts. 21, 22 and 33(2) for 5 years. Micro-enterprises and household businesses are exempt. Neither exemption applies to entities providing data-processing services, directly processing sensitive data, or processing data of ≥100,000 data subjects.
- **Art. 42(2) (p. 36).** Decree 13/2023/NĐ-CP of 17 April 2023 ceases to be effective from the date this Decree takes effect (1 January 2026).

**Status / caveats.** Article numbers and wording are verified against the signed text. The English renderings above are our paraphrases. A home-sensor AAL system that infers activities processes health-status data (Art. 4(1)(d)), and arguably also private-life data (Art. 4(1)(c)). If inferred activity labels identify the resident, they fall under Art. 10(2), and Art. 10(3) then requires notice, an explanation of how the algorithm works, and an opt-out.

---

## Vietnam 6. AI and digital-technology legislation

### 6a. Law on Digital Technology Industry

**Citation.** Luật Công nghiệp công nghệ số (Law on Digital Technology Industry), No. 71/2025/QH15.

**Dates.**
- Adopted 14 June 2025 (9th session).
- Effective 1 January 2026, except Arts. 11, 28 and 29, which took effect on 1 July 2025 (Art. 50).
- Published in Gazette No. 965+966 dated 24-7-2025.

**Source read.** https://congbaocdn.chinhphu.vn/CongBaoCP/VanBan/2025/6/45555/57751-1-2025965-96671-2025-qh15.pdf
(PDF) and `…57750-1-2025965-96671-2025-qh15.doc`.

**Verified provisions.**
- **Chapter IV "Trí tuệ nhân tạo" (Arts. 41–45).**
  - Art. 41: principles, including control of algorithms and lifecycle risk control.
  - Art. 42: national AI strategy.
  - Art. 43: management of AI systems.
  - Art. 44: identification marks for AI systems.
  - Art. 45: responsibilities of actors.
- **Other AI-related provisions:** Art. 3(9) (definition of an AI system), Art. 4(7) (policy on AI),
  Art. 12(6), and Art. 34(2)(đ) (which refers to "hệ thống trí tuệ nhân tạo rủi ro cao; hệ thống trí
  tuệ nhân tạo tác động lớn", i.e. high-risk and high-impact AI systems).

**Status / caveats.**
- **Superseded on AI.** The Law on Artificial Intelligence (6b), Art. 33, **repeals** Art. 3(9),
  Art. 4(7), Art. 12(6), Art. 34(2)(đ) and **all of Chapter IV** of this Law.
- Those AI provisions were therefore in force only from 1 January 2026 until the AI Law took effect
  on 1 March 2026. **Cite 6b, not 6a, for current AI rules.**

### 6b. Law on Artificial Intelligence

**Citation.** Luật Trí tuệ nhân tạo (Law on Artificial Intelligence), No. 134/2025/QH15.

**Dates.**
- Adopted 10 December 2025 (10th session), signed by Trần Thanh Mẫn.
- Effective 1 March 2026 (Art. 34), subject to the transition in Art. 35.
- Published in Gazette No. 40 dated 22-01-2026.
- The Law has 35 articles.

**Source read.** https://congbaocdn.chinhphu.vn/180507251028987904/2026/1/26/l134signed-176941401701024378539.pdf
(signed PDF) and `…/l134-1769414049293972506.docx`.

**Verified provisions.**

- **Art. 3, definitions.** These include:
  - AI system (machine-based, varying autonomy, may adapt after deployment, infers outputs such as
    predictions, recommendations or decisions);
  - developer, provider and deployer ("bên triển khai", which excludes personal non-commercial use);
  - user;
  - affected person;
  - serious incident.
- **Art. 4(2), principle of human control.** AI "không thay thế thẩm quyền và trách nhiệm của con
  người" (does not replace human authority and responsibility). Human control and the ability to
  intervene must be maintained over "mọi quyết định và hành vi" (all decisions and behaviour) of AI
  systems.
- **Art. 6(2)(a).** AI in essential sectors, explicitly including **health care**, is subject to
  stricter risk management: patient safety, real-world reliability, and protection of health data.
- **Art. 7, prohibited acts.** These include:
  - 7(2)(c): exploiting the vulnerabilities of vulnerable groups, expressly including **"người cao
    tuổi"** (older people) and persons who lack or have limited capacity or have cognitive
    difficulties, to cause harm;
  - 7(4): obstructing, disabling or distorting human oversight, intervention and control mechanisms.
- **Art. 9, risk classification.** Three tiers:
  - **High risk:** may cause significant harm to life, health, rights and legitimate interests,
    national or public interests.
  - **Medium risk:** may confuse, influence or manipulate users who do not realise they are
    interacting with AI or with AI content.
  - **Low risk:** all other systems.
- **Art. 10, self-classification and notification.**
  - The provider classifies the system itself before use.
  - Medium- and high-risk systems need a classification dossier and must be notified to the
    Ministry of Science and Technology via the one-stop AI portal.
  - The deployer inherits the classification but must co-reclassify if its modifications raise the
    risk.
- **Art. 11, transparency.** Systems that interact directly with humans must let users know they are
  interacting with AI. The Article also covers machine-readable marking and labelling.
- **Art. 12, incidents.** Serious-incident handling and reporting. Deployers and users must record
  and report incidents.
- **Art. 13, conformity assessment.** High-risk systems need conformity assessment before use:
  - certification by a registered body for systems on a certification list;
  - self-assessment or a third party for other systems.
  - **13(4):** the Prime Minister issues the list of high-risk systems.
- **Art. 14(1), provider obligations for high-risk systems.**
  - (a) risk management;
  - (b) data governance;
  - (c) technical documentation and "nhật ký hoạt động" (operation logs);
  - (d) design enabling "giám sát và can thiệp của con người" (human supervision and intervention);
  - (e) accountability to authorities, and functional-level information and risk warnings to users
    and **affected persons**. Disclosure of source code, detailed algorithms or parameters is
    expressly not required.
- **Art. 14(2), deployer obligations for high-risk systems.**
  - operate within the classified purpose and risk;
  - ensure data security and human intervention capability;
  - provide functional-level information to users and affected persons.
- **Art. 14(5).** Encourages civil-liability insurance.
- **Art. 29, liability.**
  - **29(1):** violations lead to administrative or criminal liability, and damage is compensated
    under civil law.
  - **29(2):** where a **high-risk** system is managed and used correctly but still causes damage,
    the **deployer** must compensate the injured person. It may then seek recourse against the
    provider or developer if they agreed this between them.
  - **29(3) exemptions:** damage caused wholly by the victim's intentional fault, force majeure, or
    urgent necessity.
  - **29(4):** third-party hacking makes the third party liable. A deployer or provider at fault
    for allowing it is jointly liable.
- **Art. 35, transition for systems already in operation before 1 March 2026.** Compliance is due
  within 18 months for health, education and finance systems, and within 12 months for others.

### 6c. Implementing instruments of the AI Law

**Decree 142/2026/NĐ-CP of 30 April 2026** detailing the AI Law (Gazette No. 278).
- Effective 1 May 2026 (Art. 45).
- **Source read:** https://congbaocdn.chinhphu.vn/180507251028987904/2026/5/18/469480-1778814202_v1_1779067280_signed.pdf
- **Art. 6(3).** High-risk means listed in the Prime Minister's high-risk list. Medium risk is
  determined by Decree Art. 9. Low risk covers the remainder.
- **Art. 8(1), listing criteria:**
  - impact, including degree of automation, degree of support for the final decision, and human
    oversight capacity;
  - use in an essential sector under Law Art. 6(2);
  - scale.
- **Art. 8(2), exclusions.** A system is excluded from listing if it:
  - (a) only performs data tasks without directly making decisions;
  - (b) has effective human oversight that allows review, override or change before a decision
    takes effect;
  - (c) is internal-only;
  - (d) "chỉ thực hiện chức năng phân tích, dự báo, đánh giá, khuyến nghị mang tính tham khảo"
    (only performs analysis, forecasting, assessment or recommendation for reference), and its
    output is not the sole basis of a final decision.

**Decision 33/2026/QĐ-TTg of 30 June 2026** issuing the List of high-risk AI systems
(Gazette No. 395).
- Effective 15 August 2026 (Art. 3).
- **Source read:** https://congbaocdn.chinhphu.vn/180507251028987904/2026/7/14/469951-1784024086_v1_1784024564_signed.pdf
- The Appendix covers six sectors: education; ethnicity and religion; health; banking; judicial
  procedure; transport.
- **Health sector:** only two entries, both AI-assisted or robotic **surgery** systems.
- No entry covers home monitoring, fall or activity detection, elder care or emergency alerting.
- **Transition (Art. 4):**
  - listed systems already in operation must comply before 1 September 2027 (health, education,
    finance) or 1 March 2027 (other sectors);
  - systems put into operation within 6 months after 15 August 2026 must comply before
    1 March 2027.

**Status / caveats.**
- On the texts read, an AAL monitoring agent would **not** be high-risk in Vietnam unless the list is
  amended. It could be **medium risk** under Law Art. 9(1)(b) and Decree Art. 9 if it converses with
  users.
- The essential-sector rule in Law Art. 6(2)(a) (health) and the Art. 7(2)(c) prohibition still
  apply. This is interpretive.
- Decree Art. 9 (medium-risk criteria) was not read in detail.
- Circular 05/2026/TT-BKHCN (National AI Ethics Framework, 10 March 2026) appears in the Gazette
  index but was not read.

---

## Vietnam 7. Civil liability, consumer protection, older persons

### 7a. Civil Code 2015

**Citation.** Bộ luật Dân sự (Civil Code), No. 91/2015/QH13.

**Dates.**
- Adopted 24 November 2015 (13th legislature, 10th session).
- Effective 1 January 2017 (Art. 689).
- Published in Gazette Nos. 1243+1244 and 1245+1246 dated 28-12-2015.

**Sources read.**
- https://congbaocdn.chinhphu.vn/CongBaoCP/VanBan/2015/11/18397/12965-1-912015qh1313017pdf (Part 1)
- https://congbaocdn.chinhphu.vn/CongBaoCP/VanBan/2015/11/18397/12968-1-912015qh1313019pdf (part containing Arts. 584–689)

**Verified provisions.**
- **Art. 584, basis of non-contractual liability.**
  - **584(1):** a person who infringes another's life, health, honour, dignity, reputation, property
    or other legitimate rights and interests and causes damage must compensate, unless the Code or
    another law provides otherwise.
  - **584(2):** no liability for force majeure or damage wholly due to the injured party's fault.
  - **584(3):** where *property* causes damage, the owner or possessor is liable.
- **Art. 585, principles.**
  - Actual damage is compensated fully and promptly.
  - Compensation may be reduced for a defendant without fault or with unintentional fault where the
    damage is excessive relative to the defendant's means.
  - The injured party bears the share caused by its own fault, and recovers nothing for loss it
    failed to mitigate.
- **Art. 601, sources of extreme danger.**
  - The list covers motor vehicles, power transmission systems, operating industrial plants,
    weapons, explosives, flammable, toxic and radioactive substances, wild animals, "và các nguồn
    nguy hiểm cao độ khác do pháp luật quy định" (and other sources defined by law).
  - Liability applies even without fault, except for the victim's intentional fault, force majeure
    or urgent necessity.
  - **No law was found designating AI systems as such a source.** The AI Law's Art. 29(2)–(3)
    instead creates a separate deployer liability for high-risk AI with the same exemptions. This
    is interpretive.
- **Art. 608.** Producers or traders of goods or services that do not ensure quality must compensate
  consumers for damage caused.
- **Arts. 22–24.** These cover loss of civil-act capacity, cognitive difficulty ("người có khó khăn
  trong nhận thức, làm chủ hành vi", declared by a court on forensic psychiatric conclusion, with a
  guardian appointed), and limited capacity. They are the categories referenced in PDPL Art. 24.

**Status / caveats.** No amending law was found in the Gazette search. A consolidated text (VBHN) was
not checked.

### 7b. Law on Protection of Consumers' Rights 2023

**Citation.** Luật Bảo vệ quyền lợi người tiêu dùng, No. 19/2023/QH15.

**Dates.**
- Adopted 20 June 2023 (5th session).
- Effective 1 July 2024 (Art. 79(1)).
- Replaces Law 59/2010/QH12.

**Source read.** https://congbaocdn.chinhphu.vn/CongBaoCP/VanBan/2023/6/39843/45917-1-2023865-86619-2023-qh15.pdf
(DOC version `…45918-…doc` read).

**Verified provisions.**
- **Art. 3(4), defective products.** Products that are unsafe and may harm life, health or property,
  where the defect was undetected at supply even though the product met current standards. This
  covers design defects in mass production and manufacturing or handling defects.
- **Art. 8(1)(a).** Older persons are "người tiêu dùng dễ bị tổn thương" (vulnerable consumers) and
  receive priority protections.
- **Art. 34.** Business organisations and individuals are liable for damage to life, health or
  property caused by defective products they supply, "kể cả khi … không biết hoặc không có lỗi" (even
  without knowledge or fault).
  - Liable parties include the manufacturer, importer, brand owner, intermediary and direct supplier.
  - Liability is joint where several contribute.
  - Compensation follows civil law.
- **Art. 35, exemptions.**
  - The defect could not be detected given the world's scientific and technical knowledge at the
    time the product caused damage.
  - The consumer knowingly used a recalled or warned product.
  - Other cases provided by civil law.

**Status / caveats.** The Law does not expressly say whether standalone software is "sản phẩm, hàng
hóa" (a product or good). Applying it to an AI service is interpretive.

### 7c. Law on the Elderly

**Citation.** Luật Người cao tuổi (Law on the Elderly), No. 39/2009/QH12 of 23 November 2009.
- Effective 1 July 2010.
- Amended by Law 41/2024/QH15 (Social Insurance; effective 1 July 2025) and Law 112/2025/QH15
  (Planning; effective 1 March 2026).

**Source read.** Consolidated text 23/VBHN-VPQH of 26 February 2026, Gazette No. 152:
https://congbaocdn.chinhphu.vn/180507251028987904/2026/3/18/469050-1773796868_v1_1773803537_signed.pdf

**Verified provisions.**
- **Art. 2.** An older person is a Vietnamese citizen aged 60 or over.
- **Art. 3(1).** Rights include health care, deciding whether to live with children or alone, and
  priority in services.
- **Art. 9.** Prohibits abusing, mistreating or discriminating against older persons, and exploiting
  their care for profit.
- **Art. 10.** Children and grandchildren have the duty and right of "phụng dưỡng" (supporting and
  caring for) older persons.
- **Art. 11(1).** Where they cannot provide care directly, they may delegate care to a service
  provider by contract "nhưng phải được người cao tuổi đồng ý" (but with the older person's consent).
  - This is relevant to family-contracted monitoring services. It concerns delegating *care*, not
    data processing.
- The Law contains no data-protection or monitoring-specific provisions.

---

## Case law

- **CJEU, Case C-203/22, *Dun & Bradstreet Austria*, judgment of 27 February 2025, ECLI:EU:C:2025:117.**
  Verified on 2026-12-21 against the Court's own press release No 22/25 (curia.europa.eu,
  cp250022en.pdf). It holds that under GDPR Art. 15(1)(h) the controller must describe "the procedure
  and principles actually applied" so that the data subject can understand which personal data were
  used and how; that "it could in particular be appropriate to inform the data subject of the extent
  to which a variation in the personal data taken into account would have led to a different result";
  that "the mere communication of an algorithm" is not sufficient; and that allegedly protected
  third-party data or trade secrets must be given to the supervisory authority or court for
  balancing. The ECLI comes from the FRA case-law database and EUR-Lex (OJ C/2025/2041). The full
  judgment text and its paragraph numbers were not read; the chapter quotes only the press release
  wording and does not cite paragraph numbers.

## Could not verify (from a primary source)

1. ~~Decree 356/2025/NĐ-CP~~ and ~~the repeal of Decree 13/2023/NĐ-CP~~: now verified against the signed Government PDF (see 5b; verified against the signed Decree).
2. **The GDPR part of the EU Digital Omnibus** (Commission proposal of November 2025, reportedly
   COM(2025) 837). Its content and status as of December 2026 come only from secondary sources;
   no adopted amending act was found in the OJ metadata.
4. **Commission guidelines under AI Act Art. 6(5)** (high-risk classification examples): whether
   and when they were issued was not checked.
5. **MDR:** the December 2025 Commission proposal for a targeted revision of the MDR/IVDR was not
   verified. The postponement to 26 May 2021 (Reg. 2020/561) was identified but not re-read.
6. **PLD:** national transposition measures.
7. **Vietnam AI Law instruments:** Decree 142/2026 Art. 9 (medium-risk criteria) and Circular
   05/2026/TT-BKHCN (AI ethics framework) were not read.
8. **Vietnamese Civil Code:** a consolidated text was not checked for post-2015 amendments to
   Arts. 584–608. None was found in the Gazette search.
