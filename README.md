# Spashta: K! Hacks 4.0 Finals build (FinTech track)

One model-agnostic explanation engine for four financial decisions: a loan denial, a product offer, a blocked payment and a credit-line cut. It gives tested reasons, error and bias checks, and a way to fix or contest, in English and Tamil. All data is synthetic.

- **Agents:** read `AGENTS.md` first. Claude Code loads it through `CLAUDE.md`; Codex reads it directly.
- **Scope, lanes, hour plan:** `docs/SCOPE.md`. Loans and recommendations must be green by H10; fraud and risk assessment come after.
- **Methods and red lines:** `docs/BLUEPRINT.md`. Task prompts: `docs/MASTER-PROMPTS.md`. Explaining it to judges: `docs/Spashta-XAI-guide.pdf`. Research: `docs/research/`.
- **Progress:** each lane's Build Reports are in `reports/`.

## What's in docs/

| Path | Contents |
|---|---|
| `SCOPE.md` | v6.2 scope, lanes, hour plan, 3-minute video (overrides the blueprint's scope) |
| `PITCH.md` | The pitch on the five Cs (why, clarity, conviction, competency, character), competition incl. Temenos XAI, judge Q&A |
| `PERSONAS-FEATURES.md` | One persona per feature (Meena, Selvi, Irfan, Aravind), with real-world sources |
| `BLUEPRINT.md` | v6.1: methods, numbers, gate, evaluation, red lines, stage card |
| `MASTER-PROMPTS.md` | Task prompts P1–P20 (P0 is replaced by `AGENTS.md`) |
| `Spashta-XAI-guide.pdf` | XAI primer, architecture, judge Q&A, for humans |
| `research/` | Research report on XAI in recommendations and fraud, plus its source notes |
| `background/` | Ideation dossier PDF, final judge verdict, event facts, prototype lessons (prose only, no prototype code) |
