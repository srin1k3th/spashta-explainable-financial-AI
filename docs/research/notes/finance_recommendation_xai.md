# Explainable AI for financial product recommendation (next-best-offer, cross-sell, loan/card matching, robo-advice): India with EU/UK/US comparison, as of Dec 2026

Status legend used throughout: **BINDING** (in force or issued as final), **FINAL-NOT-YET-EFFECTIVE**, **DRAFT** (consultation), **REPORT** (committee/advisory, not binding), **RESCINDED/CONTESTED**. Dates are the issuing or effective dates shown in the source. Research done 17 Dec 2026; roughly 24 tool calls; several items are secondary-source only and flagged.

## Q1. How do banks and fintechs use AI for product recommendation? (Concrete deployments, India first)

### Takeaway
In India, AI product recommendation shows up mainly as (a) pre-approved loan/insurance offers driven by propensity scoring over a large existing customer base (Bajaj Finance is the clearest disclosed case), (b) multi-lender loan marketplaces on payment apps (Paytm, PhonePe) that rank offers from several lenders, now under RBI's 2025 "unbiased display" rule, and (c) Account Aggregator (AA) data used to size offers. Public disclosures give scale numbers but almost never the explanation logic shown to customers.

### Cited Findings
- **Bajaj Finance / Bajaj Finserv:** the FY26 annual report frames "BFL 3.0 – A FINAI Company". It targets 200 million customers by FY2029 and lists 75+ AI applications to deploy in FY2026. The plan includes cross-selling across payments, deposits, insurance, investments and broking. — [Bajaj Finserv FY26 annual report](https://www.bajajfinserv.in/finserv-digital-annual-report-fy26/building-for-tomorrow-building-for-a-billion-futures.html)
- Bajaj Finserv FY26 reports "300+ Gen AI projects across companies". — [Bajaj Finserv FY26 annual report](https://www.bajajfinserv.in/finserv-digital-annual-report-fy26/index.html)
- The Bajaj Finserv ESG reports (FY25, FY26) describe using "data and technology to provide pre-approved loans/insurance to customers". FY26 reports ₹5,520 crore of loan disbursements "catalysed by advanced AI models" in FY2026, plus insurance revenue from "AI-driven propensity scoring and behavioural insights". No conversion-lift percentage is disclosed. — [Bajaj Finserv ESG FY26, Customer centricity](https://www.bajajfinserv.in/finserv-digital-esg-report-fy26-pdf/Customer-centricity-fy26.pdf); [ESG FY26 Manufactured & Intellectual Capital](https://www.bajajfinserv.in/finserv-digital-esg-report-fy26-pdf/Manufactured-and-Intellectual-Capital-fy26.pdf)
- **Caution:** a third-party site (matrixbcg.com) claims "20–30% higher conversion on pre-approved offers" for Bajaj. I found **no matching disclosure** in company reports, so don't use it. — [matrixbcg (unverified)](https://matrixbcg.com/products/bajajfinserv-business-model-canvas)
- **Paytm (lending marketplace):** Paytm's June 2026 RBI digital-lending disclosure says it ranks loan offers by "approval chances". The inputs include offered amount, lender system performance, pre-qualified offers and historical approval trends. This is the publicly pre-disclosed ranking metric that RBI DLD 2025 para 6 allows (see Q2). — [Paytm DLD disclosure, June 2026 (PDF)](https://paytm.com/loans-credit-cards/assets/pdf/rbiDld2026PlJune26.pdf)
- **PhonePe:** PhonePe Lending Services describes itself as a facilitator/LSP and lists partner lenders such as Aditya Birla Capital. I found no source describing AI- or AA-driven cross-sell logic at PhonePe. — [PhonePe lending disclosures](https://www.phonepe.com/lending/other-disclosures/)
- **Account Aggregator–driven offers:** Sahamati's H1 FY26 "Credit Reimagined" report says banks contribute nearly all the value in AA-enabled lending despite a small share of loan count. It reports 595.11 million cumulative fulfilled consents as of 30 Sep 2026 (per search summary; confirm in the PDF). — [Sahamati Credit Reimagined H1 FY26 (PDF)](https://sahamati.org.in/wp-content/uploads/2026/01/Credit-Reimagined-H1-FY26-Abridged-1.pdf)
- A CRIF–Sahamati study found AA-linked personal loans have a higher average ticket size. The coverage notes this is correlation, not proof that AA caused larger loans. — [Outlook Money](https://www.outlookmoney.com/banking/account-aggregator-loans-see-higher-average-ticket-size-more-first-time-borrowers-report)
- IDFC FIRST Bank markets AA-linked data sharing as a route to "higher loan offers" (bank marketing, promotional). — [IDFC FIRST blog](https://www.idfcfirst.bank.in/finfirst-blogs/personal-loan/account-aggregator-for-higher-loan-offers)
- Industry commentary describes 2026 lending moving from "AI tools" to "AI agents" that orchestrate multi-step lending workflows (vendor blog). — [M2P Fintech blog](https://m2pfintech.com/blog/how-ai-agents-are-redefining-the-lending-lifecycle/)
- Generic NBO architecture in banking is described by vendors: per-product propensity models plus an arbitration/business-rules layer. — [Dataiku, next best offer in banking](https://www.dataiku.com/blog/next-best-offer-banking) (vendor; not fetched in full)

### Inferences
- Indian NBO is a "propensity score × eligibility × business priority" ranking. The customer-visible artefact is a "pre-approved" badge with no reason. That makes "why X and not Y" an open space; RBI's 2026 dark-pattern rules (Q2) name pre-approved-loan urgency as a dark pattern.
- Multi-lender marketplaces (Paytm, PhonePe and other LSPs) now *must* show all matching offers and a pre-disclosed ranking metric. An XAI layer that explains rank position against that disclosed metric fits a binding rule directly.

### Gaps
- No primary source found for HDFC Bank, ICICI, SBI (YONO) or Axis NBO/cross-sell AI engines with technical detail; annual reports were not searched individually.
- No disclosed uplift or explanation UI from any Indian deployment.
- PhonePe's AI or AA use for offer targeting is undocumented in what I found.

## Q2. Indian regulation: mis-selling, suitability, FREE-AI, Digital Lending Directions 2025, SEBI IA/robo-advice, DPDP

### Takeaway
India now has *binding* rules that bite directly on AI product recommendation:
- RBI Digital Lending Directions 2025: unbiased multi-lender display, ranking only by a pre-disclosed metric, no dark patterns.
- RBI's 2026 Responsible Business Conduct amendments on mis-selling: suitability "even with consent", explicit consent, dark-pattern ban, full refund. Reported final, effective 1 Jan 2027.
- SEBI's Dec 2024 IA amendments: disclose AI tools; the adviser stays responsible for suitability.

The explainability and contestability asks come mainly from the **non-binding** FREE-AI report (Aug 2025).

### Cited Findings

**RBI Responsible Business Conduct (RBC) amendment on mis-selling, banks**
- **DRAFT, 11 Feb 2026:** *Draft RBI (Commercial Banks – Responsible Business Conduct) Amendment Directions, 2026*, ref. DOR.MCS.REC.No. /01-01-032/2025-26. Proposed effective date 1 Jul 2026 (para 3(2)). Key text:
  - para 4(20A) defines mis-selling as the sale of a financial product/service "whether own or third party, by a bank". Limb (1) covers products "neither suitable nor appropriate in view of the customer's profile even if with his / her explicit consent".
  - para 85I: "its suitability and appropriateness for the customer shall be determined by the bank".
  - para 4(13A): explicit consent is "a specific, informed and unambiguous indication of an individual's choice".
  - para 4(10B) defines a dark pattern as "any practice or deceptive design pattern using user interface or user experience interactions on any platform".
  - para 85K: disclosures "prominently disclosed at all points of sale / digital channels such as website, mobile app".
  - para 85U: no incentive "directly / indirectly received by the employees engaged in marketing / sales" (of third-party products).
  - para 85Y: post-sale customer feedback "within a period of 30 days from the sale", through a vertical not associated with the sale.
  - para 85ZA: on mis-selling, "refund the entire amount paid by the customer".
  - — [RBI draft RBC Amendment Directions 2026](https://rbi.org.in/scripts/bs_viewcontent.aspx?Id=4865)
- Press coverage of the draft: it bars conditional/forced bundling (own or third-party products), marketing third-party products as the bank's own, and dark patterns. Banks must publish their DSA/DMA lists. — [Moneylife](https://www.moneylife.in/article/bank-misselling-rbi-draft-rules-bar-incentives-forced-bundling-and-dark-patterns-by-banks/79655.html); [Business Today, 12 Feb 2026](https://www.businesstoday.in/personal-finance/insurance/story/rbi-proposes-full-refunds-and-stricter-rules-on-mis-selling-and-dark-patterns-in-financial-product-sales-515877-2026-02-12)
- **Reported FINAL-NOT-YET-EFFECTIVE, June 2026:** Business Today (16 Jun 2026) reports issued *Commercial Banks – Responsible Business Conduct – Second Amendment Directions*, effective **1 Jan 2027**. Per the article, the final text includes:
  - explicit consent (e.g. signed declaration or OTP), with products listed separately so customers can pick only the ones they want;
  - consent records kept for 1 year after the contract ends;
  - the consent default must be "No / I do not agree", and the user cannot proceed without going through the T&Cs;
  - no compulsory bundling of third-party products;
  - a dark-pattern ban covering false urgency/scarcity, explicitly "luring customers with pre-approved loans by claiming rates will rise", drip pricing, subscription traps and forced action.
  - — [Business Today explainer, 16 Jun 2026](https://www.businesstoday.in/amp/industry/banks/story/bt-explainer-how-rbi-plans-to-stop-product-mis-selling-deceptive-digital-practices-by-lenders-537057-2026-06-16)
  - **Status conflict:** the draft proposed 1 Jul 2026, BT reports final with 1 Jan 2027. The BT article did not mention whether the suitability definition or the full-refund clause survived. The RBI circular index lists a "Second Amendment Directions, 2026" — [RBI circular index](https://rbi.org.in/SCRIPTS/BS_CircularIndexDisplay.aspx?Id=13485). Final text not verified directly; mark as "reported final, verify on rbi.org.in".
- Analyst view: the RBC draft turns mis-selling into a *proof* problem, because banks must evidence consent and suitability. — [Forrester blog](https://www.forrester.com/blogs/the-consent-deficit-rbis-draft-rbc-directions-turn-mis-selling-into-a-proof-problem)
- A separate RBI **DRAFT** (March 2026) on advertising by REs is summarised by Khaitan & Co. Not read in detail. — [Khaitan ERGO, 5 Mar 2026 (PDF)](https://www.khaitanco.com/sites/default/files/2026-03/ERGO%20-%20RBI%20Draft%20Amendments%20on%20Advertising%20by%20REs%20-%205%20March%202026.pdf)

**RBI (Digital Lending) Directions, 2025 — BINDING**
- Issued **8 May 2025**, in force immediately except para 6 (multi-lender LSP arrangements), which applies from **1 Nov 2025**. — [RBI DLD 2025 Master Direction](https://www.rbi.org.in/SCRIPTS/BS_ViewMasDirections.aspx?id=12848)
- Para 6 requires an LSP working with multiple lenders to show a digital view of matching offers. The view must include "name(s) of the RE(s) extending the loan offer, amount and tenor of loan, APR, monthly repayment obligation and penal charges". The content "shall be unbiased, objective and shall not directly/indirectly promote or push a product of a particular RE, including the use of dark patterns/deceptive patterns". "Ranking of loan offers based on a publicly pre-disclosed metric for such ranking shall not be construed as promoting a particular product." — [RBI DLD 2025](https://www.rbi.org.in/Scripts/FS_Notification.aspx?Id=12848)
- Per Legal500: REs whose offers *do not* match must also be named. The matching method can be the LSP's own choice but must be applied uniformly to similar borrowers/products, and changes must be documented. A KFS link accompanies matched offers. — [Legal500 (Juris Corp)](https://www.legal500.com/developments/thought-leadership/the-rbis-digital-lending-directions-2025-a-unified-code-for-a-fragmented-sector/); [Mondaq](https://www.mondaq.com/india/financial-services/1628380/reserve-bank-of-india-digital-lending-directions-2025)
- Implementation example: Paytm's ranking-by-"approval chances" disclosure (Q1). — [Paytm DLD disclosure](https://paytm.com/loans-credit-cards/assets/pdf/rbiDld2026PlJune26.pdf)

**RBI FREE-AI Committee report — REPORT (non-binding), 13 Aug 2025**
- Framework for Responsible and Ethical Enablement of AI. Seven "sutras": Trust, People First, Innovation, Fairness, Accountability, Explainability, Resilience. 26 recommendations. It flags bias and lack of explainability as AI-specific risks. — [RBI report page](https://rbi.org.in/Scripts/PublicationReportDetails.aspx?ID=1306); [RBI PDF](https://website.rbi.org.in/documents/d/rbi/rbi-free-ai-committee-report_13082025); [Business Standard, 13 Aug 2025](https://www.business-standard.com/finance/news/rbi-ai-panel-calls-for-balancing-innovation-with-strong-risk-safeguards-125081301705_1.html)
- Recommendations as summarised by Chambers (section numbers from that article, not RBI's recommendation numbers):
  - a board-approved AI policy;
  - product approval and model-risk management extended to AI;
  - AI covered by audits, including independent audit;
  - customers "must be informed when interacting with AI", covering chatbots, **robo-advisors** and underwriting;
  - channels to challenge AI decisions and grievance redressal for AI disputes;
  - models for credit, underwriting and customer service should be "explainable, auditable, and free of discriminatory bias", with SHAP/LIME named as tools;
  - bias and fairness monitoring after deployment;
  - standardised AI incident reporting;
  - outsourcing contracts that allocate AI liability.
  - — [Chambers, 5 Nov 2025](https://chambers.com/articles/rbi-committee-report-on-responsible-ai-in-the-financial-sector-free-ai-framework); [Bar & Bench](https://www.barandbench.com/amp/story/law-firms/view-point/rbis-free-ai-framework-navigating-the-legal-and-regulatory-landscape); [KPMG India](https://kpmg.com/in/en/insights/2025/09/rbis-free-ai-committee-report-in-the-financial-sector.html)
- Critique: liability between REs, vendors and developers is unresolved, and there are overlaps with DPDP and consumer law. — [Legal500](https://www.legal500.com/developments/?p=52146)

**SEBI Investment Advisers (Amendment) Regulations, Dec 2024 — BINDING**
- Notified **16 Dec 2024**. New sub-regulations in reg. 18 ("disclosures to clients") require IAs using AI tools to disclose that use. IAs must protect the confidentiality, security and integrity of client data fed to AI tools. IAs "shall be responsible for the efficacy of data relied upon… derived by using artificial intelligence tools". Risk-profiling and suitability duties stay with the adviser. The same amendment created part-time IAs, who carry the same suitability duties. — [Mondaq summary](https://www.mondaq.com/india/securities/1616712/securities-and-exchange-board-of-india-investment-advisers-second-amendment-regulations-2024); [ELP Law, 27 Dec 2024](https://elplaw.in/leadership/sebi-amends-and-modernises-the-investment-adviser-regulations/); [Bar & Bench](https://www.barandbench.com/news/law-policy/sebis-amendment-to-investment-advisor-regulations-addresses-ai-concerns)
- SEBI's earlier consultation noted that AI tools "may not bring out whether the requirements of risk profiling and suitability have been complied with". — [Taxmann](https://www.taxmann.com/post/blog/sebi-mandates-investment-advisers-to-disclose-use-of-ai-tools-to-clients-in-providing-investment-advice)
- The IA investor charter (circular) lists unbiased risk profiling, suitability assessment and disclosure of AI-tool use among IA responsibilities. — [TaxGuru, investor charter](https://taxguru.in/sebi/investor-charter-investment-advisers.html)
- SEBI board agenda, Dec 2024 (primary). — [SEBI board meeting file (PDF)](https://www.sebi.gov.in/sebi_data/meetingfiles/dec-2024/1735042007618_1.pdf)

**DPDP Act 2023 + DPDP Rules 2025 — BINDING, phased**
- Rules notified **13–14 Nov 2025**:
  - Rules 1, 2 and 17–21 (Board) took effect immediately;
  - Rule 4 (consent managers) took effect after one year (**14 Nov 2026**);
  - most data-fiduciary obligations (Rules 3, 5–16, 22–23: notice, security, breach, children, SDFs) apply after **18 months (~May 2027)**.
  - — [PIB backgrounder](https://pib.gov.in/PressReleasePage.aspx?PRID=2190655); [The Leaflet](https://theleaflet.in/explainer/indias-new-digital-personal-data-protection-rules-2025-a-detailed-reading); [Delhi IT annexure (PDF)](https://it.delhi.gov.in/sites/default/files/IT/generic_multiple_files/annexure-i.pdf); [Chambers](https://chambers.com/articles/s-r-data-india-s-digital-personal-data-protection-regime-takes-effect)
- Sources differ slightly on which provisions were immediate. — [Legal500](https://www.legal500.com/developments/?p=53484)

### Inferences
- RBC limb "unsuitable even with explicit consent" plus the bank's duty to *determine* suitability (para 85I) means a recommender can no longer hide behind a click-through. The bank needs a stored, per-offer suitability rationale, which is exactly what an explanation record is. If the final text kept these clauses (unverified), this is the strongest Indian hook for "why X and not Y".
- DLD 2025 para 6 is the cleanest binding hook for *ranking* explanations. Rank must follow a pre-disclosed metric and be applied uniformly. An audit tool that checks "did the displayed rank follow the disclosed metric for this user, and would a similar user get the same rank?" maps directly onto the text.
- Explainability itself is **not** a binding RBI requirement for recommendations as of Dec 2026. It is a FREE-AI REPORT recommendation, so a demo should say "aligned with FREE-AI recommendations (non-binding)".
- DPDP does not contain a GDPR Art. 22-style right on automated decisions (not verified in sources fetched; see Gaps).

### Gaps
- I could not verify the *final* RBC Second Amendment text on rbi.org.in: whether the suitability definition, full refund and incentive ban survived, and the effective date (1 Jan 2027 per BT vs 1 Jul 2026 in the draft).
- Exact FREE-AI recommendation numbers/wording: the RBI PDF could not be parsed, so the list above relies on Chambers' paraphrase.
- Whether equivalent RBC mis-selling amendments were issued for NBFCs (draft or final): not found.
- SEBI robo-advisory-specific norms (beyond IA disclosure) and IRDAI bancassurance/mis-selling rules: not researched.
- DPDP: no source checked on profiling or automated-decision rights, or how "purpose limitation" affects cross-sell using data collected for another product.

## Q3. EU, UK and US comparison

### Takeaway
In the EU, credit scoring and life/health insurance pricing are **high-risk** under the AI Act (Annex III 5(b), 5(c)), but marketing and product recommendation are not listed. Recommenders mainly face Art. 50 AI-interaction transparency plus MiFID II suitability for investment advice. The UK Consumer Duty is outcomes-based (products and services, price and value, foreseeable harm) and is actively supervised. In the US, the CFPB's 2025 rollback withdrew 67 guidance documents, so enforcement leans on statutes (ECOA, UDAAP) and older precedents.

### Cited Findings

**EU AI Act**
- Annex III point 5(b) (BINDING text; application date being moved) covers "AI systems intended to be used to evaluate the creditworthiness of natural persons or establish their credit score, with the exception of AI systems used for the purpose of detecting financial fraud". Point 5(c) covers "risk assessment and pricing in relation to natural persons in the case of life and health insurance". — [EU AI Act Service Desk, Annex III](https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3); [artificialintelligenceact.eu Annex III](https://artificialintelligenceact.eu/annex/3/)
- Commission **DRAFT** guidelines on high-risk classification (consultation to 23 Jun 2026), per McCann FitzGerald (9 Jun 2026):
  - the 5(b) fraud exception applies only where fraud detection is the main intended purpose, and AML/CFT tools are not covered by it;
  - "AI systems used for customer support related to the assessment of their creditworthiness" are not high-risk;
  - 5(c) has no fraud carve-out;
  - P&C insurance is out of scope;
  - the Annex III application date moves "from 2 August 2026 to 2 December 2027".
  - — [McCann FitzGerald](https://www.mccannfitzgerald.com/knowledge/technology-and-innovation/essential-services-spotlight-eu-ai-act-draft-guidelines-on-high-risk-ai-classification); [Draft guidelines PDF (dirittobancario mirror)](https://www.dirittobancario.it/wp-content/uploads/2026/05/Draft-Guidelines-on-the-classification-of-high-risk-AI-Annex-III.pdf)
- Annex III systems escape high-risk status if they do not pose significant risk, "including by not materially influencing the outcome of decision making" (Art. 6(3) derogation). — [aiactblog.nl](https://www.aiactblog.nl/en/posts/high-risk-ai-essential-services); [Mondaq Ireland](https://www.mondaq.com/ireland/new-technology/1800598/high-risk-ai-in-financial-services)
- The 2 Dec 2027 date is also reported as part of the Digital Omnibus political agreement. — [Council document ST-9543-2026 (PDF)](https://data.consilium.europa.eu/doc/document/ST-9543-2026-INIT/en/pdf) (not read in full)
- Article 50(1) (BINDING; page shows it applying from **2 Aug 2026**): providers must design "AI systems intended to interact directly with natural persons" so people are informed they are interacting with AI, unless that is obvious. Other paragraphs cover machine-readable marking of synthetic content, emotion recognition/biometric categorisation notice and deepfake disclosure. Para 6: Art. 50 does not displace high-risk or other EU/national transparency rules. — [artificialintelligenceact.eu, Art. 50](https://artificialintelligenceact.eu/article/50/)
- **No source found** listing product recommendation, NBO or cross-sell in Annex III. A recommender that *also* gates credit eligibility (e.g. a "pre-approved" limit computed from a credit score) would plausibly fall under 5(b) for the scoring part. This is my inference; see below.

**MiFID II suitability for robo-advice (EU)**
- ESMA final report on revised MiFID II suitability guidelines, **ESMA35-43-3172, 23 Sep 2022** (guidelines; comply-or-explain for NCAs). It updates the 2018 guidelines and adds sustainability preferences. — [ESMA final report (MFSA mirror, PDF)](https://www.mfsa.mt/wp-content/uploads/2022/09/esma35-43-3172_final_report_on_mifid_ii_guidelines_on_suitability-2.pdf)
- The 2017 consultation proposed that robo-advice firms disclose that an algorithm is used, explain the degree of human involvement, and explain how the service works. The EACB argued for technology-neutral rules; the SMSG wanted more substantive robo-specific requirements. — [ESMA 2017 CP (PDF)](https://www.esma.europa.eu/sites/default/files/library/2017-esma35-43-748_-_cp_on_draft_guidelines_on_suitability.pdf); [SMSG advice (PDF)](https://www.esma.europa.eu/sites/default/files/library/esma22-106-474_smsg_advice_esma_mifid_ii_suitability_guidelines.pdf); [EACB response](https://www.esma.europa.eu/system/files/consultations/2017/10/eacb_response_esmacp_guidelines_suitability_final.pdf)

**UK FCA Consumer Duty — BINDING (in force for open products since 31 Jul 2023; date from background knowledge, not re-verified here)**
- Four outcomes: products and services, price and value, consumer understanding, consumer support. The products and services outcome targets harm where products are "distributed widely to customers for whom they were not designed". — [FCA, About the Consumer Duty](https://www.fca.org.uk/firms/consumer-duty/about); [FCA Consumer Duty focus areas](https://www.fca.org.uk/publications/corporate-documents/consumer-duty-focus-areas)
- On **10 Jul 2026** the FCA published its review of firms' approaches to the products and services outcome. It highlights "negative target markets" (customers for whom a product is unsuitable) as good practice. — [CMS summary](https://cms.law/en/int/legal-updates/fca-review-consumer-duty-products-services-good-practice-and-areas-for-improvement); [Forvis Mazars](https://www.forvismazars.com/uk/en/insights/financial-services-insights/consumer-duty-of-products-and-services)
- Fair-value supervision: FCA good/poor practice on fair value in consumer finance. A 2 Jul 2026 multi-firm review found legacy unit-linked customers getting poorer value than holders of newer products. — [FCA fair value in consumer finance](https://www.fca.org.uk/publications/good-and-poor-practice/fair-value-consumer-finance); [FCA unit-linked review](https://www.fca.org.uk/publications/multi-firm-reviews/unit-linked-pensions-and-savings-multi-firm-review-consumer-duty-price-and-value-practices)
- Simmons & Simmons (Mar 2026) reports six FCA investigations into potential Consumer Duty breaches, focused on fair value. — [Simmons & Simmons, Consumer Duty View Mar 2026](https://www.simmons-simmons.com/en/publications/cmn92abw80056ukto0v9dn2yr/consumer-duty-view-march-2026)
- The FCA refined the Duty in late 2025 (FS25/2 and proportionality changes). — [FCA FS25/2](https://www.fca.org.uk/publications/feedback-statements/fs25-2-action-plans-reviewing-requirements-consumer-duty); [Freshfields, Oct 2025](https://www.freshfields.com/en/our-thinking/briefings/2025/10/fca-refines-consumer-duty-balancing-protection-and-proportionality)

**US CFPB**
- **RESCINDED, 12 May 2025:** the CFPB withdrew 67 guidance documents: 8 policy statements, 7 interpretive rules, 13 advisory opinions and 39 other items including circulars and bulletins. Among them was the 2023 abusive-acts policy statement. — [Federal Register 90 FR 20084, 12 May 2025](https://www.govinfo.gov/content/pkg/FR-2025-05-12/html/2025-08286.htm); [Holland & Knight](https://www.hklaw.com/en/insights/publications/2025/05/cfpb-rescinds-67-guidance-documents); [ABA Banking Journal](https://bankingjournal.aba.com/2025/05/cfpb-rescinds-dozens-of-guidance-documents/)
- I could **not confirm** whether the CFPB's dark-patterns guidance or the adverse-action/complex-algorithm circulars (2022-03, 2023-03) were on the withdrawn list. Morgan Lewis maintains a tracker. — [Morgan Lewis CFPB guidance tracker](https://www.morganlewis.com/topics/cfpb-guidance-tracker-rescinded-and-remaining)

### Inferences
- The regulatory centre of gravity for *recommendations* differs by region:
  - EU: transparency (Art. 50), plus suitability for investments; the AI Act's high-risk regime only where the recommender embeds credit or life/health scoring;
  - UK: outcomes (target market, fair value, foreseeable harm), meaning the firm must evidence that the right people got the right product;
  - US: anti-discrimination and anti-deception statutes, with agency guidance in retreat;
  - India: conduct rules (suitability, consent, dark patterns, unbiased ranking), with explainability still only recommended.
- The UK's "negative target market" idea maps neatly onto a recommender explanation of the form "Y was not offered because you fall in its negative target market".

### Gaps
- Art. 50 application date vs any Digital Omnibus delay to Art. 50(2) was not checked.
- The final ESMA 2022 robo-advice paragraphs were not quoted from primary text.
- The UK Consumer Duty 31 Jul 2023 commencement is from background knowledge.
- CFPB 2024–2026 positions on dark patterns or digital comparison-shopping steering are unverified.

## Q4. Documented harms and enforcement: mis-selling, steering, bias

### Takeaway
The canonical evidence that sales or recommendation pressure harms customers is US: Countrywide (2011, $335M) and Wells Fargo (2012, ≥$175M) steered minority borrowers into costlier subprime loans, and Wells Fargo's 2016 cross-sell scandal led to a $100M CFPB fine. In India, enforcement so far is small RBI penalties for insurance cross-sell without disclosure and for staff incentives, which is what the 2026 RBC rules now target.

### Cited Findings
- **Countrywide, DOJ, Dec 2011, $335M:** the largest residential fair-lending settlement at the time. More than 200,000 African-American and Hispanic borrowers were charged higher fees/rates, and thousands were steered into subprime loans while similar-credit white borrowers got prime loans. — [DOJ press release](https://www.justice.gov/archives/opa/pr/justice-department-reaches-335-million-settlement-resolve-allegations-lending-discrimination)
- **Wells Fargo, DOJ, Jul 2012, ≥$175M:** $125M compensation plus $50M down-payment assistance. The complaint alleged about 4,000 Black and Hispanic wholesale borrowers (and more retail borrowers) were steered into subprime mortgages; it also covered pricing discrimination. Figures across sources don't fully reconcile (DOJ cites $184.3M for wholesale borrowers). — [DOJ press release](https://www.justice.gov/opa/pr/2012/July/12-dag-869.html); [NPR](https://www.npr.org/sections/thetwo-way/2012/07/12/156680278/wells-fargo-agrees-to-175-million-settlement-over-lending-discrimination)
- **Wells Fargo cross-sell, CFPB, 8 Sep 2016:** $100M CFPB penalty (then its largest), with a $185M total package including $35M to the OCC and $50M to Los Angeles. Employees opened roughly 1.5M deposit accounts and roughly 500–565k card accounts without consent to hit sales targets; about 5,300 staff were fired. — [CFPB press release](https://www.consumerfinance.gov/about-us/newsroom/consumer-financial-protection-bureau-fines-wells-fargo-100-million-widespread-illegal-practice-secretly-opening-unauthorized-accounts); [CFPB enforcement action](https://www.consumerfinance.gov/enforcement/actions/wells-fargo-bank-2016/)
- **Townstone Financial (redlining), CFPB:** filed Jul 2020; a settlement proposed Nov 2024 included a $105,000 penalty and an ECOA injunction. In Mar 2025 the CFPB and Townstone jointly moved to vacate it; the N.D. Ill. **denied** this in Jun 2025, calling the refund attempt "breathtaking". — [CFPB enforcement page](https://www.consumerfinance.gov/enforcement/actions/townstone-financial-inc-and-barry-sturner/); [Consumer Finance Monitor, 13 Jun 2025](https://www.consumerfinancemonitor.com/2025/06/13/court-denies-cfpb-townstone-bid-to-undo-consent-order/); [ABA Banking Journal, Apr 2025](https://bankingjournal.aba.com/2025/04/cfpb-vacates-settlement-against-lender-over-alleged-redlining/)
- **India, RBI penalties:**
  - Gayatri Co-operative Urban Bank (Telangana) was fined ₹10 lakh (order 23 Sep 2025) for insurance sales lacking adequate disclosure and transparency, in breach of RBI directions on distributing MF/insurance products. RBI's standard caveat: the penalty does not pronounce on the validity of customer transactions. — [Lokmat Times](https://www.lokmattimes.com/business/rbi-slaps-penalties-on-several-cooperative-banks-for-non-compliance-with-regulations/amp)
  - Bank of Baroda was fined ₹61.40 lakh (May 2025), partly for incentives paid to staff doing insurance corporate-agency work. — [Business Standard](https://www.business-standard.com/industry/banking/rbi-penalises-icici-axis-bob-maharashtra-idbi-for-norms-breach-125050201457_1.html)
  - RBI announced further penalties on 13 Feb 2026, two days after the mis-selling draft. — [Angel One](https://www.angelone.in/news/economy/rbi-imposes-penalties-on-csb-bank-bank-of-maharashtra-dcb-bank-and-others-for-non-compliance)

### Inferences
- The documented harm pattern relevant to AI recommenders is **steering**: comparable customers routed to costlier products, correlated with a protected attribute. Wells Fargo 2016 shows that incentive-driven cross-sell produces non-consensual sales; RBI's incentive ban (para 85U draft) and consent defaults are the Indian response.
- An ML-era analogue is a propensity model that ranks a costlier product higher for a group because that group historically converted on it. I found no public enforcement case yet where an *algorithmic* recommender (rather than human brokers) was the steering mechanism; this should be stated as a gap, not claimed.

### Gaps
- No Indian enforcement case found that involves an AI or algorithmic recommender.
- No RBI Integrated Ombudsman statistics on mis-selling complaints were retrieved (the RBIOS annual report would be the source).
- No IRDAI bancassurance mis-selling data.
- No US case found where regulators alleged algorithmic product steering (e.g. digital comparison platforms); not searched deeply.

## Q5. What XAI looks like for finance recommendations (SHAP on propensity, counterfactuals, fairness audits): academic and industry work

### Takeaway
The literature is thin and mostly applies SHAP to per-product propensity models. Counterfactuals are well developed for credit denial but rarely applied to "why not product Y". I found no peer-reviewed paper combining SHAP, counterfactuals and fairness audits for bank NBO. FREE-AI names SHAP/LIME as examples.

### Cited Findings
- "Augmented Cross-Selling Through Explainable AI" (ECIS 2022) applies SHAP to a cross-purchase propensity model over 220,185 energy-retail customers. The explanations held for actual buyers. It is cross-sell XAI, but not banking. — [arXiv 2208.11404](https://arxiv.org/pdf/2208.11404.pdf)
- A NOVA IMS thesis (Banco Primus) models personal-loan cross-sell and conversion with LR, RF and XGBoost plus SHAP. It notes few empirical studies link predictive modelling with explainability for bank loan cross-sell (academic thesis, not peer-reviewed). — [run.unl.pt](https://run.unl.pt/bitstreams/85871644-5ca3-4cad-9ad0-9d9dff2855fc/download)
- A 2026 WIJAR paper builds a banking-insurance pipeline (uptake, churn, claims, fraud) with SHAP. It reports a *simulated* cross-sell conversion gain of about 18% (low-tier venue; simulated). — [WIJAR 2026 (PDF)](https://wijar.westcliff.edu/wp-content/uploads/2026/05/Gharami-1.pdf)
- A survey of financial XAI defines counterfactual explanations as the minimal changes that reverse an outcome, and describes SHAP-then-genetic-algorithm counterfactuals (bankruptcy). — [arXiv 2309.11960, "A Comprehensive Review on Financial Explainable AI"](https://arxiv.org/pdf/2309.11960)
- "Do not explain without context" argues that model explanations need a reference or context to be meaningful. This is relevant to choosing baselines for "why X not Y". — [arXiv 2105.13787](https://arxiv.org/pdf/2105.13787)
- FREE-AI (REPORT) explicitly cites SHAP/LIME as interpretation tools REs should use. — [Chambers](https://chambers.com/articles/rbi-committee-report-on-responsible-ai-in-the-financial-sector-free-ai-framework)

### Inferences
- For a ranked recommender, the natural XAI unit is the **contrast** between two items' scores (score_X − score_Y) for the same user. Attribution should be run on that difference, not on each score alone. Contrastive and counterfactual work in recommender systems exists in general ML, but I did not retrieve a finance-specific source.
- Fairness audits for recommenders differ from credit audits. The harm is *which product* a group is shown (cost/APR exposure), not approve/deny, so the metric is something like "mean APR or fee of top-ranked offer by group among similar-eligibility users". That mirrors the Countrywide/Wells steering theory.

### Gaps
- No finance-specific peer-reviewed paper found on counterfactual "why not product Y" explanations or on group-fairness audits of NBO rankers.
- No bank engineering blog found that describes production NBO explanations (e.g. for customers or relationship managers).

## Q6. What a credible demo of "why was I offered product X and not Y" should include

### Takeaway
A credible demo should explain the **ranking decision**, separating three layers: eligibility (hard rules), suitability (profile fit) and commercial priority (propensity or margin). Every claim should be tied to a specific rule: DLD 2025 pre-disclosed metric and uniformity; RBC suitability, consent defaults and no dark patterns; FREE-AI disclosure and contestability (non-binding); FCA negative target market; and an anti-steering check. The items below are inferences from the cited rules; nothing here is a regulatory requirement unless marked so above.

### Cited Findings (rule hooks the demo elements map to)
- Display all matching offers and name non-matching REs. Show APR, tenor, EMI and penal charges. Rank only by a publicly pre-disclosed metric. No push or dark patterns (BINDING, DLD 2025 para 6, from 1 Nov 2025). — [RBI DLD 2025](https://www.rbi.org.in/Scripts/FS_Notification.aspx?Id=12848); [Legal500](https://www.legal500.com/developments/thought-leadership/the-rbis-digital-lending-directions-2025-a-unified-code-for-a-fragmented-sector/)
- Suitability determined by the bank, even with consent. Explicit consent per product with a default of "No". No urgency on pre-approved loans. Post-sale feedback within 30 days (DRAFT Feb 2026 / reported FINAL effective 1 Jan 2027). — [RBI draft](https://rbi.org.in/scripts/bs_viewcontent.aspx?Id=4865); [Business Today, Jun 2026](https://www.businesstoday.in/amp/industry/banks/story/bt-explainer-how-rbi-plans-to-stop-product-mis-selling-deceptive-digital-practices-by-lenders-537057-2026-06-16)
- Tell customers they are interacting with AI, provide a route to challenge AI decisions, and use explainability tools (REPORT, FREE-AI Aug 2025). — [Chambers](https://chambers.com/articles/rbi-committee-report-on-responsible-ai-in-the-financial-sector-free-ai-framework)
- Disclose AI-tool use; suitability remains the adviser's duty (BINDING, SEBI IA amendments Dec 2024, investment products). — [Mondaq](https://www.mondaq.com/india/securities/1616712/securities-and-exchange-board-of-india-investment-advisers-second-amendment-regulations-2024)
- Negative target markets as good practice (UK FCA review, 10 Jul 2026). — [CMS](https://cms.law/en/int/legal-updates/fca-review-consumer-duty-products-services-good-practice-and-areas-for-improvement)
- AI-interaction disclosure (EU AI Act Art. 50(1), from 2 Aug 2026). — [AI Act Art. 50](https://artificialintelligenceact.eu/article/50/)
- Steering theory: comparable borrowers routed to costlier products by protected group. — [DOJ Countrywide](https://www.justice.gov/archives/opa/pr/justice-department-reaches-335-million-settlement-resolve-allegations-lending-discrimination)

### Inferences (proposed demo checklist; my synthesis, not sourced requirements)
1. **Show the full candidate set, not only the winner.** List X (offered), Y (not offered or ranked lower) and any non-matching products, each with APR, fee, tenor and EMI, mirroring DLD para 6.
2. **Three-layer reason for "not Y":**
   - (a) *Ineligible*: a hard rule failed, e.g. FOIR or income floor; show the rule and the margin.
   - (b) *Unsuitable*: a profile mismatch, e.g. a negative target market; show which profile fact.
   - (c) *Ranked lower*: show the disclosed ranking metric and the score gap.
   - Never present (c), commercial priority, as if it were (a) or (b). That conflation is the mis-selling risk.
3. **Contrastive attribution on the score difference** (X minus Y) over a few grouped features, each with an influence share. Grey out drivers that are not stable, consistent with Spashta's "confirmed driver" idea of testing reasons by re-scoring.
4. **Counterfactual "you'd get Y if…"** limited to actionable, non-sensitive changes, and re-scored through the actual model, not estimated.
5. **Uniformity check:** a nearest-neighbour "similar applicants got the same ranking" test, mapping to the DLD requirement that the matching method applies uniformly to similar borrowers.
6. **Anti-steering audit:** for matched-eligibility cohorts, compare the APR/fee of the top-ranked offer across a protected or proxy attribute (gender, region), and flag gaps. Say "flagged for review", never "proves bias" (Spashta red line).
7. **Commercial-incentive transparency:** show whether a product is own or third party, and whether ranking used margin or commission. This connects to RBC's ban on third-party incentives and the rule against marketing third-party products as own.
8. **Consent and dark-pattern hygiene in the UI itself:** per-product opt-in defaulting to "No", no countdowns or "rates rising" copy, and a visible "you are interacting with AI" label.
9. **Contest path and record:** a one-tap challenge or grievance plus a stored explanation record (what was shown, rank metric version, consent), because RBC turns mis-selling into a proof problem (Forrester).
10. **Honest status labelling on the slide:** DLD 2025 binding; RBC amendments reported final from 1 Jan 2027 (verify); FREE-AI non-binding; EU high-risk does not cover recommenders per se. Do not claim any legal entitlement to an explanation in India.

### Gaps
- No real-world customer-facing "why X not Y" UI from an Indian or global bank was found to benchmark against.
- No user-comprehension studies on recommender explanations in Indian languages were found.
- Whether Spashta's denial-focused pipeline (group Shapley/Owen, on-manifold deletion test) transfers cleanly to pairwise ranking contrasts is a design question, not answered by sources. Note that the repo's v6.1 scope is credit denial; this material is input to `specs/SCOPE-v6.2-multi-domain.md`, not a change to v6.1.
