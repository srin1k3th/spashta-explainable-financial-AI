# Similar challenges, competitions and hackathons on explainable / transparent AI for financial decisions

Scope: what was asked, what data was used, who won and why, and what judges rewarded. Researched 17 Dec 2026. Several organiser sites (fico.gcs-web.com, qz.com, financialservices.gov.in, globalfintechfest.com, aix360.res.ibm.com) refused automated fetches (403 or certificate errors). Facts from those sites come only from search-result snippets and are marked **[snippet only]**.

## 1. FICO Explainable Machine Learning (xML) Challenge, 2017-2018

### Takeaway
FICO asked for a black-box model plus explanations on its public HELOC data. The judging tested whether humans could *predict the model's output from the explanation alone, and how fast*. That is why IBM's tiny rule set (2 rules of 3 conditions each) took first place despite low AUC. Duke's fully transparent two-layer additive model, with a dashboard, matched black-box accuracy and was ranked first by FICO's own criteria (FICO Recognition Award). NYU came second.

### Cited Findings
- **Announcement and partners:** FICO announced the challenge on 7 Dec 2017 with Google, UC Berkeley, Oxford, Imperial College London, MIT and UC Irvine. **[snippet only]** — [Quartz](https://qz.com/1150883/fico-is-running-a-competition-with-google-to-fix-how-credit-is-granted)
- **Task:** produce a risk score for the probability that a HELOC holder fails to make a payment over 24 months. **[snippet only]** — [Quartz](https://qz.com/1150883/fico-is-running-a-competition-with-google-to-fix-how-credit-is-granted)
- **What the instructions asked for:** build a black-box model and an explanatory local model. A globally interpretable model was *not* expected; Duke built one anyway. — [Chen, Rudin et al., "A Holistic Approach to Interpretability in Financial Lending" (arXiv 2106.02605)](https://ar5iv.labs.arxiv.org/html/2106.02605)
- **Data (FICO HELOC):**
  - About 10,000 rows and 23 features; the target is whether a consumer was 90+ days past due at least once in 24 months; roughly half the population defaults. — [arXiv 2106.02605](https://ar5iv.labs.arxiv.org/html/2106.02605)
  - Another account gives 10,459 rows (9,871 unique), 48% "Good" / 52% "Bad", with missing values coded as negative integers. — [XAI Stories, ch. 7 (Biecek et al.)](https://pbiecek.github.io/xai_stories/heloc-credits.html)
- **How the organisers judged:**
  - Judging focused mainly on how easy the explanations were to use.
  - Judges got partial explanations for four observations and had to predict the black box's outputs.
  - They could not use visualisation tools, and could not check whether the local explanations were faithful to the global model. — [arXiv 2106.02605](https://ar5iv.labs.arxiv.org/html/2106.02605)
- **Scoring formula:** a linear combination of the data scientists' prediction accuracy (70% weight) and time taken (30%). **[snippet only; from a secondary paper citing FICO's presentation; treat as less authoritative]** — [FICO press release](https://fico.gcs-web.com/news-releases/news-release-details/fico-announces-winners-inaugural-xml-challenge); [Zhang et al. 2023, JFDS](https://www.math.pku.edu.cn/teachers/ZhangRuixun/paper/2023_JFDS_xML.pdf)
- **Winners:**
  - **First place: IBM Research** (Sanjeeb Dash, Oktay Günlük, Dennis Wei). **[snippet only]** — [FICO press release](https://fico.gcs-web.com/news-releases/news-release-details/fico-announces-winners-inaugural-xml-challenge)
  - **Second place: NYU** (undergraduates Steffen Holter and Oscar Gomez, supervised by Enrico Bertini). The field was "mainly professional groups, high-profile industry-affiliated labs, and doctoral candidates". — [NYU Tandon news, 14 Feb 2019](https://engineering.nyu.edu/news/summer-undergraduate-research-students-score-big-fico-challenge)
  - **FICO Recognition Award: Duke** (Chaofan Chen, Kangcheng Lin, Cynthia Rudin, Yaron Shaposhnik, Sijia Wang, Tong Wang), worth $3,000, for "going above and beyond expectations with a fully transparent global model and a user-friendly dashboard". **[snippet only]** — [FICO press release](https://fico.gcs-web.com/news-releases/news-release-details/fico-announces-winners-inaugural-xml-challenge)
- **IBM's entry:** Boolean Decision Rules via Column Generation (BRCG). Column generation searches over the exponential space of possible clauses. The FICO challenge data was one of its 16 test datasets. — [IBM Research publication page](https://research.ibm.com/publications/boolean-decision-rules-via-column-generation); [arXiv 1805.09901](https://ar5iv.labs.arxiv.org/html/1805.09901)
- **Why IBM placed first:** its submission (in AI Explainability 360) took first place for the highest score in the empirical evaluation; the model had only two rules of three conditions each, at about 72% accuracy. **[snippet only; from IBM's own "AIX360: Impact and Design" paper, which could not be read in full]** — [arXiv 2109.12151](https://arxiv.org/pdf/2109.12151)
- **Duke's model:**
  - A two-layer additive risk model: 10 subscales built from the 23 features.
  - Monotonicity is enforced through piecewise-constant features with non-negative coefficients.
  - 10-fold cross-validation: accuracy 0.738, AUC 0.806. For comparison: XGBoost 0.732 / 0.800; a 4-layer neural net 0.727 / 0.796; Dash et al. rules 0.711 accuracy / 0.621 AUC. — [arXiv 2106.02605](https://ar5iv.labs.arxiv.org/html/2106.02605)
  - Paper: "An Interpretable Model with Globally Consistent Explanations for Credit Risk". It claims to be "as accurate as other neural networks". — [arXiv 1811.12615](https://arxiv.org/abs/1811.12615)
- **Duke's dashboard and explanations:**
  - Shows the 23 inputs, the 10 coloured subscales and the final score. Clicking a subscale reveals its calculation; red means higher risk.
  - Also shows top contributing factors, rule-based summaries and similar past cases.
  - "OptConsistentRule" produces sparse, globally consistent rules of the form "For all 700 (7.1%) people where…, the model predicts default". Each takes under 7 seconds and uses fewer than 3 features on average.
  - Case-based explanations show the top 5 past cases that satisfy the same rule.
  - The paper says the entry "was ranked first by FICO's criteria, earning the FICO Recognition Prize". — [arXiv 2106.02605](https://ar5iv.labs.arxiv.org/html/2106.02605)
- **Duke's critique of post-hoc explanations:** they can contradict each other even on the same model (example: a credit-score notice praising low utilisation alongside a "thin file" warning), and they may not reflect the model's real calculation. The paper cites work showing LIME and SHAP can mislead. — [arXiv 2106.02605](https://ar5iv.labs.arxiv.org/html/2106.02605)
- **SHAP on HELOC in practice (a student case study):**
  - SHAP force plots showed each client's drivers.
  - SHAP-based "what-if" advice worked poorly: changing a feature sometimes had no effect, and correlated features were hard to isolate.
  - The authors excluded ExternalRiskEstimate from the explanation model because it dominated the others and is not actionable for the client.
  - For a client with no usable data, the only guidance possible was "provide more proof of credit history". — [XAI Stories, ch. 7](https://pbiecek.github.io/xai_stories/heloc-credits.html)

### Inferences
- The judging rewarded **human simulatability**: can a person predict the decision from the explanation, quickly? It did not reward AUC. A 2-rule model with AUC 0.62 beat models with AUC 0.80 on the main criterion. Judges reward explanations a person can *use*, not ones that are merely complete.
- FICO's separate recognition of Duke shows a second track judges value: **a global model that is faithful by construction, plus a usable dashboard, plus case-based evidence ("people like you")**. Spashta's near-cut-off reference applicants and its Confirmed-driver test (checking that a stated reason really moves the model) answer Duke's faithfulness critique directly, and should be pitched that way.
- Lesson: drop non-actionable dominant features from customer-facing advice, and don't treat SHAP values as recourse. This matches Spashta's sensitive-field and "one tested fix" rules.

### Gaps
- FICO's official press-release text and the official scoring rubric could not be fetched (403). The 70/30 weighting is secondary.
- The exact date of the results announcement (reportedly around NeurIPS, December 2018) was not verified.
- The number of entries is not known.
- What NYU built is not described in the NYU article (likely a visual-analytics tool, given Bertini's lab, but unverified).

## 2. Indian hackathons: SIH, RBI HaRBInger, NPCI, PSB Hackathon Series / GFF

### Takeaway
Indian regulator- and bank-run hackathons focus heavily on **fraud: real-time detection, mule accounts, UPI**, rather than on credit explainability. Winners are mostly startups and companies with deployable products: a consumer alert-and-feedback loop, cross-bank mule tagging, multilingual explainable alerts. No official SIH problem statement specifically on explainable credit was found. Explainability shows up as a supporting feature ("XAI outputs as part of the compliance story"), not as the headline.

### Cited Findings
- **RBI HaRBInger 2024 (third edition):**
  - Themes: "Zero Financial Frauds" and "Being Divyang Friendly". Finale on 4 Jan 2025 in Bengaluru; results press release on 7 Jan 2025. — [RBI press release](https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=59465)
  - **Problem 1, "Real-time prediction, detection and prevention of fraud using alternate data, including publicly available information":** won by FPL Technologies (OneCard) with "OneRadar". It is a consumer app that alerts customers and collects their feedback, a decision model that uses those signals, and an expert platform where humans review the feedback to improve the model. — [RBI press release](https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=59465)
  - **Problem 2, CBDC transaction anonymity:** won by Xaults, using stealth addresses and zero-knowledge proofs. — [RBI press release](https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=59465)
  - **Problem 3, identifying mule bank accounts and wallets (joint winners):**
    - Epifi (Fi) with "Satark": a digital footprint per account from financial, non-financial, device and external data, with several AI models flagging mules in real time.
    - NapID Cybersec with "Tager AI": "Loop Tagging" tracks funds across banks, detects mules and secures funds for recovery. — [RBI press release](https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=59465)
  - **Prize:** reported as ₹40 lakh per problem statement. **[snippet only; secondary news; not in the RBI release text read]** — [Inc42](https://inc42.com/buzz/rbi-kicks-off-global-hackathon-to-build-tech-tools-to-curb-financial-frauds/amp)
  - Other official pages: [HaRBInger 2024 page](https://fintech.rbi.org.in/FT_HaRBInger_2024.aspx); [launch release](https://website.rbi.org.in/web/rbi/-/press-releases/reserve-bank-of-india-launches-its-third-global-hackathon-harbinger-2024)
- **PSB Hackathon Series 2025** (Department of Financial Services with the Indian Banks' Association and 12 public-sector banks; showcased at Global Fintech Fest 2025):
  - Prizes per challenge: ₹5 lakh / ₹3 lakh / ₹2 lakh. **[snippet only]** — [DFS PSB hackathon page](https://financialservices.gov.in/beta/en/psb-hackathon); [GFF PSB hackathon page](https://2025.globalfintechfest.com/gff-hackathons/psb-hackathon)
  - **Central Bank of India challenge** (AI fraud detection for UPI and digital payments): won by VNITx (VNIT Nagpur) with "FraudLens". It is modular, so it plugs into existing banking apps; it detects vishing, account takeover and fake SMS; it supports multiple Indian languages; and it gives explainable AI outputs as part of its compliance pitch. **[snippet only]** — [DFS: Central Bank of India PDF](https://financialservices.gov.in/beta/sites/default/files/2025-10/Central-Bank-of-India.pdf)
  - **Union Bank of India challenge:** AI-driven credit for borrowers with no credit history, because "many individual persons and MSMEs in India do not have credit history". **[snippet only]** — [DFS: Union Bank of India PDF](https://financialservices.gov.in/beta/sites/default/files/2025-10/Union-Bank-of-India.pdf)
  - **UCO Bank FinTech & Cybersecurity Hackathon 2025:** digital fraud detection; 19 teams registered and 11 reached the final. **[snippet only]** — [DFS: UCO Bank PDF](https://financialservices.gov.in/beta/sites/default/files/2025-10/UCO-Bank.pdf)
  - **SBI with IIT Guwahati ("Finnovation 2025"):** part of the same series. — [PSU Connect](https://www.psuconnect.in/bank-news/sbi-and-iit-guwahati-conclude-psb-hackathon-series-2025-finnovation)
- **NPCI:** the main global hackathon found was the PayAuth Challenge (2021), on alternative UPI authentication; biometrics firm Tech5 won. It was not about fraud explainability. — [NPCI press release](https://www.npci.org.in/PDF/npci/press-releases/2021/NPCI-announces-Tech5-as-the-winner-of-the-PayAuth-Challenge-for-developing-an-alternative-solution-for-authorising-UPI-payments.pdf)
- **Other Indian events:**
  - LenDenClub ran an AI hackathon (powered by AWS) on alternative scoring models for underserved borrowers. — [ThePrint/ANI](https://theprint.in/ani-press-releases/lendenclub-hosts-ai-hackathon-powered-by-aws-to-develop-alternative-scoring-models-and-close-credit-gap-for-the-underserved/2655564)
  - EY Techathon had BFSI problem statements. — [EY Techathon 6.0](https://www.ey.com/en_in/techathon-6/problem-statement-2-bfsi)
  - Neither page showed explainability-specific winners.

### Inferences
- In India, "Zero Financial Frauds" and mule accounts are the regulator's stated priority. A fraud flow that **explains to the customer and learns from their feedback** mirrors the shape of the RBI-winning OneRadar (customer alert, feedback, human review). Spashta's "This was me / This wasn't me" plus the analyst console has the same structure and could be framed that way, without claiming any RBI link.
- Multilingual output plus XAI was a differentiator in a winning PSB entry (FraudLens). Spashta's EN/TA copy matches this.
- Credit explainability for borrowers is largely **unaddressed** in Indian hackathon winners found. That makes it a gap Spashta can claim, but judges may need the regulatory hook spelled out. (The RBI guidance itself is out of scope for this note; another researcher may cover it.)

### Gaps
- No official Smart India Hackathon problem statement on explainable credit, loans or fraud was found; the SIH portal was not searched directly. A Scribd document on "AI-powered CIBIL score for MSMEs with an XAI module" could not be tied to SIH.
- No sourced details were found on HaRBInger 2021 or 2023 themes and winners.
- Nothing was found on SEBI or IFSCA hackathons.
- The PSB Hackathon PDFs could not be fetched (certificate errors), so those details are snippet-level.

## 3. International XAI / consumer-credit sprints and competitions (CFPB, FCA, MAS, BIS, Kaggle)

### Takeaway
The closest analogue to Spashta is the **CFPB Tech Sprint on electronic adverse-action notices (Oct 2020)**. Its judges rewarded notices that weigh each reason, say what to change, point to alternatives, and link to the credit report with correction guidance. The **FCA Financial Inclusion TechSprint (2024)** rewarded post-decline "why, and what next" tools. Regulator sprints supply synthetic or survey data and judge on impact, creativity and market readiness. Kaggle credit competitions reward accuracy and, more recently, stability over time; they do not reward explanation.

### Cited Findings
- **CFPB Tech Sprint, "Electronic Disclosures of Adverse Action Notices"** (5-9 Oct 2020, virtual):
  - Task: "develop innovative electronic ways to notify consumers of, and inform them about, adverse credit actions".
  - Size: more than 75 participants from more than 29 organisations, in 13 teams.
  - Judging criteria: Creativity/Innovation; Effectiveness/Impact (value to several stakeholders); Market readiness (time to market or adoption).
  - Winners: Affirm "Lighthouse" (Creativity); "The Explanators" (Effectiveness/Impact); "Team ECOA" (Market readiness).
  - Ideas showcased:
    - notices showing how much each denial reason contributed, what the applicant could change, and other credit options;
    - links to credit reports and guidance on requesting corrections;
    - financial-literacy content;
    - chatbots, custom videos and mobile-first layouts;
    - an interactive "approval simulator" showing which actions would most likely lead to approval;
    - methods for finding principal reasons in AI/ML models.
  - CFPB's stated lessons: consumers benefit from relative weights, how to change the outcome, and alternatives; notices can educate; presentation matters. — [CFPB Tech Sprint page](https://www.consumerfinance.gov/rules-policy/competition-innovation/cfpb-tech-sprints/electronic-disclosures-tech-sprint/)
- **FCA Financial Inclusion TechSprint** (with FinTech Scotland):
  - Launched 7 Mar 2024; Demo Day 30 May 2024 in Glasgow with about 250 attendees; 3 months; 12 teams.
  - Data: FCA Financial Lives 2022 survey plus synthetic data from the FCA Digital Sandbox.
  - Problem statements: (1) raise acceptance for everyday products; (2) better outcomes after a decline; (3) excluded groups.
  - Winners:
    - NestEgg: Open Banking plus bureau data matches borrowers to lenders likely to accept them; its decision engine "explains rejection reasons and gives borrowers specific tips".
    - MoneyLine with Inbest: a post-rejection portal with tailored, bite-sized options, filtered to avoid overwhelming the customer.
    - Vouchsafe: identity vouching by a trusted referee.
    - People's Choice, Ask Silver: a WhatsApp scam checker.
  - Also showcased: Zühlke's synthetic-data bias testing; Poli's AI simplification of terms and conditions.
  - The page reports no quantitative outcomes. — [FCA page](https://www.fca.org.uk/firms/techsprints/financial-inclusion-techsprint)
- **FCA Synthetic Data AML Solution Sprint (SAMLS):**
  - Teams test AI transaction monitoring on FCA-provided synthetic AML data, and assess how synthetic data affects "effectiveness, efficiency and explainability".
  - The data was built with the Alan Turing Institute, Plenitude and Napier AI from real UK retail-banking data, with synthetic laundering scenarios added.
  - Runs 13 May to 8 July 2026. — [FCA research note](https://www.fca.org.uk/publications/research-notes/research-note-synthetic-data-anti-money-laundering-project-report); [FCA TechSprints](https://www.fca.org.uk/firms/innovation/techsprints)
- **MAS Veritas (Singapore), the FEAT principles:**
  - A fairness methodology for credit risk scoring (UOB with Element AI) and a Transparency Assessment Methodology (Standard Chartered, HSBC, Truera), applied to credit scoring and customer marketing.
  - Open-source code was published; the Veritas Toolkit v1 came out in Feb 2022.
  - MAS's example: a credit model without fairness checks "may unfairly grant fewer loans to females compared to males even when female applicants' credit scores are better". — [MAS Veritas](https://www.mas.gov.sg/schemes-and-initiatives/veritas); [MAS 2022 release](https://www.mas.gov.sg/news/media-releases/2022/mas-led-industry-consortium-publishes-assessment-methodologies-for-responsible-use-of-ai-by-financial-institutions)
- **MAS Global FinTech Hackcelerator 2026:** Indian firm FinBox won the GXS Bank challenge, "Adaptive Risk Modelling Systems", with a platform that scores credit and fraud risk in a single decision. There were 195 applications from 52 jurisdictions; the prize was SGD 80,000. **[secondary news]** — [Outlook Business](https://www.outlookbusiness.com/spotlight/news-wire/finbox-wins-the-monetary-authority-of-singapores-global-fintech-hackcelerator-2026); [MAS Hackcelerator 2025 annex](https://www.mas.gov.sg/-/media/mas-media-library/news/media-releases/2025/annex-a---about-global-fintech-hackcelerator-2025.pdf)
- **BIS G20 TechSprint:**
  - Six editions (2020-2025); 3 problem statements each.
  - 2023 was co-run with the RBI; 2025 (with SARB) was on "trust and integrity in scalable and open finance".
  - No explainability-specific winner was confirmed. — [BIS G20 TechSprint 2025](https://www.bis.org/hub/2025_g20_techsprint.htm); [BIS/RBI 2023 winners](https://www.bis.org/press/p230904.htm); [Retrospective report](https://www.bis.org/publications/g20-techsprint-retrospective-report)
- **Kaggle Home Credit Default Risk (2018):**
  - About 7,198 teams; first prize reported as $35,000 (secondary).
  - Top solutions stacked many gradient-boosted models with heavy feature engineering.
  - deepsense.ai finished 5th, about 0.1 percentage point behind the leader, and cited a "TARGET_NEIGHBORS_500_MEAN" feature (mean default rate of the 500 nearest neighbours) inspired by the winner's write-up. — [deepsense.ai](https://deepsense.ai/wait-so-loans-need-to-be-repaid-the-home-credit-risk-prediction-competition-on-kaggle/); [NoxMoon repo (17th of 7,198, best solo)](https://github.com/NoxMoon/home-credit-default-risk)
- **Kaggle Home Credit "Credit Risk Model Stability" (2024):** a custom metric rewarded a high mean Gini that *stays stable across time periods*. Student reports found LightGBM the most stable. **[secondary]** — [Erdős Institute project](https://www.erdosinstitute.org/project-database/spring-2024/home-credit---credit-risk-model-stability-iii); [clist listing](https://clist.by/account/daniilor/resource/kaggle.com/)

### Inferences
- Spashta's loan flow lines up almost exactly with the CFPB sprint's showcased features: weighted reasons, a tested fix (≈ "approval simulator"), a correction packet (≈ "links to credit report and guidance on corrections"), and alternatives via the Recommendations flow. The CFPB three-criterion rubric (creativity, impact, market readiness) is a reasonable proxy for how fintech judges score.
- The FCA winners show that **post-decline "what next" beats "why" alone**. Both explainability winners combined a reason with specific tips or options.
- Regulator sprints legitimise **synthetic data** (FCA Digital Sandbox, FCA SAMLS). Spashta's "synthetic applicant" labelling fits that norm.
- The Kaggle stability metric shows judges in credit care about **consistency across reruns and time**. Spashta's fixed seeds and the planted stability measures in its SHAP/LIME benchmark speak to this.
- The "500 nearest neighbours" feature in a top Kaggle solution is a cousin of Spashta's near-cut-off reference applicants: neighbour-based reasoning is both predictive and explainable.

### Gaps
- No Devpost hackathon winner specifically on explainable credit or adverse-action notices was found. Hackquest and AWS Builder projects (CredVeda AI, SecureX Score, CreditChain AI) show no confirmed placements.
- The Home Credit 2018 first-place team and the 2024 stability-competition winners were not confirmed from primary Kaggle pages.
- Give Me Some Credit was not researched.
- Bank of England-specific AI challenges were not found.
- The UK FCA's 2019-2020 TechSprints on AI explainability were not confirmed.

## 4. Notable student and open projects that demo explainable credit decisions well

### Takeaway
The demos that impressed combine three things: (a) faithful explanations, (b) explanations tailored to each audience (customer vs officer vs data scientist), and (c) evidence from similar cases. IBM's AIX360 credit-approval demo, built on the FICO data, is the canonical example of the audience split. Duke's dashboard is the canonical example of transparency by construction.

### Cited Findings
- **IBM AI Explainability 360:** the FICO challenge entry was released inside the AIX360 toolkit, and the toolkit's demo uses the HELOC credit-approval data. **[snippet only; the demo site's certificate failed]** — [arXiv 2109.12151](https://arxiv.org/pdf/2109.12151); [AIX360 demo](https://aix360.factsheets.vpc.res.ibm.com/data)
- **Duke's online dashboard:** subscale drill-down, colour-coded risk, globally consistent rules with population coverage ("For all 700 (7.1%) people where…"), and the top-5 most similar past cases. — [arXiv 2106.02605](https://ar5iv.labs.arxiv.org/html/2106.02605)
- **Duke Data Science capstone "Explainable Financial Decisions"** exists as a follow-on student project (details not read). — [Duke capstone](https://datascience.duke.edu/capstones/explainable-financial-decisions/)
- **CFPB sprint:** the "approval simulator" idea showed which actions would most likely flip a denial. — [CFPB](https://www.consumerfinance.gov/rules-policy/competition-innovation/cfpb-tech-sprints/electronic-disclosures-tech-sprint/)
- **Counterfactual work on HELOC** ("Efficient Search for Diverse Coherent Explanations", arXiv 1901.04909) was surfaced in the FICO-challenge literature (not read in detail). — [arXiv 1901.04909](https://arxiv.org/pdf/1901.04909)

### Inferences
- **Explanations per audience** (applicant ranges vs officer exact values) and **case-based evidence** are proven crowd-pleasers. Spashta already has both. Its differentiator against these demos is *testing* each reason (Confirmed-driver) and *detecting data errors* (correction packet). Neither AIX360 nor Duke did either.

### Gaps
- The persona-to-method mapping in the AIX360 demo was not verified from the live demo (fetch failed); from memory, the data scientist gets BRCG, the loan officer ProtoDash, and the customer CEM, but treat this as unverified.
- No public "adverse action notice generator" student project with judged results was found.

## 5. Patterns: what judges reward vs common failure modes

### Takeaway
Across FICO, CFPB, FCA and RBI, judges rewarded:
- explanations a non-expert can act on quickly (simulatability, time);
- a concrete consumer benefit after the decision (what to change, alternatives, corrections);
- market or deployment readiness and integration into existing bank systems;
- a closed loop with human review.

They did not reward raw accuracy alone, or attribution plots that can't be acted on.

### Cited Findings
- FICO's organisers scored whether judges could predict model outputs from explanations, and how fast (70/30, secondary source). IBM's 2-rule model won despite a lower AUC (0.621) than Duke's (0.806). — [arXiv 2106.02605](https://ar5iv.labs.arxiv.org/html/2106.02605); [FICO release](https://fico.gcs-web.com/news-releases/news-release-details/fico-announces-winners-inaugural-xml-challenge) **[snippet only]**
- FICO separately recognised Duke for a fully transparent model plus a "user-friendly dashboard". **[snippet only]** — [FICO release](https://fico.gcs-web.com/news-releases/news-release-details/fico-announces-winners-inaugural-xml-challenge)
- The CFPB criteria were creativity, effectiveness/impact for several stakeholders, and market readiness. — [CFPB](https://www.consumerfinance.gov/rules-policy/competition-innovation/cfpb-tech-sprints/electronic-disclosures-tech-sprint/)
- FCA winners paired a decline reason with "specific tips" or "bite-sized options… filtered to avoid overwhelming customers". — [FCA](https://www.fca.org.uk/firms/techsprints/financial-inclusion-techsprint)
- RBI's fraud winner had a consumer-feedback loop with human expert review. The PSB winner stressed modular integration into existing bank apps, Indian languages and XAI outputs. — [RBI](https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=59465); [DFS Central Bank PDF](https://financialservices.gov.in/beta/sites/default/files/2025-10/Central-Bank-of-India.pdf) **[snippet only]**
- **Failure modes documented:**
  - post-hoc explanations that contradict each other or are unfaithful — [arXiv 2106.02605](https://ar5iv.labs.arxiv.org/html/2106.02605);
  - SHAP "what-if" advice that doesn't move the score, and non-actionable dominant features — [XAI Stories](https://pbiecek.github.io/xai_stories/heloc-credits.html);
  - a customer with no usable data gets no useful explanation — [XAI Stories](https://pbiecek.github.io/xai_stories/heloc-credits.html).

### Inferences
- Pitch-level advice for Spashta:
  - lead with the **customer's next action** (fix, correction packet, cheaper offer), not with attribution charts;
  - show a **simulatability moment**: a judge reads the reasons and can predict the outcome;
  - show **faithfulness evidence**: the Confirmed-driver deletion test answers Duke's critique;
  - show **deployability**: offline, counted model calls, hash-linked record;
  - state **honest limits** (synthetic data; draft packet).
- Likely negatives (inferred, not sourced as judge statements):
  - SHAP force plots or dashboards shown to lay users;
  - LLM-generated reasons with no faithfulness check;
  - claiming accuracy gains on synthetic data;
  - implied bank or regulator partnerships. (Spashta's red lines already forbid claimed integrations.)
- "Farida: no error found" fits the FCA, CFPB and Duke emphasis on honesty: showing a case where the tool says "nothing to fix" adds credibility.

### Gaps
- No primary source was found in which judges of these events explicitly criticise "SHAP dashboards nobody can read" or "LLM wrappers". Those are inferred patterns, not documented judge statements.
- The BIS G20 TechSprint retrospective (25-page PDF) may contain judge lessons but was not read beyond its introduction.
