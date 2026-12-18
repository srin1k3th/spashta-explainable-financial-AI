# Competitors and gaps: credit-decision explanation and consumer recourse (2024–2026)

Researched 17 Dec 2026 with 15 web searches. Prose only. Search snippets only, no full page reads, so treat every line as "as seen in search results". **[VC]** marks a vendor claim that is not independently verified. **[UNVERIFIED]** marks something we could not confirm.

## 1. Lender-side XAI (what ships)

- **Temenos (XAI, AI Studio, Loan Origination).** A patented XAI platform is embedded in Temenos Infinity and lending, with "explainable" decisions for retail, SME, corporate, mortgage and BNPL lending. AI Studio is pitched as a platform to build, govern, deploy and monitor models. Zest AI decisioning is integrated into Temenos Loan Origination. Named users are Rawbank and Atradius. Claimed results: "more than 20% reduction in default rate, 15% fewer good rejections" **[VC]**. Its explanations face the lender's underwriter, not the applicant.
  URLs: https://www.temenos.com/innovation/ai/ai-studio/ ; https://temenos.com/wp-content/uploads/2024/12/Temenos-XAI-for-Business-and-Corporate-Banking-002.pdf ; https://www.businesswire.com/news/home/20200422005802/en
- **FICO.** It ships an xAI Toolkit in FICO Platform Analytics Workbench (tree ensembles and neural nets), long-standing score reason codes at execution time, and Falcon "Reason Reporter" for fraud. FICO's own study found only 11% agreement on the top-3 reason codes between its method and LIME **[VC, but a useful admission of disagreement]**. I found nothing on Decision Optimizer reason codes **[UNVERIFIED]**.
  URLs: https://devcloud.fico.com/en/latest-thinking/white-paper/xai-toolkit-practical-explainable-machine-learning ; https://www.fico.com/en/blogs/analytics-optimization/explainable-ai-fraud-detection
- **Zest AI.** Shapley-based adverse-action reasons for ML underwriting. Its 2025 white paper "Model explainability re-explained" claims the method is "theoretically and empirically sound" **[VC]** and argues against loose post-hoc methods. It has a blog response to CFPB 2022-03.
  URLs: https://www.zest.ai/wp-content/uploads/2025/08/Modelexplainability_reexplained.pdf ; https://www.zest.ai/learn/resources/cfpb-circular-2022-03/
- **Upstart.** SHAP-generated adverse-action reasons with "directional information", for example "lack of information about recent inquiries". It had a CFPB no-action letter. I found no "what would change" counterfactual in its notices.
  URL: https://upstart.com/lenders/regulatory-compliance/adverse-action-notices
- **Experian / Equifax / TransUnion CIBIL.** Experian publishes ML-explainability guidance and says reason codes are needed per declined applicant. Equifax markets NeuroDecision Technology as "xAI" **[VC]**. TransUnion CIBIL has score reason codes in its guide and the Enhanced CreditVision Score, but I found no applicant-facing ML explainability product **[UNVERIFIED]**.
  URLs: https://www.experian.com/blogs/global-insights/balancing-ai-opportunity-with-explainability-in-credit-risk-management/ ; https://www.transunioncibil.com/product/credit-scores
- **AryaXAI (Arya.ai, an Aurionpro company), launched Dec 2024.** An XAI and alignment platform: SHAP, LIME, SmoothGrad and Integrated Gradients, feature-level attributions, audit trails. Aurionpro separately sells Integro lending and Cred AI (Feb 2026, underwriting context). I found no confirmed bank deployment of AryaXAI for credit **[VC / UNVERIFIED]**. **It is the closest Indian competitor on "explain any model".**
  URLs: https://news.siliconindia.com/technology/aurionpro\s-aryaai-unveils-aryaxai-to-enhance-ai-transparency-and-safety-nid-233456-cid-2.html ; https://analyticsindiamag.com/ai-origins-evolution/this-indian-startup-is-making-black-box-ai-models-spill-the-beans/
- **Fiddler AI, H2O.ai.** General model monitoring and explainability (Shapley-based). Both were evaluated in FinRegLab's 2023 study of seven diagnostic vendors for credit underwriting, alongside Zest, Arthur, Solas, Stratyfy and Relational AI.
  URL: https://finreglab.org/wp-content/uploads/2023/12/FinRegLab_2023-12-07_Research-Report_Explainability-and-Fairness-in-Machine-Learning-for-Credit-Underwriting_Policy-Analysis.pdf
- **Lentra, Perfios, FinBox (Indian lending tech).** AI decisioning and underwriting SaaS for banks and NBFCs. Perfios CAM AI (Aug 2025) automates credit memos: "85% faster" **[VC]**. Explainability is listed as a buyer criterion (FinBox guides), but I found no public per-decision explanation docs for Lentra or Perfios **[UNVERIFIED]**.
  URLs: https://research.finbox.in/blog/best-ai-underwriting-software-nbfcs-india/ ; https://fintech.global/?p=211220

**Takeaway:** attribution-based reason codes for lenders are a crowded, mature category. Everyone uses Shapley or SHAP variants.

## 2. Consumer-side (India and abroad)

- **CIBIL's own dispute flow.** Online and free. The consumer picks a report section, explains the error and attaches proof. The lender verifies, with a target of about 30 days; the report is then updated and the score refreshed. It covers only data already in the report. It does not say which error mattered to any particular denial.
  URL: https://www.cibil.com/consumer-dispute-resolution
- **OneScore, Paisabazaar, BankBazaar, Paytm, CreditMantri.** Free score and report, score simulators, generic articles on "why loans get rejected", and dispute-help guides. OneScore advertises error-fixing help and a score simulator **[VC]**. Paisabazaar tells users to "identify the reason" themselves. No app tells a rejected applicant the lender's actual reason, or which report error would flip that lender's decision. Simulators model the bureau score, not the lender model. I found nothing CRED-specific **[UNVERIFIED]**.
- **Business Today (May 2026): "30% of Indians face loan rejection without knowing why"** **[secondary statistic, UNVERIFIED]**: https://www.businesstoday.in/personal-finance/banking/story/30-indians-face-loan-rejection-without-knowing-why-can-ai-solve-this-credit-awareness-gap-531823-2026-05-17
- **Credit Karma (US).** Direct Dispute for TransUnion inside the app (redirects for Equifax), and a VantageScore-based simulator that gives approximate score ranges. It is still score-centric and not tied to the lender's decision.
  URL: https://www.creditkarma.com/advice/i/credit-karma-direct-dispute

**Takeaway:** dispute flows and score simulators exist. Linking a *specific* denial to *which* data error mattered for *that* lender's model is absent from everything we found.

## 3. Recourse and counterfactual tools

- **DiCE (Microsoft).** Open source, evaluated on German Credit and Lending Club. Microsoft marks the project concluded and archival.
  URL: https://www.microsoft.com/en-us/research/project/dice/overview/
- **CARLA.** A research benchmarking library for recourse methods, not a deployment tool.
- **Research flags.** Counterfactuals can be manipulated (arXiv 2106.02666), and recourse cost can differ across groups.
- **Production.** I found no documented production use of DiCE or CARLA in lending, and no lender or vendor notice saying "change X to get approved". Banks typically give at most one example.

**Takeaway:** "tested fix" is an open product space, but it is not a novel *method*. Don't claim to have invented counterfactuals.

## 4. Weak spots flagged, and how vendors respond

- **CFPB Circular 2022-03.** Complex models don't excuse vague reasons; checklist reasons that don't reflect the real drivers are non-compliant. **It was withdrawn in May 2025 (90 FR 20084, per NCLC) [verify].**
  URL: https://www.consumerfinance.gov/compliance/circulars/circular-2022-03-adverse-action-notification-requirements-in-connection-with-credit-decisions-based-on-complex-algorithms/
- **Krishna et al. 2022, "The Disagreement Problem" (TMLR).** Post-hoc methods often disagree, and practitioners resolve this ad hoc. https://arxiv.org/abs/2202.01602
- **Slack et al. 2020, "Fooling LIME and SHAP" (AIES).** A scaffolded biased model hides from perturbation-based explainers. https://arxiv.org/abs/1911.02508
- **Rudin 2019 (Nature Machine Intelligence).** Use interpretable models for high stakes; post-hoc explanations can mislead. https://www.nature.com/articles/s42256-019-0048-x
- **Vendor responses.** Zest asserts its Shapley method is sound and that others are "post hoc" **[VC]**. Upstart adds direction to reasons. FICO points to constrained or interpretable ML and its own reason reporter. Equifax promotes a monotone-constrained neural net. **None of these vendors publicly ships a per-reason *verification* test (does deleting the reason actually move the score?), or shows when its explanations fail.**
- **India.** RBI FREE-AI committee report (Aug 2025) is advisory: "Understandable by Design", consumer protection extended to AI. Digital Lending Directions 2025 cover creditworthiness inputs and the Key Facts Statement. A written rejection reason appears in a *draft* direction for all-India financial institutions (AIFIs); I could not confirm one for banks or NBFCs **[UNVERIFIED; legal claims stay "unverified"]**.
  URLs: https://rbi.org.in/Scripts/PublicationReportDetails.aspx?ID=1306 ; https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12848

## 5. Gaps that are real and demo-able in 24h (ranked)

1. **Explanations that test themselves ("Confirmed driver" or greyed).** The disagreement problem, Slack's attack and FICO's 11% top-3 overlap all show that reasons are unstable, yet no vendor we found shows a per-reason pass/fail test to the applicant or the auditor. On synthetic data with fixture models this is a cheap, visible differentiator, and it lets us show our own misses.
2. **Error-to-decision linking.** CIBIL, OneScore and Credit Karma handle disputes, but none ranks which report error *matters for this denial* by re-scoring the lender's model. This is demo-able with the Meena persona: stale late payment, re-score, flip.
3. **Tested recourse for the applicant in Tamil/English.** DiCE and CARLA are research-only, and Upstart and Zest notices carry no "what would change" line. A tested fix plus a correct-and-re-decide path, in plain Tamil, is unclaimed in India per our searches.
4. **Proxy-bias screen per denial.** Vendors do portfolio-level fair-lending analysis (FinRegLab); a per-decision flip test is rarer. Present it as a screen and never as proof.
5. **One-tap grievance with a hash-chained record.** It is low novelty but closes the loop that dispute apps leave open, and it is useful for the RBI FREE-AI auditability narrative. Keep its legal status "unverified".

## 6. Gaps we should NOT claim

- "First explainable AI for credit." Temenos, FICO, Zest, Upstart, AryaXAI, Equifax, Fiddler and H2O all ship this.
- "First Shapley or SHAP reason codes", or "model-agnostic explanation". Zest, Upstart and AryaXAI already do it.
- "First credit dispute tool" or "first score simulator". CIBIL, Credit Karma, OneScore and Bajaj all have them.
- "Invented counterfactual recourse". DiCE, CARLA and a large literature exist; claim only "tested, applicant-facing".
- "Regulators require this explanation in India." Unverified; the AIFI clause is a draft and FREE-AI is advisory. CFPB 2022-03 is withdrawn, so cite it only as a historical signal.
- "Robust to manipulation." We don't defeat Slack-style scaffolding in general; at most our fixture-based blind test caught *one* planted defect.
- Any integration, pilot or partner with the vendors above (red line).
