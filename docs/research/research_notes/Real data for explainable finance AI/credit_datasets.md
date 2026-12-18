# Real (non-synthetic) public credit datasets for an explanation layer over a black-box credit model

Scope note: researched 17 Dec 2026 with about 28 search and fetch calls. Kaggle web pages render with JavaScript and the fetcher could not read them, so Kaggle facts come from Kaggle's public `api/v1/datasets/view` JSON endpoint where that worked, or from secondary sources (labelled). Statements tagged "(from prior knowledge, unverified)" are background I could not confirm with a fetched source in this session. They sit under Inferences or Gaps, never as cited facts.

## Q1. FICO HELOC (FICO Explainable Machine Learning Challenge, 2018): fields, monotonicity, licence, how to get it now, size

### Takeaway
HELOC is about 10k real, anonymised US credit-bureau records with 23 human-readable bureau features and a binary repay or default target (RiskPerformance). The official copy is behind a FICO community licence-request form. OpenML (id 45553, an ARFF or Parquet file, no login) and Hugging Face mirrors exist, but their licence is listed as "Unknown (Kaggle) / Custom (FICO website)", so treat redistribution or demo use as not cleared. It has no protected attributes and no payment-amount fields, so it is good for reasons and recourse but useless for bias tests or record-versus-payments consistency checks.

### Cited Findings
- OpenML hosts "FICO-HELOC-cleaned" as dataset 45553 (version 1, status active, uploaded 2023-06-04). Rows with only the -9 special value were dropped and the special values (-9, -8, -7) were encoded as missing. Default target: `RiskPerformance`. Licence field: "Unknown (Kaggle) / Custom (FICO website)". Direct files: https://openml.org/data/v1/download/22116521/FICO-HELOC-cleaned.arff and https://data.openml.org/datasets/0004/45553/dataset_45553.pq. The Kaggle source is averkiyoliabev/home-equity-line-of-creditheloc. — [OpenML JSON API d/45553](https://www.openml.org/api/v1/json/data/45553)
- The OpenML listing reports 9,871 instances and 24 attributes. A related entry, 45554, says the full feature descriptions require requesting access on the FICO website. The two entries disagree on missing values: 45553 is listed with 0 missing while its description says the special values were encoded as missing, so check which version you load. — [OpenML d/45553](https://api.openml.org/d/45553); [OpenML d/45554](https://api.openml.org/d/45554)
- Another paper's copy has N = 10,459 entries (the raw size before rows that are all -9 were dropped). — [Russell 2019, arXiv 1901.04909](https://arxiv.org/pdf/1901.04909)
- The official home is FICO's community site (community.fico.com/s/explainable-machine-learning-challenge). The data is available "under appropriate agreement to a data set usage license". — search summary of [OpenML d/45554](https://api.openml.org/d/45554) and [arXiv 2109.12151 (AIX360)](https://arxiv.org/pdf/2109.12151)
- The Hugging Face mirror `mstz/heloc` lists 23 features: estimate_of_risk (ExternalRiskEstimate), months_since_first_trade, months_since_last_trade, average_duration_of_resolution, number_of_satisfactory_trades, nr_trades_insolvent_for_over_60_days, nr_trades_insolvent_for_over_90_days, percentage_of_legal_trades, months_since_last_illegal_trade, maximum_illegal_trades_over_last_year, maximum_illegal_trades, nr_total_trades, nr_trades_initiated_in_last_year, percentage_of_installment_trades, months_since_last_inquiry_not_recent, nr_inquiries_in_last_6_months, nr_inquiries_in_last_6_months_not_recent, net_fraction_of_revolving_burden, net_fraction_of_installment_burden, nr_revolving_trades_with_balance, nr_installment_trades_with_balance, nr_banks_with_high_ratio, percentage_trades_with_balance. Its licence tag is just "cc", which is too vague to rely on and conflicts with FICO's terms. — [HF mstz/heloc README](https://huggingface.co/datasets/mstz/heloc/blob/main/README.md)
- The task is to predict whether the applicant repays the HELOC account within 2 years. The challenge was run by FICO with Google and academic partners. — [HF mstz/heloc](https://huggingface.co/datasets/mstz/heloc); [Quartz](https://qz.com/1150883/fico-is-running-a-competition-with-google-to-fix-how-credit-is-granted)
- HELOC is one of the four built-in datasets of the CARLA recourse benchmark (with Adult, COMPAS and Give Me Some Credit). CARLA describes it as anonymised credit-bureau data on 9,871 individuals. CARLA's preprocessing turns categorical features into binary ones. — [CARLA GitHub](https://github.com/carla-recourse/CARLA); [arXiv 2108.00783](https://arxiv.org/abs/2108.00783?context=cs)
- IBM AI Explainability 360 uses the FICO HELOC data in its demo. — [AIX360 demo](https://aix360.factsheets.vpc.res.ibm.com/data)

### Inferences
- Field names are human-interpretable bureau aggregates (delinquency counts, inquiries, utilisation-style burden), so reason codes such as "too many recent inquiries" map directly onto features. That makes HELOC the best real dataset for "tested reasons for denial" and recourse demos.
- (From prior knowledge, unverified) FICO's original data dictionary marks an expected monotonicity direction for most features (for example, a higher ExternalRiskEstimate means lower risk), which suits monotone-constrained LightGBM. Confirm against the dictionary from the FICO request form.
- There is no sex, race or age field and no payment-amount history, so HELOC cannot support gender-bias tests or the "record says late, payments show paid" check.

### Gaps
- I could not read FICO's actual licence text. It is unclear whether showing HELOC-derived screens in a public demo or video is permitted, and whether the community form is still open in late 2026.
- The monotonicity column in FICO's data dictionary is not verified in this session.

## Q2. UCI Default of Credit Card Clients (Taiwan, 2005; UCI id 350): fields, licence, quirks, inconsistency literature

### Takeaway
This is the only easily scriptable real dataset that has both a monthly repayment-status history (PAY_0..PAY_6) and the matching bill and payment amounts (BILL_AMT1..6, PAY_AMT1..6), plus SEX, AGE, EDUCATION and MARRIAGE. It is licensed CC BY 4.0 and needs no login (`ucimlrepo` id 350). That makes it the strongest real candidate for a "status says late but amounts show paid" consistency detector and for a gender or age bias test. Its PAY codes -2 and 0 are undocumented, which is itself a known inconsistency.

### Cited Findings
- UCI page facts: licence CC BY 4.0; 30,000 instances; 23 features; no missing values; Taiwan; citation year 2009 (donated 25 Jan 2016); one file of 5.3 MB ("default of credit card clients.xls"); DOI 10.24432/C55S3H; `ucimlrepo` id 350; binary target "default payment next month" (1 = yes). — [UCI 350](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients)
- Variables:
  - X1 LIMIT_BAL is the credit limit in NT dollars, covering individual and family (supplementary) credit.
  - X2 SEX: 1 = male, 2 = female.
  - X3 EDUCATION: 1 = graduate school, 2 = university, 3 = high school, 4 = others.
  - X4 MARRIAGE: 1 = married, 2 = single, 3 = others.
  - X5 AGE is in years.
  - X6–X11 (PAY_0..PAY_6) are repayment status from Sep 2005 back to Apr 2005, coded -1 = pay duly, 1..8 = months of delay, 9 = nine or more.
  - X12–X17 (BILL_AMT1..6) are bill statement amounts.
  - X18–X23 (PAY_AMT1..6) are amounts paid in the previous month.
  
  — [UCI 350](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients)
- The official documentation defines only -1 and 1..9 for PAY_x, but the data contains -2 and 0. An RStudio Pubs analysis reports "undocumented values for repayment status variables: -2 and 0". A Hugging Face viewer shows PAY_0 ranging from -2 to 8. — [RPubs analysis](https://rstudio-pubs-static.s3.amazonaws.com/281390_8a4ea1f1d23043479814ec4a38dbbfd9.html); [HF scikit-learn/credit-card-clients](https://huggingface.co/datasets/scikit-learn/credit-card-clients)
- A 2018 arXiv paper shows sample records with -2 in the PAY fields without explaining the code. — [Islam et al., arXiv 1807.01176](https://arxiv.org/pdf/1807.01176)
- A 2019 student report on this dataset describes "serious semantic coherence issues" that disrupted its clustering, classification and pattern-mining work (not peer-reviewed). — [Amendola, Gadler et al. report](https://danyele.github.io/lecture_notes/ReportGroup1.pdf)
- The Hugging Face mirror `scikit-learn/credit-card-clients` is tagged cc0-1.0, which conflicts with UCI's CC BY 4.0. Treat CC BY 4.0 (attribution required) as authoritative. — [HF README](https://huggingface.co/datasets/scikit-learn/credit-card-clients/blob/main/README.md); [UCI 350](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients)
- Search surfaced further mirrors on OpenML (for example d/43435 and d/45036) and in the R package creditmodel (`UCICreditCard`). — [OpenML d/43435](https://api.openml.org/d/43435); [OpenML d/45036](https://api.openml.org/d/45036); [CRAN creditmodel](https://search.r-project.org/CRAN/refmans/creditmodel/html/UCICreditCard.html)
- A secondary dataset catalogue gives the positive (default) rate as about 22%. — [Nguyen, Credit Score book, Appendix C](https://mikenguyen13.github.io/credit_score/appendices/C-datasets.html)

### Inferences
- The dataset has PAY_k (status), BILL_AMT and PAY_AMT for the same six months, so a rule-trace detector can flag rows where status says "delayed k months" while PAY_AMT for that month covers the bill or minimum due. It can also flag rows where status is -1 ("paid duly") but PAY_AMT is 0 against a positive bill. These are real, naturally occurring inconsistencies, not planted ones, which makes a stronger demo claim, worded as "the record and the payment amounts disagree" rather than "the record is wrong".
- (From prior knowledge, unverified) A common community reading is that -2 means "no consumption / no balance" and 0 means "revolving credit used, minimum paid". This comes from forum posts attributed to the donor, not from the UCI page. Present -2 and 0 as "undocumented code, sent to review" instead of guessing.
- (From prior knowledge, unverified) BILL_AMT contains negative values (credit balances), and EDUCATION and MARRIAGE contain codes outside the documented set (EDUCATION 0, 5, 6; MARRIAGE 0). Check these when loading.
- SEX, AGE and MARRIAGE support a gender or age proxy test. The data is not Indian, but it comes from an Asian credit-card market and is real.
- Bill and payment amounts are in NT dollars, and the dates are 2005.

### Gaps
- I found no peer-reviewed paper that systematically audits PAY-status versus PAY_AMT contradictions in this dataset. The only evidence is informal analyses and one student report. Our own check would therefore be novel but cannot cite prior validation.
- I did not verify which OpenML id is the canonical faithful copy (both 43435 and 45036 appeared).

## Q3. HMDA (US Home Mortgage Disclosure Act) loan-level data: denial reasons, protected attributes, licence, size, subsets

### Takeaway
HMDA is the only large real dataset with lender-reported denial reasons (up to 4 codes per application: DTI, employment history, credit history, collateral, and others) alongside race, ethnicity, sex and age. It is a US public record and can be fetched by script, filtered by state and year, from the FFIEC Data Browser API with no login. That makes it ideal for testing "do our model's top reasons agree with the stated denial reasons?" and for bias tests. It has no credit score and no repayment history, so there is no consistency-check material.

### Cited Findings
- Fields `denial_reason-1` to `denial_reason-4` share codes 1–9: 1 debt-to-income ratio, 2 employment history, 3 credit history, 4 collateral, 5 insufficient cash (down payment, closing costs), 6 unverifiable information, 7 credit application incomplete, 8 mortgage insurance denied, 9 other. Code 10 (not applicable) appears only in denial_reason-1. — [FFIEC LAR data fields](https://ffiec.cfpb.gov/documentation/publications/loan-level-datasets/lar-data-fields/)
- Protected and related fields:
  - derived_race (AIAN, Asian, Black, NHPI, White, 2+ minority races, Joint, Free Form Text Only, Race Not Available).
  - derived_sex (Male, Female, Joint, Not Available).
  - applicant_sex codes 1/2/3/4/6.
  - Applicant age in bins (<25 through >74, 8888) plus applicant_age_above_62.
  - income (gross annual, $000s).
  - debt_to_income_ratio, binned (<20%, 20–<30%, 30–<36%, single values 36–49%, 50–60%, >60%).
  - loan_amount, combined_loan_to_value_ratio, interest_rate, and property_value (rounded to the midpoint of a $10k bin).
  - Credit-score *type* (Equifax Beacon 5.0, FICO Classic 04/98, VantageScore 2/3/4, FICO 8/9/10/10T). Not the score itself.
  
  — [FFIEC LAR data fields](https://ffiec.cfpb.gov/documentation/publications/loan-level-datasets/lar-data-fields/)
- action_taken: 1 originated, 2 approved not accepted, 3 denied, 4 withdrawn, 5 file closed for incompleteness, 6 purchased loan, 7 preapproval denied, 8 preapproval approved not accepted. The data-fields page covers activity years 2017–2025. — [FFIEC LAR data fields](https://ffiec.cfpb.gov/documentation/publications/loan-level-datasets/lar-data-fields/)
- The public Modified LAR is the public-facing version with 27 fields redacted for privacy. The redactions include the free-form text for denial reason code 9. — [FFIEC Modified LAR schema / Using MLAR](https://ffiec.cfpb.gov/documentation/publications/modified-lar/resources/using-mlar-data)
- Lenders may report up to three denial reasons under the older Regulation C (12 CFR 203.4(c)). The post-2018 schema has four fields. — [National Mortgage Professional](https://nationalmortgageprofessional.com/news/56510/denials-under-hmda); [FFIEC LAR data fields](https://ffiec.cfpb.gov/documentation/publications/loan-level-datasets/lar-data-fields/)
- Data Browser API:
  - Base URL: `https://ffiec.cfpb.gov/v2/data-browser-api/view/`.
  - CSV endpoints: `/view/csv` for a state, MSA, county or LEI subset, and `/view/nationwide/csv`.
  - `years` is required. `states` takes two-letter codes.
  - Example: `https://ffiec.cfpb.gov/v2/data-browser-api/view/csv?states=CA,MD,DC&years=2018&actions_taken=5`.
  - Years 2018–2025. No login or API key is mentioned.
  
  — [FFIEC Data Browser API docs](https://ffiec.cfpb.gov/documentation/api/data-browser/)
- Licence: "No license is attached; the data is a US public record". A 2022 modified LAR has about 16 million rows and 99 columns (secondary source). — [Nguyen, Credit Score book, Appendix C](https://mikenguyen13.github.io/credit_score/appendices/C-datasets.html)
- The field list adds up to about 92 LAR fields plus 7 census fields, 99 in total (the fetcher's own count of the field page, consistent with the 99 columns above). — [FFIEC LAR data fields](https://ffiec.cfpb.gov/documentation/publications/loan-level-datasets/lar-data-fields/)
- A Minneapolis Fed analysis (2024) is titled "Lender-reported reasons for mortgage denials don't explain racial disparities". This is directly relevant to testing stated reasons against outcomes by race. — [Minneapolis Fed 2024](https://minneapolisfed.org/article/2024/lender-reported-reasons-for-mortgage-denials-dont-explain-racial-disparities)

### Inferences
- Demo use: train a black-box on one state and year (for example `states=DE&years=2023`, a small state, for a manageable file), restricted to action_taken in {1, 3}. Then check whether the engine's top reason group ("DTI", "collateral/LTV") matches the lender's denial_reason-1. That would be a real-world agreement test with ground-truth stated reasons, which no other public dataset offers.
- Weaknesses for our use: no credit score or credit history fields (only the score *type*), so the code-3 "credit history" reasons cannot be reproduced from features. DTI is binned. The data is US mortgages only. Missing-reason and "Exempt" values are common.
- As a US government public record it is effectively free for demo or commercial use (a secondary source says no licence is attached). Attribute the source to CFPB/FFIEC.

### Gaps
- The exact URL and file size of the 2024/2025 Snapshot national loan-level file could not be fetched (the page is rendered by JavaScript). Use the Data Browser API for state subsets instead.
- The share of denied applications with a missing or "Other" denial reason was not quantified.

## Q4. Home Credit Default Risk (Kaggle, 2018): tables, payment history, gender, rules, size, country

### Takeaway
This is the richest real multi-table credit dataset. It has external bureau records (bureau, bureau_balance with monthly status), installment-level *due versus actual* payment dates and amounts (installments_payments), and CODE_GENDER. It is therefore technically ideal for "bureau says late vs payments show paid" checks and gender bias tests. However, it is a Kaggle *competition* dataset: it needs a Kaggle login plus acceptance of the competition rules, and the terms (from a secondary source) allow academic and internal use but not redistribution of the raw files. Demo or public use is legally the weakest of the major options. Country is not stated in the sources reached (see Gaps).

### Cited Findings
- `application_train.csv` has 307,511 rows and 122 columns. The full archive is about 2.5 GB unzipped, with seven auxiliary tables. Terms are "Kaggle competition rules", which "allow use of the data for academic research and internal model development". "Redistribution of the raw files is not allowed". Commercial internal use is "case-by-case". (Secondary source.) — [Nguyen, Credit Score book, Appendix C](https://mikenguyen13.github.io/credit_score/appendices/C-datasets.html)
- bureau_balance is 27,299,925 rows by 3 columns (SK_ID_BUREAU, MONTHS_BALANCE, STATUS). installments_payments is 13,605,401 rows by 8 columns. installments_payments has one row for every payment made and one row for every payment missed. — [ongxuanhong notebook](https://nbviewer.jupyter.org/github/ongxuanhong/data-science-mini-course/blob/master/04_feature_engineering/003_bureau_balance.ipynb); [gegznav Home Credit](https://gegznav.github.io/ds-projects/home-credit); [harnalashok data linkages](https://harnalashok.github.io/credit_risk/data_linkages.html)
- The data comes as seven linked tables, with the target in the "application" table. External data was not allowed in the competition. — [Will Koehrsen tutorial](https://willkoehrsen.github.io/machine%20learning/kaggle/python/project/machine-learning-kaggle-competition-part-one-getting-started); [kozodoi solution](https://github.com/kozodoi/Kaggle_Home_Credit)

### Inferences
- (From prior knowledge, unverified) installments_payments columns are NUM_INSTALMENT_VERSION, NUM_INSTALMENT_NUMBER, DAYS_INSTALMENT (due), DAYS_ENTRY_PAYMENT (actual), AMT_INSTALMENT (due) and AMT_PAYMENT (paid). bureau_balance STATUS is coded C/X/0/1–5 (DPD buckets). These would allow cross-checking "bureau status shows DPD" against "own-lender payments show paid on time". The two sources cover different loans (bureau = other lenders, installments = Home Credit's own previous loans), however, so a mismatch is not a direct contradiction of the same tradeline.
- (From prior knowledge, unverified) Home Credit serves mainly unbanked or thin-file borrowers across several countries. The competition data has no country column and is believed to be from one market, but this is not documented in the sources reached. Other details from the same unverified recollection:
  - other tables: previous_application (about 1.67M rows), POS_CASH_balance (about 10M), credit_card_balance (about 3.8M), bureau (about 1.7M);
  - DAYS_EMPLOYED has the sentinel 365243;
  - CODE_GENDER contains a handful of "XNA" values.
- (From prior knowledge, unverified) Standard Kaggle competition rules restrict data to non-commercial use, competition participation, and academic research or education. Showing a model trained on it in a hackathon demo is probably acceptable. Shipping or re-hosting the files in a repo is not.

### Gaps
- I could not read the Kaggle Home Credit Rules or Data tabs directly (JavaScript-rendered, and the competitions API needs authentication). The licence wording above is from a secondary source and must be checked by a human on kaggle.com before use.
- Country of origin is not confirmed by any source reached.

## Q5. Lending Club accepted/rejected loans: availability, licence, fields

### Takeaway
LendingClub's own download pages are gone after the 2020 shutdown of its P2P platform. The usable copy is the community Kaggle snapshot `wordsforthewise/lending-club`, licensed CC0 (public domain), about 648 MB compressed, last updated April 2019. It covers about 2.26M accepted loans (151 columns, 2007–2018Q4) and a large rejected-loans file with only 9 columns. It is real, open, and fine for demos, but it has no sex, race or age fields and is heavy with leakage.

### Cited Findings
- Kaggle API metadata for `wordsforthewise/lending-club`: title "All Lending Club loan data"; licence CC0: Public Domain; total size 648,053,013 bytes; last updated 2019-04-10. — [Kaggle API view](https://www.kaggle.com/api/v1/datasets/view/wordsforthewise/lending-club)
- Accepted loans are about 2.26M rows by 151 columns. Rejected loans are about 27M rows by 9 columns. The original LendingClub release page is deprecated after the 2020 platform closure. — [Nguyen, Credit Score book, Appendix C](https://mikenguyen13.github.io/credit_score/appendices/C-datasets.html)
- Another analysis reports the accepted file at about 2.3M rows, 151 columns and 1.6 GB, and the rejected file at "over 16 million" rows with only nine features. This conflicts with the about-27M figure above, possibly because of a different snapshot. — [gegznav Lending Club analysis](https://gegznav.github.io/ds-projects/lending-club)
- LendingClub removed rejected loans from its own site sometime in 2019, and its download page carried a "scary copyright notice". — [nateGeorge preprocess_lending_club_data](https://gh.r-mj.com/nateGeorge/preprocess_lending_club_data)

### Inferences
- (From prior knowledge, unverified) The rejected file's 9 columns are Amount Requested, Application Date, Loan Title, Risk_Score, Debt-To-Income Ratio, Zip Code (3-digit), State, Employment Length and Policy Code. It has no reason codes.
- (From prior knowledge, unverified) The accepted file mixes origination features (fico_range_low/high, dti, annual_inc, emp_length, home_ownership, delinq_2yrs, inq_last_6mths, revol_util, addr_state, zip_code) with post-origination fields (total_pymnt, last_pymnt_amnt, recoveries, last_fico_range). These leak the outcome and must be dropped.
- There are no protected attributes. Only zip3 and state are available as geographic proxies.

### Gaps
- No primary statement from LendingClub on the current legal status of its historical data was found.

## Q6. German Credit (Statlog) vs South German Credit, Give Me Some Credit, Australian, CARLA and OpenML benchmarks

### Takeaway
Use South German Credit (UCI 522, CC BY 4.0, 1,000 rows, 1973–75) rather than Statlog German. Grömping (2019) showed that the Statlog coding is badly wrong (for example, foreign_worker is reversed). Give Me Some Credit (Kaggle 2011, 150k rows, 10 features) is real and widely used for recourse (it is in CARLA). It is a competition dataset with no protected attributes except age, and its lateness counts contain sentinel codes.

### Cited Findings
- South German Credit (UCI 522):
  - Licence CC BY 4.0; 1,000 credits (700 good, 300 bad, with bad credits heavily oversampled); 20 predictors plus target `credit_risk`; no missing values; data from 1973–1975; donated 28 Nov 2019; DOI 10.24432/C5X89F.
  - Variables: status, duration, credit_history, purpose, amount, savings, employment_duration, installment_rate, personal_status_sex, other_debtors, present_residence, property, age, other_installment_plans, housing, number_credits, job, people_liable, telephone, foreign_worker.
  
  — [UCI 522](https://archive.ics.uci.edu/dataset/522/south+german+credit)
- UCI states that the Statlog version "has coding errors" and "does not come with any background information". The South German version corrects the coding based on Open Data LMU (2010). — [UCI 522](https://archive.ics.uci.edu/dataset/522/south+german+credit)
- Citation: Grömping, U. (2019), *South German Credit Data: Correcting a Widely Used Data Set*, Report 4/2019, Reports in Mathematics, Physics and Chemistry, Beuth University of Applied Sciences Berlin (PDF: http://www1.beuth-hochschule.de/FB_II/reports/Report-2019-004.pdf). In the Statlog version the foreign_worker coding is reversed. — [rchallenge docs](https://search.r-project.org/CRAN/refmans/rchallenge/html/german.html); [Fabris et al., Algorithmic Fairness Datasets, arXiv 2202.01711](https://arxiv.org/pdf/2202.01711)
- Statlog German Credit: UCI id 144, DOI 10.24432/C5NC77, 1,000 rows, 20 features, about 30% bad. — [Nguyen, Appendix C](https://mikenguyen13.github.io/credit_score/appendices/C-datasets.html)
- Give Me Some Credit: Kaggle 2011; `cs-training.csv` has 150,000 rows by 11 columns and `cs-test.csv` has 101,503 rows without the target; terms are Kaggle competition rules (academic and internal use, no raw redistribution). — [Nguyen, Appendix C](https://mikenguyen13.github.io/credit_score/appendices/C-datasets.html)
- Give Me Some Credit column example: NumberOfTime30-59DaysPastDueNotWorse is the "number of times borrower has been 30-59 days past due but no worse in the last 2 years". OpenML mirrors include d/45577, d/44089 and d/46518. — [OpenML d/45577](https://api.openml.org/d/45577); [empulse docs](https://empulse.readthedocs.io/en/latest/guide/datasets/give_me_some_credit.html)
- CARLA (pip `carla-recourse`) ships Adult, COMPAS, Give Me Some Credit and HELOC as its benchmark datasets. It describes Give Me Some Credit as 150,000 individuals from the 2011 Kaggle competition. — [CARLA GitHub](https://github.com/carla-recourse/CARLA)

### Inferences
- (From prior knowledge, unverified) Give Me Some Credit's three past-due count columns contain the sentinel values 96 and 98 in a few hundred rows. MonthlyIncome and NumberOfDependents have missing values. Its other fields are RevolvingUtilizationOfUnsecuredLines, age, DebtRatio, NumberOfOpenCreditLinesAndLoans, NumberRealEstateLoansOrLines and NumberOfTime60-89DaysPastDueNotWorse, NumberOfTimes90DaysLate, with target SeriousDlqin2yrs.
- (From prior knowledge, unverified) Australian Credit Approval (Statlog, UCI 143) has 690 rows with *anonymised* attribute names (A1–A14), so it is useless for human-readable reasons.
- folktables is US Census ACS (income, employment and similar tasks), not credit, so it is out of scope as a credit dataset.
- South German's personal_status_sex mixes sex and marital status, and even the corrected version cannot fully separate them for all categories. Its 1,000 rows from the 1970s are a weak base for a model, but fine for a bias-test toy.

### Gaps
- The Australian dataset's licence and size were not verified in this session.
- Give Me Some Credit's sentinel 96/98 values were not confirmed by a fetched source.

## Q7. Indian real data sources: is any public Indian loan-level or bureau data real?

### Takeaway
No open, real, borrower-level Indian credit-bureau dataset was found. Bureau data (CIBIL, Experian, Equifax, CRIF) is consent-gated by RBI rules, and RBI's loan-level BSR-1 is supervisory, not public. The one plausible *real* Indian loan-level dataset is the L&T Financial Services vehicle-loan default data (Analytics Vidhya "FinHack", 2019; about 233k rows by 41 columns, with a bureau score PERFORM_CNS.SCORE and Aadhaar/PAN/voter-ID *flags*). Its Kaggle copies have licence "Unknown". The popular Kaggle "Indian loan approval" (CIBIL score) and Analytics Vidhya "Dream Housing Finance" datasets have no documented provenance and should be treated as synthetic or unverified. The Account Aggregator sandboxes (Setu, Finvu) provide *mock* bank-statement data only.

### Cited Findings
- L&T vehicle loan data: it comes from L&T Financial Services and Analytics Vidhya's "DataScience FinHack" competition; one Kaggle copy has 233,154 rows and 41 columns. PERFORM_CNS.SCORE is the bureau score, with a companion text-description column. The target `loan_default` flags a missed first EMI. Columns include Aadhaar, PAN and voter-ID flags plus IDs such as UniqueID and Employee_code_ID. — [Jovian notebook](https://jovian.ai/akarhade5/loan-prediction); [sowmyamanojna report](https://sowmyamanojna.github.io/Loan-Default-Prediction/docs/report.pdf); [RPubs](https://rstudio-pubs-static.s3.amazonaws.com/523852_e9f2abf3ebff486c8ed0fb0920d84b22.html)
- Kaggle copy `avikpaul4u/vehicle-loan-default-prediction`: licence Unknown; 63,413,657 bytes; last updated 2019-11-12. Its description mentions loanee demographics, loan details and credit bureau history. — [Kaggle API view](https://www.kaggle.com/api/v1/datasets/view/avikpaul4u/vehicle-loan-default-prediction)
- Kaggle `architsharma01/loan-approval-prediction-dataset` ("Loan-Approval-Prediction-Dataset"): MIT licence; about 384 KB; updated 2023-07-16. It has CIBIL score, income, employment status, loan term, loan amount, asset values and loan status. Its page does not state a source or whether the data is synthetic. — [Kaggle API view](https://www.kaggle.com/api/v1/datasets/view/architsharma01/loan-approval-prediction-dataset)
- Analytics Vidhya "Loan Prediction" practice problem ("Dream Housing Finance"): 614 training rows by 13 columns and 367 test rows. It has Gender, Married, Education, Dependents, income, LoanAmount and Credit_History. No collection provenance was found, and only marketing copy calls it "real bank loan data". — [GitHub mirror](https://github.com/shrikant-temburwar/Loan-Prediction-Dataset); [Analytics Vidhya](https://www.analyticsvidhya.com/blog/2022/05/loan-prediction-problem-from-scratch-to-end/)
- RBI's 2018 Public Credit Registry task-force report:
  - Credit data is split across four private bureaus.
  - BSR-1 is a loan-level statistical return with no amount threshold.
  - The proposed registry would make access to a borrower's data "dependent on the borrower's consent".
  
  This shows there is no open loan-level release. — [RBI PCR report](https://rbi.org.in/Scripts/PublicationReportDetails.aspx?ID=895)
- RBI credit-information-reporting directions standardise formats for individual, corporate and microfinance segments. This data goes to licensed credit bureaus, not to the public. — [RBI CIC reporting directions](https://website.rbi.org.in/documents/d/rbi/commercial-banks-credit-information-reporting)
- The Setu Account Aggregator sandbox's mock FIP returns JSON or XML. A DEPOSIT account has 15–30 transactions over 6 months. Custom mock data is on request. Schemas follow ReBIT FI types (api.rebit.org.in). The Finvu sandbox also loads test accounts that follow ReBIT schemas. — [Setu FI data types](https://docs.setu.co/data/account-aggregator/fi-data-types); [Setu mock FIP custom data](https://support.setu.co/support/solutions/articles/81000417391-custom-financial-data-generation-in-setu-mock-fips); [Sahamati AA hackathon FAQ](https://sahamati.org.in/account-aggregator-hackathon-tech-faq/); [Finvu sandbox](https://finvu.github.io/sandbox/get_started)

### Inferences
- For an India-flavoured demo, the honest framing is: "real-data validation on Taiwan, HMDA and HELOC; Indian personas are synthetic, with a bank-statement shape modelled on the ReBIT Deposit schema". The AA mock data is synthetic and must be labelled so.
- The L&T vehicle-loan data is the only candidate for "real Indian loan-level" data. Its licence is unknown (it originated as hackathon data), so use it only for internal validation, not shipped screens, unless a human confirms the terms.
- (From prior knowledge, unverified) The `architsharma01` dataset has values that look too regular to be real (for example, CIBIL scores spread uniformly from 300 to 900 with near-deterministic approval by score), which suggests it is synthetic. Do not call it real.
- (From prior knowledge, unverified) RBI DBIE and data.gov.in publish only aggregates (for example, sectoral credit by bank group or state-wise priority-sector lending). They are useful for slide context but have no loan-level rows.

### Gaps
- The L&T/LTFS data's original terms on Analytics Vidhya could not be read, so its licence is unknown.
- No search reached data.gov.in or MFIN/SIDBI pages directly. No loan-level release from them was found, but they were not exhaustively checked.

## Q8. Which datasets can be fetched by script without login (OpenML, UCI, sklearn fetchers)?

### Takeaway
No login is needed for UCI Taiwan (`ucimlrepo.fetch_ucirepo(id=350)`), UCI South German (id 522), Statlog German (id 144), OpenML HELOC (45553, ARFF or Parquet URL), OpenML Give Me Some Credit mirrors (for example 45577), and HMDA through the FFIEC Data Browser CSV API. A Kaggle account (and rule acceptance for competitions) is needed for Home Credit, the original Give Me Some Credit, Lending Club and the L&T vehicle loan data.

### Cited Findings
- UCI 350 and 522 list `ucimlrepo` ids 350 and 522. — [UCI 350](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients); [UCI 522](https://archive.ics.uci.edu/dataset/522/south+german+credit)
- OpenML HELOC 45553 has direct ARFF and Parquet download URLs. — [OpenML JSON d/45553](https://www.openml.org/api/v1/json/data/45553)
- The HMDA Data Browser API serves CSV with no authentication mentioned. — [FFIEC Data Browser API](https://ffiec.cfpb.gov/documentation/api/data-browser/)
- CARLA's `OnlineCatalog("heloc" | "give_me_some_credit" | "adult" | "compas")` downloads preprocessed versions. — [CARLA GitHub](https://github.com/carla-recourse/CARLA)
- Freddie Mac (Single-Family Loan-Level) and Fannie Mae (Single-Family Loan Performance) data: each covers more than 50M loans with monthly performance files, and both need a click-through registration. — [Nguyen, Appendix C](https://mikenguyen13.github.io/credit_score/appendices/C-datasets.html); [Freddie Mac](https://www.freddiemac.com/research/datasets/sf-loanlevel-dataset)

### Inferences
- Summary matrix for the team. Synthetic datasets are excluded; all rows below are real data unless marked.

| Dataset | Real? | Rows × cols | Protected attrs | Status history + payment amounts | Human-readable | Login | Licence for demo |
|---|---|---|---|---|---|---|---|
| UCI Taiwan (350) | Real, TW 2005 | 30,000 × 23 | SEX, AGE, MARRIAGE, EDUCATION | **Yes** (PAY_k + BILL_AMT + PAY_AMT, 6 months) | Yes | No | CC BY 4.0 (attribution) |
| FICO HELOC | Real, US | 10,459 (9,871 cleaned) × 24 | None | No (counts only) | Yes | FICO form; OpenML mirror no | Custom FICO, unclear |
| HMDA (state subset) | Real, US public record | Millions per year nationally | Race, ethnicity, sex, age bin | No | Yes, with **actual denial reasons** | No | Public record |
| Home Credit | Real | 307,511 × 122 plus 7 tables (2.5 GB) | CODE_GENDER, age (DAYS_BIRTH) | **Yes** (installments due vs paid; bureau monthly status) | Yes | Kaggle + rules | Competition rules, no redistribution |
| Lending Club | Real, US 2007–18 | ~2.26M × 151 accepted; rejected × 9 | None (zip3, state) | Partial (post-origination payment totals, leaky) | Yes | Kaggle | CC0 (Kaggle mirror) |
| South German (522) | Real, DE 1973–75 | 1,000 × 21 | personal_status_sex, age, foreign_worker | No | Yes | No | CC BY 4.0 |
| Give Me Some Credit | Real, US 2011 | 150,000 × 11 | age only | Counts only | Yes | Kaggle (OpenML mirrors no) | Competition rules |
| L&T vehicle loan (India) | Likely real (hackathon) | ~233k × 41 | DOB, employment type (unverified) | Bureau score, delinquency counts (unverified) | Yes | Kaggle | Unknown |
| Kaggle "loan approval" (CIBIL) | Unverified, likely synthetic | small (384 KB) | — | No | Yes | Kaggle | MIT |
| AA sandbox (Setu/Finvu) | **Synthetic mock** | 15–30 txns per account | — | Bank-statement shape only | Yes | Sandbox signup | Sandbox terms |

- Recommendation for the Spashta Loans flow: use UCI Taiwan as the real-data validation set for the error detector (natural status-versus-payment mismatches, plus SEX and AGE for a proxy test). Use HELOC for reason quality, recourse and monotonicity. Use a small HMDA state-year subset for "model reasons vs lender-stated denial reasons" agreement. All three can be fetched offline-cacheable with no login and carry the clearest licences, apart from HELOC's FICO terms.

### Gaps
- Exact OpenML ids for faithful Taiwan and Give Me Some Credit copies were not individually verified (several mirrors exist with differing unique-value counts, per [OpenML d/45577](https://api.openml.org/d/45577) and [OpenML d/44089](https://api.openml.org/d/44089) search snippets).
- Whether `sklearn.datasets.fetch_openml` works for each id offline after caching was not tested in this session.
