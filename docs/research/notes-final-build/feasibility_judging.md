# Feasibility and judging research: notes for the final scope decision

Prose only. Compiled 17 Dec 2026 from 13 web searches. Sources are listed per section. Blog and vendor sources are practitioner opinion, not evidence; academic papers are cited by venue. I read search snippets only, not full papers, so check any figure before it goes on a slide.

## Recommendation signals

1. **One domain, one polished flow.** Every judge and winner write-up found says the same thing: a single happy path, polished until it looks intentional, beats a broad build. One judge says projects with "three features and no center" do not survive judging, even when they are technically stronger. Four domains (denial, recommendation, fraud block, limit cut) is the "no center" pattern. Recommendation: build loan denial only (Meena) end to end. Show the other three domains as one slide that says "same engine, same contract; not built".
2. **A live demo beats slides, with a recorded backup.** Practitioner sources agree that a rough live demo earns more trust than a polished slide. Use one or two slides at most, and record a fallback video. MLH budgets about 2 minutes of demo plus 1 minute of Q&A per team, so assume a short slot. Expect the standard questions: who pays, what was real and what was mocked, and what comes next.
3. **Rubrics reward completion and clarity.** SIH lists novelty, complexity, clarity, feasibility, practicability, sustainability, impact, UX and future potential. MLH reportedly scores technology, design, completion and learning, weighted equally. None of these rewards method count. A half-working component costs "completion" and earns almost nothing for "innovation".
4. **The honest technical core is small.** It is group Shapley over 5 groups with an interventional baseline, plus one deletion faithfulness check. Both are defensible from the literature (Chen et al. 2020; Jullum et al. groupShapley; Hooker 2019). Owen values for the top 2 groups add precision that judges cannot see in 2 minutes. Mark them SHOULD, not MUST.
5. **Recourse must be scoped down and labelled.** Ustun 2019 guarantees recourse only for linear models. Karimi 2021 shows that independent feature changes ignore causal effects. Upadhyay 2021 shows that recourse is invalidated when the model is updated. So a small grid over 1–2 actionable fields, re-scored against the actual model and labelled "valid for this model version only", is the honest version. A full recourse optimiser is a time sink.
6. **Lead with the Slack 2020 threat model.** Perturbation explainers can be gamed by a model that behaves differently off the data manifold. This is the best justification for the on-manifold, donor-based deletion test. It is also a strong, honest answer to "why not just SHAP?" Say "we reduce this risk", never "we prevent it".
7. **Against Temenos: be the complement, not the competitor.** Temenos sells XAI credit scoring and AI Studio, a platform to build, govern and explain the bank's own models (it acquired Logical Glue). Spashta's distinct angle is a model-agnostic layer facing the applicant: errors, proxy test, recourse and grievance in Tamil. Never claim better attribution than Temenos. Claim a different user (the denied applicant) and a different job (contest and correct).
8. **Likely cut order if time slips:** Owen refinement → Hindi → the extra domains → the proxy test beyond one planted case (M3) → the hash chain beyond a simple linked hash list. Keep: reasons with influence share, the confirmed-driver deletion test, one error suspect re-scored (Meena's stale late payment), one tested fix, and the Tamil screen.

## 1. Judging: what wins

- **MLH Judging Plan:** about 4 minutes per project (2 for presentation and demo, 1 for Q&A, 1 for transition). The guide asks for a demo, not a presentation. https://guide.mlh.io/general-information/judging-and-submissions/judging-plan ; https://guide.mlh.io/general-information/judging-and-submissions
- **MLH on judging:** an older guide, "How to judge a hackathon". https://news.mlh.io/how-to-judge-a-hackathon-finding-the-chosen-one-05-15-2014
- **SIH idea-stage criteria** (no finale rubric is published): the nine criteria listed in signal 3. https://www.sih.gov.in/pdf/IdeasubmissionprocessSIH2020.pdf ; https://sih.gov.in/letters/Guidelines-College-SPOC.pdf
- **ETHIndia:** no official rubric found. The nearest Indian national final is HackIndia, which judges on three criteria. https://hackindiaxyz.github.io/handbook/national-finals-2025/judging-criteria
- **Judge notes (a year of judging):** a working demo beats an ambitious slide deck, and a project with no center fails. https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l
- **JetBrains, notes from the judging table (2026):** a working demo beats clean architecture; polish one happy path. https://blog.jetbrains.com/ai/2026/06/how-to-win-a-hackathon-notes-from-the-judging-table/
- **Demo craft:** keep the flow short and fixed, use one or two slides, and record a backup. https://posthog.com/newsletter/how-to-demo ; https://angelhack.com/blog/10-tips-to-help-you-rock-your-next-hackathon-demo/ ; https://developer.salesforce.com/blogs/2014/07/deliver-winning-pitch-hackathons
- **VC view:** a rough real demo beats a polished slide about something that doesn't exist. https://www.alexanderjarvis.com/how-to-do-a-demo-in-a-venture-capital-pitch/ ; https://www.thevccorner.com/p/how-to-give-top-tier-demos
- **Competing student projects:** "explainable credit score with SHAP" is a crowded Devpost pattern (Empowr AI, NEXUS, CredVeda, and others). The differentiators have to be the tested drivers, error re-scoring and the applicant's grievance path, not the SHAP bars themselves. https://devpost.com/software/empowr-ai ; https://devpost.com/software/nexus-ai-developers ; https://builder.aws.com/content/3KCJaZ4PEZfbwLnRweWJgn1CB9G/credveda-ai
- **The evidence is thin.** I found no formal study of live demos versus slides, and the HSBC and Barclays judging posts did not surface.

## 2. Methods: what is robust enough to demo honestly

- **Interventional vs observational Shapley** (Chen, Janizek, Lundberg, Lee 2020, "True to the Model or True to the Data?"):
  - Interventional values are true to the model, but they query off-manifold points.
  - Observational values are true to the data, but they can credit features the model never uses.
  - For an "explain this model's decision" product, interventional is the defensible choice. Grouping correlated fields (for example income and FOIR) limits the off-manifold problem.
  - https://arxiv.org/abs/2006.16234
- **Correlated features and groups:**
  - groupShapley (Jullum, Redelmeier, Aas) groups dependent features, which cuts compute and makes the output easier to read.
  - Aas et al. show that KernelSHAP's independence assumption misattributes credit when features are dependent.
  - Owen values do depend on how the groups are chosen.
  - https://arxiv.org/abs/2106.12228 ; https://arxiv.org/pdf/1903.10464 ; https://arxiv.org/html/2602.17107v1 ; https://arxiv.org/html/2408.05701v1
  - **Implication:** with 5 groups, exact group Shapley takes only 32 coalitions, so there is no sampling noise. That is cheap and stable, and a better demo property than per-feature KernelSHAP.
- **Explanations can be gamed** (Slack, Hilgard, Jia, Singh, Lakkaraju, AIES 2020): a scaffolded model behaves fairly on the perturbed samples and biased on real inputs, and so fools LIME and SHAP. https://arxiv.org/abs/1911.02508 ; https://doi.org/10.1145/3375627.3375830
- **Recourse:**
  - Ustun, Spangher and Liu (FAT* 2019) solve recourse by integer programming with actionability constraints, guaranteed only for linear models. https://arxiv.org/abs/1809.06514
  - Karimi, Schölkopf and Valera (FAccT 2021) argue that counterfactuals say where to go, not how. Real actions are interventions with downstream effects, for example raising income changes FOIR. The blueprint's step of re-deriving FOIR is a small, honest nod to this. https://arxiv.org/abs/2002.06278
  - Upadhyay, Joshi and Lakkaraju (NeurIPS 2021, ROAR) show that recourses are often invalidated by model updates. Their robust method is reported as 67–100% more robust (check this figure before quoting it). https://arxiv.org/abs/2102.13620
- **Faithfulness test** (Hooker et al., NeurIPS 2019, ROAR remove-and-retrain):
  - Many attribution methods were no better than random.
  - Retraining is expensive, and redundant features mask drops.
  - For a black box you cannot retrain, the minimal credible test is deletion without retraining. Replace a group with realistic donor values, re-score, and report the drop with an interval against a random-group baseline. That is the blueprint's confirmed-driver test.
  - State plainly that it tests the model's use of a feature, not its importance in the data.
  - https://arxiv.org/abs/1806.10758

## 3. Simplest credible version of each component, and the time sinks

| Component | Simplest version that still carries the idea | Time-sink risk |
|---|---|---|
| Attribution | Exact group Shapley over 5 groups, against the 20-medoid reference | Low. Owen refinement: medium, and invisible to judges |
| Confirmed driver | Donor deletion with 20 donors, a bootstrap interval, and a threshold | Medium. Calibrating the reference-class percentile can eat hours |
| Error re-scoring | One rule-based suspicion (a stale late payment) re-scored with FOIR re-derived | Medium. Generalising to many error types is a sink |
| Proxy test | One planted proxy (M3, home-based) caught; M5 missed and shown as a miss | High if generalised beyond the planted cases |
| Recourse | A grid over 1–2 actionable fields, verified by re-scoring, labelled model-version-specific | High if it becomes an optimiser or a causal model |
| Hash chain | Each record stores the previous record's hash, plus a verify button | Low. Signatures or ledgers are a sink |
| Tamil screens | Static, pre-translated copy keyed by reason code | Low to build. The native-speaker review is the risk |
| Four domains | One built, three on a slide | Very high. Each domain needs its own data, model, copy and personas |
| Common sinks (from the practitioner sources) | Data generation, live-model plumbing, UI polish, environment setup, and last-minute demo breakage | Mitigate by caching the demo at H14 |

## Overclaim checks against incumbents

Temenos XAI and AI Studio already offer explainable credit scoring and model governance to banks (Logical Glue acquisition, 2020 SaaS XAI launch). All of this is vendor-reported. https://www.temenos.com/innovation/ai/ai-studio/ ; https://www.businesswire.com/news/home/20200422005802/en/Temenos-Launches-SaaS-Explainable-AI-Models-Banks ; https://finextra.com/newsarticle/34138/temenos-buys-explainable-ai-firm-logical-glue

Avoid three claims:
- "the first explainable credit decisioning";
- "more accurate explanations than incumbents";
- any phrasing that implies integration with Temenos.

The safe positioning is: "applicant-facing, model-agnostic contest-and-correct layer; complements lender-side XAI platforms".
