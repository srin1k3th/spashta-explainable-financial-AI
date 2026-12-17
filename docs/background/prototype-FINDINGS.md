# What the ideation prototype taught us (16 Dec 2026)

This is a throwaway browser simulation in vanilla JS, in three files (`index.html`, `engine.js`, `app.js`). It uses synthetic data (36,000 applicants), a 20-unit MLP trained in the page as the black box, and the full pipeline behind a counted `score()` socket. It is not the product, and its code is not ported. We wrote every fixture ourselves, so **nothing here is blind**: "designed-to-miss" is the most we can claim. All numbers are synthetic and come from small samples (n = 12–40). They are design-time sanity checks, never results.

The final state uses v6's settings: 30% of genuine 61+ DPDs show no bounce, and Owen values run on the same 20 medoids at both levels. Where a number changed from an earlier state, both are given.

## Findings that change the design

1. **The error-injection rate decides whether the hero story exists.** With stale 61–90 DPD errors injected into 3% of rows, about as common as real 61–90 DPDs, the network learned that "61–90 DPD with zero bounces" is harmless. Meena's stale record then didn't cause her denial. Keep injected errors rare relative to the true event: here, stale records are 0.16× genuine 61–90 DPDs (0.8% of eligible rows). Put this in `GENERATOR_SPEC.md`.
2. **A model with nothing planted isn't "clean".** M1 was trained on data where occupation and region carry *zero* true risk, yet it leans on them. Occupation's Owen value reached about 0.4 log-odds, and before routing, *region* came out as a tested "driver" for one persona. So:
   - Sensitive fields (occupation, region, age, city tier) are **never** plain reasons. They are routed to the fairness section.
   - Never say "Bank X's model is clean"; say "nothing was planted in it".
3. **The proxy flip is off-manifold, so it needs a direction rule and a margin.** Before that rule, borderline Meena flipped in 40% of noisy re-scores. The prototype flags only a *disadvantage* to the woman-leaning value that beats 0.3 log-odds *and* flips the decision.
4. **"Would fixing it matter" must flow through derived fields.** An income missing a zero hurts through FOIR, not through the income field. Ranking errors by Owen value caught 0 of 15. Re-scoring with a plausible value and re-deriving FOIR caught 11 of 15 in the earlier world, and 7–8 of 12–15 under v6's settings.
5. **One influence number per field.** An early hero screen showed 59% (Owen share) next to 71% (fix delta) for the same field. Now only the Owen share is shown, and the fix delta ranks suspects silently.
6. **Bilingual stacking doubles the screen length.** On stage, show at most 2 reasons in EN+TA. The comprehension-check mode is Tamil only: the top 2 confirmed reasons, then the fix.
7. **The proxy flip target must be on-manifold too.** Flipping "home-based business" to the most common *male* occupation (salaried) gives a tailor an unrealistic profile, and the network treated "salaried" as riskier, which hid the penalty. Flipping instead to the man-leaning value most common among her **50 nearest neighbours** (shop-based business) raised M3's catch from 60% to 80–90%.
8. **A model with nothing planted can still be flagged, correctly.** M1 got 0–1 proxy flags in 30–40 denials, plus 1 in the auditor view, because the network uses occupation. Report these as "flags on a model with nothing planted", never as false alarms.
9. **The proxy blind spot is the candidate screen.** M4's penalty sits on three fields, none of which predicts gender on its own (AUC < 0.6), so none is ever flipped: 0 caught. M5 (occupation OR region R4) caught about 45%: the occupation half is caught, the region half missed.
10. **NEW: the hero rule has 31–33% precision under v6's own generator.** With 30% of genuine 61+ DPDs showing no bounce, "61+ DPD but no bounce" fires on genuine late payers about twice as often as on stale records: **22 true / 50 false** in node, **13 / 40** in the browser. Before this change, precision was 100% by construction. The hero itself gets *stronger* (Meena's driver share 59% → 77%, margin +0.46 → +1.10), but two out of three "this looks wrong" prompts would be wrong. The rule needs evidence that the *late tradeline* is serviced from the consented account (EMI debits matched to that loan); "no bounce anywhere" isn't enough.
11. **NEW: a false-alarm rate over random denials hides the problem.** In the same run, "denials with no injected error, flagged" was **0/30**, because few random denials are no-bounce late payers. Report precision on the rule's **firing population**.
12. **NEW: Arjun can't meet a 0.3 margin, and shouldn't.** He is cast as *fragile*. His denial margin is 0.10–0.13, and no bank-statement value gives both a ≥ 0.3 denial and a ≥ 0.3 approval after the fix, because the fix moves him only about 0.45. The margin rule should apply to Meena and Farida. For Arjun, the requirement is that his suggested fix survives the 5× jitter check.
13. **NEW: the cost arithmetic holds.** With 20 medoids at both levels and no coalition reuse: p50 11,041 and p95 16,141 rows per denial for reasons, matching the blueprint's "≈ 11k typical, ≤ 16.2k worst". Owen features now sum exactly to their group.

## Numbers from the in-browser evaluation (final state; synthetic; M1 unless stated)

| Check | Result |
|---|---|
| Denials with at least one confirmed reason | 28 / 30 |
| Candidate reasons: confirmed / greyed / hidden | 45 / 29 / 13 of 87 (no reference class in this gate, so the product's gate will be stricter) |
| Sufficiency (still denied on shown reasons alone) | 28 / 30 |
| Rows per denial, reasons only | p50 11,041; p95 16,141 |
| **Late-payment rule precision where it fires** | **13 / 40** (the rest are genuine no-bounce late payers) |
| Error catch: stale DPD / income missing a zero / duplicated enquiries (designed-for) | 9 / 12 · 7 / 12 · 3 / 12 |
| Error catch: tenure stored in years (untargeted: no rule) | 3 / 12 |
| Denials with no injected error, flagged (errors / bias) | 0 / 30 and 0 / 30 (see finding 11: this hides the precision problem) |
| Proxy test on decisions the penalty changed: M3 (designed-for) / M5 OR (designed-to-miss) / M4 three-field (designed-to-miss) | 18 / 20 · 9 / 20 · 0 / 20 |
| Full evaluation time in the browser | about 10 s |

## Persona margins (log-odds relative to the cut-off, final state)

- **Meena:** +1.10 as recorded; −0.35 once the DPD is corrected; +0.85 on M3 with the corrected record. (An earlier world needed M3's penalty at 1.2; here +0.9 would give about +0.55.)
- **Arjun:** +0.10, fragile by design. Denied on income regularity. Recourse: a bank statement as income proof, or no new enquiries for 6 months.
- **Farida:** +0.49. Denied on FOIR. Recourse: a 48-month tenure, or a smaller amount.

## Not tested here

Real-model latency over HTTP, ONNX, Tamil and Hindi copy quality (the copy is a draft for native review), the comprehension check, tradeline-to-statement matching, and adaptive attacks.
