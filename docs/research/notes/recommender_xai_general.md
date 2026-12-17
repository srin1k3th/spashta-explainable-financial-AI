# Explainable AI for Recommender Systems (general), as of Dec 2026

Scope note: research notes only (prose, no code), compiled 17 Dec 2026 from about 20 searches and fetches. Items marked **[not verified this session]** come from well-known literature that I did not re-open in this session. Check them before putting them on a slide.

## Q1. Method families: post-hoc vs intrinsic, model-agnostic vs model-specific

### Takeaway
The standard taxonomy (Zhang & Chen, 2020) crosses *what the explanation shows* (user-based, item-based, feature/aspect-based, textual, visual, social) with *how it is produced* (an intrinsically interpretable model, or a post-hoc method). The work that has grown most since 2021 is post-hoc **counterfactual** explanations (PRINCE, CountER, CoCountER), **KG-path** explanations made faithful by constrained decoding (PEARLM), and **LLM-generated** natural-language explanations, whose faithfulness is mostly unestablished.

### Cited Findings
- **Canonical survey (older, 2018–2020):** Zhang & Chen, "Explainable Recommendation: A Survey and New Perspectives", *Foundations and Trends in IR* 14(1):1–101, 2020 (arXiv v1 April 2018). It says explanations can be post-hoc or come directly from an interpretable model, and it lists their goals as transparency, persuasiveness, effectiveness, trustworthiness, satisfaction and system debugging. It classifies work with a "two-dimensional taxonomy" — [arXiv 1804.11192](https://arxiv.org/abs/1804.11192). The two axes are display style/information source and model family (matrix factorisation, topic models, graph, deep, KG, rule mining, post-hoc) **[axis names from the full paper; not verified this session, since the abstract page does not name them]**.
- **Item-based ("because you watched/bought X").** Netflix's "Because you watched" rows can surface titles with no obvious genre overlap because "its algorithms look beyond genre" (2017, older) — [Quartz](https://qz.com/1059434/netflix-finally-explains-how-its-because-you-watched-recommendation-tool-works). Amazon Personalize ships a "Because you watched X" use case: "videos that other users also watched based on a video that you specify". This is item-to-item co-occurrence, so the explanation is the model logic itself (intrinsic) — [AWS docs](https://docs.aws.amazon.com/personalize/latest/dg/VIDEO_ON_DEMAND-use-cases.html).
- **User-based vs item-based framing changes effectiveness.** Rotterdam School of Management research in the *Journal of Marketing* found that framing the same recommendation as user-based ("customers also…") rather than item-based can make it much more effective. Amazon uses "Customers also viewed" — [RSM Discovery 2019 (older)](https://www.rsm.nl/discovery/2019/where-does-it-come-from/).
- **Counterfactual, user-action side (post-hoc, model-specific).** PRINCE (Ghazimatin et al., WSDM 2020, older) finds a minimal set of the user's own past actions whose removal would replace the recommended item. It uses a polynomial-time optimal algorithm (built on the random-walk/PageRank structure of the recommender) and was evaluated on Amazon and Goodreads — [arXiv 1911.08378](https://arxiv.org/abs/1911.08378); [MPI project page](https://www.mpi-inf.mpg.de/departments/databases-and-information-systems/research/impact/counterfactual-explanations-for-recommenders).
- **Counterfactual, item-aspect side.** CountER (Tan et al., CIKM 2021) solves a joint optimisation for the minimal change to item aspects that reverses the recommendation — [arXiv 2108.10539](https://arxiv.org/pdf/2108.10539.pdf). Related: "Counterfactual Explanations for Neural Recommenders" (ACCENT, Tran et al., SIGIR 2021) — [arXiv 2105.05008](https://arxiv.org/pdf/2105.05008).
- **Counterfactual + LLM.** CausalX (arXiv 2503.08051, 2025) argues that current approaches decouple recommendation generation from explanation creation, and it uses counterfactual adjustment with LLMs to address popularity bias — [arXiv 2503.08051](https://arxiv.org/html/2503.08051v1).
- **Session-based counterfactuals.** An RL method gives factual and counterfactual explanations for session-based recommendation (2025) — [arXiv 2504.13632](https://arxiv.org/pdf/2504.13632).
- **KG / path-based.** PGPR-style RL path reasoning picks next entities from general knowledge-driven rewards "without considering personalized user behavior". LOGER (2021) instead uses learned logical-rule weights so that paths reflect the model's reasoning — [arXiv 2104.07869](https://arxiv.org/pdf/2104.07869). PEARLM (2023) points out that earlier path-generating models can emit paths that do not exist in the KG. It adds constrained decoding to "guarantee plausible and verifiable explanations" — [arXiv 2310.16452](https://arxiv.org/abs/2310.16452). X-KGRank (2026) has an LLM explain a retrieved KG path while LightGCN does the actual ranking (explainer decoupled from ranker) — [arXiv 2608.01732](https://arxiv.org/pdf/2608.01732).
- **LLM / natural-language explanations.** Said's review (*Frontiers in Big Data*, 2025) finds that LLM use in explainable recommendation is "still in an early stage". Its systematic search found only six papers that generate recommendation explanations with LLMs — [PMC11808143](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11808143/); [arXiv 2411.19576](https://arxiv.org/abs/2411.19576v2). A late-2025 survey of generative recommendation notes that some systems show a "thinking" model's reasoning trace as the explanation — [arXiv 2510.27157](https://arxiv.org/pdf/2510.27157). A 2026 paper separates *factual hallucination* from *preference inconsistency* (an explanation grounded in true attributes whose reasoning contradicts what the user values) and prunes KG paths before the LLM writes the text — [arXiv 2603.03080](https://arxiv.org/pdf/2603.03080.pdf).
- **Display/HCI taxonomy.** A 2025 survey covers display content, display methods and evaluation methods of explanation interfaces — [arXiv 2505.09065](https://arxiv.org/pdf/2505.09065).

### Inferences
- Rough mapping (my synthesis):
  - item-based "because you X" and co-occurrence are **intrinsic and model-specific**;
  - feature/aspect attributions (SHAP/LIME-style) are **post-hoc and model-agnostic**;
  - PRINCE is **post-hoc but model-specific** (it needs the graph/random-walk structure);
  - CountER and ACCENT are **post-hoc**, and need gradient or internal-model access;
  - KG paths are usually **intrinsic and model-specific**;
  - LLM text is **post-hoc**, with faithfulness not guaranteed unless it is grounded in a computed artefact.
- A query-only engine (batched score calls only) is unusual. Most recommender counterfactual papers assume white-box or gradient access. That is a real differentiator, but it means the engine must use search (bounded grids, deletion), not gradient optimisation.
- The engine's tools map onto this literature as follows:
  - **Deletion tests:** the PRINCE question ("which of my actions, if removed, change the result?"), applied to groups of history items.
  - **Bounded counterfactual grids:** the CountER question ("minimal aspect change that flips the result").
  - **Group Shapley/Owen:** feature-group attribution over user-history segments, item aspects and context.

### Gaps
- I could not open the full Zhang & Chen PDF to confirm the exact names of the taxonomy axes.
- I found no 2025–2026 survey dedicated to counterfactual recommendation explanations. A search for one returned only papers.

## Q2. Explaining a ranking: why A above B; Shapley for rankings

### Takeaway
Contrastive "why A rather than B" is the natural form of a ranking question. It has a small but active literature (2024–2025): CoCountER and pairwise ranking interpretation. The main Shapley-for-ranking method is **RankSHAP** (ICLR 2025), which uses an NDCG value function and ranking versions of the Shapley axioms. An earlier rival, **RankingSHAP** (Heuss et al. 2024), is criticised by the RankSHAP authors for violating those axioms.

### Cited Findings
- **RankSHAP** (Chowdhury, Zick & Allan; arXiv May 2024, ICLR 2025):
  - Defines Rank-Efficiency, Rank-Missingness, Rank-Symmetry and Rank-Monotonicity.
  - RankSHAP is the Shapley value with an NDCG characteristic function, chosen because NDCG decomposes additively.
  - Gives polynomial-time and KernelSHAP-style approximations.
  - Reports +30.78% Fidelity and +23.68% wFidelity over the best competitor on MS MARCO and Robust04, with BERT, T5 and LLaMA-2 re-rankers, plus a user study.
  - Also reports that existing ranking attributions "weakly correlate and sometimes contradict each other".
  - Sources: [arXiv 2405.01848](https://arxiv.org/abs/2405.01848); [ICLR 2025 proceedings](https://proceedings.iclr.cc/paper_files/paper/2025/hash/5aee2e1e186ac504c964095f06a31723-Abstract-Conference.html).
- **Critique of RankingSHAP and RankLIME.** RankSHAP's authors say these methods rely on non-additive measures and fail the axioms. This is the authors' own claim, not independently verified — [ICLR 2025 PDF](https://proceedings.iclr.cc/paper_files/paper/2025/file/5aee2e1e186ac504c964095f06a31723-Paper-Conference.pdf).
- **CoCountER** (Yu & Hu, arXiv Oct 2025) builds counterfactual data with soft swap operations so it can explain the ranking of *any pair* of items. It reports that earlier counterfactual methods give intuition-contradicting explanations because they optimise the total of the changed aspects rather than each aspect — [arXiv 2510.10920](https://arxiv.org/abs/2510.10920).
- **Pairwise interpretation of item rankings.** A CEUR workshop paper asks why one item is ranked above another. It grounds the answer in the recommender's actual operation and uses counterfactual learning over the user's history to find the items that flip the comparison — [CEUR Vol-4261 paper1](https://ceur-ws.org/Vol-4261/paper1.pdf).
- **"Why not item X?"** Nizri, Azaria & Hazon let users ask why a specific item was *not* recommended. Contrastive explanations made people more convinced that the recommended item was better — [eScholarship PDF](https://escholarship.org/content/qt9xd206g2/qt9xd206g2.pdf).
- **Question taxonomy.** A workshop paper lists consumer- and provider-side forms, including "Why is Item A being ranked ahead of Item B in my recommendations?" — [CEUR Vol-3815 paper1](https://ceur-ws.org/Vol-3815/paper1.pdf).
- **Theory.** People asking "Why P?" usually mean "Why P rather than Q?" (Miller's social-science survey). Lipton: to explain P rather than Q, cite a causal difference between P and not-Q. Both are quoted in Karimi et al.'s recourse survey — [arXiv 2010.04050](https://arxiv.org/pdf/2010.04050).
- **Practitioner view.** The Center for Democracy & Technology says a useful explanation should show why one item was recommended over another — [CDT](https://cdt.org/?p=12697).

### Inferences
- For a query-only engine, the cleanest ranking analogue of "denial vs approved reference" is a **pairwise value function**: the score difference s(A) − s(B), or the margin to the top-k cut-off (the score of the k-th item). Shapley over feature groups on that difference gives exactly additive "why A over B" shares. It is the same maths as the credit case, with the contrastive reference set to item B or the cut-off item instead of approved applicants.
- RankSHAP's listwise NDCG value function answers a different question ("what drives the whole list's quality"). The pairwise or margin-to-cut-off version is closer to a user-facing "why is this here / why not that". Choose explicitly, and state that choice to judges.
- The same scoring call runs for every candidate, so batched queries suit pairwise games. The cost is roughly 2^g coalitions × (items in the pair) score calls for g groups (exact for g ≈ 5).

### Gaps
- No evidence found of a production system that shows *pairwise* "why A over B" explanations to end users. It appears to be research-only.
- I did not open the Heuss et al. RankingSHAP paper itself.

## Q3. Industry systems with public explanation features

### Takeaway
Deployed explanations are coarse, templated **reason categories** ("you watched similar", "popular in your region", "because you watched X"), plus published signal lists (Meta system cards) and user controls. None publishes per-item quantitative attributions. Critics call several of them vague.

### Cited Findings
- **Meta (Facebook/Instagram):**
  - June 2023: Meta released 22 system cards and said it would extend "Why Am I Seeing This?" to Reels and Explore, after earlier launches for some Feed content and all ads. It withholds some signals because disclosure could help bad actors evade its defences — [Meta Newsroom, June 2023](https://about.fb.com/news/2023/06/how-ai-ranks-content-on-facebook-and-instagram/).
  - The Transparency Center's ranking page (updated 31 Dec 2023) lists 30 system cards (15 Facebook, 10 Instagram, 5 Meta Platforms Technologies). It says the cards "describe some of the key models and underlying signals" and that controls "may not be available… to everyone" — [Meta Transparency: explaining ranking](https://transparency.meta.com/en-gb/features/explaining-ranking/).
- **Facebook Feed system card** (fetched; page dated 4 Dec 2026, though a search snippet showed 24 June 2026, so the page is updated often):
  - Eligible posts are narrowed to about 500 and scored for relevance by predictions (scroll past, engage, skip, click "Interested", open full screen, click links, interact with friends).
  - Example signals: post position, share of friends' posts, time spent, comment counts, 30-second-plus video views, past interactions with the poster.
  - Controls: Interested / Not interested, Show more / less (temporarily raises or lowers the score of the post and similar posts), snooze, favourites, and a chronological Feeds tab.
  - Source: [Meta Facebook Feed AI system card](https://transparency.meta.com/features/explaining-ranking/fb-feed).
- **TikTok "Why this video"** (launched 20 Dec 2022):
  - Reached from Share → question-mark icon.
  - Reasons shown: user interactions (watches, likes, shares, comments, searches); accounts followed or suggested; content posted recently in your region; popular content in your region.
  - Engadget called the explanations "a bit vague", and a hands-on review called the feature an empty gesture toward transparency.
  - Sources: [TikTok Newsroom](https://newsroom.tiktok.com/learn-why-a-video-is-recommended-for-you?lang=en); [Engadget](https://www.engadget.com/tiktok-will-explain-recommendations-algorithm-for-you-page-130016909.html); [TechCrunch](https://techcrunch.com/2022/12/20/tiktoks-tell-you-why-a-particular-video-appeared-in-for-you-feed).
- **YouTube.** The help page "How YouTube recommendations work" says the system learns from over 80 billion signals and uses satisfaction surveys, not just watch time — [YouTube Help 16089387](https://support.google.com/youtube/answer/16089387?hl=en-GB); [YouTube blog](https://blog.youtube/inside-youtube/on-youtubes-recommendation-system/).
- **Spotify.** The "Understanding recommendations" page (a DSA-style disclosure) explains steering by asking DJ, choosing genres for Discover Weekly, chatting with AI Playlist, and negative feedback (not interested / thumbs down), which reduces similar recommendations — [Spotify Safety & Privacy](https://www.spotify.com/uk/safetyandprivacy/understanding-recommendations).
- **Netflix.** "Because you watched X" rows (2017 description, older) — [Quartz](https://qz.com/1059434/netflix-finally-explains-how-its-because-you-watched-recommendation-tool-works).
- **Amazon.** "Customers also viewed" labels — [RSM 2019](https://www.rsm.nl/discovery/2019/where-does-it-come-from/). Developer-side "Because you watched X" recipe in Amazon Personalize — [AWS](https://docs.aws.amazon.com/personalize/latest/dg/VIDEO_ON_DEMAND-use-cases.html). Third-party engines offer the same recipe — [Recombee](https://docs.recombee.com/recipes/video/fully-personalized-homepage/because-you-watched).

### Inferences
- The gap the team could target: industry shows *categorical, untested* reasons. None says whether a shown reason actually moved the score (no deletion test) or how much (no share). "Tested reason vs greyed reason" carries over directly from credit, and it fills a gap that is visible on real products.
- Meta's stated reason for withholding signals (adversarial evasion) is a real counter-argument that judges may raise. Explanations shown to users can reveal how to game the ranking.

### Gaps
- I could not confirm current (2024–2026) wording or mechanics for:
  - YouTube's in-product per-video "why" label;
  - Amazon's consumer "Why recommended? / Because you purchased" feature;
  - LinkedIn's feed or job-recommendation explanations.
- No official help or engineering pages surfaced for these three. Treat any claim about them as unverified.
- Whether TikTok expanded "Why this video" after 2022 was not checked.

## Q4. Evaluation, and known pitfalls

### Takeaway
Evaluation splits into **user-centric** measures (trust, persuasiveness, satisfaction, scrutability; usually needing user studies, which few papers run) and **offline** measures (fidelity/faithfulness by deletion or insertion, counterfactual validity and minimality, text overlap with reviews). The main pitfalls:
- post-hoc justifications that do not reflect the model;
- explanations that persuade rather than inform;
- adversarial manipulation of perturbation-based explainers;
- poisoning through counterfactual APIs;
- membership-inference leakage through counterfactuals.

### Cited Findings
- **Evaluation survey.** Chen, Zhang & Wen (2022) review how explanations are evaluated, set out the strengths and weaknesses of each method, and give guidelines for choosing among them — [arXiv 2202.06466](https://arxiv.org/pdf/2202.06466.pdf).
- **Few user studies.** A systematic survey of user characteristics in explainable recommender evaluation found that, in its corpus, only about one in five papers evaluates explanations with users. Persuasiveness and scrutability are described as hard to measure experimentally — [arXiv 2412.14193](https://arxiv.org/pdf/2412.14193).
- **LLM explanations may not reflect preferences.** A 2025 dissertation found that preference-based LLM explanations were not consistently perceived as more personalised or persuasive than generic ones. Explanations "frequently fail to reflect the actual importance of user preferences", with large variance across models and domains — [UFCG dissertation 2025](https://bdtd.ufcg.edu.br/bitstream/riufcg/41298/1/%c3%8dTALLO%20DE%20SOUSA%20SILVA%20-%20DISSERTA%c3%87%c3%83O%20-%20%28PPGCC%29%202025.pdf).
- **Automatic metrics miss user needs.** A 2025 paper on LLM explanations for a matrix-factorisation recommender notes that automatic evaluation metrics often fail to capture users' actual needs and perceptions — [arXiv 2509.18980](https://arxiv.org/html/2509.18980v1).
- **Perception–evidence gap.** A controlled study defines this as a change in user judgement when only the explanation varies and the item-level evidence is fixed. It separates this from faithfulness; the effects it found were small and non-uniform — [CEUR Vol-4261 paper2](https://ceur-ws.org/Vol-4261/paper2.pdf).
- **Explainers can be fooled.** Slack et al. (2019/2020, AIES 2020) show that a heavily biased classifier can be wrapped so LIME and SHAP explanations look innocuous, because those methods rely on off-manifold input perturbations — [arXiv 1911.02508](https://arxiv.org/abs/1911.02508).
- **Counterfactual explanations as an attack surface.** H-CARS poisons recommender systems using counterfactual explanations ("The Dark Side of Explanations", 2023) — [ar5iv 2305.00574](https://ar5iv.labs.arxiv.org/html/2305.00574).
- **Privacy leakage through recourse and counterfactuals:**
  - Pawelczyk et al. (AISTATS 2023) give counterfactual-distance membership-inference attacks that show significant leakage — [PMLR v206](https://proceedings.mlr.press/v206/pawelczyk23a/pawelczyk23a.pdf).
  - "Explanations Leak" (Feb 2026) characterises a three-way trade-off between privacy leakage, predictive performance and explanation quality for counterfactuals served through ML-as-a-service APIs, and evaluates differential-privacy and active-learning defences — [arXiv 2602.03611](https://arxiv.org/abs/2602.03611).
  - A scoping review notes that few studies examine privacy and security threats from counterfactual explanations in recommenders — [arXiv 2505.02828](https://arxiv.org/pdf/2505.02828).
- **Path-explanation fidelity.** Earlier generative path models could produce paths not in the KG. PEARLM's constrained decoding fixes this — [arXiv 2310.16452](https://arxiv.org/abs/2310.16452). A 2026 TU Delft thesis reports trade-offs between accuracy and explanation quality across path-based, embedding-based and hybrid recommenders — [TU Delft repository](https://repository.tudelft.nl/record/uuid:419046e8-193f-4bd9-ad11-c7704233d0bd).
- **Background classics (older; not verified this session):**
  - Tintarev & Masthoff's seven explanation aims: transparency, scrutability, trust, effectiveness, persuasiveness, efficiency, satisfaction.
  - Bilgic & Mooney (2005), "Explaining Recommendations: Satisfaction vs. Promotion": explanations that maximise promotion can hurt satisfaction.
  - Eiband et al. (CHI EA 2019), "placebic" explanations: explanations with no real information can raise trust about as much as real ones.
  - I did not open these in this session, so check the URLs before citing.

### Inferences
- Persuasiveness and faithfulness pull in opposite directions in commerce, where the platform profits from persuasion. A product-recommendation version of the engine should present itself as *faithfulness-first*: a reason is shown only if a deletion test confirms the model used it. That directly answers the "placebic / persuasive justification" critique.
- On-manifold deletion (donor values rather than zeroing) is the documented defence against the Slack et al. off-manifold attack. Name that link explicitly.
- Bounded counterfactual grids served to end users create two exposures: a membership-inference surface (Pawelczyk; Explanations Leak 2026) and a gaming/poisoning surface (H-CARS). In a demo, keep counterfactuals to the user's *own* controllable history and aspects. Do not reveal donor or neighbour records.
- Offline metrics the team could report on synthetic data:
  - deletion/insertion fidelity (score drop when the top group is removed);
  - counterfactual validity rate and size;
  - stability across bootstrap donors;
  - agreement with planted ground truth: a fixture model with a known planted driver (analogous to M3).

### Gaps
- I found no benchmark or industry report giving quantitative fidelity numbers for any *deployed* recommender explanation feature.
- No study found that directly measures membership-inference leakage from recommender counterfactual explanations. The 2025 scoping review flags this as understudied.

## Q5. EU DSA (Art. 27, Art. 38) and the EU AI Act on recommender transparency

### Takeaway
The DSA requires **system-level**, not per-item, transparency. All online platforms must state the "main parameters" of their recommender systems in their T&Cs (the most significant criteria and the reasons for their relative importance) and offer an easy way to switch between options. Very large platforms (VLOPs/VLOSEs) must also offer at least one option not based on profiling. The AI Act does not make ordinary recommenders high-risk. Recommenders fall outside the Art. 50(1) interaction-disclosure duty, which applies from 2 Aug 2026. The relevant AI Act constraint is the Art. 5 ban on manipulative techniques.

### Cited Findings
- **DSA Art. 27(1)** (Regulation (EU) 2022/2065, OJ L 277, 27.10.2022): platforms using recommender systems "shall set out in their terms and conditions, in plain and intelligible language, the main parameters used in their recommender systems, as well as any options for the recipients of the service to modify or influence those main parameters" — [Springlex mirror of OJ text](https://www.springlex.eu/en/packages/dsa/dsa-regulation/article-27/); official: [EUR-Lex 32022R2065](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32022R2065).
- **DSA Art. 27(2):** the main parameters "shall explain why certain information is suggested to the recipient of the service". They include at least (a) "the criteria which are most significant in determining the information suggested" and (b) "the reasons for the relative importance of those parameters" — [Springlex](https://www.springlex.eu/en/packages/dsa/dsa-regulation/article-27/).
- **DSA Art. 27(3):** where several options exist, a functionality to "select and to modify at any time their preferred option", "directly and easily accessible from the specific section… where the information is being prioritised" — [Springlex](https://www.springlex.eu/en/packages/dsa/dsa-regulation/article-27/).
- **DSA Art. 38:** VLOPs and VLOSEs "shall provide at least one option for each of their recommender systems which is not based on profiling as defined in Article 4, point (4), of Regulation (EU) 2016/679" — [Springlex Art. 38](https://www.springlex.eu/en/packages/dsa/dsa-regulation/article-38/).
- **Scope and practice.** Art. 27 applies to all online platforms, not only VLOPs. Commentators call the wording ambiguous and say platforms often fail the user-control limb, or link the explanation from the T&Cs rather than including it — [Verfassungsblog, Feb 2023](https://verfassungsblog.de/action-recommended/); [CEUR Vol-3898 short2](https://ceur-ws.org/Vol-3898/short2.pdf).
- **Recitals.** DSA recital 55 says visibility restriction can include "demotion in ranking or in recommender systems" — [EUR-Lex](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32022R2065).
- **AI Act Art. 50.** Commission-linked and Bundesnetzagentur guidance on Art. 50 transparency says AI-enabled recommender systems fall *outside* the Art. 50(1) duty to disclose interaction with an AI. They lack the required "exchange of information with a conversational or responsive character". Art. 50 compliance does not cure Art. 5 prohibitions or high-risk obligations. Art. 50 applies from 2 Aug 2026 — [Bundesnetzagentur guidelines](https://bundesnetzagentur.de/EN/Areas/Digitalisation/AI/04_Transparency/guidelines/start.html); [Commission FAQ on Art. 50](https://digital-strategy.ec.europa.eu/en/faqs/transparency-obligations-under-article-50-ai-act); [EUR-Lex C/2026/6005](https://eur-lex.europa.eu/eli/C/2026/6005).
- **AI Act Art. 5 and high-risk classification (not verified this session):**
  - Art. 5(1)(a)–(b) of Regulation (EU) 2024/1689 bans AI systems that use subliminal, purposefully manipulative or deceptive techniques, or that exploit vulnerabilities, to materially distort behaviour and cause significant harm. This is the AI Act provision most relevant to persuasive recommender design.
  - Recommender systems are *not* listed in Annex III (high-risk). The Parliament's 2023 proposal to add VLOP recommenders was dropped from the final text.
  - Credit scoring of natural persons *is* Annex III high-risk, and the Art. 86 right to explanation attaches only to Annex III high-risk decisions.
  - Verify against [EUR-Lex 32024R1689](https://eur-lex.europa.eu/eli/reg/2024/1689/oj) before stating any of this.

### Inferences
- Legally, product recommendations sit in a *lower* explanation regime than credit. The DSA asks for system-level "main parameters and their relative importance" plus user controls, not per-item reasons. The AI Act's per-decision explanation right (Art. 86) targets high-risk uses such as credit **[unverified]**.
- Pitch implication: for recommendations, the engine's per-item tested reasons go *beyond* compliance (a trust or product feature). Aggregating influence shares across users could produce the Art. 27(2)(b) "relative importance of parameters" disclosure from measured evidence rather than prose. That is a concrete, honest business angle, as long as no claim is made that it satisfies the DSA.
- Under the team's red lines, any statement like "DSA-compliant" must stay marked "unverified". This is EU law, and the event is in India.

### Gaps
- I did not fetch the AI Act text itself in this session. The Art. 5, Annex III and Art. 86 points above are marked unverified.
- I did not check for India-specific rules on recommender transparency (e.g. under the IT Rules or the DPDP Act 2023). This is out of the assigned scope, but relevant to the team.
- I found no Commission guidance (as of Dec 2026) that defines how granular Art. 27 "main parameters" must be.
