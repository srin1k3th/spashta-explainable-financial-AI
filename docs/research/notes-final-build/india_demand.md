# India demand evidence: explaining credit denials and fixing credit-data errors (2023–2026)

Compiled 17 Dec 2026 from about 12 web searches (search-result summaries, not full-text reads). Anything marked UNVERIFIED was not checked against the primary document.

## Verdict

**Strongest, best-evidenced need: credit-data errors.**
- CIBIL alone logged **22,94,855 complaints in FY2024-25**: 17,14,771 traced to lenders' data and 5,80,084 to CIBIL itself (CIBIL regulatory disclosure).
- CIC complaints to the RBI Ombudsman rose from 1,039 (FY23) to 3,847 (FY24) to 4,585 (FY25), with over 84% loan-related, such as incorrect reporting (KNN news report; UNVERIFIED against the RBI PDF).
- RBI made this a binding cost item in Oct 2023: ₹100/day compensation after 30 days (lender 21 days + CIC 9 days).
- This is real, quantified, regulated pain. Weak spot: no recent independent error-rate survey exists. The "1 in 4 reports has an error" figure is from 2013 (Credit Sudhaar, a vendor).

**Medium need: reasons for rejection.**
- Banks and AIFIs must, under a binding rule since 2007 and restated in the Nov 2025 AIFI directions, "convey in writing the main reason / reasons" for rejecting any loan, credit cards included.
- The NBFC equivalent was not confirmed in these searches (UNVERIFIED).
- The Digital Lending Directions 2025 (8 May 2025) focus on the KFS, APR and multi-lender display. I found no explicit rejection-reason clause (UNVERIFIED).
- The rule demands *a* reason, not a *tested* reason. Lenders can comply with a canned line. So demand for faithful, tested reasons is regulatory-adjacent, not mandated.

**Rising but soft need: AI explainability and model risk.**
- FREE-AI (13 Aug 2025) is a committee report, not binding. It has 7 Sutras, including "Understandable by Design", and 26 recommendations. Per secondary summaries, these include disclosing AI use to customers, a channel to contest AI decisions, and explainable, auditable credit models.
- RBI then issued a draft "Guidance on Regulatory Principles for Model Risk Management" on 24 Jun 2026, covering AI/ML and third-party models, with comments due 24 Jul 2026. It follows an Aug 2024 credit-model draft. Whether it is final is UNVERIFIED: some copies are dated 3 Dec 2026.
- This supports a lender-side and validator-side buyer, not a binding mandate today.

**Weakest or unproven: the claim that glass-box models make the tool moot.**
- Evidence on the critique's premise is thin both ways.
- Temenos markets "fully transparent XAI" credit scoring, but I found no Indian bank deployment.
- Indian commentary (Lendingkart, an interested party) says the industry is moving from logistic scorecards toward random forests and gradient boosting.
- I found no survey of model types used by Indian lenders.
- Counter-argument the team can make: even a glass-box model cannot tell whether its *input* (a bureau late payment) is wrong. That is the error-detection half, and it is the best-evidenced need. Also, FREE-AI and the MRM draft cover third-party and vendor models, where query-only access is realistic.

**Applicant-side need is evidenced but anecdotal.**
- A May 2026 Business Today report says about 30% of Indians faced loan or card rejection and many did not know why. The survey's sponsor and method are UNVERIFIED.
- Reuters (2021) reported AI-app rejections given without explanation.
- Most digital-lending complaints concern harassment and recovery, not rejections.

**Implication for the build:** lead with *error detection → correction path* (hard numbers, binding RBI clock and compensation). Frame tested reasons as making the existing written-reason duty faithful, and the explanation layer as FREE-AI and MRM-aligned, without claiming it is legally required.

## 1. RBI rules on reasons for rejection

- **Banks/FIs (2007 FPC circular, carried into later master circulars):** for all categories of loans, irrespective of threshold and including credit cards, convey in writing the main reason(s) for rejection. Binding. https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=3315
- **AIFI Responsible Business Conduct Directions (Nov 2025):** same wording, "within the stipulated time". https://website.rbi.org.in/documents/d/rbi/all-india-financial-institutions-responsible-business-conduct
- **NBFC Directions (28 Nov 2025):** an acknowledgement of applications is required, and the disposal time frame "preferably" indicated. I could not confirm an explicit rejection-reason clause for NBFCs (UNVERIFIED; read RBI/DOR/2025-26/362). https://rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12968
- **Digital Lending Directions 2025 (8 May 2025):** KFS, APR, LSP and multi-lender disclosure. No rejection-reason clause found (UNVERIFIED). https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12848
- **FREE-AI report (13 Aug 2025):** non-binding. Recommendations reportedly include telling customers about AI use, a mechanism to dispute AI decisions, and explainable, auditable, non-discriminatory credit models (secondary summaries). https://rbi.org.in/scripts/PublicationReportDetails.aspx?ID=1306 ; summary: https://chambers.com/articles/rbi-committee-report-on-responsible-ai-in-the-financial-sector-free-ai-framework
- **Model risk:** an Aug 2024 draft on credit model risk, then the 24 Jun 2026 draft MRM guidance (AI/ML, third-party models, independent validation, tiering). Status is UNVERIFIED. https://rbi.org.in/scripts/bs_viewcontent.aspx?Id=5240 ; https://www.rbi.org.in/SCRIPTs/BS_PressReleaseDisplay.aspx?prid=63006

## 2. Credit-report errors

- **RBI framework (circular RBI/2023-24/72, 26 Oct 2023; 6-month implementation, so live from about Apr 2024):**
  - ₹100 per calendar day if a credit-data complaint is unresolved after 30 days (lender 21 days, CIC 9 days).
  - Paid within 5 working days of resolution.
  - Escalation to the RB-IOS Ombudsman.
  - https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12554
- **CIBIL FY2024-25:** 22,94,855 complaints: 17,14,771 at credit institutions and 5,80,084 at CIBIL. Unresolved within the turnaround time: 14,261 and 31,133. Raised in the Lok Sabha by Karti Chidambaram. https://www.cibil.com/regulatory ; https://www.cibil.com/content/dam/cibil/consumer/regulatory/2024-25.pdf ; https://ianslive.in/cibil-receives-over-22-lakh-complaints-in-2024-25-58-lakh-due-to-its-errors--20250826183658
- **RBI Ombudsman FY2024-25 (released 1 Dec 2025):**
  - 13,34,244 complaints in total (+13.55%); loans and advances were 29.25%, the largest category.
  - CIC complaints: 4,585 in FY25 and 3,847 in FY24 (KNN; UNVERIFIED in the PDF).
  - https://rbi.org.in/Scripts/PublicationsView.aspx?id=23441 ; https://knnindia.co.in/news/newsdetails/sectors/rbi-ombudsman-complaints-jump-1355-in-fy25-cic-grievances-hit-3-year-high-rbi-report
- **Error-rate surveys:** only Credit Sudhaar, 2013: about 1 in 4 of 2,116 reports had an error, and a separate survey found every third report had errors. It is old and vendor-run. https://www.businesstoday.in/personal-finance/banking/story/one-in-4-credit-reports-have-an-error-credit-sudhaar-130275-2013-09-23

## 3. Models Indian lenders use

- I found no survey. Lendingkart (IndiaAI article) says traditional underwriting used expert or logistic scorecards and is moving to random forests and gradient boosting. https://indiaai.gov.in/article/abhishek-singh-on-lendingkart-strengthening-the-indian-msme-one-algorithm-at-a-time
- Global evidence on whether gradient boosting beats logistic regression is mixed.
- Temenos XAI claims "fully transparent" credit models. I found no Indian deployment. https://temenos.com/products/xai
- Adoption of explainable-by-design models in India: no evidence either way (gap).

## 4. Applicant-side behaviour

- Business Today (17 May 2026): about 30% of Indians faced a rejection, many without knowing why ("The Hidden Cost of Not Knowing"; sponsor UNVERIFIED). https://www.businesstoday.in/personal-finance/banking/story/30-indians-face-loan-rejection-without-knowing-why-can-ai-solve-this-credit-awareness-gap-531823-2026-05-17
- Reuters/Context (2021): AI loan apps rejecting applicants without explanation; concerns that alternative-data scoring excludes women. https://www.context.news/digital-rights/as-ai-based-loan-apps-boom-in-india-some-borrowers-miss-out
- In practice, applicants learn the reason by pulling their own bureau report and raising a dispute on the CIC site; the dispute is routed to the lender. https://www.business-standard.com/finance/personal-finance/correcting-errors-raise-dispute-on-credit-bureau-website-alert-lender-125070700495_1.html
