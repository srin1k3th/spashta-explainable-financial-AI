# Real (and not-so-real) public datasets for bank product recommendation and payment fraud, for an offline 24-hour XAI build

Research date: 17 Dec 2026. Kaggle pages render with JavaScript and could not be fetched directly in this session (fetches of the Santander and IEEE-CIS rules pages returned only the page title). Licence and rule facts for Kaggle-hosted data therefore come from secondary sources and are flagged where unverified.

## Q1. Product recommendation: Santander Product Recommendation and other real bank offer/product datasets

### Takeaway
Santander Product Recommendation is the only large, real, multi-product bank dataset with customer attributes (sex, age, income, segment) and monthly holdings over ~1.5 years, but it is Kaggle competition data (rules acceptance needed; competition rules normally restrict use outside the competition, which I could not verify by fetch). UCI Bank Marketing is real, small, single-product (term deposit), CC BY 4.0, and the cleanest licence for a demo. No public real dataset found pairs customers with multiple concrete offers and their prices/APRs; the closest real price data are product-level (CFPB TCCP credit-card APRs) or loan-level (HMDA mortgage interest_rate/rate_spread), both US.

### Cited Findings

**Santander Product Recommendation (Kaggle competition, 2016)**
- Host Santander; prize $60,000; metric MAP@7; ran 26 Oct 2016 to 21 Dec 2016. Competition URL: kaggle.com/c/santander-product-recommendation — [search summary of GitHub solution repos](https://github.com/kweonwooj/kaggle_santander_product_recommendation)
- Monthly snapshots starting 2015-01-28; task is to predict which products existing customers add in 2016-06-28 relative to holdings at 2016-05-28 — [syllogismos blog](https://syllogismos.github.io/blog/2017/01/02/santander-product-recommendation-kaggle)
- train_ver2.csv ~13.65 million rows; 956,646 unique customer codes (`ncodpers`); one month (June 2015) has 631,957 rows; train/test split by time — [syllogismos blog](https://syllogismos.github.io/blog/2017/01/02/santander-product-recommendation-kaggle)
- Customer attributes include `ind_empleado` (employee status), `pais_residencia` (country, mostly ES), `sexo` (coded H/V), `age`, `renta` (gross household income), `segmento` (01 VIP / 02 individuals / 03 college graduate), `canal_entrada` (joining channel code) — [syllogismos blog](https://syllogismos.github.io/blog/2017/01/02/santander-product-recommendation-kaggle)
- 24 product flags (`ind_*_ult1`): savings account, guarantees, current account, derivada account, payroll account, junior account, más particular, particular, particular plus, short/medium/long-term deposits, e-account, funds, mortgage, pensions (x2), loans, taxes, credit card, securities, home account, payroll, direct debit — [syllogismos blog](https://syllogismos.github.io/blog/2017/01/02/santander-product-recommendation-kaggle)
- No source fetched in this session states the Santander data licence; the general advice is to check the competition's Rules and Data tabs — [web search result summary](https://kaggle.com/terms)
- Kaggle competition data can be added to notebooks only after the rules are accepted — [InfoWorld](https://www.infoworld.com/article/3564164/kaggle-where-data-scientists-learn-and-compete.html)

**UCI Bank Marketing (real Portuguese bank, term-deposit telemarketing)**
- Source: Moro, Rita, Cortez; paper "A data-driven approach to predict the success of bank telemarketing", Decision Support Systems 2014; donated 13 Feb 2012 — [UCI](https://archive.ics.uci.edu/dataset/222/bank+marketing)
- Data from May 2008 to Nov 2010; files bank-full.csv (45,211 rows, 17 inputs), bank-additional-full.csv (41,188 rows, 20 inputs), plus 10% samples; zip ~1 MB (999.8 KB) — [UCI](https://archive.ics.uci.edu/dataset/222/bank+marketing)
- Target `y`: subscribed a term deposit (yes/no). Fields: age, job (12 cats), marital, education, default, balance (avg yearly, EUR), housing, loan, contact, day, month, duration (seconds of last call), campaign, pdays, previous, poutcome — [UCI](https://archive.ics.uci.edu/dataset/222/bank+marketing)
- UCI flags age, job, marital and education as "Demographic" — [UCI](https://archive.ics.uci.edu/dataset/222/bank+marketing)
- Licence: CC BY 4.0; DOI 10.24432/C5K306; download https://archive.ics.uci.edu/static/public/222/bank+marketing.zip — [UCI](https://archive.ics.uci.edu/dataset/222/bank+marketing)
- Caveats: `duration` is known only after the call (outcome leakage if used for prediction; this is an inference from the field definition, the UCI page gives no warning); metadata inconsistencies (16 vs 17 vs 20 features, "unknown" categories, `contact` missing values) — [UCI](https://archive.ics.uci.edu/dataset/222/bank+marketing)

**Real price/APR data (for "ranking departs from a disclosed metric")**
- CFPB Terms of Credit Card Plans (TCCP) survey: twice-yearly public data on card products from 150+ issuers; data dictionary includes median purchase APRs at origination by credit-score tier (lower/middle/higher), balance-transfer and cash-advance APR indicators — [CFPB TCCP about](https://www.consumerfinance.gov/consumer-tools/credit-cards/explore-cards/about); [data dictionary](https://consumerfinance.gov/data-research/credit-card-data/terms-credit-card-plans-survey/data-dictionary)
- CFPB retired its interactive card-comparison tool, but raw TCCP data remain available — [CFPB](https://www.consumerfinance.gov/consumer-tools/credit-cards/explore-cards/)
- CFPB's small-vs-large-issuer APR conclusions are disputed by the Consumer Bankers Association (credit unions capped at 18% included) — [Consumer Finance Monitor](https://www.consumerfinancemonitor.com/?p=41326)
- HMDA (US mortgages, real, loan-level, modified for privacy): public LAR schema includes `interest_rate`, `rate_spread` (APR minus APOR), `applicant_sex`, `applicant_age`, `applicant_race_1..5`; 2024 data on the FFIEC HMDA platform (ffiec.cfpb.gov/data-publication/modified-lar) — [FFIEC public LAR schema](https://ffiec.cfpb.gov/documentation/publications/loan-level-datasets/public-lar-schema); [LAR data fields](https://ffiec.cfpb.gov/documentation/publications/loan-level-datasets/lar-data-fields/); [CFPB 2024 HMDA release](https://www.consumerfinance.gov/about-us/newsroom/2024-hmda-data-on-mortgage-lending-now-available/)
- No public dataset of consumer loan offers with rates (multiple offers per customer) was found — [search over CFPB public data inventory](https://www.consumerfinance.gov/data-research/public-data-inventory/)

**Indian / insurance cross-sell**
- Searches did not surface the Analytics Vidhya "Health Insurance Cross Sell" dataset or any real Indian bank product-holding dataset — [search results](https://dev.to/adwaith0/how-to-generate-synthetic-upi-transaction-data-for-fraud-detection-1k94)

### Inferences
- Santander is the only real candidate for "why this product and not that one" at customer level, and its fields are human-readable (age, income, segment, tenure, channel, current holdings), so reasons like "you already hold a payroll account; customers like you most often add X next" are feasible. But it has no prices, APRs or offer terms, so it cannot test "ranking departs from total cost of credit"; and it includes `sexo` and `age`, which Spashta's red lines treat as sensitive (never a plain reason).
- Santander is Spanish, 2015–2016, Kaggle competition data: treat as "use for research/education only, do not redistribute, do not ship in the repo"; for a public demo, prefer Spashta's own synthetic R3 fixture and cite Santander only as a reference if the rules are checked by a human.
- UCI Bank Marketing is the safest real dataset licence-wise (CC BY 4.0, ~1 MB, offline-friendly), but it is a single offer (term deposit, yes/no), so it supports "why was I contacted/offered" rather than "why this not that".
- For a disclosed-metric ranking test with real prices, CFPB TCCP (product-level APRs by credit tier) could be used to build realistic product menus; HMDA's interest_rate/rate_spread with sex/age/race is the only large real source where offered price and protected attributes co-occur (US mortgages, not India). Both are US government public data; licence terms (US public domain) were not explicitly confirmed in fetched text.
- No real Indian product-recommendation or offer-APR dataset appears to exist publicly; Spashta's synthetic Recommendations fixture is the honest choice, labelled synthetic.

### Gaps
- Exact Santander licence/rules text (Kaggle pages could not be rendered). Commonly, Kaggle competition rules restrict competition data to competition participation and non-commercial/academic use and forbid redistribution, but I could not quote this for Santander — a human should read kaggle.com/c/santander-product-recommendation/rules.
- Santander test-set size and compressed file size not confirmed.
- Santander Customer Transaction Prediction (2019) not researched in this session; from general knowledge its 200 features are anonymised `var_0..var_199`, making it useless for customer-readable reasons (unverified here).
- Health Insurance Cross Sell (Analytics Vidhya) provenance and licence not found.

## Q2. Fraud datasets: IEEE-CIS, ULB, BAF, PaySim, Sparkov, Elliptic, Indian/UPI

### Takeaway
Real fraud datasets are either masked (IEEE-CIS: real Vesta e-commerce data, many fields masked, competition rules) or PCA-transformed (ULB: V1–V28, DbCL 1.0), so neither yields customer-readable reasons. BAF (Feedzai, NeurIPS 2022) is synthetic-generated-from-real (CTGAN on Laplace-noised real data) with protected attributes, but it is account-opening fraud, not payments, and has no customer history. PaySim (simulated from real African mobile-money logs) and Sparkov (fully simulated, CC0) have customer IDs and time, so they support "unusual for you" reasons, but they are not real. No public, real, transaction-level UPI or Indian fraud dataset was found.

### Cited Findings

**IEEE-CIS Fraud Detection (Vesta, Kaggle 2019)**
- 590,540 transactions, 20,663 fraudulent (3.5%) — [NVIDIA blog](https://developer.nvidia.com/blog/leveraging-machine-learning-to-detect-fraud-tips-to-developing-a-winning-kaggle-solution)
- Amazon Fraud Dataset Benchmark lists it as card-not-present, real (anonymised), 67 features used, licence = "competition rules"; you must join the competition from your Kaggle account or the API returns 403 — [amazon-science/fraud-dataset-benchmark](https://github.com/amazon-science/fraud-dataset-benchmark)
- `TransactionDT` is a timedelta from a reference datetime, not a real timestamp; `card1`–`card6` are payment-card info (e.g., card type); field meanings are masked and "a pairwise dictionary is not provided for privacy protection and contract agreement" — [GitHub shejz](https://www.github.com/shejz/IEEE-CIS-Fraud-Detection); [Medium](https://medium.com/@mr.priyankmishra/a-realistic-approach-to-ieee-cis-fraud-detection-25faea54137)
- Label `isFraud` 0/1; no fetched source defined how it was assigned (e.g., chargeback) — [GitHub shejz](https://www.github.com/shejz/IEEE-CIS-Fraud-Detection)

**ULB / Worldline Credit Card Fraud (Kaggle mlg-ulb/creditcardfraud)**
- 284,807 transactions, 28 PCA features, 0.18% fraud, licence ODC Database Contents License (DbCL) 1.0, real (PCA-transformed) — [amazon-science/fraud-dataset-benchmark](https://github.com/amazon-science/fraud-dataset-benchmark)
- European cardholders, September 2013; features are principal components with generic names V1, V2…, "leaving no useful real-world information for the users, and making it impossible to study algorithmic fairness" — [BAF paper, NeurIPS 2022](https://arxiv.org/pdf/2211.13358)
- Collected in a research collaboration of Worldline and ULB's Machine Learning Group — [search summary / Packt](https://subscription.packtpub.com/book/data/9781789612851/14/ch14lvl1sec58/getting-familiar-with-the-dataset)
- Licence is DbCL 1.0, not ODbL (the brief's "ODbL" is not supported by any source found) — [amazon-science/fraud-dataset-benchmark](https://github.com/amazon-science/fraud-dataset-benchmark)

**Bank Account Fraud (BAF) suite, Feedzai, NeurIPS 2022**
- Online bank account-opening fraud at a large consumer bank; each row is one application; label `is_fraud`; 8 months (Feb–Sep); monthly fraud prevalence 0.85%–1.5% in the original data — [BAF paper](https://arxiv.org/pdf/2211.13358)
- Generation: reduced to 30 features (from LightGBM importance, then manual selection for interpretability); each column perturbed with a Laplacian noise mechanism for a differential-privacy budget ε before training; age and income categorised; CTGAN models trained (70 trained by random search); a `month` column added; 2.5M samples drawn then subsampled to 1M per dataset matching monthly distribution — [BAF paper](https://arxiv.org/pdf/2211.13358)
- Six datasets (Base + Variants I–V), 1M rows each; protected attributes `customer_age`, `income`, `employment_status`; suggested split months 1–6 train, 7–8 test; metric TPR at 5% FPR; fairness via FPR ratio (predictive equality) — [BAF paper](https://arxiv.org/pdf/2211.13358); [NeurIPS proceedings](https://proceedings.nips.cc/paper_files/paper/2022/file/d9696563856bd350e4e7ac5e5812f23c-Paper-Datasets_and_Benchmarks.pdf)
- Variants: Base (group-size and prevalence disparity, ~77/23 age split, fraud 0.9% vs 1.8%); I (stronger group-size disparity, minority ~10%); II (equal sizes, prevalence 0.4% vs 1.9%); III (separability disparity via two appended features); IV (prevalence disparity only in first 6 months); V (separability bias only in first 6 months) — [ar5iv HTML of BAF paper](https://ar5iv.labs.arxiv.org/html/2211.13358)
- Older applicants show higher fraud rates in the original data (fraudsters impersonate older people, who get larger credit lines) — [BAF paper](https://arxiv.org/pdf/2211.13358)
- Each row gets a unique identifier derived from feature values so no repetition between real and generated data; no per-customer history described — [BAF paper](https://arxiv.org/pdf/2211.13358)
- Download via Kaggle: https://www.kaggle.com/datasets/sgpjesus/bank-account-fraud-dataset-neurips-2022 (parquet or CSV) — [feedzai/bank-account-fraud](https://github.com/feedzai/bank-account-fraud)
- GitHub repo LICENSE is Apache 2.0, with a header "For commercial uses of the code please contact oss-licenses@feedzai.com"; this covers the repo/code, the dataset licence was not stated on the pages fetched — [LICENSE](https://raw.githubusercontent.com/feedzai/bank-account-fraud/main/LICENSE)
- Paper text says the data has "informative feature names" are lacking in ULB and that PaySim has informative names but no sensitive attributes — [BAF paper](https://arxiv.org/pdf/2211.13358)
- The paper's appendix correlation table shows anonymised `feat_1..feat_25` alongside named protected attributes — [ar5iv](https://ar5iv.labs.arxiv.org/html/2211.13358); this conflicts with the widely used Kaggle release, which (from general knowledge, not verified in this session) has named columns such as `income`, `name_email_similarity`, `velocity_6h`, `credit_risk_score`, `proposed_credit_limit`, `device_os`, `month`.

**PaySim (Lopez-Rojas, Elmir, Axelsson, EMSS 2016)**
- Simulates mobile-money transactions based on real transaction logs of a mobile money service in an African country (multinational company); Kaggle version scaled to 1/4 of the original — [GitHub mirror BBQtime](https://github.com/BBQtime/Synthetic-Financial-Datasets-For-Fraud-Detection); [PaySim paper PDF](https://ddd.uab.cat/pub/poncom/2014/128517/ssc14_a2014a86iENG.pdf)
- 6,362,620 transactions, 5 transaction types, 8,213 frauds (0.13%) — [arXiv 2607.19266](https://arxiv.org/pdf/2607.19266)
- Also on Mendeley as "Synthetic Mobile Money Transaction Dataset" — [Mendeley](https://data.mendeley.com/datasets/zhj366m53p)
- BAF authors describe PaySim as a suite of 5 synthetic datasets with informative feature names but no sensitive attributes — [BAF paper](https://arxiv.org/pdf/2211.13358)
- A Zenodo UPI-fraud study used a "large online payments fraud dataset" of 6.3M+ records — [Zenodo 17551619](https://zenodo.org/records/17551619) (the size matches PaySim; see Inferences)

**Sparkov (Kaggle kartik2112/fraud-detection)**
- Synthetic, CC0 1.0, 1,316,675 rows, 17 features used, 5.7% fraud (train), card-not-present — [amazon-science/fraud-dataset-benchmark](https://github.com/amazon-science/fraud-dataset-benchmark)
- Generated with the Sparkov Data Generation tool; 1,000 customers, 800 merchants; timeframe reported inconsistently (6 months vs Jan 2019–Dec 2020) — [Fraud Dataset Benchmark paper](https://arxiv.org/html/2208.14417v3); [baselight listing](https://baselight.app/u/kaggle/dataset/kartik2112_fraud_detection)
- Columns include `cc_num`, `trans_num`, `unix_time`, `merchant`, `category`, `amt`, `job`, cardholder and merchant location; ~22 features — [Stirling project write-up](https://cs.stir.ac.uk/courses/it/projects/PastProjects/exemplars/Guneet_Kaur.pdf)

**Elliptic (Bitcoin)**
- 203,769 transaction nodes, 234,355 edges, 166 features (94 local + 71/72 aggregate), all except time step anonymised and standardised; 2% illicit, 21% licit, 77% unknown — [arXiv 1908.02591](https://arxiv.org/abs/1908.02591v1); [arXiv 2005.14635](https://arxiv.org/pdf/2005.14635)
- Elliptic++ adds 822,942 wallet addresses; authors note feature meanings are not fully described for IP reasons — [arXiv 2306.06108](https://arxiv.org/pdf/2306.06108)
- A Hugging Face mirror lists MIT, but that is third-party repackaging; original licence not confirmed — [HF yhoma](https://huggingface.co/datasets/yhoma/elliptic-bitcoin-dataset/blob/main/README.md)

**Indian / UPI**
- No public transaction-level NPCI fraud data found; government figures are aggregates (e.g., 13.42 lakh UPI fraud incidents, Rs 1,087 crore in FY24) — [YourStory](https://yourstory.com/2025/12/upi-frauds-peak-in-fy24-show-signs-of-decline-parliament-data); [Lok Sabha answer](https://eparlib.sansad.in/bitstream/123456789/3018042/1/AU2481_5bIzKk.pdf)
- Mendeley "Digital_Payments_2025_Dataset" is synthetic, aggregate monthly, no fraud labels — [Mendeley](https://data.mendeley.com/datasets/7c6pwhj2h6)
- A Kaggle "UPI payment" dataset has 1,000 rows of simulated transactions — [baselight](https://baselight.app/u/kaggle/dataset/willianoliveiragibin_upi_payment)
- IIT Kharagpur ASIA CCS '26 UPI-fraud paper links a UPI simulator, not a real data release — [IIT KGP PDF](https://cse.iitkgp.ac.in/~mainack/publications/upifraud-2026-asiaccs.pdf)
- LocalCircles survey: 1 in 5 UPI users faced fraud in 3 years, 51% did not complain — [Business Standard](https://www.business-standard.com/finance/news/upi-transaction-fraud-india-survey-one-in-five-users-hit-localcircles-125062601141_1.html)

### Inferences
- Real vs synthetic, precisely: IEEE-CIS = real (masked); ULB = real (PCA-transformed); BAF = synthetic generated from real data (CTGAN on DP-noised real data); PaySim = agent-based simulation calibrated on real logs (synthetic); Sparkov = fully simulated; Elliptic = real (anonymised features, crypto). Every "UPI fraud" dataset found is synthetic or aggregate. The 6.3M-row "online payments fraud" sets used in Indian UPI papers are almost certainly PaySim relabelled (matching row count), so they are not Indian and not real.
- Customer-understandable reasons: ULB cannot (V1–V28). IEEE-CIS mostly cannot (masked C/D/M/V groups; only amount, product code, card type, email domain, device type are readable). Elliptic cannot. BAF can give readable application-level reasons (device, velocity, email similarity, address tenure) if the Kaggle columns are as named, but it is account opening, not "why was my payment blocked". PaySim and Sparkov can give readable payment reasons (amount, type, merchant category, time, location).
- "Reasons relative to the customer's own history" needs a customer/card id plus timestamps: Sparkov (cc_num + unix_time) and PaySim (nameOrig + step, per general knowledge of its schema; schema not fetched) support it; IEEE-CIS only partially (no explicit customer id; card1+addr1 etc. are used as proxy ids, and TransactionDT is relative); ULB (no id, Time in seconds) and BAF (one row per application) do not.
- Licences for a demo: Sparkov CC0 (freest); ULB DbCL 1.0 (database contents licence, generally permits use); BAF dataset licence unconfirmed (code repo Apache 2.0 with commercial-contact note); PaySim licence unconfirmed; IEEE-CIS is competition data (must accept rules; do not redistribute).
- For Spashta's Fraud flow (Irfan, UPI, "against own last 30 days"), no real dataset fits; the team's own synthetic generator remains right for the demo. If a "proper" real benchmark is wanted for the slide, IEEE-CIS (real, but masked) or BAF (synthetic-from-real, protected attributes, for a fairness side-check) are the defensible choices; both must be labelled precisely.

### Gaps
- Exact Kaggle competition rule text for IEEE-CIS (data use, redistribution) not fetched; the benchmark repo only links to the rules.
- BAF dataset licence on Kaggle (often cited as CC BY-NC-SA 4.0) not confirmed; the paper's checklist marked licence N/A per the ar5iv rendering.
- BAF full column list and exact overall fraud rate in Base.csv not confirmed from a primary source (the ar5iv rendering shows anonymised feat_1..feat_25 in an appendix table; the paper's Table 1 reports 1.8% in one context, which conflicts with the 0.85–1.5% monthly range).
- PaySim licence and exact column list (step, type, amount, nameOrig, oldbalanceOrg, newbalanceOrig, nameDest, isFraud, isFlaggedFraud, from general knowledge) not verified.
- Sparkov columns `trans_date_trans_time`, `gender`, `dob` not confirmed; timeframe conflicting.
- IEEE-CIS file sizes and full field groups (C1–C14, D1–D15, M1–M9, V1–V339, id_01–id_38, DeviceType, DeviceInfo) from general knowledge only.
- Elliptic2 not researched.
