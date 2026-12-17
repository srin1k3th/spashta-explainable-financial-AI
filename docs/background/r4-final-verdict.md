# Round 4: final verdict on Spashta blueprint v6

**Seat:** generic hackathon judge, last pass before the team travels. I checked the round-3 improver's code claims and re-ran the prototype under v6's own settings: 30% of genuine late payers with no bounce, and Owen values on 20 medoids at both levels.

## Score

| Axis | r1 (v3.1) | r2 (v4) | r3 (v5) | **r4 (v6 as written)** | **v6.1 (with errata below)** |
|---|---|---|---|---|---|
| Innovation | 6.5 | 6.5 | 7.0 | 7.0 | 7.0 |
| Implementation | 5.5 | 6.5 | 6.5 | 7.0 | 7.0 |
| Impact | 7.0 | 7.5 | 7.5 | 7.5 | 7.5 |
| Business value | 4.0 | 6.0 | 6.5 | 6.0 | 6.5 |
| Feasibility | 5.0 | 7.0 | 7.0 | 7.0 | 7.0 |
| Presentation | 7.0 | 7.0 | 7.0 | 7.5 | 7.5 |
| **Overall** | **6.1** | **6.8** | **7.0** | **7.1** | **7.3** |

Business value drops for v6 as written because its hero error rule is wrong two times out of three under its own generator (hole 1). That undercuts "explanations decide which data errors are worth fixing", which is the business case. The errata fix it.

**The ceiling now is execution, not design.** A 7.3 plan that is green at H14 and rehearsed three times beats an 8.0 plan that demos at H20. The team's own estimate, P(H14 green) ≈ 55%, is the number to move. Every SHOULD after S1 is optional.

## Holes left in v6 (all found by running it)

### 1. The hero rule's precision is 31–33% under v6's own generator (must fix)
v6 correctly added "30% of genuine 61+ DPDs show no bounce" so the rule would have real false alarms. In the prototype, that one change makes "61+ DPD but no bounce" fire on genuine late payers about twice as often as on stale records: **22 true vs 50 false** in node, **13 / 40** in the browser.
- The hero gets *stronger*: Meena's driver share rises from 59% to 77%, and her margin from +0.46 to +1.10.
- But two out of three applicants told "this looks wrong" would be contesting a true record. That's grievance spam, which is the opposite of the business case.

**Fix (no new feature, a tighter rule in F5):**
- Fire only when the **late tradeline's EMI debits appear in the consented statement** and were paid on time. Add a non-input bureau/statement detail, like the enquiry dates v6 already adds.
- With no match, show the officer only: "Can't be checked against this statement."
- In synthetic data, the match makes precision high by construction. Label it that way; the pilot measures the real number.

### 2. A false-alarm rate over random denials hides hole 1
In the same run, "denials with no injected error, flagged" was **0 / 30**, because few random denials are no-bounce late payers. If the §8 slide reports that row, it's misleading by omission. Report **precision on the rule's firing population** instead. A professor who asks "how often does it fire on genuine late payers?" should get the number before they ask.

### 3. The persona-margin rule contradicts Arjun's role
v6 casts Arjun as *fragile* and also demands a margin of at least 0.3 log-odds from every persona. In the prototype he sits at +0.10. No bank-statement value gives a ≥ 0.3 denial and a ≥ 0.3 approval after the fix, because the fix moves him only about 0.45.
- **Fix:** the margin rule covers Meena and Farida. For Arjun, the requirement is that his suggested fix survives the 5× jitter check.

### 4. The proxy flip target in §4.6 is still off-manifold
§4.6 step 2 flips to "the other group's most common value" (salaried). For a tailor, the network scored "salaried" as *riskier*, which masked the planted penalty. Flipping to the other-leaning value **most common among the applicant's 50 nearest neighbours** (shop-based business) raised M3's catch from 60% to 80–90%. The Stage card already says "shop-based"; §4.6 must match it.

### 5. Stale items
- §7.1's "before hashing" list: M5 was built before v6 arrived (the improver read an older copy), "single-file" is fixed, and "blind" is relabelled "designed-to-miss" throughout. Hashes are recorded in `BLIND-COMMIT.md`.
- §4.4: the 10-row cost line is superseded. The prototype now runs 20 medoids at both levels and measures **p50 11,041 / p95 16,141 rows**, matching v6's arithmetic.

## Where the improver was right and I was wrong (r3)
- **Hole I (cost):** 10 medoids at level 2 only breaks additivity. v6 keeps 20 at both levels, and the prototype confirms v6's 11k / 16k arithmetic.
- **Hole C:** the mechanism holds, but M4 is designed-to-miss, not blind. We wrote it.
- **Hole H:** "0.01 points at +0.9" came from an earlier generator state. In the current state, +0.9 gives Meena about +0.55 on M3. v6's +0.9 is fine.

## What's excellent, final list
- **The arc.** Scenes 2→3: a confirmed driver resting on data that looks wrong, then "would be approved once corrected".
- **The badge** that admits it doesn't mean "true".
- **Sensitive-field routing**, and "nothing planted" instead of "clean".
- **The blind protocol** with a hash committed to a third party before H0, honestly limited to "blind to the builders".
- **The Stage card.**
- **Honesty that judges remember:** misses in red, designed-to-miss rows named, prototype numbers kept off slides.

## Tonight, in order (before travel)
1. **Native Tamil review** of the badge and the hero sentence, using the prototype's comprehension-check mode as the stimulus.
2. **Comprehension check:** 4–6 Tamil-speaking adults who aren't students, with one question.
3. **C writes `BLIND_SPEC.md`** and, before H0, sends its SHA-256 in a timestamped message to a third party (see `BLIND-COMMIT.md`).
4. **Print the Stage card** with the errata applied: scene 3's line and Q&A 9.

(No disclosure email: corrected by the team. Per the finalists' group, only coding before the event is prohibited.)
