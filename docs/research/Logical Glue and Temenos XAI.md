# Logical Glue and Temenos XAI: a brief for the Temenos judge

*Prepared 17 Dec 2026. Prose only. Vendor claims are marked **[vendor claim]**. Sections marked **[inference]** are our analysis, not sourced fact. Where a source could not be fetched directly (FinTech Futures and Finextra returned HTTP 403), the claim rests on search-result excerpts and on other outlets that carried the same press release.*

---

## Executive summary

- **What Logical Glue was.** A London start-up founded in 2012, co-founded by Professor Hani Hagras of the University of Essex, a researcher in type-2 fuzzy logic. It sold a cloud platform that built predictive models automatically. One of its model options was a white-box, rule-based ("glass-box") fuzzy-logic model built to show why a decision was made. Its customers were lenders and insurers.
- **The deal.** On 17 July 2019 Temenos announced that it had completed the purchase of Logical Glue for **GBP 12 million**. Temenos CEO Max Chuard called explainable AI "a game changer for our customers". The stated rationale was to speed up Temenos's AI roadmap with a patented XAI platform and ready-made credit-scoring models, and to respond to GDPR and US ECOA demands for reasons behind adverse decisions.
- **What Temenos did with it.** The platform became **Temenos XAI**, now called **Temenos AI Studio**. It was sold as SaaS from April 2020, offered on Oracle Cloud from 2022, and pre-integrated with Temenos Data Hub and Analytics. Its models cover credit and soft scoring, attrition, next-best-product, cash-flow prediction and FCM sanctions or AML screening. Named users include **Atradius**, which won an award in April 2023, and **Rawbank** in the DRC. Hagras stayed on as Temenos Chief Science Officer.
- **The key technical point.** Temenos XAI's explanation comes **from the model itself**. The bank builds a transparent fuzzy-rule model on Temenos's platform, and that model's rules are the explanation. Temenos markets this as "100% explainable models". A 2018 patent family (GB2584982A, granted in the US as US12327201B2 in June 2025) also covers fitting a type-2 fuzzy surrogate to an *opaque* model. That is a mimic, not a test of what drove the decision.
- **The gap for Spashta [inference].** No public source shows Temenos offering an **independent, query-only test** of whether a stated reason actually drove a decision by a third-party or legacy model. We also found no public evidence of data-error re-scoring, applicant recourse paths, or explanations in Indian languages. Spashta is complementary: it audits any model, including Temenos XAI's own, from the outside.
- **Context in 2023–2026.** GenAI is now the focus: the Product Manager Copilot (May 2025), Copilot for Core, Copilot for Workbench, and the FCM AI Agent. Temenos has had three CEOs since 2023 (Chuard leaves, Andreades acting, Brulard from May 2024 to September 2025, Takis Spiliopoulos permanent from 3 December 2025). In February 2024 Hindenburg published a short-seller report, which an April 2024 independent review called "inaccurate and misleading". Temenos has its largest engineering base in **Chennai** (since 1996) and in Bengaluru.

---

## 1. Logical Glue before the acquisition

### 1.1 Founders and background
- Logical Glue was co-founded in 2012 by Professor **Hani Hagras**, described by Temenos as "an award-winning, global expert in Fuzzy Logic and XAI systems". He was its Chief Science Officer. Source: Temenos/Business Wire release, 17 Jul 2019 (https://www.ansa.it/sito/notizie/economia/business_wire/news/2019-07-17_1171982025.html; original at https://www.businesswire.com/news/home/20190717005634/en/).
- Hagras is a professor at the University of Essex. His research covers interval and general type-2 fuzzy systems (https://www.essex.ac.uk/people/HAGRA01400/hani-hagras).
- Other named people: **Daniel McPherson** (co-founder), **Robert De Caux** (Chief Product Officer) and Jon Rimmer (UX architect), per Finovate, July 2017 (https://finovate.com/logical-glue-locks-investment-new-look-founder-tom-singh). Aggregator profiles name **Colin Magee** as CEO. Verify this on Companies House officers (https://find-and-update.company-information.service.gov.uk/company/06872149/officers).
- Corporate entity: **Logical Glue Limited**, company no. **06872149**, incorporated 7 Apr 2009. It is still listed as **Active**, with its registered office "c/o Temenos UK Limited, 70 Fenchurch Street, London" (https://find-and-update.company-information.service.gov.uk/company/06872149). The 2009 incorporation is earlier than the 2012 "founded" date in press material; the company likely traded under the brand from 2012 (unverified).

### 1.2 Funding, customers, products
- **Funding:** Tom Singh, founder of New Look, invested in 2017; terms were not disclosed (Finovate, above; https://www.comparethecloud.net/opinions/logical-glue-secures-investment-to-develop-machine-learning-white-box-insights). We found no larger institutional round in public sources.
- **Products:** A cloud platform for "prediction problems" with automatic data categorisation, feature selection, customisable models and one-click cloud deployment. It was shown at FinovateEurope 2016 as "Ensemble". Users chose among three model types: best statistical, best machine learning, and a **white-box decision engine** "designed to show why a decision was made" (Finovate 2017, above).
- **Claimed results [vendor claim]:** acceptance rates up 40%, profit up 5–20%, defaults down 15%, debt recovery up 18%, and manual underwriting interventions cut 20-fold (Finovate 2017, above).
- **Partners and customers:** Experian, Equifax and miiCard are named as partners (Finovate 2017). The Lloyd's managing agent **Azur** partnered with it for underwriting risk analysis (https://technologymagazine.com/digital-transformation/azur-announces-partnership-logical-glue). The 2019 release says only "financial clients in the UK and Europe" and names none.
- **Awards (per the 2019 release):** the Lord Stafford Achievement in Innovation Award, and Most Innovative Cloud Product at the Computing Excellence Awards.

### 1.3 Patents
Public records show **two patent families** tied to Logical Glue. Counts differ between aggregators: CB Insights lists 1 patent, PitchBook lists 5 documents (https://www.cbinsights.com/company/logical-glue, https://pitchbook.com/profiles/company/96336-82).

| Family | Title | Inventors | Status | What it claims |
|---|---|---|---|---|
| **US8515884B2** (pub. US20110071969A1; priority 23 May 2008; granted 20 Aug 2013) | "Neuro type-2 fuzzy based method for decision making" | Faiyaz Doctor, Hani Hagras | Active; adjusted expiry 2030. Assigned to Logical Glue Ltd in 2013, then to **Temenos Headquarters SA on 17 Jun 2021** | Train an adaptive neural network that finds the most important inputs. From it, derive type-1 fuzzy sets for each data source and combine them into a type-2 "footprint of uncertainty" that models a group decision. Score a new case against it. (https://patents.google.com/patent/US20110071969) |
| **GB2584982A / WO2020089597A1 / EP3874421A1 / US20220036221A1 → US12327201B2** (priority 30 Oct 2018) | "An explainable artificial intelligence mechanism" | Hani Hagras, Gonzalo Ruiz Garcia | GB withdrawn (2025); WO ceased; EP pending; **US granted, published 10 Jun 2025** | Given an **opaque model's** input and output, generate a **type-2 fuzzy logic model** trained on synthetic samples or on the opaque model's own outputs, then explain the output locally or globally. Local mode samples around the input, selects dominant features by step-wise linear regression, weights samples by distance and prunes rules. Global mode uses transparent surrogate models. (https://patents.google.com/patent/GB2584982A/en) |

**Why this matters for the pitch.** The 2018 family is a **surrogate-explanation** method, similar in spirit to LIME but with fuzzy rules. It explains a black box by imitating it nearby. It does not intervene on the real model to test whether a named reason changes the score. That difference is exactly where Spashta's deletion test sits.

### 1.4 How the "explainable" models worked
- **Glass-box modelling.** The model *is* a set of linguistic fuzzy rules (e.g. "IF income is Low AND utilisation is High THEN risk is High"), learned from data by a neuro-fuzzy process (patent US8515884B2). Type-2 fuzzy sets model uncertainty in the membership functions themselves.
- **Predictor importance and reasons.** The AI Studio factsheet shows per-decision screens: a probability split (e.g. "Attrition 53.3% vs 46.7%") with ranked bars for the factors pushing each way, plus portfolio "drill-down" and "fuzzy rules" views (https://www.temenos.com/wp-content/uploads/2026/07/AI-Platforms_FS.pdf).
- **Automated model building.** A GUI pipeline from data to model, aimed at "a data scientist or a business user". It covers logistic regression, "patented Neural Networks", "Explainable AI Fuzzy Logic Based models", XGBoost and ensembles, with monitoring of stability, Gini and KS (same factsheet) **[vendor claim]**.
- **Human editing.** Temenos claims bankers can "integrate human experience to augment and edit" the rules, and that the rules are "fully auditable" (Temenos XAI deck, Dec 2024, https://temenos.com/wp-content/uploads/2024/12/Temenos-XAI-for-Business-and-Corporate-Banking-002.pdf) **[vendor claim]**.

---

## 2. The deal (July 2019)

- **Date:** completion announced **17 Jul 2019**, Geneva (Business Wire via ANSA, above). Trade coverage followed on 17–18 July: FinTech Futures (https://www.fintechfutures.com/ai-in-fintech/temenos-acquires-ai-firm-logical-glue), Finextra (https://finextra.com/newsarticle/34138/temenos-buys-explainable-ai-firm-logical-glue), FinTech Global (https://fintech.global/2019/07/18/banking-software-company-temenos-acquires-logical-glue-for-12m/).
- **Price:** **GBP 12 million** in the release. Temenos said it would be non-IFRS EPS-neutral in 2019 and accretive from 2020. Advisers were Davis Polk for Temenos (https://www.davispolk.com/experience/davis-polk-advises-temenos-its-acquisition-logical-glue) and Lighthouse Advisory Partners for Logical Glue (https://cambridgenetwork.co.uk/news/lighthouse-advisory-partners-advises-logical-glue-ltd-its-acquisition-temenos-ag).
- **Stated rationale (release):**
  - accelerate the AI roadmap with "a patented, proven XAI platform";
  - "AI credit scoring models … immediately available worldwide";
  - embed the platform "within the cloud-native, cloud-agnostic Temenos banking platform" across front office, core, wealth, payments and fund administration;
  - integrate fully with the Temenos Data Lake to form a "Smart Data Lake";
  - answer the GDPR "right to explanation" and US ECOA adverse-action reasons.
- **Quotes:**
  - Max Chuard (CEO, Temenos): "Explainable AI is a game changer for our customers."
  - Hani Hagras (co-founder and CSO, Logical Glue): "we are helping financial institutions harness the explosive power of XAI."
  - Wording varies slightly between outlets.
- **Analyst view:** Forrester (Jost Hoppermann) read the deal as a sign of "the strategic need for highly specialized AI know-how and control of an AI engine", with the patent as a bonus (https://www.forrester.com/blogs/why-temenos-acquisition-of-a-small-ai-software-vendor-is-relevant-beyond-the-size-of-its-business/).

---

## 3. The integration (2019–2026)

### 3.1 Products that carry XAI
- **Temenos XAI, renamed Temenos AI Studio.** The factsheet's URL is filed under 2026/07 (https://www.temenos.com/wp-content/uploads/2026/07/AI-Platforms_FS.pdf). It describes a "patented AI Studio platform" that is "embedded in the Temenos Platform" and offers "100% explainable Models". Delivery is "on-premise, in the cloud or as a SaaS", via GUI or APIs. It is "pre-integrated with Temenos Data Hub and Temenos Analytics" and holds "USA and European patents" **[vendor claim]**. Current page: https://www.temenos.com/innovation/ai/ai-studio/.
- **Temenos Infinity (origination and decisioning).** Temenos said its credit-scoring model, "integrated with Temenos Infinity", brings automated decisions that are "transparent and explainable to the end-user". The April 2020 COVID-era SaaS models could be used "as part of the Temenos AI portfolio or … integrated with Temenos Infinity" (https://www.businesswire.com/news/home/20200422005802/en/Temenos-Launches-SaaS-Explainable-AI-Models-Banks; https://www.fintechfutures.com/ai-in-fintech/temenos-rolls-out-ai-models-to-help-banks-lend-quicker-during-coronavirus).
- **The SaaS models of April 2020:** SME Smart Decisioning, Urgent Relief Loan, Loan Pre-Approvals, Digital Financial Advice, and Personalisation (same sources).
- **Financial Crime Mitigation (FCM):** FCM XAI Sanction Screening and FCM XAI Subscriber build "human understandable rules". The claimed result is a "Reduction of False Positives by further 20-40%" **[vendor claim]** (Dec 2024 deck; sanctions whitepaper https://www.temenos.com/wp-content/uploads/2023/02/Sanctions-Screening-XAI_Whitepaper_V01_.pdf).
- **Other integrations:** Fund Administration (Multifonds) has an XAI integration factsheet (https://www.temenos.com/wp-content/uploads/2021/01/Temenos_Fund_Administration___XAI_Integration_Fact_Sheet.pdf). Temenos Quantum, the low-code tool, was integrated with XAI (https://www.finextra.com/pressarticle/81726/temenos-quantum-integrates-with-explainable-ai-platform). We found no public source for a dedicated "XAI in Transact" module. Transact is reached through the platform and Data Hub.
- **Oracle Cloud (2022):** Temenos XAI was described as "a platform-agnostic, stand-alone product that integrates through an easy-to-use interface or APIs with any third-party product", sold on Oracle Cloud Marketplace (https://www.temenos.com/?p=79004).

### 3.2 Use cases
The Dec 2024 deck lists business and retail credit scoring, soft scoring, business health score, cash-flow prediction, attrition, lifetime value, next-best-product, FCM AML outlier detection, sanctions screening and sentiment analysis. Claimed outcomes **[vendor claims, unverified]**:
- defaults down 20% and good-application rate up 15% (credit soft scoring);
- for a business scoring model, "more than 20% reduction customer default rate and more 15% reduction in good application rejection rate";
- attrition down 20%;
- sales efficiency up 73% with next-best-product.

### 3.3 Named customers and case studies
- **Atradius** (trade-credit insurer, Madrid). On 5 Apr 2023 it won the IBS Intelligence Global Fintech Innovation award for Best Risk Management Implementation for using Temenos XAI to analyse credit applications, "automating manual workloads, accelerating approvals, and reducing claims". Rolf Imig of Atradius is quoted on a "smooth" implementation (https://www.temenos.com/?p=101677).
- **Rawbank** (DRC). It uses Temenos XAI for retail, SME and corporate credit-risk models. The story is undated and gives *expected* outcomes only: lower loss given default, faster approvals (https://www.temenos.com/success-story/rawbank-success-story/; PDF https://www.temenos.com/wp-content/uploads/2023/09/Rawbank-Reference-Case-Study-PDF.pdf).
- **upSWOT,** a partner, builds models on Temenos XAI (per Exchange coverage). A "Tier 1 bank" uses the FCM AI Agent, which automates over 20% of sanctions alerts **[vendor claim]** (https://temenos.com/ai).
- We found no named Indian user of Temenos XAI.

### 3.4 Temenos-built models only, or third-party models?
- Temenos says AI Studio "can fully integrate with … third-party products" and that XAI integrates "with any third-party product". In context, this means **data and system integration**: AI Studio hosts and explains models built *in* AI Studio.
- The deck contrasts Temenos with Google Cloud, H2O.ai, PoolParty and IBM Watson. It says "Temenos delivers the only fully transparent XAI modelling technique".
- The patent covers explaining an opaque model by surrogate, but **we found no public product documentation that Temenos explains a bank's own externally built model** (e.g. a bank's in-house LightGBM). Treat this as **unverified**, and ask the judge.

### 3.5 What the end customer sees versus the analyst
- **Analyst or bank user:** probability split, ranked contributing factors, fuzzy rule base, portfolio drill-down by risk bucket, stability and accuracy monitoring (factsheet screenshots).
- **End customer:** marketing promises plain-language reasons. The factsheet says the platform "explains clearly, in plain language, to customers and regulators how AI-based decisions are made". The 2024 deck promises "actionable insights for the customer". We found **no published end-customer screen, no recourse flow, and no non-European language support**.

---

## 4. 2023–2026

### 4.1 Generative AI and responsible-AI statements
- **May 2025:** Product Manager Copilot, built on Azure OpenAI and embedded in the Temenos Retail core, launched at TCF '25 in Madrid; general availability was planned for Q4 2025 (https://www.temenos.com/?p=143022; Finextra, "Temenos opens up the box with GenAI co-pilot", https://www.finextra.com/newsarticle/46005/temenos-opens-up-the-box-with-genai-co-pilot).
- **2025–2026:** Copilot for Core, Copilot for Workbench, Conversational Studio and the FCM AI Agent, including an instant-payments variant announced at TCF 2026. The AI page is headed "Secure, Explainable Artificial Intelligence for Banking" (https://temenos.com/ai; https://ffnews.com/news/temenos-launches-embedded-ai-capabilities-to-help-banks-move-faster-stay-in-control-and-create-better-experiences).
- **Responsible AI:** The 2024 deck frames the approach as Explainable, Transparent, Responsible, AI Private Models, Infused, and "Secure, Safe & Private". It dates the AI journey as prescriptive analytics (2016), predictive (2018), explainable (2019), then generative. Copilot for Core is said to follow "responsible AI and data confidentiality practices" **[vendor claim]**.
- **Inference:** marketing weight has moved from XAI to GenAI. XAI now sits inside "AI Studio" rather than as a headline product.

### 4.2 Leadership and strategy
- **Jan 2023:** Max Chuard leaves; chairman Andreas Andreades acts as executive chairman/CEO (https://www.bankingdive.com/news/temenos-ceo-brulard-vmware-saas-andreades-retire-chuard-banking-software/714196/).
- **15 Feb 2024:** Hindenburg Research publishes a short report alleging accounting and roundtripping problems, and Temenos shares fall sharply (https://www.bloomberg.com/news/articles/2024-02-15/temenos-sinks-as-hindenburg-says-it-s-short-the-stock).
  - **15 Apr 2024:** an independent examination finds the allegations "inaccurate and misleading", with no impact on published financial statements (https://www.temenos.com/?p=124858; https://www.fintechfutures.com/fintech/temenos-review-brands-hindenburg-research-allegations-inaccurate-and-misleading-).
  - Hindenburg disputes that reading (https://hindenburgresearch.com/?p=3130).
- **May 2024:** Jean-Pierre Brulard, ex-VMware, becomes CEO (https://www.pymnts.com/personnel/2024/temenos-appoints-vmware-veteran-jean-pierre-brulard-as-ceo/). He said GenAI was, alongside cloud, the area to "invest massively" in over four years.
- **Sep 2025:** Brulard leaves with immediate effect, shares fall about 12–14%, and CFO Takis Spiliopoulos becomes interim CEO (https://www.aol.com/news/temenos-ceo-brulard-steps-down-165411634.html).
- **3 Dec 2025:** Spiliopoulos is named permanent CEO (https://ffnews.com/news/temenos-appoints-takis-spiliopoulos-as-chief-executive-officer).
- **Take-private or sale talk:** our searches found **no confirmed source** for 2024–2026. There were earlier private-equity interest reports in 2023, which we did not re-verify here. Treat any sale talk as unverified.

### 4.3 Temenos in India
- Chennai since **1996**. Bengaluru since **2008**, via the Financial Objects acquisition. In 2015 there were about 1,800 staff, with a plan for 2,500 (https://business-standard.com/article/pti-stories/temenos-to-raise-headcount-in-india-to-2-500-in-three-years-115061701141_1.html). Great Place to Work lists **4,155** India-based employees (undated; https://www.greatplacetowork.in/great/company/temenos-india-private-limited). Hyderabad is also cited.
- **Customers and partners:** Grameen Koota went live on T24/Transact via Tech Mahindra (https://www.temenos.com/?p=4163). In 2022 Bahwan CyberTek became the exclusive partner for India, Sri Lanka, Nepal and Bhutan (https://www.temenos.com/?p=89610). We found no recent named Indian bank go-live (2023–2026). India is mainly a **delivery and engineering hub**, not a large customer market (inference).

### 4.4 Do Logical Glue's people or brand survive?
- The **brand is retired** in products: it is now "Temenos XAI" and then "AI Studio". logicalglue.com redirects to acquisition material.
- The **legal entity survives:** Logical Glue Limited 06872149 is active, with Temenos UK as its address and accounts filed for FY2024.
- **Hani Hagras** remained Temenos **Chief Science Officer** at least to April 2023 (Atradius release). The Dec 2024 deck was authored by Temenos staff. His current role is not verified for 2026; check LinkedIn.
- The core patent moved to Temenos Headquarters SA in June 2021. The XAI-mechanism family was granted in the US in June 2025, so **Temenos still invests in it** (inference).

---

## 5. Analysis **[inference]**

### 5.1 Gaps an independent, query-only explanation tester could fill
1. **Explaining models Temenos did not build.** Temenos XAI is strongest when the bank builds a glass-box model *in AI Studio*. Most Indian lenders run scorecards, GBMs or bureau-vendor models elsewhere. A tester that needs only batched `predict_proba` inside the bank's perimeter covers these models without migration.
2. **Testing the explanation itself.** A glass-box rule base is faithful to the glass-box model, but a surrogate (the 2018 patent) is only faithful locally *by assumption*. A deletion or intervention test with an interval and a reference-class threshold checks whether a stated reason really moved the score. It also works as an *independent audit of Temenos XAI's own outputs*, which a model-risk team would value.
3. **Data errors versus model reasons.** We found no Temenos material on re-scoring with a corrected input (e.g. a stale late payment) to show that a denial depends on a data error.
4. **Recourse and grievance.** Temenos promises "actionable insights". We found no applicant recourse paths (tested fixes, correct-and-re-decide) and no grievance record.
5. **Proxy and sensitive-field handling.** No public Temenos material describes per-decision proxy tests (e.g. occupation as a gender proxy).
6. **Indian languages.** No evidence of Tamil or Hindi customer-facing explanations. India is a Temenos engineering base but a thin customer market. Vernacular recourse is a differentiator if Temenos wants Indian NBFC or co-operative bank business (Spashta's own regulatory claims remain unverified per its blueprint).

### 5.2 Partnership angles
- **Temenos Exchange** is a curated marketplace of about 200 fintechs (claimed), assessed by The Disruption House, with the SCALE developer programme (API portal and sandboxes) (https://www.temenos.com/?p=71116; https://archive.temenos.com/?p=87441; IMPACT guide https://archive.temenos.com/wp-content/uploads/2022/01/Temenos-IMPACT-Partner-Program-Guide.pdf). Spashta could be listed as a "decision explanation and recourse" add-on to Infinity origination.
- **Complement AI Studio:** Spashta as an *auditor* of AI Studio and third-party models, feeding model-risk evidence (SR 11-7-style or RBI model-risk expectations, unverified) into Temenos governance.
- **India delivery:** the Chennai and Bengaluru engineering bases, plus partners such as Bahwan CyberTek and Tech Mahindra, are natural routes to pilots. No pilot or partnership exists; do not imply one.

### 5.3 Likely objections from a Temenos leader
1. *"We already have patented, 100% explainable XAI."* Answer: yes, for models built in it. We test any model, including yours, by query only. Faithfulness and explainability are different properties.
2. *"Surrogate or perturbation methods are unstable."* Answer: that is why we report intervals, a reference-class threshold and greyed reasons, and show misses.
3. *"Banks won't send model access to a start-up."* Answer: it runs inside the lender's perimeter and calls only `predict_proba`.
4. *"GenAI is our priority now."* Answer: GenAI copilots still need grounded, tested reasons to narrate. We supply the tested facts, and the LLM only phrases them.
5. *"Synthetic data only. Where is the evidence?"* Answer: agree. Show the blind-test result, including what we missed.
6. *"India is not our main lending-software market."* Answer: vernacular recourse is portable, and India is where Temenos builds.

---

## What to say to the Temenos judge

1. "Logical Glue gave Temenos glass-box models: when you build in AI Studio, the rules *are* the explanation. We respect that, and we're not competing with it."
2. "Most lenders' credit models weren't built in AI Studio. Spashta explains *any* model through `predict_proba` alone, inside the bank's perimeter."
3. "We add the step that explanations usually skip: we *test* each reason by removing it on-manifold, and grey out reasons that don't clear the bar. 'Confirmed driver' means the model used it, not that the data is right."
4. "Your 2018 patent fits a fuzzy surrogate to an opaque model. Spashta could independently check those surrogate reasons. Think of it as an auditor for XAI, including yours."
5. "We separate model reasons from data errors by re-scoring corrected values, then give the applicant a tested fix and a correct-and-re-decide path, in Tamil and English."
6. "It's all synthetic data today. No bank, no pilot, no integration. Our blind test shows what we caught *and* what we missed."
7. "The natural home is Temenos Exchange, next to Infinity origination, built by people in the same city as your Chennai engineering centre."

---

### Open items to verify before the pitch
- Hagras's current role (LinkedIn).
- Whether AI Studio officially supports explaining externally built models (ask the judge).
- Any 2025–2026 sale or take-private reports.
- Exact dates of the Rawbank case.
- Exact wording of the 2019 quotes on the original Business Wire page.
