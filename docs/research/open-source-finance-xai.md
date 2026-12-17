# Open-source finance XAI ideas for Spashta

17 December 2026. Priorities reflect relevance to the three customer questions, data available to the team, and what an independent judge can check in three minutes. This is a source review. Project-reported capabilities are distinguished below from measurements made by Spashta.

## 1. Loans — let a judge test the explanation

IBM's AI Explainability 360 credit approval demo gives different views of the same HELOC decision to a customer, an officer and a data scientist. Its examples include contrastive explanations and representative cases. Duke's public FICO implementation learns a two-layer additive model on bureau attributes, giving a transparent model whose components can be inspected. IBM Research won the FICO competition and Duke received a separate recognition award. The organizer explicitly evaluated whether a domain expert could infer a prediction from an explanation and how long the task took. The AIX360 tutorial and IBM’s winning competition submission are distinct artifacts. [IBM demo](https://aix360.factsheets.vpc.res.ibm.com/data) · [AIX360 source](https://github.com/Trusted-AI/AIX360) · [Duke code](https://github.com/cfchen-duke/2layer_additive_risk_model) · [Organizer’s account](https://investors.fico.com/news-releases/news-release-details/fico-announces-winners-inaugural-xml-challenge/)

**Borrow the test.** Before revealing the re-score, let the judge inspect the disputed entry and corresponding payment evidence and predict whether the recorded decision will change. Replay on the same saved model. In the existing synthetic loan fixture the measured margin moves from +0.681 to −0.421. The explanation, prediction and observed result fit on one screen. Include a second case where available evidence is insufficient or the result stays the same. Capture prediction accuracy and time across readers if making a usability claim. Effort is mostly UI wiring because the first re-score already exists. [Spashta H3 results](https://github.com/srin1k3th/k_hacks_finals/blob/f3e85d3/reports/l-data.md)

**Real-data variant.** Use held-out Taiwanese UCI accounts from the existing 6,000-account benchmark. Preselect cases by a fixed sampling rule, show the model’s top reason group, replace that group with values from a documented reference and measure score change. Show how often the top group moves the score more than a randomly selected group. This tests the behavior of the fitted default-risk model. Payment disputes require dated, matched evidence and an adjudicated outcome. [UCI dataset](https://doi.org/10.24432/C55S3H)

**Useful second reference.** Actionable Recourse uses an action set and can enumerate feasible changes that flip a linear classifier. For Spashta’s MLP, borrow the feasible-action definition. Recompute FOIR and directly re-score up to two editable inputs. Show when the allowed changes fail. Keep a historical-data correction distinct from a future choice such as reducing the requested amount. [Actionable Recourse code and examples](https://github.com/ustunb/actionable-recourse/)

## 2. Recommendations — show the price terms behind the ordering

CFPB published its Explore Credit Cards comparison code and the issuer-reported terms behind it. The agency retired the interactive tool because the source data lacked the timeliness needed by consumers. This is a concrete design lesson for India: a source date belongs beside the rate and fee. A second reference, FAR-Trans, includes code for evaluating financial asset recommendations and their economic outcomes on actual investment transactions. For loans the corresponding customer outcome is total borrowing cost at the requested tenor. [CFPB source directory](https://github.com/cfpb/consumerfinance.gov/tree/136b9a52873dc038052fa9e362f1c7b12c244393/cfgov/tccp) · [CFPB data and retirement notice](https://www.consumerfinance.gov/data-research/credit-card-data/terms-credit-card-plans-survey/) · [FAR-Trans experiments](https://github.com/JavierSanzCruza/far-trans)

**Borrow the data provenance and make the result reproducible.** Show principal, term, applicable interest, upfront deductions, mandatory fees, instalments and source date for both eligible offers. Let the judge reconstruct the difference from total repayments minus net cash received. If the platform’s displayed order is available, put it beside the cost order. Distinguish the published rate range from a borrower’s quoted rate. Two comparable redacted Indian quotes and a dated ranking screen would support a real individual ranking audit. Private quotes have yet to be collected. The current fixture already yields ₹13,683.02 over 24 months. [Spashta ranking report](https://github.com/srin1k3th/k_hacks_finals/blob/1f5e1bc/reports/r.md) · [Indian example of published terms](https://sbi.bank.in/web/personal-banking/loans/gold-loan/personal-gold-loans)

## 3. Fraud — show what an analyst can investigate in a fixed shift

FraudLens publishes an MIT-licensed fraud-scoring app with local SHAP explanations and validation-based threshold selection. It keeps anonymized model components identifiable as such. The Fraud Detection Handbook supplies executable examples of average precision and card precision at a fixed investigator capacity. Its worked simulator and the real ULB/Worldline dataset have different fields. [FraudLens source](https://github.com/luffy-loop/FraudLens) · [Handbook evaluation](https://fraud-detection-handbook.github.io/fraud-detection-handbook/Chapter_3_GettingStarted/BaselineModeling.html) · [ULB dataset](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud)

**Borrow the review-budget test.** On the real ULB data, order events by time, fix a budget on validation and score the final interval once. At 50 reviewed transactions, show actual frauds caught, genuine transactions referred, and total frauds in the interval. Compare with reviewing the 50 largest payments. ULB exposes time, amount and anonymized components over two days. Use transaction precision@50; card precision needs card identifiers. Validating customer-facing reasons about new payees or unusual amounts requires per-customer history, interpretable fields and a block record. The real-data queue experiment remains to be run.

## Demo allocation and build decision

| Sequence | Time | What the judge can check |
|---|---:|---|
| Loan decision | 90 s | Predict the re-score and reveal it. Show the source and model version. |
| Offer comparison | 45 s | Trace the difference in total cost back to two terms. |
| Payment review | 30 s | Inspect positives and false alarms at one review budget. |
| Evidence summary | 15 s | Identify which results came from real records and which came from controlled fixtures. |

First spend engineering time on the Loans replay and reader test. The Recommendations engine already has the arithmetic. Source-backed quotes are the missing input there. Fraud requires a measured holdout result before quoting a number. The three ideas can use the current offline stack. No accuracy or latency figures from these external projects have been reproduced in this review.
