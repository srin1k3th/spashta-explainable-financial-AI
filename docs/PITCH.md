# The pitch, built on the five Cs

The judges include a VC and a senior leader from Temenos. The VC's framework: **why this problem → clarity → conviction → competency → character.** We lead with **clarity and conviction**.

**Rules for every number and claim:**
- Numbers in [brackets] come only from on-site runs.
- Figures marked *verify* stay off slides until checked.
- Every persona is a synthetic applicant.
- The do-not-claim list is in `docs/SCOPE.md` §9.
- For the Temenos judge, read `docs/Spashta-Temenos-context.pdf` Part A first.

---

## 0. Why this problem (20 seconds)

> "13.34 lakh complaints reached RBI's ombudsman system last year, and loans were the biggest category. Behind those numbers are three moments when a financial system says no and won't say why: a denied loan, an offer you didn't ask for, a payment frozen at the worst time. The decisions are automated. The answers aren't."

Source: RBI Ombudsman Annual Report 2024-25 (13.34 lakh complaints; loans and advances 29.25%). For Loans, the CIBIL complaint figures in `docs/SCOPE.md` §2 can be added once verified.

---

## 1. Clarity: the 90-second spine (from `docs/SCOPE.md` §8)

Demo time: Loans about 60%, Recommendations about 20%, Fraud about 20%.

> "Three moments when a financial system says no and won't say why.
>
> **Meena** was denied a loan. The reason given, repayment history, is real: our test confirms the model used it. But the late payment behind it never happened; her bank statement shows the EMI was paid. Re-score with the corrected entry and she's approved. We hand her the correction, with RBI's 30-day clock on it.
>
> **Selvi** was shown a gold loan first. The app is supposed to rank offers by a disclosed metric, but the gold loan costs ₹Y more than the business loan she qualified for. We show her the cheapest option and flag the ranking.
>
> **Irfan's** ₹48,000 payment to a new supplier was blocked. After he confirms it was him, we tell him why, in Tamil, and release it. The analyst sees the full, tested reasons.
>
> Explanation tools exist; Temenos has shipped them since 2019. What's missing is a tested answer the customer can act on. Synthetic data, built in 24 hours, and here's what it caught and what it missed."

**Customer, competition and solution, if a judge asks directly:**
- **Customer:** the person who pays is a lender's grievance and model-risk team. The person who benefits is the applicant.
- **Competition:** see the table below. Explainable credit models exist and are in production. We explored a narrower case.
- **Solution:** for each of the three questions, an answer that is tested, says what to do next, and is in the customer's language.

**The competition slide** (accurate and generous; no "what they don't do" column):

| Who | What they do | How we relate |
|---|---|---|
| **Temenos XAI** (from Logical Glue, acquired 2019) | Interpretable-by-design credit models in production since 2019 | We address a narrower case: lenders keeping black-box models they won't rebuild |
| **AryaXAI** (Aurionpro) | Indian enterprise explainability platform | Closest in market; we focus on the customer's next step |
| **FICO and credit bureaus** | Reason codes for their own scores | We look at a lender's own model, query only |
| **Fiddler, TruEra, open-source SHAP** | Monitoring and attributions for data scientists | We focus on what the customer and grievance desk see |

**For the Temenos judge, use only this positioning** (Part A, A3):
> "Many lenders already run black-box models they won't rebuild. For those, we explored whether you can check, from the outside and by query only, which stated reasons the model actually relied on, and turn data errors into something the applicant can fix. It's a prototype on synthetic data. We'd value your view on whether that's a real problem for banks, or whether interpretable models make it moot."

**Never say:**
- that Temenos is a channel, partner or distribution route for us;
- that we audit their XAI;
- that our method is stronger;
- that Temenos "can't" do something.

---

## 2. Conviction: why this approach and these models

Each belief has evidence behind it. Say one line each; go deeper only if asked.

| We believe… | So we chose… | Because (evidence) |
|---|---|---|
| **A stated reason should be tested, not just computed** | The Confirmed-driver test (Loans): delete each reason using 20 real look-alikes, bootstrap a 90% interval, beat a comparison set. A deletion test in the Fraud analyst console | Explainers can be fooled through unrealistic queries (Slack et al. 2020). A reason nobody tested is a guess |
| **The most useful answer is often "your data is wrong"** | Re-scoring with a plausible corrected value (FOIR re-derived), ranked by whether the fix changes the decision; a correction packet as a draft | In our design simulation, attribution ranking caught 0 of 15 "income missing a zero" errors (they act through FOIR); re-scoring caught most |
| **A recommendation should match what was disclosed** | Rank by the disclosed metric (total cost of credit) and compare it with the platform's actual order; a flip test on occupation | The Digital Lending Directions 2025 require ranking by a pre-disclosed metric. That gives a checkable standard, and the explanation is arithmetic a customer can verify |
| **Fraud reasons must protect the customer without teaching fraudsters** | Reasons only after "This was me" plus OTP, against the customer's own last 30 days; the full detail goes to the analyst | Revealing detection logic before verification would teach fraudsters what to avoid |
| **Don't ask a bank to rebuild its model** | Query only: a counted adapter and a schema | Many lenders keep black-box models for a while. **Honest caveat:** interpretable-by-design models are arguably the better approach (Rudin 2019); our bet is only on lenders who don't rebuild |
| **Compare people with who got approved, not with the average** | A reference of applicants approved just above the cut-off | That's the applicant's real question. US Reg B commentary names this method (a precedent, not Indian law) |
| **Exact and replayable beats approximate** | Group Shapley over 5 data sources (32 coalitions, exact) | A reviewer can replay it and get the same answer. Sampling-based SHAP can't promise that |
| **An LLM explaining a black box is a second black box** | No LLM on any decision path; reviewed English and Tamil templates | LLM explanations of recommenders often don't reflect the actual preferences behind them (research report) |
| **You can't measure misses on real data** | Synthetic data with planted errors, plus a **blind test** whose spec hash went to a third party before the start | Ground truth lets us show what we caught *and* missed |

**Why these fixture models:**
- **M1, "Bank X":** the opaque black box.
- **M4:** built in secret by C for the blind test, so the Loans numbers can't be self-serving.
- **R3:** the platform's ranker, with a planted tilt toward the higher-APR gold loan.
- **F1:** a gradient-boosted fraud classifier with class weighting. **F3** is the same with a planted region penalty, for the screen.

**The conviction close:** *"We didn't build another score. We built the check on the score: does the stated reason hold up, is the data behind it right, and what can the customer do next?"*

---

## 3. Competency: we can execute it

- **Shown live:** three flows, each with its own engine. Loans green by H10, Recommendations by H13, all three by H16. Measured: [Loans error-detection precision and recall], [Confirmed-driver pass rate], [latency], [blind result on M4], [fraud precision, recall and false-positive rate].
- **How we built it:** 3 people and coding agents in owned lanes. Each agent wrote a build plan before building and a report after, with hour gates and tests as expected numbers.

---

## 4. Character: we don't give up, and we don't hide misses

**The story** (30 seconds; a judge is likely to ask "what was hard?"):

> "Our first plan scored 6.1 out of 10 in a harsh review, so we rebuilt it four times. Then our own simulation showed that our hero rule, 'a late payment but no bounced EMIs means a data error', was right only one time in three. We could have hidden that. Instead we redesigned the rule, and today it fires only when that loan's EMIs actually appear in the bank statement. Our numbers slide shows what we missed, in red."

**Say these weaknesses before a judge does** (Temenos context, A2):
- Post-hoc explanations are approximations, and our thresholds are design choices.
- Everything is synthetic.
- We planted most of the defects we found; the blind test is small.
- Cost at production scale is untested.

---

## 5. Business and moat (for the VC; 30 seconds; details in Q&A)

- **Who pays:** lenders: per explained decision, per grievance handled, and an audit licence. Flat fees, **never commissions tied to a product**, because we flag rankings that depart from the disclosed metric.
- **Moat, if this became a company (a hypothesis, not a claim):**
  - **Customers:** once installed, the record of decisions, corrections and grievances is replayable history that's costly to leave.
  - **Data:** a cross-lender set of confirmed corrections, which no single lender sees.
  - **Distribution:** realistically, a method like this reaches banks only through an established platform or a bureau. We haven't earned that conversation.
- **Not a wrapper:** there's no LLM in the core. The work is in the tests, the re-scoring and the correction data.

---

## 6. The Temenos judge: likely questions (answers from Part A, A5)

| Question | Answer |
|---|---|
| We already have 100% explainable models. Why does this exist? | "For models built that way, you probably don't need us. We were thinking about lenders still running black-box models. Whether that's a big enough group is something you'd know better than us." |
| How is this different from Temenos XAI? | "Your models are explainable by construction, which is the stronger guarantee. Ours is an after-the-fact check on a model we can't see inside. It's weaker in principle; it just doesn't need the model rebuilt." |
| Post-hoc methods are unreliable. | "Agreed, that's the main risk. That's why we grey out reasons that fail a test and show the cases we missed, but it reduces the problem, it doesn't remove it." |
| Would a bank ever trust a student prototype? | "No, not as it is. It would need real data, independent validation and years of hardening. Today it's a demonstration of an idea." |
| Why would a bank buy from you rather than a vendor they already use? | "Most likely they wouldn't. Realistically a method like this would only reach banks through an established platform. We haven't earned that conversation." |
| Latency and scale? | "About 11,000 model calls per explained denial, measured on a laptop [p50/p95 from on-site runs]. We haven't tested it against a real production scoring service." |

**Questions to ask him, if there's time** (A4; real questions land better than claims):
1. When banks adopt your platform, do they rebuild models as glass-box, or keep existing ones and add explanations?
2. How do model-risk teams validate explanations today?
3. Do customers ever see the explanations, or mostly analysts and regulators?

## 7. The VC: likely questions

| Question | Answer |
|---|---|
| Why now? | The Digital Lending Directions 2025 (binding) require offers ranked by a disclosed metric. The RBI FREE-AI report (2025, not binding) calls for explainable AI. Account Aggregator rails make consented statements available. Mis-selling and suitability rules are reported for 2027 (*verify*) |
| Market? | A bottom-up template for one mid-size lender, with every assumption labelled. The first thing a pilot would measure: how many denials come from correctable data errors |
| Who's the incumbent? | Name them plainly: Temenos has shipped explainable credit models since 2019, and AryaXAI sells in India. We explored a narrower case |
| Why you? | We tested our own idea harder than anyone else would: four review rounds, a blind test, misses shown |
| Biggest risk? | Interpretable-by-design models could make the problem moot, and enterprise sales are long. Both are why this is a prototype, not a company yet |

---

## 8. Mapping onto the organisers' template (fill in at H0)

Whatever the template's sections, place them in this order:
1. Why
2. Clarity (the 90-second spine)
3. Demo: Loans, then Recommendations, then Fraud
4. Conviction table
5. Numbers (caught and missed)
6. Business and moat
7. Competency and character
8. Ask

In the 3-minute video, spend about 70% on the spine and the demo (Loans about 60% of demo time) and about 20% on conviction.
