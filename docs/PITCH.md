# The pitch, built on the five Cs

The judges include a VC and a senior leader from Temenos. The VC's framework: **why this problem → clarity → conviction → competency → character.** We lead with **clarity and conviction**. Numbers in [brackets] come only from on-site runs. Every persona is a synthetic applicant.

---

## 0. Why this problem (20 seconds)

> "Last year, 13.34 lakh complaints reached RBI's ombudsman system, and loans were the biggest category. Behind those numbers are people like Meena, a tailor in Chennai, denied a loan by a model nobody could explain. In her case, the reason was a late payment that never happened. We chose this because the decision is already automated, the explanation still isn't, and a wrong 'no' costs the applicant a loan and the lender a good customer."

Source: RBI Ombudsman Annual Report 2024-25 (13.34 lakh; loans and advances 29.25%).

---

## 1. Clarity: customer, competition, solution in 90 seconds

**The script** (about 220 words; rehearse to 85–90 seconds):

> **Customer.** "The person who pays is a lender's grievance head and model-risk team. Wrong denials are lost revenue, and data errors carry compensation clocks. The person who benefits is the applicant.
>
> **Competition.** Banks already have SHAP for their data scientists. Platform vendors, Temenos included, offer explainable models inside their own stack. Credit bureaus explain their own scores. But nobody tests whether an explanation is really what drove the decision. And nobody tells the applicant which error to fix, in their own language.
>
> **Solution.** Spashta plugs into any model with query access only: no retraining, no replacement. For every decision, whether a loan denial, a product offer, a blocked payment or a limit cut, it:
> 1. computes the reasons and **tests each one** on real look-alike applicants;
> 2. **re-scores suspicious data** to see whether fixing it would change the outcome;
> 3. checks for **proxy bias**;
> 4. gives the applicant a way to **fix or contest** it, with a tamper-proof record for the bank and the auditor.
>
> Meena's late payment is a confirmed driver, and her own bank statement contradicts it. One tap: 'Would be approved once the bureau corrects this.'"

**The competition slide** (one table; accurate and generous):

| Who | What they do well | What they don't do | Us relative to them |
|---|---|---|---|
| **Temenos XAI** (from Logical Glue, acquired 2019) | Explainable credit scoring built into Temenos's banking products | Explain models *outside* their stack; test the explanations; applicant-side error correction | **Complement and channel:** we test any model, theirs included, and close the applicant loop |
| **AryaXAI** (Aurionpro) | Indian enterprise XAI platform, well funded | Applicant-facing loop; error re-scoring (per public materials) | Closest competitor; we win on the applicant and grievance workflow |
| **FICO, credit bureaus** | Reason codes for *their own* scores | Explain a lender's own model | Model-agnostic |
| **Fiddler, TruEra, open-source SHAP** | Monitoring and dashboards for data scientists | Anything applicant-facing; testing reasons | Different buyer |
| **In-house SHAP** | Free, fast | Faithfulness: FICO's reason codes matched LIME's top 3 in only **11%** of high-risk cases | The gate is the difference |

**Line for the Temenos judge:** *"We're not trying to replace a platform's explainability. We're the independent test that works across every model a bank runs, which makes platforms like Temenos a channel for us, not a competitor."*

---

## 2. Conviction: why this approach and these models

Each belief has evidence behind it. Say one line each; go deeper only if asked.

| We believe… | So we chose… | Because (evidence) |
|---|---|---|
| **Explanations must be tested, not just computed** | The Confirmed-driver gate: delete each reason using 20 real look-alikes, bootstrap a 90% interval, beat a comparison set | Explainers can be fooled through unrealistic queries (Slack et al. 2020). FICO's own reason codes and LIME agreed only 11% of the time. A reason nobody tested is a guess |
| **Never ask a bank to replace its model** | Query-only, model-agnostic: `predict_proba` plus a schema | Models are vendor-owned, validated and regulated; replacing one takes years. We demonstrate the same engine on a neural net, LightGBM, and four decision types |
| **Compare people with who got approved, not with the average** | A contrastive reference: 20 look-alikes approved just above the cut-off | That's the applicant's real question. US Reg B commentary names this method (a precedent, not Indian law) |
| **Exact and replayable beats approximate** | Group Shapley over 5 data sources (32 coalitions, exact), then Owen values inside the top groups | A regulator can replay it and get the same answer. Sampling-based SHAP can't promise that |
| **The most valuable explanation is "your data is wrong"** | Re-scoring suspicious data, not ranking by attribution | In our design simulation, attribution ranking caught 0 of 15 "income missing a zero" errors (they act through FOIR); re-scoring caught most |
| **An LLM explaining a black box is a second black box** | No LLM on the decision path; reviewed Tamil, English and Hindi templates | Faithfulness is the product. LLM explanations of recommenders often don't reflect the actual preferences behind them (research report) |
| **You can't measure misses on real data** | Synthetic data with planted errors and biases, plus a **blind test** whose spec hash went to a third party before the start | Ground truth lets us show what we caught *and* missed |

**Why these fixture models:**
- an **MLP** as the opaque black box;
- **LightGBM**, the common choice for tabular credit models;
- **planted variants** (M3, M5, R3, F3), so every catch and miss can be measured;
- one we **built to miss** (M5) and one **built in secret** (M4), so the numbers can't be self-serving.

**The conviction close:** *"Explainability tools today compute reasons. We test them. That's the difference between a dashboard and evidence."*

---

## 3. Competency: we can execute it

- **Shown live:** one engine across four decisions (loan, offer, payment, limit). Loans and offers were green by H10. [rows per decision], [seconds], [catch rates], [blind result].
- **How we built it:** 3 people and 4 coding agents in owned lanes. Each agent wrote a build plan before building and a report after, with hour-gates and tests as expected numbers.
- **What this tells a buyer:** the in-perimeter, query-only design is exactly what a bank's model-risk team needs to approve.

---

## 4. Character: we don't give up, and we don't hide misses

**The story** (30 seconds; a judge is likely to ask "what was hard?"):

> "Our first plan scored 6.1 out of 10 in a harsh review, so we rebuilt it four times. Then our own simulation showed that our hero rule, 'a late payment but no bounced EMIs means a data error', was right only one time in three. We could have hidden that. Instead we redesigned the rule, and today it fires only when that loan's EMIs actually appear in the bank statement. Our numbers slide shows what we missed, in red."

Close every Q&A answer honestly: what's measured, what's assumed, what's next.

---

## 5. Business and moat (for the VC; 30 seconds; details in Q&A)

- **Who pays:** lenders (per explained decision, per grievance, an audit licence, an outcome fee per loan recovered). Flat fees, **never commissions tied to a product**, because we flag steering.
- **Moat = distribution and customers:**
  - **Distribution:** embedded in the software lenders already run (core banking and loan-origination vendors, bureaus, auditors, Account Aggregator and ULI).
  - **Customers:** once installed, Spashta becomes the system of record for decisions and disputes, with a replayable audit trail, so switching is costly.
  - **Data loop:** a later consumer app for rejected applicants feeds a cross-lender data set of corrections no single bank or bureau sees.
- **Not a wrapper:** no LLM in the core; the IP is the testing engine plus the correction data.

---

## 6. The Temenos judge: likely questions

| Question | Answer |
|---|---|
| How does this fit a core banking or origination stack? | It sits beside the decision engine, inside the bank, and needs only a batch scoring endpoint and a schema. Explanations run after the decision, so they don't slow down underwriting |
| Latency and scale? | About 11,000 model rows per explained denial, milliseconds in-process. Only denials and contests are explained, not every application. [Measured p50/p95] |
| How is this different from Temenos XAI? | Temenos makes models explainable inside its platform. We independently test any model's explanations, including third-party and in-house ones, and run the applicant's correction and grievance loop. Complementary; we'd plug into platforms like yours |
| Model-risk governance? | Every record holds the model-version hash, reasons with their tests, and re-scores; replay reproduces it. Sensitive fields are never plain reasons; proxy flags go to human review |
| What about an LLM-based credit model? | If it returns a score for a batch of rows, we can test it. That's the point of query-only |

## 7. The VC: likely questions

| Question | Answer |
|---|---|
| Why now? | Digital Lending Directions (2025, binding): offers must be ranked by a disclosed metric. The RBI FREE-AI report (2025, not binding) calls for explainable AI. Mis-selling and suitability rules are reported for 2027 (verify). Account Aggregator rails make consented statements available |
| Market? | A bottom-up template for one mid-size lender, with every assumption labelled. The pilot measures the biggest one first: how many denials come from correctable data errors |
| Why you? | We tested our own idea harder than anyone else would: four review rounds, a blind test, misses shown |
| Biggest risk? | Long enterprise sales, so we start with auditors and software vendors as channels |

---

## 8. Mapping onto the organisers' template (fill in at H0)

Whatever the template's sections, place: **Why → Clarity (the 90 s) → Demo → Conviction table → Numbers (caught and missed) → Business and moat → Competency and character → Ask.**

In the 3-minute video, spend about 70% on clarity and the demo, and about 20% on conviction.
