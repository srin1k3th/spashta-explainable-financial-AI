# Prior art and tools for explainable credit decisions (query-only wrapper around a black-box credit model)

Scope note: the target system wraps a black-box credit model through batched `predict_proba` only. "Plug-in" notes below say how each item fits that constraint. Licences marked "(verified)" were confirmed in this session from a search result or primary page; licences marked "(per repo, re-check LICENSE)" are from the researcher's prior knowledge of the repo and were NOT re-verified this session. Research date: 17 Dec 2026.

## Q1. Which tools can be pip-installed and run offline on CPU within a 24-hour build?

### Takeaway
SHAP (KernelExplainer / PermutationExplainer), LIME, DiCE (model-agnostic "random"/"genetic" methods), InterpretML/EBM, AIX360 (ProtoDash), fairlearn and AIF360 are all pip-installable, CPU-only and query-compatible. CARLA, Alibi and Quantus are riskier: CARLA pins very old Python/TensorFlow, Alibi changed to a non-open-source licence, and Quantus is image-oriented.

### Cited Findings

**Explanation libraries (area 1)**

| Tool | Link / paper | Licence | Maturity | Plug-in to a query-only wrapper |
|---|---|---|---|---|
| SHAP | [github.com/shap/shap](https://github.com/shap/shap); Lundberg & Lee 2017, [arXiv 1705.07874](https://arxiv.org/abs/1705.07874) | MIT (per repo, re-check LICENSE) | Very mature, widely used | `shap.KernelExplainer(f, background)` or `shap.explainers.Permutation` take any callable `f = predict_proba`; background set = e.g. near-cut-off approvals. Gives the obvious baseline to beat. |
| LIME | [github.com/marcotcr/lime](https://github.com/marcotcr/lime); Ribeiro et al. 2016, [arXiv 1602.04938](https://arxiv.org/abs/1602.04938) | BSD-2-Clause (per repo, re-check LICENSE) | Mature but little recent development | `LimeTabularExplainer(...).explain_instance(x, predict_proba)`; query-only by design. Known unstable across seeds, so it is a good foil for a stability benchmark. |
| Alibi (Seldon) | [github.com/SeldonIO/alibi](https://github.com/SeldonIO/alibi); Klaise et al., JMLR 2021 | Changed from Apache-2.0 to Business Source License 1.1 in 2024 (per repo, re-check LICENSE): free for non-production use only | Mature | `AnchorTabular` and `KernelShap` accept a black-box predictor; Anchors give rule-style "sufficient conditions" reasons. Licence makes it awkward for anything beyond a demo. |
| AIX360 (IBM) | [github.com/Trusted-AI/AIX360](https://github.com/Trusted-AI/AIX360); Arya et al. 2019, [arXiv 1909.03012](https://arxiv.org/abs/1909.03012) | Apache-2.0 (per repo, re-check LICENSE) | Research toolkit; activity has slowed (Linux Foundation AI project) | ProtoDash ([arXiv 1707.01212](https://arxiv.org/abs/1707.01212)) is model-free: picks weighted prototypes from a reference set, directly analogous to choosing "near-cut-off approvals" as comparators. CEM ([arXiv 1802.07623](https://arxiv.org/abs/1802.07623)) needs gradients in its original form (TF/Keras model), so it does not fit query-only without a surrogate. BRCG (Dash, Günlük, Wei, NeurIPS 2018, [arXiv 1805.12233](https://arxiv.org/abs/1805.12233)) is a directly interpretable rule model, not a wrapper; can serve as a global surrogate. AIX360's flagship tutorial is the FICO HELOC credit-approval case (data scientist / loan officer / customer personas), which is the closest open prior art to a three-audience credit explainer. |
| InterpretML / EBM | [github.com/interpretml/interpret](https://github.com/interpretml/interpret); Nori et al. 2019, [arXiv 1909.09223](https://arxiv.org/abs/1909.09223) | MIT (per repo, re-check LICENSE) | Mature, actively maintained by Microsoft | EBM is a glass-box model, not a wrapper; use as (a) an interpretable challenger model or (b) a global surrogate fitted on the black box's queried outputs. Also bundles a blackbox SHAP/LIME interface. |
| DiCE | [github.com/interpretml/DiCE](https://github.com/interpretml/DiCE); Mothilal, Sharma, Tan, FAT* 2020, [arXiv 1905.07697](https://arxiv.org/abs/1905.07697) | MIT (per repo, re-check LICENSE) | Mature; `pip install dice-ml` | Model-agnostic methods `random`, `genetic`, `kdtree` need only `predict_proba`; supports `features_to_vary` and `permitted_range`, so sensitive fields (occupation, region, age) can be frozen. |
| CARLA | [github.com/carla-recourse/CARLA](https://github.com/carla-recourse/CARLA); Pawelczyk et al., NeurIPS 2021 Datasets & Benchmarks, [arXiv 2108.00783](https://arxiv.org/abs/2108.00783) | MIT ([ecosyste.ms mirror](https://awesome.ecosyste.ms/projects/github.com%2Fcarla-recourse%2Fcarla)) | README lists Python 3.7 and `pip install carla-recourse` ([search summary of README](https://github.com/carla-recourse/CARLA)); maintenance status unclear (last ecosyste.ms sync Apr 2025) | Benchmark harness for ~10 recourse methods; many need a differentiable model. On Python 3.11 expect dependency conflicts; borrow its metrics (validity, sparsity, distance, redundancy) rather than installing it. |

**Recourse / counterfactual methods (area 2)**

| Method | Link | Licence | Real credit datasets used | Plug-in |
|---|---|---|---|---|
| Actionable Recourse (Ustun, Spangher, Liu, FAT* 2019) | [arXiv 1809.06514](https://arxiv.org/abs/1809.06514); code [github.com/ustunb/actionable-recourse](https://github.com/ustunb/actionable-recourse) | BSD-3-Clause (per repo, re-check LICENSE) | Credit datasets (Taiwan default, Give Me Some Credit, German) as reported in the paper (re-check) | Integer-programming method for **linear** models only; needs a MIP solver. For a black box, reuse the idea (action sets: immutable / monotone / bounded features; "no recourse exists" as a reportable outcome) rather than the code. |
| DiCE | see above | MIT | Paper evaluates Adult, COMPAS, German credit, LendingClub (re-check) | Query-only via genetic/random methods. |
| FACE (Poyiadzi et al., AIES 2020) | [arXiv 1909.09369](https://arxiv.org/abs/1909.09369) | No official package; reimplemented inside CARLA | Paper uses synthetic + MNIST + credit-style data (re-check) | Graph over real data points; counterfactuals are real, densely-supported points. Directly compatible with "on-manifold" requirement: path through observed approved applicants. Easy to reimplement with a k-NN graph in ~50 lines. |
| CARLA benchmark | see above | MIT | Adult, COMPAS, Give Me Some Credit ([arXiv 2108.00783](https://arxiv.org/abs/2108.00783), re-check list) | Source of metric definitions. |

**Faithfulness / robustness testing (area 3)**

| Item | Link | Licence | Plug-in |
|---|---|---|---|
| Slack et al. 2020, "Fooling LIME and SHAP" (AIES) | [arXiv 1911.02508](https://arxiv.org/abs/1911.02508); code [github.com/dylan-slack/Fooling-LIME-SHAP](https://github.com/dylan-slack/Fooling-LIME-SHAP) | per repo | Shows perturbation explainers can be gamed by a model that detects off-manifold queries (COMPAS, German credit, Communities & Crime). Argument for on-manifold references (real applicants as donors) and a deletion test. |
| ROAR (Hooker et al., NeurIPS 2019) | [arXiv 1806.10758](https://arxiv.org/abs/1806.10758) | n/a (method) | Remove-and-retrain needs retraining, which a query-only wrapper cannot do on the bank's model; cite as motivation, use deletion-without-retrain instead. |
| Deletion / insertion curves (RISE, Petsiuk et al. 2018) | [arXiv 1806.07421](https://arxiv.org/abs/1806.07421) | n/a (method) | Query-only: replace top-k features with reference values and watch the score fall. Direct analogue of a "Confirmed driver" deletion test. |
| OpenXAI (Agarwal et al., NeurIPS 2022 D&B) | [arXiv 2206.11104](https://arxiv.org/abs/2206.11104); [github.com/AI4LIFE-GROUP/OpenXAI](https://github.com/AI4LIFE-GROUP/OpenXAI) | MIT ([ecosyste.ms index](https://awesome.ecosyste.ms/projects/github.com%2FAI4LIFE-GROUP%2FOpenXAI)) | 22 metrics for faithfulness, stability, fairness; 7 real-world datasets, 16 pre-trained models ([arXiv 2206.11104](https://arxiv.org/abs/2206.11104)). Metric code (PGI/PGU, rank/feature agreement, relative input stability) can be copied as plain numpy. Includes tabular credit datasets (researcher recollection: German, HELOC, Give Me Some Credit — re-check). Models are PyTorch. |
| Quantus (Hedström et al., JMLR 2023) | [github.com/understandable-machine-intelligence-lab/Quantus](https://github.com/understandable-machine-intelligence-lab/Quantus); [arXiv 2202.06861](https://arxiv.org/abs/2202.06861) | LGPL-3.0 (per repo, re-check LICENSE) | 30+ metrics but designed around image tensors/PyTorch; tabular use is possible but fiddly. Low value for a 1-day tabular build. |
| Krishna et al., "The Disagreement Problem in Explainable ML" (TMLR) | [arXiv 2202.01602](https://arxiv.org/abs/2202.01602) | n/a | Defines 6 metrics incl. feature agreement = \|top-k(A) ∩ top-k(B)\|/k, rank agreement and sign agreement; finds state-of-the-art explainers often disagree; 4 real datasets, 6 methods, 6 models ([arXiv html v4](https://arxiv.org/html/2202.01602v4)). Use these exact metric definitions for "our reasons vs SHAP vs LIME". |

**Credit-specific explanation research**
- "Explaining Adverse Actions in Credit Decisions Using Shapley Decomposition" studies Shapley-based adverse-action reasons for declined credit applications — [arXiv 2204.12365](https://arxiv.org/abs/2204.12365) (results not verified this session).
- An Edinburgh Credit Research Centre paper argues the model that generates the score must be the source of reason codes, which excludes proxy/surrogate "explanations" — [CRC Edinburgh](https://crc.business-school.ed.ac.uk/sites/crc/files/2021-10/Comparative-Analysis-of-Machine-Learning-Credit-Risk-Model-Interpretability-Model-Explanations-Reasons-for-Denial-and-Routes-for-Score-Improvements.docx).
- HELOC data originates from the FICO Explainable Machine Learning Challenge; worked explanation case study at [XAI Stories ch. 7](https://pbiecek.github.io/xai_stories/heloc-credits.html).

**Fairness tooling (area 5)**

| Tool | Link | Licence | Plug-in |
|---|---|---|---|
| fairlearn | [github.com/fairlearn/fairlearn](https://github.com/fairlearn/fairlearn) | MIT (per repo, re-check LICENSE) | `MetricFrame` needs only `y_true`, `y_pred`, sensitive feature: query-only friendly; good for an auditor view (approval rate / FNR by group). |
| AIF360 (IBM) | [github.com/Trusted-AI/AIF360](https://github.com/Trusted-AI/AIF360) | Apache-2.0 (per repo, re-check LICENSE) | Ships German credit loaders and 70+ metrics; heavier install (optional TF/R deps), but metrics module works with sklearn only. |

### Inferences
- For a Python 3.11 offline stack (numpy/pandas/sklearn/lightgbm), the low-risk add-ons are `shap`, `lime`, `dice-ml`, `fairlearn`; each is a single pip install with no GPU. `interpret` and `aif360` are heavier but workable. Skip installing CARLA, Alibi (licence) and Quantus; copy metric definitions instead.
- Every query-only method (KernelSHAP, LIME, DiCE-genetic, deletion tests) costs model rows; counting rows per explanation (as the wrapper's counted adapter already does) is itself a benchmark axis few papers report.

### Gaps
- Licences marked "per repo" were not re-opened this session; check each LICENSE file before citing on a slide (especially Alibi's BSL change date and Quantus's LGPL).
- Exact current Python-version support of AIX360 and CARLA on 3.11/3.13 not verified.

## Q2. Which real-dataset results could be reproduced quickly as a credible benchmark?

### Takeaway
The most defensible 1-day benchmark is HELOC (FICO challenge, ~10k rows, 23 features) or German credit (1,000 rows) with: a LightGBM black box, KernelSHAP vs LIME vs the team's method, measured on (a) stability across 5 seeds, (b) Krishna top-k feature agreement, (c) deletion-test pass rate, (d) model rows and seconds per decision. All four metrics are query-only and the papers above give citable definitions.

### Cited Findings
- HELOC (FICO xML Challenge) is the standard explainable-credit dataset; AIX360's credit tutorial and XAI Stories both use it — [AIX360](https://github.com/Trusted-AI/AIX360), [XAI Stories ch. 7](https://pbiecek.github.io/xai_stories/heloc-credits.html).
- Feature-agreement metric definition (intersection of top-k sets / k) and finding that explainers often disagree — [Krishna et al. arXiv 2202.01602](https://arxiv.org/html/2202.01602v4).
- OpenXAI provides stability (relative input/representation stability) and faithfulness (prediction gap on important/unimportant features) metrics over real tabular datasets — [arXiv 2206.11104](https://arxiv.org/abs/2206.11104).
- Off-manifold perturbation is the mechanism by which LIME/SHAP can be fooled — [Slack et al. arXiv 1911.02508](https://arxiv.org/abs/1911.02508); this justifies a "pass rate under on-manifold deletion" metric.
- Real credit datasets (sources not re-verified this session for licence; well-known locations):
  - German Credit (Statlog), 1,000 rows, UCI — [archive.ics.uci.edu/dataset/144](https://archive.ics.uci.edu/dataset/144/statlog+german+credit+data) (UCI datasets are generally CC BY 4.0; re-check).
  - Default of Credit Card Clients (Taiwan), 30,000 rows, UCI — [archive.ics.uci.edu/dataset/350](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients) (CC BY 4.0, re-check).
  - Give Me Some Credit, Kaggle competition, ~150k training rows — [kaggle.com/c/GiveMeSomeCredit](https://www.kaggle.com/c/GiveMeSomeCredit) (competition rules apply; requires Kaggle login to download).
  - HELOC: FICO community download requires accepting FICO's terms — [community.fico.com xML challenge](https://community.fico.com/s/explainable-machine-learning-challenge) (licence terms not verified; mirrors on OpenML/Kaggle have unclear redistribution rights).

### Inferences
- Because the repo rule is "everything offline, no pre-built code", the dataset must be downloaded and committed (or cached) during the window; German credit and Taiwan (UCI, small, permissive) are the safest; HELOC has the strongest credit-explainability pedigree but murkier redistribution terms.
- A credible slide: "On 30 HELOC denials, top-1 reason agreement SHAP vs LIME = X%; LIME top reason changes in Y of 5 reruns; Z% of SHAP's top reasons pass the deletion test; rows/decision: KernelSHAP N vs ours M." This exactly matches Codex 2's stretch item 7 in AGENTS.md. Report SHAP where it holds up (per the do-not-overclaim rule).
- Using a real dataset only for the benchmark keeps the persona demo fully synthetic, consistent with the "synthetic applicant" red line.

### Gaps
- No published number found for "reason-code agreement between FICO-style reason codes and SHAP/LIME on HELOC"; the search surfaced only qualitative discussion. The team would be producing a new measurement, not reproducing one.
- Exact datasets in Krishna et al. and in OpenXAI were not confirmed from the papers' experiment sections this session.

## Q3. Is the CFPB Consumer Complaint Database usable as real data on credit-report errors, and to build a dispute router/classifier?

### Takeaway
Yes. It is a real, free, daily-updated public dataset with a Product/Issue/Sub-issue taxonomy (including "Incorrect information on your report") and consumer-consented free-text narratives — usable both for a scale statistic and as training data for a dispute-routing classifier. Caveat: 2024–2025 volumes are inflated by a surge (CFPB itself flags integrity issues), so cite official report figures, not raw counts.

### Cited Findings
- Download: "Download all complaint data (CSV ZIP)"; database "generally updates daily"; programmatic API documented at cfpb.github.io/api/ccdb; data "freely available for anyone to use, analyze, and build on"; complaints published after company response or 15 days — [CFPB Consumer Complaint Database](https://www.consumerfinance.gov/data-research/consumer-complaints/).
- Fields include Date received, Product, Sub-product, Issue, Sub-issue (categorical, product-dependent), Consumer complaint narrative (consent-based), Company, State, ZIP code, Submitted via, Date sent to company, Company response, Timely response?, Consumer disputed?, Complaint ID — [CFPB field reference](https://cfpb.github.io/api/ccdb/fields.html). Historical complaints keep the product/issue labels chosen at filing time (taxonomy changed Aug 2023), so counts by label depend on date — [field reference](https://cfpb.github.io/api/ccdb/fields.html); [CFPB 2024 Consumer Response Annual Report, p.6 fn 8](https://files.consumerfinance.gov/f/documents/cfpb_cr-annual-report_2025-05.pdf).
- 2024 official figures ([CFPB Consumer Response Annual Report, May 2025](https://files.consumerfinance.gov/f/documents/cfpb_cr-annual-report_2025-05.pdf)):
  - ~3,187,900 complaints received in 2024 (p.5).
  - ~2,703,400 were credit or consumer reporting complaints; 91% sent to companies; companies closed 42% with explanation, 52% with non-monetary relief, 0.03% monetary relief (p.19).
  - The most common credit-reporting issue was "Incorrect information on your report" (p.20, Fig. 9); its monthly average in 2024 rose 247% vs the prior two years; credit-report complaints overall +182% (p.21).
- 2025: ~5.8 million of >6.6 million complaints (~88%) were credit/consumer reporting; FCRA §611(e) report: ~4.8M of >5.6M complaints Jan 2024–Jun 2025 concerned credit/consumer reporting — [search summary of CFPB reports](https://files.consumerfinance.gov/f/documents/cfpb_fcra-611e-report_2025-12.pdf), [ABA Banking Journal Dec 2026](https://bankingjournal.aba.com/2026/12/cfpb-reports-sharp-rise-in-credit-reporting-complaints-outlines-changes/) (not opened; figures from search snippet — verify).
- CFPB published "The CFPB is correcting flaws to restore integrity and utility to the consumer complaint system" — [CFPB newsroom](https://www.consumerfinance.gov/about-us/newsroom/the-cfpb-is-correcting-flaws-to-restore-integrity-and-utility-to-the-consumer-complaint-system/) (title only seen; content, likely about credit-repair-organisation volume, not verified).
- FTC 2012 accuracy study (Section 319 FACTA, released Feb 2013): 1,001 participants reviewed 2,968 reports; 1 in 5 consumers had an error on at least one of three reports; 5% had errors that could lead to less favourable terms (credit-risk tier dropped after correction) — [FTC press release](https://search.ftc.gov/news-events/news/press-releases/2013/02/ftc-study-five-percent-consumers-had-errors-their-credit-reports-could-result-less-favorable-terms); 2015 follow-up of 121 consumers with unresolved disputes — [FTC 2015 report](https://www.ftc.gov/system/files/documents/reports/section-319-fair-accurate-credit-transactions-act-2003-sixth-interim-final-report-federal-trade/150121factareport.pdf). Industry (CDIA) contested the materiality — same sources.

**Adverse-action guidance**
- CFPB Circular 2022-03 and Circular 2023-03: creditors using complex algorithms must give specific, accurate principal reasons; sample-form checklist reasons cannot be used if they don't reflect the actual reason — [CFPB 2023 press release](https://www.consumerfinance.gov/about-us/newsroom/cfpb-issues-guidance-on-credit-denials-by-lenders-using-artificial-intelligence/), [Circular 2023-03 page](https://www.consumerfinance.gov/compliance/circulars/circular-2023-03-adverse-action-notification-requirements-and-the-proper-use-of-the-cfpbs-sample-forms-provided-in-regulation-b/), [Federal Register 17 Apr 2024](https://www.govinfo.gov/content/pkg/FR-2024-04-17/html/2024-08003.htm).
- **Both circulars were withdrawn on 12 May 2025** among 67 guidance documents; CFPB said withdrawal is not necessarily final — [Federal Register 12 May 2025](https://www.govinfo.gov/content/pkg/FR-2025-05-12/html/2025-08286.htm), [CFPB withdrawn guidance list](https://www.consumerfinance.gov/compliance/guidance/withdrawn-guidance/), [Morgan Lewis tracker](https://morganlewis.com/topics/cfpb-guidance-tracker-rescinded-and-remaining). The underlying ECOA/Regulation B duty to state specific principal reasons remains in the regulation itself.

**India**
- RBI circular RBI/2023-24/72 (26 Oct 2023): compensation of ₹100 per calendar day if a credit-information complaint is not resolved within 30 calendar days of filing; credit institutions have 21 days to send corrected data to the CIC (the remaining split of the 30 days for the CIC was not confirmed this session); liability apportioned; recourse to RBI Integrated Ombudsman Scheme 2021 — [RBI notification 12554](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12554&Mode=0), [Business Standard](https://business-standard.com/finance/news/lenders-and-cic-to-pay-rs-100-per-day-for-record-update-delay-rbi-123102601227_1.html), [CIBIL framework page](https://www.cibil.com/framework-for-compensation).
- CIBIL received 22,94,855 complaints in FY2024-25, 5,80,259 attributed to errors on CIBIL's side (press report of CIBIL's regulatory disclosure) — [Lokmat Times](https://www.lokmattimes.com/business/cibil-receives-over-22-lakh-complaints-in-2024-25-58-lakh-due-to-its-errors); primary disclosure PDF — [CIBIL 2024-25](https://www.cibil.com/content/dam/cibil/consumer/regulatory/2024-25.pdf) (not opened; verify before using on a slide). Note: "complaints" ≠ "disputes"; breakdown not confirmed.
- RBI Ombudsman received 796 complaints against CIBIL and 1,039 against all CICs in FY2022-23 — [Republic World](https://www.republicworld.com/business/complaints-against-cibil-to-rbi-ombudsman-rise-in-fy23); CICs were ~1.5% of Ombudsman complaints in FY2025-26 — [RBI Ombudsman annual report](https://rbi.org.in/scripts/PublicationsView.aspx?Id=24129) (search snippet).
- CIBIL complaint resolution TAT is 30 days under the Credit Information Companies (Regulation) Act 2005 — [CIBIL regulatory page](https://www.cibil.com/regulatory).

### Inferences
- A defensible scale slide: "In 2024 the US CFPB received ~2.7M credit/consumer-reporting complaints; the top issue was incorrect information on the report (CFPB annual report)", plus the FTC 1-in-5 / 5% figures and India's ₹100/day framework. All three are primary-sourced. The CIBIL 22.9 lakh figure should stay "verify" until the PDF is read (AGENTS.md §4.5 rule on unverified figures).
- Dispute routing demo: filter Product = credit reporting, has narrative = true, label = Sub-issue (e.g. "Information belongs to someone else", "Account status incorrect", "Account information incorrect") → TF-IDF + logistic regression gives an offline, deterministic, explainable classifier with no LLM. But it is US-English data; the India/Tamil product would only borrow the taxonomy. Narratives must be committed as a local snapshot (no network on the decision path).
- Because CFPB adverse-action circulars are withdrawn, slides should cite ECOA/Reg B and say "CFPB guidance (2022–23, withdrawn May 2025)" rather than presenting the circulars as current law.

### Gaps
- Full-database row count and CSV size not found (page doesn't state them); exact count of "Incorrect information on your report" complaints requires downloading and filtering, or querying the API's aggregations.
- No primary verification of the 2025 (5.8M) figure or the CFPB integrity-flaws statement contents.
- No public CIBIL dispute-category breakdown (e.g., wrong DPD vs not-my-account) located.

## Q4. Open datasets or projects pairing a credit record with transaction/payment evidence to detect reporting errors?

### Takeaway
No open dataset was found that pairs a bureau record with independent transaction evidence and labels reporting errors. The closest real-data proxies are Home Credit Default Risk (bureau tradelines + the lender's own instalment payment history) and the PKDD'99 Czech "Berka" bank data (accounts, transactions, loans); planting errors synthetically remains necessary.

### Cited Findings
- No source surfaced in this session's searches describing an open bureau-vs-statement error dataset (negative result across searches on credit-report error detection and the CFPB/FTC material above). The FTC study's method was manual review of real reports with consumers, not a released dataset — [FTC press release](https://search.ftc.gov/news-events/news/press-releases/2013/02/ftc-study-five-percent-consumers-had-errors-their-credit-reports-could-result-less-favorable-terms).
- Candidate proxies (not opened this session; descriptions from researcher knowledge, verify): Home Credit Default Risk (Kaggle) has `bureau.csv` / `bureau_balance.csv` (other-lender tradelines) and `installments_payments.csv` / `credit_card_balance.csv` (payment history) — [kaggle.com/c/home-credit-default-risk](https://www.kaggle.com/c/home-credit-default-risk); PKDD'99 Berka financial dataset (Czech bank: accounts, transactions, loans, cards) — [relational.fel.cvut.cz/dataset/Financial](https://relational.fel.cvut.cz/dataset/Financial).

### Inferences
- Home Credit is the best real-data shape for "bureau says X, payment evidence says Y": an error-planting experiment (flip a DPD bucket or overdue amount in `bureau_balance` and test whether a rule detector catches it against instalment evidence) could yield real-data-grounded precision/recall. Kaggle competition rules likely restrict redistribution, so keep it out of the repo and describe it as "evaluated on a local copy".
- This gap is itself a pitch point: the error-detection-plus-re-score idea has no open benchmark, so the synthetic planted-error evaluation is a reasonable, honestly-labelled substitute.

### Gaps
- Licences/redistribution terms for Home Credit and Berka not verified.
- No academic paper found that measures bureau-error detection from transaction data.

## Q5. Fairness/bias testing on real lending data

### Takeaway
HMDA-based studies give citable real-world evidence that algorithmic lending can still produce pricing disparities; fairlearn/AIF360 make the measurement part trivial. For a hackathon, cite the studies and apply the metrics to the synthetic cohort, not re-run HMDA.

### Cited Findings
- Bartlett, Morse, Stanton, Wallace, "Consumer-Lending Discrimination in the FinTech Era": lenders charge otherwise-equivalent Latinx/African-American borrowers higher rates (7.9 bps on purchase mortgages per the NBER digest — snippet truncated, verify); FinTechs do not discriminate in approval but pricing discrimination persists; 0.74–1.3M minority applications rejected due to discrimination 2009–2015 (from an earlier version) — [NBER w25943](https://www.nber.org/papers/w25943), [NBER Digest](https://www.nber.org/digest/oct19/w25943.shtml). Published J. Financial Economics 143 (2022) 30 — [Stanford Law listing](https://law.stanford.edu/publications/consumer-lending-discrimination-in-the-fintech-era-3/) (sources disagree on 2021 vs 2022 issue year).
- Fuster, Goldsmith-Pinkham, Ramadorai, Walther, "Predictably Unequal? The Effects of Machine Learning on Credit Markets", J. Finance 77(1):5–47 (2022): 9.4M US mortgages 2009–2013; Black and Hispanic borrowers disproportionately less likely to benefit from ML; main driver is ML flexibility rather than triangulating race — [RePEc](https://econpapers.repec.org/RePEc:bla:jfinan:v:77:y:2022:i:1:p:5-47), [VoxEU summary](https://cepr.org/article/effect-machine-learning-credit-markets).
- HMDA public loan-level data (ffiec.cfpb.gov) is the shared data source behind such studies (US government data; not re-verified this session) — [FFIEC HMDA data browser](https://ffiec.cfpb.gov/data-browser/).
- Tooling: fairlearn MetricFrame and AIF360 metrics (see Q1 table).

### Inferences
- For the Spashta L-bias lane (proxy test on M3), Fuster et al.'s "flexibility vs triangulation" distinction is the right framing for "occupation acts as a gender proxy" findings; cite it in the auditor view copy and pitch, without claiming to prove discrimination.
- HMDA has no Indian analogue; any India fairness claim must be on synthetic data and labelled as such.

### Gaps
- Exact Bartlett et al. headline numbers (bps, version) need checking against the published JFE version.
- No Indian lending-fairness study with public loan-level data was searched for in this session.
