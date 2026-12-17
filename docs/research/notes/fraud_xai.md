# Explainable AI in fraud detection (card, UPI, account takeover, mules): India focus plus global practice, as of Dec 2026

Scope note: these notes were researched on 17 Dec 2026 using about 25 web searches and fetches. Vendor claims are marked **[vendor claim]**. Where a fact comes only from a search-engine summary and was not read on the primary page, it is marked **[snippet-level, verify]**. Everything below is prose research only: no code.

---

## Q1. Industry systems: what explanations do FICO, Visa, Mastercard, Featurespace, Feedzai, SAS and India's NPCI, RBIH and RBI platforms provide, and how do analysts consume them?

### Takeaway
Industry fraud explanations are built for **analysts and issuers, not customers**. Each score comes with a small number of coarse reason codes: FICO Falcon gives 3, and Mastercard DI gives one letter code in the authorisation message. Analyst case managers add natural-language "whitebox" summaries, and TreeSHAP or TimeSHAP is used internally by data scientists. India's national layer is a set of **shared risk scores**: NPCI's federated scores, RBIH's MuleHunter.AI and RBI's DPIP, which was still being rolled out. None of these publicly documents a customer-facing explanation.

### Cited Findings

**FICO Falcon (cards and enterprise fraud)**
- FICO filed a patent in 1996 for "Reason Reporter", which it calls one of the first commercial explainable-AI tools. Falcon's neural-network fraud score comes with **three reason codes** for the most influential factors, which "can aid in the investigation". **[vendor claim]** — [FICO blog: Explainable AI in Fraud Detection – A Back to the Future Story](https://www.fico.com/en/blogs/analytics-optimization/explainable-ai-fraud-detection)
- **Method.** During training, each input variable is binned and moments of the historical scores are computed per bin. At scoring time, deviations from those bin moments estimate which inputs drive the score. Reason codes map to a variable or a group of variables. This is a precomputed lookup-style attribution, not per-query Shapley. — [same FICO blog](https://www.fico.com/en/blogs/analytics-optimization/explainable-ai-fraud-detection)
- **FICO's self-reported comparison with LIME** on high-scoring cases: only 11% had the same top-3 reason codes as Reason Reporter, and 53% shared 2 of 3. FICO argues LIME "picks up local noise". This is self-reported, not independent. — [same FICO blog](https://www.fico.com/en/blogs/analytics-optimization/explainable-ai-fraud-detection)
- FICO also publishes "Explainability in Fraud Management — What to Focus On Now" and "In Fraud Detection, We Can Live with the 'Black Box'". The titles signal FICO's position that fraud explainability matters less than credit explainability. I could not retrieve the body of the second post: the fetch returned an index page. — [FICO blog list](https://www.fico.com/blogs/explainability-fraud-management-what-focus-now)

**Visa (Advanced Authorization and Featurespace)**
- **VAA score.** Every VisaNet transaction is scored in real time and the score is sent to the issuer. Visa describes the scale as 1–99, with 99 the riskiest. Another Visa page says 0–99. This conflict is unresolved. Issuers pair the score with **Visa Risk Manager rules**, for example "decline above score X". No per-transaction reason is publicly documented. — [Visa: what is fraud scoring](https://www.visa.com/en-us/thought-leadership/risk-fraud/what-is-fraud-scoring); [Visa payment authorization](https://www.visa.com/en-us/solutions/fraud-management/payment-authorization)
- A Visa Analytics Platform document shows issuers monitoring decline reason codes and high-risk score trends, with an example rule that declines transactions scoring above 50. — [Visa VAP Manage Risk PDF](https://usa.review.visa.com/dam/VCOM/regional/na/us/partner-with-us/documents/vap-manage-risk.pdf)
- **Featurespace.** Visa announced the acquisition on 26 Sep 2024 and completed it on 19 Dec 2024. Featurespace was folded into Visa's Risk and Identity Solutions unit. ARIC Risk Hub is marketed as "explainable anomaly detection" **[vendor claim]**. No public detail was found on what analysts actually see. — [Visa press release](https://corporate.visa.com/en/sites/visa-perspectives/press-releases/visa-completes-acquisition-featurespace.html); [CB Insights profile](https://www.cbinsights.com/company/featurespace)

**Mastercard Decision Intelligence (DI)**
- DI returns a **transaction score plus a reason code** in the authorisation message so that the issuer can act in real time. It offers "reason codes to contextualize risk". **[vendor claim]** — [Mastercard DI page](https://www.mastercard.com/global/en/business/cybersecurity-fraud-prevention/risk-decisioning/decision-intelligence.html)
- **Encoding**, from a Mastercard infographic: the risk assessment is on a **0–9 scale**, and a **letter reason code (A–Z)** covers items such as suspicious account activity and new accounts with insufficient data. Both are carried in **three bytes** of the authorisation message ("Digital Transaction Insights"). This shows how coarse network-level explanation is. — [Mastercard Data-Only infographic PDF](https://www.mastercard.com/content/dam/public/mastercardcom/globalrisk/pdf/Data-Only-Infographic.pdf); [Mastercard DI playbook PDF](https://www.mastercard.com/content/dam/mccom/shared/business/b2b/reports/decision-intelligence-beyond-mastercard-playbook.pdf)

**Feedzai** (most transparent about its XAI stack). Source: Balayan & Jesus, Feedzai Techblog, 24 Jan 2024 ([Medium](https://medium.com/feedzaitech/explainability-for-fraud-one-size-does-not-fit-fraudsters-526bf8e35713)).
- **Data scientists and ML engineers** get feature-based tools:
  - Tree Interpreter (in-model, information gain);
  - ablation (remove a feature and retrain);
  - shuffle feature importance;
  - **TreeSHAP** on LightGBM, random forests and Feedzai's FairGBM;
  - **TimeSHAP** for RNN or sequence models, which attributes to both **features and past events**.
- **Risk analysts** get **"Whitebox Explanations"** in Case Manager: natural-language descriptions of the patterns behind a score. They also get **concept-based explanations**, which surface "suspicious" or "genuine" behaviours, because "risk analysts often do not have a deep technical background in ML".
- The post defines **stability** as "the similarity of explanations for similar instances". It matters because analysts rely on recurring patterns. The post gives no measurement.
- Feedzai markets a "Next Generation of Whitebox Explanations" for analysts and investigators, "explainable decisions for regulators", and an LLM agent called **Farol** in RiskOps Studio that writes case summaries and answers plain-language questions. **[vendor claims]** — [Feedzai AI page](https://www.feedzai.com/solutions/ai/); [Feedzai AI in Case Manager press release](https://www.feedzai.com/pressrelease/feedzai-launches-ai-in-case-manager-powered-by-next-generation-ai-capabilities); [The Paypers on Farol](https://thepaypers.com/fraud-and-fincrime/news/feedzai-launches-farol-agent-to-speed-up-fraud-investigations)

**SAS**
- Not researched: I found no SAS-specific source within the call budget. See Gaps.

**India: NPCI (UPI)**
- NPCI runs a fraud risk management function. It is piloting a **federated model**: banks score with customer attributes, NPCI scores with transaction and device patterns, and the two exchange **only scores, not raw data**. The aim is fewer false positives.
  - Reports differ on the size of the pilot: 3–4 banks versus nearly a dozen.
  - Banks reportedly get real-time fraud scores at no cost and can decline, or ask NPCI to block.
  - One report says the flagged payer sees a **warning in their UPI app**.
  - No public description of the warning text was found.
  - [NPCI Fraud Risk Management](https://www.npci.org.in/who-we-are/risk-management/fraud-risk-management); [eWeek on NPCI AI](https://www.eweek.com/news/npci-ai-payments-fraud-rules-apac-india/); [the420.in on NPCI federated model](https://the420.in/?p=128549); [Free Press Journal: NPCI pilots AI to track stolen money](https://www.freepressjournal.in/amp/tech/npci-pilots-ai-model-to-track-stolen-money-in-real-time-stop-digital-frauds)
- **Scale of UPI fraud.** In FY24 there were 13.42 lakh UPI fraud incidents involving ₹1,087 crore, according to Parliament data. Better reporting may explain part of the rise. — [YourStory, Dec 2025](https://yourstory.com/2025/12/upi-frauds-peak-in-fy24-show-signs-of-decline-parliament-data)

**India: RBIH MuleHunter.AI**
- **What it is.** The RBI Innovation Hub (RBIH) built MuleHunter.AI, an AI/ML model that flags suspected **mule accounts**; RBI announced it in Dec 2024.
- **How it was built.** RBIH consulted banks on how they flag mules and identified **19 patterns**. Examples are sudden activity in a dormant account, and many credits followed by one large debit.
- **Positioning.** It is presented as better than rule-based systems and as reducing false alarms **[claim reported by press]**.
- **Rollout.**
  - It was piloted in 2 large public-sector banks.
  - In 2025, at least 15 more banks were implementing it, including Canara, PNB, Bank of India, Bank of Baroda and AU SFB.
  - It gives smaller banks detection infrastructure.
- No public material describes how MuleHunter explains a flag to the bank or to the account holder.
- Sources: [Entrepreneur India](https://india.entrepreneur.com/business-news/rbi-launched-mulehunterai-to-curb-financial-digital-frauds/483939); [Business Standard explainer](https://www.business-standard.com/amp/finance/personal-finance/explained-rbi-has-a-new-ai-tool-mulehunter-ai-to-reduce-digital-frauds-124120900250_1.html); [Moneycontrol via TradingView](https://de.tradingview.com/news/moneycontrol:a5b3a2fea094b:0-rbi-s-fraud-detection-tool-mulehunter-ai-expands-reach-with-over-15-more-banks-nearing-rollout). The primary Business Standard article returned HTTP 403, so details are from search summaries **[snippet-level, verify]**.

**India: RBI Digital Payments Intelligence Platform (DPIP)**
- **Design.** RBI announced DPIP as Digital Public Infrastructure. RBIH was to build a prototype with 5–10 banks. Public and private banks were brought in during June 2025.
- **Purpose.** DPIP is meant to collect, analyse and disseminate real-time intelligence so that banks can flag and block suspicious transactions. Reports mention AI/ML and a per-transaction risk score.
- **Status.**
  - In Sep 2025 the Finance Ministry pushed RBI over delays.
  - A later report on the Governor's FIBAC 2026 remarks said RBI was "preparing to give banks access". I could not confirm the date of that report **[snippet-level, verify]**.
- Sources: [RBI publication](https://www.rbi.org.in/SCRIPTs/PublicationsView.aspx?id=23810); [YourStory Jun 2025](https://yourstory.com/2025/06/rbi-curb-digital-frauds-gains-momentum-banks-to-set-up-dpip); [Business Standard Sep 2025](https://www.business-standard.com/finance/news/fin-min-pushes-rbi-to-expedite-launch-of-platform-to-curb-digital-frauds-125093000979_1.html); [Indian Television](https://indiantelevision.com/iworld/rbi-plans-digital-payment-intelligence-platform-to-tackle-fraud/)
- **Bank fraud value**, citing the RBI annual report: ₹36,014 crore in FY25 versus ₹12,230 crore in FY24 **[secondary report]**. — [Angel One / press via DPIP search](https://www.angelone.in/news/market-updates/digital-payments-intelligence-platform-under-development-by-rbi)

### Inferences
- The industry standard for fraud explanation is **"score + up to 3 coarse reason codes + analyst case notes"**. That is structurally the same output Spashta already produces for credit: up to 3 tested reasons. The gap Spashta could fill is **testing** those reasons. FICO's own figure, only 11% agreement on the top 3 between two explainers, shows that reason codes are method-dependent. On-manifold confirmation of a "driver" would therefore be a real differentiator for analysts.
- India's national layer (NPCI federated scores, MuleHunter, DPIP) is **score-sharing infrastructure**. A query-only explainer that needs only `predict_proba` fits a bank that consumes these scores as inputs. However, an external score such as an NPCI risk score appears to the explainer as an **opaque feature**: Spashta could only say "the network risk score drove this", not why.
- Because the analyst, not the customer, is the primary consumer, a fraud extension should lead with an **analyst screen**: reason codes, influence shares, and whether each driver is confirmed. The customer screen should come second.

### Gaps
- **SAS Fraud Management:** no source was retrieved on its explanation features.
- **Visa VAA:** no public documentation of per-transaction reason or condition codes. The VisaNet technical specs are not public.
- **FICO "live with the black box":** body text not retrieved.
- **MuleHunter.AI:** no public information on its model type, how it explains flags, or its accuracy or false-positive figures.
- **NPCI:** the exact text of the in-app UPI "warning" was not found.

---

## Q2. Customer-facing explanations: what are customers told, how is the tension between explaining and tipping off handled, and what are the RBI rules?

### Takeaway
Customers usually get a generic "declined for security reasons" message, often followed by a verification step such as a call, OTP or app confirmation. The bank does not reveal which rule or feature fired, and banks and ombudsmen explicitly justify this as avoiding tipping off fraudsters. India regulates **liability and timelines**, not explanation content:
- the 2017 zero/limited-liability circular, with a 10-working-day shadow credit and 90-day resolution;
- the 2025 authentication directions, which allow risk-based extra checks and put full loss on the issuer if they are not followed;
- the 2024 fraud master directions, which require natural justice and a show-cause notice with "complete details", but only for **classifying persons or entities as fraud**, not for transaction declines.

### Cited Findings

**The tension between explaining and tipping off (global evidence, mostly UK)**
- UK Financial Ombudsman decisions repeatedly accept that banks keep fraud parameters confidential "for security reasons". In one case, RBS "wouldn't say what fraud parameters triggered the alert". The ombudsman "won't interfere with banks placing blocks … for security reasons". — [FOS DRN-4746399](https://www.financial-ombudsman.org.uk/decision/DRN-4746399.pdf); [FOS DRN-4786905](https://financial-ombudsman.org.uk/decision/DRN-4786905.pdf)
- NatWest won't disclose a reason where "a legal or security concern" prevents it. Banks argue that disclosure "could tip off criminals", which leaves innocent customers "in the dark and financially cut off". — [FOS decision](https://financial-ombudsman.org.uk/decision/DRN-4560939.pdf); [Telegraph via PressReader, Feb 2019](https://www.pressreader.com/uk/the-daily-telegraph-your-money/20190202/281500752488388)
- In Canada, a bank withheld its reasons, which could include suspected fraud or money laundering. — [CBC](https://amp.cbc.ca/lite/story/1.6050316)
- Bank support pages present a fraud flag as something the customer resolves by **verifying**, for example by confirming the payment in the app or by phone, after which the payment can be retried. "A fraud flag is probabilistic, not final. A bank representative can override a declined transaction in real time." — [Santander UK: declined payment](https://santander.co.uk/personal/support/payment-support/declined-payment); [Yahoo Finance](https://finance.yahoo.com/markets/crypto/articles/bank-ai-just-blocked-payment-124354300.html)
- **Counterfactuals for blocked transactions.** A 2026 arXiv paper proposes counterfactuals such as "would not have been blocked if the amount had been lower". It limits them to transactions that enter a dispute or analyst review, which it estimates at about **2–5% of blocked transactions**, and frames them as customer recourse. — [arXiv 2603.01235](https://arxiv.org/pdf/2603.01235)

**RBI: customer liability for unauthorised electronic transactions** (circular RBI/2017-18/15, DBR.No.Leg.BC.78/09.07.005/2017-18, dated 6 Jul 2017; read on the primary page) — [RBI notification](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=11040&Mode=0)
- **Zero liability** applies in two cases:
  - the bank's own contributory fraud, negligence or deficiency, whether or not the customer reports it;
  - a third-party breach, where the fault lies elsewhere in the system, if the customer reports **within 3 working days** of the bank's communication.
- **Limited liability**:
  - **Customer negligence**, such as sharing credentials: the customer bears the full loss until they report it, and the bank bears any loss after reporting.
  - **Third-party breach reported in 4–7 working days**: the customer pays the lower of the transaction value or the cap.
  - The caps are **₹5,000** for BSBD accounts; **₹10,000** for other savings accounts, PPIs, gift cards, MSME and individual current accounts up to ₹25 lakh, and credit cards with limits up to ₹5 lakh; and **₹25,000** for other current, CC and OD accounts and credit cards above ₹5 lakh.
- **Reporting after 7 working days**: liability follows the bank's Board-approved policy.
- **Shadow reversal**: the bank must credit the disputed amount **within 10 working days** of notification, value-dated to the transaction date.
- **Resolution**: within the Board-approved timeline and **not exceeding 90 days** from receipt. If the complaint is not resolved, the bank pays compensation as set out in paras 6–9.
- **Burden of proof** lies on the **bank**.

**RBI Authentication Mechanisms for Digital Payment Transactions Directions, 2025** (issued 25 Sep 2025; compliance from **1 Apr 2026**)
- At least **two distinct authentication factors** are required unless exempt (Annexure-1). For transactions other than card-present ones, at least one factor must be **dynamic**. SMS OTP is not discontinued.
- **Risk-based**: "Based on the perceived risk associated with the transaction, additional checks beyond the minimum two-factor authentication may be resorted to". Issuers may use **DigiLocker** for notifying and confirming high-risk transactions.
- Cross-border card-not-present (CNP) validation by issuers was due by **1 Oct 2026**.
- **Liability**: losses from non-compliant transactions must be compensated "in full without demur".
- Sources: [RBI Directions (Id=12898)](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12898&Mode=0); [RBI final directions PDF](https://website.rbi.org.in/documents/d/rbi/finaldirectionsauthenticationmechanismsfordigitalpaymenttransactionsnew); [RBI press release](https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=61282). These points come from search summaries of the RBI pages **[snippet-level, verify]**. I did not check for amendments after April 2026.

**RBI Master Directions on Fraud Risk Management**
- **2024 directions** (Commercial Banks and AIFIs, 15 Jul 2024):
  - They require a Board-approved fraud policy that ensures "compliance with principles of natural justice in a time-bound manner".
  - They supersede the 2016 fraud classification directions.
  - [RBI Master Direction Id=12702](https://www.rbi.org.in/Scripts/BS_ViewMasCirculardetails.aspx?id=12702)
- **"Commercial Banks – Fraud Risk Management Directions, 2026"**, shown on the RBI site with a 31 Jul 2026 page date **[snippet-level, verify]**:
  - Natural justice applies to all persons or entities classified as fraud, and to their promoters and whole-time or executive directors.
  - Before classification, the bank must issue a **show-cause notice (SCN)** that gives "complete details of transactions / actions / events" on which the fraud classification is contemplated.
  - It is unclear whether this formally supersedes the 2024 text.
  - [RBI Master Direction Id=13641](https://rbi.org.in/SCRIPTs/BS_ViewMasDirections.aspx?id=13641)

### Inferences
- **The RBI rules most relevant to a fraud-explanation product are the timelines**: 3, 4–7 and 7+ working days for reporting, 10 working days for shadow credit, and 90 days for resolution. They are relevant because liability turns on whether a transaction was **unauthorised** and who was **negligent**. A record of what the model saw and why it scored as it did, like Spashta's hash-chained record, plausibly serves the dispute and grievance path better than it serves the point of decline. **Unverified as a business claim.**
- The SCN "complete details" requirement is the closest Indian rule to a **right to explanation in fraud**. It applies to fraud **classification of borrowers or entities**, which is close to credit and red-flagged-account territory, not to card or UPI declines. Spashta's red lines say claim no legal entitlement. Keep that here: do not imply customers have a right to a reason for a fraud block.
- **A tiered design fits the tipping-off evidence**:
  - The customer is told only a coarse category and the recourse, for example "verify in app", "unusual for your account" or "payee flagged by network", and only **after** verification succeeds or in the dispute flow.
  - The analyst sees full reasons and influence shares.
  - Counterfactuals on thresholds ("lower amount would pass") are shown **to analysts only**.
- **Treat "correct-and-re-decide" differently in fraud.** Unlike credit, a customer's correction ("it was me", "this is my new device") is itself a fraud-attack surface, so it must go through step-up authentication. This mirrors the RBI 2025 risk-based extra checks.

### Gaps
- No published Indian bank or NPCI template for the customer-facing decline or warning text was found. Equivalent liability rules for PPIs and NBFC cards were not checked.
- I did not check whether RBI's Integrated Ombudsman Scheme or any 2025–26 circular addresses **explanation** of fraud blocks or mule-account freezes, as opposed to liability.
- No primary source was found on India-specific practice for disclosing reasons for **account freezes** in mule cases, for example freezes ordered under cybercrime-portal (I4C) instructions.

---

## Q3. Methods: SHAP on GBMs, counterfactuals, graph explanations for mules, class imbalance and baselines, drift and adversarial adaptation

### Takeaway
**Production uses:**
- TreeSHAP or TimeSHAP for data scientists;
- binned or lookup reason codes and natural-language summaries for analysts;
- GNNExplainer-style subgraph explanations for mule rings in research.

The **choice of background or reference** is the critical, under-studied lever in fraud. Resampling (SMOTE or undersampling) distorts SHAP attributions when the background is drawn from the resampled distribution. Evidence that explanations actually **improve analyst decisions is weak**: one application-grounded study found "no evidence for the incremental utility" of three popular explainers.

### Cited Findings

**SHAP, TreeSHAP and TimeSHAP in production**
- Feedzai uses TreeSHAP on LightGBM and FairGBM, and **TimeSHAP** for sequence models. TimeSHAP attributes to **events** in a customer's transaction history as well as to features. — [Feedzai Techblog 2024](https://medium.com/feedzaitech/explainability-for-fraud-one-size-does-not-fit-fraudsters-526bf8e35713)
- FICO's Reason Reporter uses binned score-moment deviations, a precomputed attribution, and FICO claims it is more stable than LIME. **[vendor claim]** — [FICO blog](https://www.fico.com/en/blogs/analytics-optimization/explainable-ai-fraud-detection)

**Class imbalance and the background/reference choice**
- A preprint argues that SHAP should use a **background set drawn before oversampling**. It cites Mayrhofer et al., who showed that resampling distorts attributions when the background comes from the marginal distribution, and states that SHAP "cannot interact with oversampled class-imbalanced datasets without biasing feature attribution". **[preprint; Mayrhofer not verified]** — [Research Square preprint](https://assets-eu.researchsquare.com/files/rs-9211270/v1/9c8a9cbe-3ce7-41d0-9676-07d1ecfc1abd.pdf?c=1789544494)
- A multi-domain study on 10 datasets reports that undersampling worsens SHAP stability and that only **class weighting** gave stable attributions. **[truncated excerpt, verify]** — [ResearchGate: Does Class Imbalance Undermine SHAP Explanations?](https://www.researchgate.net/publication/404129962_Does_Class_Imbalance_Undermine_SHAP_Explanations_A_Multi-Domain_Empirical_Study_of_Feature_Attribution_Stability)
- A comparative credit-card fraud paper reports that synthetic oversampling "inadvertently degrades post-hoc explanation fidelity by introducing optimism bias". — [IJERT paper](https://www.ijert.org/research/explainable-machine-learning-for-credit-card-fraud-detection-and-a-comparative-analysis-of-shap-and--IJERTV15IS061185.pdf)
- **Under distribution shift**, SHAP values stayed fairly stable while predictive performance degraded. The authors call this an "explainability–reliability gap": stable explanations do not imply a reliable model. — [MDPI FinTech 5(3):77](https://doi.org/10.3390/fintech5030077)
- A 2026 arXiv paper on class weighting versus amount conditioning in card fraud includes a **temporal explanation audit**. I did not read beyond the title. — [arXiv 2607.14686](https://arxiv.org/pdf/2607.14686)

**Counterfactuals**
- **Proposal.** Counterfactuals for blocked transactions in the dispute or analyst pipeline, about 2–5% of blocks. — [arXiv 2603.01235](https://arxiv.org/pdf/2603.01235)
- **A TU Delft thesis on PaySim** found that diverse counterfactual generation is computationally expensive and sometimes produces **infeasible** examples. It recommends human-grounded evaluation. — [TU Delft repository](https://repository.tudelft.nl/record/uuid:cebcca1b-e6e4-47ae-8f28-063d88227c64)
- **A 2026 review in AI Review (Springer)** argues that for auditable decisions such as chargebacks and AML alerts, post-hoc rationales are insufficient unless stability and faithfulness are **empirically verified**. — [Springer s10462-026-11516-7](https://link.springer.com/article/10.1007/s10462-026-11516-7)
- No published user study was found that measures how fraud analysts use counterfactuals.

**Graph explanations (mules and AML)**
- **GCN + GNNExplainer on Elliptic (Bitcoin).**
  - The explainer shows subgraphs and salient features for illicit nodes, mapped to fan-out and mixing patterns.
  - The authors stress the limits: illicit nodes are under 2%, there is label noise, and performance is unstable.
  - [AIRCC IJNSA v17n6](https://aircconline.com/ijnsa/V17N6/17625ijnsa02.pdf)
- **2026 hybrid AML framework.**
  - It scores explainers against **documented laundering typologies** using Jaccard overlap. Mean overlap was **21.4% for GNNExplainer, 10.5% for attention weights and 1.0% for random**.
  - This is a ground-truth evaluation of the explanations. Even the best overlap is low.
  - [arXiv 2609.37155](https://arxiv.org/pdf/2609.37155)
- **"Detection, Attribution, Narration"** is an end-to-end pipeline for explainable money-mule identification. Its methods were not verified. — [arXiv 2607.17586](https://arxiv.org/pdf/2607.17586)
- **Other approaches.** Granger-causal explanations (SAGE-FIN) on Elliptic++, and GNNExplainer combined with Shapley values on a J.P. Morgan synthetic dataset. — [arXiv 2507.01980](https://arxiv.org/pdf/2507.01980); [arXiv 2509.12262](https://arxiv.org/pdf/2509.12262)

**Do explanations help analysts?**
- Amarasinghe, Rodolfa, Jesus, Chen, Balayan, Saleiro, Bizarro, Talwalkar and Ghani (Feedzai, CMU and others; arXiv 2022, revised 2023):
  - They redid an e-commerce fraud study with professional analysts under realistic conditions.
  - They reached "drastically different conclusions" from the earlier study (Jesus et al., FAccT 2021, DOI 10.1145/3442188.3445941).
  - They found "**no evidence for the incremental utility** of the tested methods".
  - Users' subjective ratings of explanations did not predict task performance.
  - [arXiv 2206.13503](https://arxiv.org/abs/2206.13503)

**Drift and adversarial adaptation**
- **Drift:**
  - Synthetic tabular generators fail to preserve behavioural fraud patterns, including temporal, velocity and multi-account signals. — [arXiv 2604.13125](https://arxiv.org/pdf/2604.13125)
  - The MDPI distribution-shift paper above shows explanations staying stable while the model degrades.
  - Label delay is a known issue: the fraud-benchmark repo adds simulated label delay. — [GitHub masenka31/fraud-benchmark](https://github.com/masenka31/fraud-benchmark)
- **Adversarial:** FraudBench (2026) benchmarks adversarial robustness for financial risk models and shows results are protocol-sensitive. I did not read the details. — [arXiv 2608.24551](https://arxiv.org/pdf/2608.24551)

### Inferences
- **Reference choice transfers directly from credit to fraud, and matters more.** Spashta's credit reference is approved applicants near the cut-off. The fraud analogue is **genuine transactions near the alert threshold**, ideally from the same customer's own history or a peer segment ("what makes this different from your normal"). It should **not** be the global mean, which is about 99.8% genuine and dominated by low-amount routine payments, and it must never be drawn from SMOTE-resampled data.
- **The 5-source-group Shapley structure maps naturally to fraud.** Feature groups correspond to the evidence families analysts recognise: amount; velocity and history; device and session; payee or merchant and network reputation; location and time. Exact group Shapley over about 5 groups is tractable with query-only access.
- **On-manifold deletion is harder in fraud.** Many features are aggregates over history: velocity counts, time since last transaction, device age. Replacing one with a donor value can create an inconsistent record, for example a "new device" with "50 prior logins". Donor imputation should be at the **group level**, which is consistent with group Shapley.
- **Counterfactual re-scoring for data errors has a fraud analogue.** Example: a stale or wrong device ID, a geolocation error, or a mis-tagged merchant category. "Errors that matter" could surface these. But "re-decide" must require step-up authentication (see Q2).
- **Mule networks are graph-level problems**, and a query-only `predict_proba` explainer over account features cannot explain graph structure unless graph features (fan-in/fan-out, hop distance to a flagged account) are inputs. Even research explainers recover only about 21% of the true ring structure. That makes it an honest "what we missed" for a hackathon.
- The Amarasinghe et al. null result is a strong Q&A risk. Judges may ask "do explanations help at all?". The defensible answer is that Spashta **tests** explanations and does not claim they improve analyst accuracy.

### Gaps
- No public industry source states which **baseline or reference** production fraud SHAP systems use.
- Results of the Jesus et al. 2021 FAccT study (explainers tested, effect sizes) were not retrieved.
- No quantitative study was found of fraudsters adapting to **disclosed** reasons, that is, direct evidence of tipping-off harm. The tipping-off rationale is asserted by banks, not measured.
- Model-extraction or probing risk when an explainer exposes many `predict_proba` queries was not researched.

---

## Q4. Pitfalls: false-positive costs, explanation instability, bias in fraud flags

### Takeaway
False declines are widely claimed to cost far more than fraud. The figures come mostly from merchant-side vendors and conflict with each other. Explanation instability is documented: FICO's 11% top-3 agreement, and sensitivity to resampling and background. The best-documented **bias in AI fraud flags** comes from welfare fraud, not payments: the UK DWP Universal Credit model showed statistically significant disparities by age, disability, marital status and nationality. I found no documented case of bias in Indian payment-fraud flags.

### Cited Findings

**False positives**
- **Conflicting cost figures, all vendor estimates:** US false declines cost about $118bn a year; online merchants lose $443bn a year; "up to $13 of legitimate revenue declined per $1 of fraud prevented" in the US. **[vendor claims; figures conflict]** — [ClearSale: true cost of false declines](https://www.clear.sale/blog/understanding-the-true-cost-of-false-declines); [ClearSale: false declines](https://www.clear.sale/blog/everything-you-need-to-know-about-false-declines)
- A patent states that 3–4% of cross-border transactions are declined by wrong rules. — [USPTO patent 11449850](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11449850)
- An academic cost model argues that prior work misses the administrative overhead of false positives. — [HICSS-55: False Positives in Credit Card Fraud Detection](https://aisel.aisnet.org/cgi/viewcontent.cgi?article=1215&context=hicss-55)
- **Feedback loop:** declining too many legitimate transactions can lead to more false positives, because declined transactions are never labelled as genuine. — [Ravelin](https://www.ravelin.com/blog/reduce-false-positives-fraud)
- NPCI's stated aim for the federated model is to reduce false positives. MuleHunter.AI is pitched as reducing false alarms against rules. **[claims]** — [the420.in](https://the420.in/?p=128549); [Entrepreneur India](https://india.entrepreneur.com/business-news/rbi-launched-mulehunterai-to-curb-financial-digital-frauds/483939)

**Explanation instability**
- FICO's own figures: Reason Reporter and LIME agreed on the exact top 3 in 11% of cases and on 2 of 3 in 53%. — [FICO blog](https://www.fico.com/en/blogs/analytics-optimization/explainable-ai-fraud-detection)
- Feedzai names stability ("similar explanations for similar instances") as an analyst requirement. — [Feedzai Techblog](https://medium.com/feedzaitech/explainability-for-fraud-one-size-does-not-fit-fraudsters-526bf8e35713)
- **Effects of resampling and background:** see Q3. Undersampling or SMOTE degrades SHAP stability, while class weighting is the most stable. — [ResearchGate](https://www.researchgate.net/publication/404129962_Does_Class_Imbalance_Undermine_SHAP_Explanations_A_Multi-Domain_Empirical_Study_of_Feature_Attribution_Stability)

**Bias in fraud flags (documented cases)**
- **UK DWP Universal Credit advances model.**
  - A Feb 2024 internal "fairness analysis", released under FOI and reported in Dec 2024, found a "statistically significant referral… and outcome disparity for all the protected characteristics analysed": **age, disability, marital status, nationality**.
  - Race, sex, religion and other characteristics were not analysed.
  - DWP said there were "no immediate concerns".
  - In 2025, Big Brother Watch said the model, which scores almost 1 million advance claims a year, shows "consistent, statistically significant bias".
  - DWP said the model saved under £5m directly over 3 years.
  - [Computer Weekly](https://www.computerweekly.com/news/366616983/DWP-fairness-analysis-reveals-bias-in-AI-fraud-detection-system); [Computing](https://computing.co.uk/news/2024/ai/ai-bias-uncovered-in-uk-welfare-system); [Civil Service World](https://www.civilserviceworld.com/news/article/what-is-the-cost-of-dwps-uc-antifraud-algorithm)
- An Independent Monitor for Authorities page says DWP assured it that nationality "is not a risk factor". This sits uneasily with the fairness analysis, and the page's date looks inconsistent. **[verify]** — [IMA](https://ima-citizensrights.org.uk/?p=10832)

### Inferences
- **Spashta's proxy-bias test has a direct fraud use case.** In India, sensitive or proxy fields in fraud models are plausibly region or pin code, device price tier, app language, age (via account age) and occupation (gig income patterns). The DWP case shows that disparities can appear even when the protected field is not an input, which is exactly the proxy problem. Spashta's red lines still apply: never say the model is "fair", and never say the test "proves" bias.
- **False positives are the business case.** A tested explanation that lets an analyst release a false positive faster, or tells a customer what to verify, attacks the real cost. Any ₹ or percentage savings claim must stay "unverified", because the cited figures are vendor estimates from other markets.

### Gaps
- No documented case of region, age or gender bias in **Indian** bank, UPI or mule-account fraud flags was found.
- No public figures were found on Indian false-decline or false-freeze rates. Account freezes of innocent recipients in mule investigations are reported anecdotally in Indian media, but I did not source them.
- No independent (non-vendor) estimate of the global cost of false declines was found.

---

## Q5. Public datasets usable at a hackathon (sizes and licences)

### Takeaway
The usable labelled sets are:
- **ULB Credit Card Fraud**: 284,807 rows, PCA-anonymised, so useless for human-readable reasons;
- **IEEE-CIS**: 590,540 rows, competition-rules licence, so no redistribution;
- **PaySim**: about 6.36m rows of mobile money, CC BY-SA 4.0 per one benchmark, with a known balance-column leak;
- **Sparkov**: 1.30m rows, CC0 per one benchmark, with readable fields such as category, age and location.

There is **no credible labelled public UPI dataset**. UPI-like data must be generated, as Spashta already does for credit.

### Cited Findings

| Dataset | Size and fraud rate | Licence | Notes | Source |
|---|---|---|---|---|
| **ULB Credit Card Fraud** (Kaggle mlg-ulb/creditcardfraud) | 284,807 transactions, 492 frauds (0.172%), 2 days, Sep 2013, European cardholders | **DbCL 1.0** (Open Data Commons Database Contents License) per a third-party benchmark; not confirmed on Kaggle | Features V1–V28 are **PCA components**. Only Time and Amount are raw, and the original features are withheld for confidentiality | [OpenML 1597](https://api.openml.org/d/1597); [Amazon fraud-dataset-benchmark](https://www.github.com/amazon-science/fraud-dataset-benchmark) |
| **IEEE-CIS Fraud Detection** (Vesta, Kaggle 2019) | 590,540 train transactions, about 3.5% fraud | "Subject to Competition Rules", **not an open licence**. Mirrors relabel it, for example as CC BY-SA, which is unreliable | Many anonymised columns (V-, C-, D-, M-), plus an identity table | [Kaggle competition data](https://www.kaggle.com/c/ieee-fraud-detection/data?select=train_transaction.csv); [fraud-benchmark repo](https://github.com/masenka31/fraud-benchmark) |
| **PaySim** (mobile-money simulator, African operator logs) | 6,362,620 rows, about 0.129% fraud, 30 days (744 hourly steps) | CC BY-SA 4.0 per one benchmark table. Kaggle mirrors say CC BY 4.0 or Unknown | **Leakage through balance columns** (oldbalanceOrg and newbalanceOrig) | [arXiv 2512.13040](https://arxiv.org/pdf/2512.13040); [Kaggle PaySim mirror](https://www.kaggle.com/datasets/mtalaltariq/paysim-data) |
| **Sparkov** (Kaggle kartik2112/fraud-detection; generator by Brandon Harris) | 1,296,675 rows in the train split, about 0.6% fraud; 1,000 customers × 800 merchants; 1 Jan 2019 – 31 Dec 2020 per the Kaggle description (FDB says 6 months) | **CC0** per the Amazon FDB; not confirmed on Kaggle | Readable fields: category, amount, gender, city or state, job, date of birth, merchant lat/long. Good for human-readable reasons and for proxy-bias demos | [Amazon FDB / arXiv 2208.14417](https://arxiv.org/html/2208.14417v3); [Baselight mirror](https://baselight.app/u/kaggle/dataset/kartik2112_fraud_detection); [FraudBench](https://arxiv.org/pdf/2608.24551) |
| **Amazon Fraud Dataset Benchmark (FDB)** | A curated collection of 9 public fraud datasets with standard splits | Per dataset | A useful index of licences | [GitHub amazon-science/fraud-dataset-benchmark](https://www.github.com/amazon-science/fraud-dataset-benchmark) |
| **MoMTSim mobile-money dataset** | Labelled synthetic set with **account takeover** and refund-fraud scenarios | Not checked | Peer-reviewed data article | [PMC12036017](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12036017/) |
| **Elliptic / Elliptic++** (Bitcoin) | Illicit nodes are under 2% of labelled nodes | Not checked | A graph AML benchmark, the closest public proxy for **mule-network** explanation. It is crypto, not bank accounts | [AIRCC paper](https://aircconline.com/ijnsa/V17N6/17625ijnsa02.pdf); [arXiv 2507.01980](https://arxiv.org/pdf/2507.01980) |
| **UPI-like sets** | A Kaggle "UPI payment" set of 1,000 rows, apparently unlabelled; a Hugging Face set with a fraud flag of unclear provenance; a Mendeley set of aggregate 2025 Indian payment volumes, not transactions | Varies or unclear | No credible labelled UPI transaction dataset | [Baselight UPI](https://baselight.app/u/kaggle/dataset/willianoliveiragibin_upi_payment); [HF ColdHearted/fraud_detection](https://huggingface.co/datasets/ColdHearted/fraud_detection/viewer/default/train); [Mendeley 7c6pwhj2h6](https://data.mendeley.com/datasets/7c6pwhj2h6) |

- **Caution on synthetic generators.** A 2026 benchmark finds that synthetic tabular generators **fail to preserve behavioural fraud patterns**, such as temporal, velocity and multi-account signals. It is a warning for any SDV-style UPI generator. — [arXiv 2604.13125](https://arxiv.org/pdf/2604.13125)

### Inferences
- **For Spashta's explanation demo, Sparkov is the best public fit.** It has readable features, has sensitive-ish fields (gender, age from date of birth, job, city) that suit a proxy-test demo, and is CC0 per FDB. Confirm the licence on the Kaggle page.
- **ULB is unsuitable for customer-facing reasons.** PCA features cannot be named in English or Tamil, and naming "V14" would undermine the product. It is fine only as a fidelity sanity check.
- **IEEE-CIS cannot be redistributed** in a public repo or demo bundle because of the competition rules.
- **PaySim's balance leak** means a model can "explain" fraud through an accounting artefact. That makes it a good **negative example** for "confirmed driver ≠ true cause", consistent with Spashta's red line.
- **For UPI or mule scenarios, extend the team's own labelled synthetic generator** with planted patterns, as the credit fixtures do (M3 and M5). Candidate patterns come from MuleHunter's published examples: a dormant account suddenly active, and many credits followed by one large debit. Validate velocity and multi-account signals explicitly, given the generator-fidelity warning.

### Gaps
- The ULB, Sparkov and PaySim licences were not confirmed on the Kaggle pages themselves; they come from third-party benchmark tables.
- The Elliptic and Elliptic++ sizes and licences, and the MoMTSim size and licence, were not retrieved.
- No public labelled **account takeover** login or session dataset was identified, other than the scenarios in MoMTSim.
- No public Indian mule-account dataset exists as far as I found. The full list of MuleHunter's 19 patterns is not public in the sources found.
