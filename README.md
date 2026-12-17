# Spashta: K! Hacks 4.0 Finals build (FinTech track)

Spashta answers three questions customers get no real answer to: **"Why was I denied?"** (Loans, the hero), **"Why this offer, not that one?"** (Recommendations) and **"Why was my payment blocked?"** (Fraud). Each answer is tested, says what to do next, and is in English or Tamil. All data is synthetic.

- **Agents:** read `AGENTS.md` first. Claude Code loads it through `CLAUDE.md`; Codex reads it directly.
- **Scope, lanes, hour plan:** `docs/SCOPE.md` (the final build). Loans green by H10, Recommendations by H13, all three by H16.
- **Progress:** each lane's Build Reports are in `reports/`.

## What's in docs/

| Path | Contents |
|---|---|
| `SCOPE.md` | The final build: three flows, lanes, hour plan, 90-second pitch spine, do-not-claim list (replaces SCOPE v6.2) |
| `PERSONAS-FEATURES.md` | One persona per flow (Meena, Selvi, Irfan), with real-world sources |
| `PITCH.md` | The pitch on the five Cs (why, clarity, conviction, competency, character), competition, judge Q&A |
| `PROPOSALS.md` | Ideas noted but **not approved**; don't build from it without your human's go |
| `contracts/` | One contract per flow, frozen at H2 (written by each flow's owner) |
| `BLUEPRINT.md` | v6.1: the Loans methods, numbers, gate, evaluation, red lines. SCOPE wins where they differ |
| `MASTER-PROMPTS.md` | Task prompts P2–P20, written for Loans (P0 is replaced by `AGENTS.md`) |
| `Spashta-XAI-guide.pdf` | XAI primer, Loans architecture, judge Q&A, for humans |
| `Spashta-Temenos-context.pdf` | How to talk to the Temenos judge (Part A), and the research brief on Logical Glue and Temenos XAI (Part B) |
| `research/` | Research reports and their notes (recommendations and fraud XAI; the final-build decision; Logical Glue and Temenos) |
| `background/` | Ideation dossier PDF, final judge verdict, event facts, prototype lessons (history; prose only, no prototype code) |
