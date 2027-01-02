# World Model Evals

A portfolio project: a small **World Model** trained from scratch, and the **Eval Platform** that decides which of its **Checkpoints** is better. Domain words are defined in [`GLOSSARY.md`](GLOSSARY.md); the build plan is [`docs/plan.md`](docs/plan.md).

## How we build: Ash drives

Ash is learning Python through this project, so when implementing, Ash is the **driver** (writes all the code) and the agent is the **navigator**:

1. Write one failing test at the next seam. Explain in simple language what it checks and the Python concept needed to pass it, defining each new term the first time it appears.
2. Ash writes the code. When Ash is stuck, give the smallest hint that unblocks, and the answer only when asked for it.
3. Run the test. Once it passes, review Ash's code: point out bugs and unidiomatic Python, and let Ash make the fix.
4. Repeat until the ticket is done, then run `code-review` and commit once Ash agrees.

Files with no test (config, CI): explain what the file needs, Ash writes it (or runs the command that generates it, like `uv lock`), and the agent checks it with the command that uses it.

## Agent skills

### Issue tracker

Issues and specs live in this repo's GitHub Issues (`ashwini-vaddadi/world-model-evals`), used through the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default triage labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
