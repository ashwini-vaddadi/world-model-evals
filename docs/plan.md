# Build plan

How the **World Model** and its **Eval Platform** get built, stage by stage. Every decision behind this plan was made on the [World Model Evals portfolio project](https://github.com/ashwini-vaddadi/world-model-evals/issues/1) map; each stage links the decisions it builds on. Words in **bold** are defined in [`GLOSSARY.md`](../GLOSSARY.md).

## How to read this plan

- **Thin slice first.** Stages 0–4 build a rough version of the whole pipeline end to end, from the game to a public **Dashboard** page. Stages 5–6 add the two remaining signals (human ratings and the AI judge). Stages 7–11 deepen it.
- **Stage size:** 20–40 hours, about one to two weeks at 20 hours a week. A stage that grows bigger gets split.
- **Each stage names one main job-gap** (and at most one secondary) from the list below.
- **Each stage has a three-part "done" check:** one command that shows it working, the tests that must pass, and something public.
- **Python concepts** are introduced only when a stage needs them.
- **Issues:** a stage's GitHub issues are opened when that stage starts, not before.
- Hour estimates are rough guesses; total about **335 hours, roughly 17 weeks**.

### How to work a stage

1. **Fresh session: `/to-spec`, then `/to-tickets`.** Keep both in the same session so the tickets build on the spec's reasoning. `/to-spec` writes from what's already in the conversation and doesn't interview, so start by asking it to read the stage's sources (replace `N`):

   > `/to-spec` Stage N of `docs/plan.md`. First read that stage, the decision tickets it links under "Builds on", `GLOSSARY.md` and `AGENTS.md`.

   Once the spec is published, run `/to-tickets` in the same session and approve the breakdown.
2. **One fresh session per ticket: `/implement`.** `/clear` between tickets; each run needs only its ticket and the spec.
3. **`/retro` at the end of the stage,** in the last ticket's session, before clearing.

### Job-gaps

1. Python craft (packaging, typing, tests)
2. Training models in PyTorch
3. Evaluation methods (choosing scores, knowing what they miss)
4. Statistics for decisions (paired comparisons, confidence intervals)
5. Human evaluation and AI judges
6. Data and pipeline engineering (storage, versioning, safe reruns)
7. Kubernetes and GPU batch jobs
8. System design and explaining it

### At a glance

| # | Stage | Main gap | Secondary | Hours |
|---|---|---|---|---|
| 0 | Design first and repo skeleton | 8 System design | 1 Python craft | 20 |
| 1 | The game and recording | 1 Python craft | 6 Data | 25 |
| 2 | Train the conv predictor | 2 PyTorch | — | 20 |
| 3 | Store, generate, score | 6 Data | 3 Eval methods | 35 |
| 4 | Compare and publish (first public Evaluation) | 4 Statistics | 8 System design | 35 |
| 5 | Human ratings | 5 Human eval / AI judges | 4 Statistics | 25 |
| 6 | AI judge | 5 Human eval / AI judges | — | 20 |
| 7 | Deepen the conv model and the evals | 3 Eval methods | 2 PyTorch | 30 |
| 8 | DIAMOND diffusion U-Net | 2 PyTorch | 3 Eval methods | 40 |
| 9 | Containers and kind | 7 Kubernetes | 6 Data | 40 |
| 10 | The EKS run | 7 Kubernetes | — | 25 |
| 11 | Scale-up story and interview prep | 8 System design | — | 20 |

```mermaid
flowchart LR
  S0[0 Design + skeleton] --> S1[1 Game] --> S2[2 Conv training] --> S3[3 Store, generate, score] --> S4[4 Compare + publish]
  S4 --> S5[5 Human ratings] --> S6[6 AI judge] --> S7[7 Deepen conv + evals] --> S8[8 DIAMOND]
  S8 --> S9[9 Containers + kind] --> S10[10 EKS run] --> S11[11 Scale-up + interview prep]
```

---

## Stage 0 — Design first and repo skeleton

**Builds**

- `docs/design.md` v1: goals and non-goals, the parts, the data flow of one **Evaluation**, where state lives, failure handling. Mermaid diagrams.
- Three ADRs in `docs/adr/`: (1) no queue or workflow tool, steps hand off through the results store; (2) static **Dashboard** with no running server; (3) idempotent steps keyed by their inputs.
- A `uv` project for the `wme` package with empty `game/`, `model/` and `evals/` subpackages, and a Typer `wme` command that prints its version.
- `pytest` with one test, `ruff` for linting, and a GitHub Actions workflow that runs both on every push, with a status badge in a short `README.md`.
- `.gitignore` covers `data/` and `store/`; `configs/` exists for TOML settings.
- One-off: regenerate the `gh` token with the **Workflows** permission added, so workflow files can be pushed.

**Python:** packaging with `uv`, modules and packages, a Typer command, a first `pytest` test.

**Done when**

- Command: `uv run wme --version` prints the version.
- Tests: `pytest` and `ruff check` pass locally and in CI.
- Public: design doc v1 and the three ADRs are on `main`, and the CI badge is green.

**Builds on:** [Decide the Eval Platform's overall architecture](https://github.com/ashwini-vaddadi/world-model-evals/issues/12), [Set up tools and the public GitHub repo](https://github.com/ashwini-vaddadi/world-model-evals/issues/2).

---

## Stage 1 — The game and recording

**Builds**

- The game in `game/`, drawn straight into a 64×64 NumPy image: walls, a player steered by 5 **Actions**, a bouncing ball, a coin that reappears at a seeded random spot. Each object has a unique colour.
- **True State** recorded at every step.
- `wme record`: 1,000 **Episodes** of 256 steps (random **Actions**, each held a random few steps), every bit of randomness from the **Episode**'s one seed. Split by seed: train 0–799, validation 800–899, test 900–999.
- Files: `data/<dataset-name>/<split>/episode_<seed>.npz` plus `manifest.json` (game code version, recording settings, seed ranges, checksums).
- The colour finder (reads object positions from a frame), self-tested on real frames.
- The first **Eval Set** files: `configs/eval-sets/eval-v1.toml` (full, seeds 900–999) and a 16-Episode quick set for development.

**Python:** classes, `dataclasses`, NumPy arrays, seeded random number generators.

**Done when**

- Command: `wme record --dataset game-v1` writes 1,000 Episodes and a manifest.
- Tests: the same seed gives byte-identical Episodes; the colour finder matches True State exactly on real frames; objects never leave the walls.
- Public: a short GIF of a recorded Episode in the README.

**Builds on:** [Pick the game environment and data format](https://github.com/ashwini-vaddadi/world-model-evals/issues/4), [Pick the automatic scores](https://github.com/ashwini-vaddadi/world-model-evals/issues/17) (colour finder, unique colours), [Decide how Samples and results are stored and versioned](https://github.com/ashwini-vaddadi/world-model-evals/issues/13) (Eval Set files).

---

## Stage 2 — Train the conv predictor

**Builds**

- The plain conv next-frame predictor in `model/`: 4 frames plus an **Action** (a learned embedding added at the narrowest point) in, one frame out, one-step pixel loss.
- The two-function model interface `evals/` will use: *load a Checkpoint*, and *given starting frames and Actions, generate the frames that follow*.
- `wme train --config configs/train/conv.toml`: 100k steps at batch 32 on the M1 Max GPU (about 30 minutes), a **Checkpoint** every 10k steps.
- **Checkpoint** folders: `store/checkpoints/<run>/step-<n>/` with `weights.pt` and `info.json`, written under a temporary name then renamed. Reusing a **Training Run** name is an error.

**Python:** PyTorch modules and training loops, type hints.

**Done when**

- Command: `wme train` produces `conv-001` with 10 Checkpoints, and training loss falls.
- Tests: the model's input and output shapes; a tiny training run overfits one batch; the interface generates 252 frames from 4.
- Public: a loss chart and a side-by-side GIF (real vs. predicted) in the README.

**Builds on:** [Pick the world-model design](https://github.com/ashwini-vaddadi/world-model-evals/issues/6), [Time training speed on the M1 Max](https://github.com/ashwini-vaddadi/world-model-evals/issues/11), [Decide how Samples and results are stored and versioned](https://github.com/ashwini-vaddadi/world-model-evals/issues/13).

---

## Stage 3 — Store, generate, score

**Builds**

- The results store: `store/wme.sqlite` with plain-SQL tables, numbered migrations applied on startup, and Checkpoint hash checks.
- Work keys built from inputs (with hand-bumped code versions); the git commit and an "uncommitted changes" flag recorded on every result.
- `wme generate`: makes **Samples** in-process for every **Eval Set** **Episode** (first 4 real frames, then the recorded **Actions**), saved as `.npz` under `store/samples/<checkpoint-id>/<settings-fingerprint>/`; skips keys that already exist.
- `wme score` with the thin-slice **Scorers**: PSNR (capped at 60 dB), LPIPS, player and ball position error plus how often each is missing, coin match until first touch then plausibility, direction agreement, and steps until failure. Each keeps a per-step curve and a per-Sample average.
- Two pretend Checkpoints: perfect replay and frozen frame.

**Python:** `sqlite3`, `pathlib`, hashing, context managers.

**Done when**

- Command: `wme generate` then `wme score` on `conv-001/step-100000` over `eval-v1`; running both again does no new work.
- Tests: perfect replay scores perfectly (LPIPS 0, PSNR 60 dB, position error 0, 100% direction agreement, no failure in 252 steps); frozen frame fails early with about 20% direction agreement; an interrupted run resumes without duplicates; migrations apply to an empty database.
- Public: the Scorers and work keys described in the design doc.

**Builds on:** [Decide how Samples and results are stored and versioned](https://github.com/ashwini-vaddadi/world-model-evals/issues/13), [Pick the automatic scores](https://github.com/ashwini-vaddadi/world-model-evals/issues/17), [Research running FVD, FID and LPIPS on 64×64 clips on the M1 Max](https://github.com/ashwini-vaddadi/world-model-evals/issues/16).

---

## Stage 4 — Compare and publish (first public Evaluation)

**Builds**

- `wme compare`: a paired, per-Episode **Comparison** for each **Score**, with a bootstrap 95% CI (10,000 resamples, fixed seed), win/tie/loss counts, capped-Episode counts and the "main Score saturated" flag. Guardrail margins and the minimum gain in TOML.
- The Scores-only **Recommendation** with its one-line reason, marked provisional.
- `wme promote <checkpoint> --first` and `wme promote <checkpoint> --evaluation <id>`, each promotion recorded.
- `wme evaluate --candidate … [--no-publish]` running generate → score → compare → publish (the judge slots in at stage 6).
- `wme publish [--preview]`: Jinja2 templates, one CSS file, matplotlib SVG charts, zero JavaScript. A Home page and one Evaluation page (Recommendation, Comparisons table, dot charts and per-step curves with the frozen-frame floor, an 8-Episode real/Baseline/Candidate video gallery, small print). It rebuilds the whole site and replaces the history-less `gh-pages` branch.
- `wme status` and `wme show <id>`.
- One-off: switch on GitHub Pages to deploy from `gh-pages`.
- Revise `docs/design.md` to match what was actually built.

**First public Evaluation:** Baseline `conv-001/step-010000` (set with `--first`), Candidate `conv-001/step-100000`. The platform should say the Candidate is better on steps until failure.

**Python:** Jinja2 templates, matplotlib.

**Done when**

- Command: `wme evaluate --candidate conv-001/step-100000` publishes `eval-001` to `ashwini-vaddadi.github.io/world-model-evals`.
- Tests: perfect replay vs. frozen frame gives "better" and "recommend keep"; reversed gives "worse" and "recommend drop"; a Checkpoint against itself gives "can't tell"; a known +5 shift lands inside the CI and the same seed gives identical numbers twice.
- Public: `eval-001` is live on the Dashboard; design doc revised.

**Builds on:** [Decide how Scores compare a Candidate with the Baseline](https://github.com/ashwini-vaddadi/world-model-evals/issues/18), [Decide the Dashboard views and CLI commands](https://github.com/ashwini-vaddadi/world-model-evals/issues/22), [Pick how the live demo works and where it is hosted](https://github.com/ashwini-vaddadi/world-model-evals/issues/9).

---

## Stage 5 — Human ratings

**Builds**

- The **Rubric** as a versioned file in the repo, with a two-line game description.
- `wme rate --evaluation <id> --rater <name> [--tunnel]`: a FastAPI page on the laptop with Jinja2 templates and plain HTML forms (no JavaScript), reusing the Dashboard's CSS. It shows the Rubric, then 50 blinded side-by-side pairs, with "A is better", "B is better" or "Tie". `--tunnel` opens a Cloudflare quick tunnel and closes it when rating stops.
- The 50 Episodes picked once per **Evaluation** with a fixed seed; left/right shuffled separately for each rater, with the mapping stored. Ratings unique by rater + pair.
- The full **Recommendation** logic: Scores-only "drop" is final; otherwise humans must be confidently better ((wins − losses) ÷ non-tie pairs, bootstrap 95% interval above 0, per-pair majority across passes); fewer than two passes or agreement under 70% gives "inconclusive, keep the Baseline".
- Evaluation statuses `scored` → `awaiting ratings` → `final`; rerunning `wme evaluate` picks up new ratings.
- The Human Ratings section of the Evaluation page.
- `wme export`: human ratings and promotions to CSVs in the committed `results/` folder.

**Python:** FastAPI, HTTP forms.

**Done when**

- Command: two rating passes (Ash plus a friend, or Ash twice a week apart) on one Evaluation, then `wme evaluate` turns it `final`.
- Tests: majority and tie rules; agreement maths; "inconclusive" with one pass or under 70% agreement; side mapping translates choices back to Candidate/Baseline.
- Public: a `final` Evaluation with Human Ratings on the Dashboard; ratings CSVs in `results/`.

**Builds on:** [Decide how human ratings work](https://github.com/ashwini-vaddadi/world-model-evals/issues/19), [Decide the statistical keep-or-drop logic](https://github.com/ashwini-vaddadi/world-model-evals/issues/21), [Pick how the live demo works and where it is hosted](https://github.com/ashwini-vaddadi/world-model-evals/issues/9).

---

## Stage 6 — AI judge

**Builds**

- Contact sheets: one 1024×1024 image per **Sample**, every 4th frame in an 8×8 grid, each frame enlarged 2× with nearest-neighbour scaling, step number in the corner. Layout versioned.
- `wme judge`: Claude Sonnet 5.6 (model named in TOML, temperature 0) sees the same 50 blinded pairs and the **Rubric**, answers with a one-sentence reason then a choice. Asked twice with sides swapped; disagreement counts as Tie. Up to 3 retries, then "no answer". Answers cached by work key (model ID + Rubric version + layout version). API key from an environment variable or a git-ignored `.env`.
- Alignment with the human majority, the consistency rate, and the "misaligned" (under 70%) or "unchecked" flag. Advisory only: never changes the **Recommendation**.
- `wme judge` added to `wme evaluate`; AI judge section on the Evaluation page; **AI Judge Answers** added to `wme export`.
- One-off: Claude Haiku 5.5 on the first rated Evaluation, results written into `docs/design.md` ("evaluating the evaluator").

**Python:** API clients, retries with backoff, secrets from `.env`.

**Done when**

- Command: `wme judge` on the Evaluation rated in stage 5, then `wme evaluate` republishes it with the AI judge section.
- Tests: swapped-answer-to-Tie rule; a rerun makes no new API calls; alignment and consistency maths with fake answers; contact-sheet image size and layout.
- Public: AI judge numbers on the Dashboard; the Haiku vs. Sonnet comparison in the design doc.

**Builds on:** [Decide how the AI judge works](https://github.com/ashwini-vaddadi/world-model-evals/issues/20), [Research cheap current vision models for the AI judge](https://github.com/ashwini-vaddadi/world-model-evals/issues/24).

---

## Stage 7 — Deepen the conv model and the evals

**Builds**

- Multi-step training for the conv predictor: it also learns from its own predictions. Trains `conv-002`, the first same-design **Candidate** the platform should catch improving.
- The swapped-Action test: a new kind of **Sample** whose **Actions** are deliberately different from the **Episode**'s; the player must end up somewhere different. Shown on the Dashboard, not deciding.
- Dashboard: a Baseline history page and a How it works page (Rubric, Eval Set, link to the design doc).
- Revisit the guardrail margins after the first few real Evaluations, with the reason for any change in git.

**Done when**

- Command: `wme evaluate --candidate conv-002/step-100000` against the current conv Baseline, rated and judged, then promoted with `wme promote` if recommended.
- Tests: swapped Actions move the perfect-replay player differently; multi-step loss runs on one batch.
- Public: the Evaluation, the Baseline history page and the How it works page are live.

**Builds on:** [Pick the world-model design](https://github.com/ashwini-vaddadi/world-model-evals/issues/6), [Pick the automatic scores](https://github.com/ashwini-vaddadi/world-model-evals/issues/17), [Decide the Dashboard views and CLI commands](https://github.com/ashwini-vaddadi/world-model-evals/issues/22).

---

## Stage 8 — DIAMOND diffusion U-Net

**Builds**

- A DIAMOND-style diffusion U-Net behind the same two-function interface: EDM noise setup, 3 cleanup steps per frame, **Action** embedding as in the conv model.
- First run 100k steps overnight (about 5.3 hours), a **Checkpoint** every 10k.
- 4 **Samples** per **Episode** for random models (seed in the work key), averaged within each Episode before pairing; humans and the AI judge see the seed-0 Sample. Whether a design is random is a setting of the design.
- Paper Scores: FID and FVD on the full 100-Episode Eval Set, shown with the real-vs-real reading as a noise floor, labelled "only comparable between our own Checkpoints", never deciding.
- The first cross-design **Evaluation**: diffusion **Candidate** vs. conv **Baseline**. The coin should be sharp instead of a blurry average.

**Done when**

- Command: `wme train --config configs/train/diamond.toml` overnight, then `wme evaluate` on the best diffusion Checkpoint, rated and judged.
- Tests: the U-Net passes the same interface tests as the conv model; 4 seeds give 4 different, reproducible Samples; FID of real vs. real is near the noise floor.
- Public: the cross-design Evaluation on the Dashboard.

**Builds on:** [Pick the world-model design](https://github.com/ashwini-vaddadi/world-model-evals/issues/6), [Research small world-model designs that train on an M1 Max in hours](https://github.com/ashwini-vaddadi/world-model-evals/issues/5), [Decide how Scores compare a Candidate with the Baseline](https://github.com/ashwini-vaddadi/world-model-evals/issues/18), [Research running FVD, FID and LPIPS on 64×64 clips on the M1 Max](https://github.com/ashwini-vaddadi/world-model-evals/issues/16).

---

## Stage 9 — Containers and kind

**Builds**

- One Dockerfile, built by `wme image build` with `docker buildx` for x86 + CUDA and ARM + CPU, tagged by short git commit (`dev` for local builds).
- The storage layer's second backend (S3 via `boto3`), plus `wme push`, `wme pull` and `wme worker`.
- Docker Desktop (8–12 GB memory) and a `kind` cluster from a committed config file; images loaded with `kind load docker-image`.
- Job, then Indexed Job from a committed YAML template filled by `string.Template`: work order JSON in S3, index `i` takes every Nth Sample, `backoffLimitPerIndex: 2`, `podFailurePolicy` ignoring `DisruptionTarget`, per-index reports, `activeDeadlineSeconds` and `ttlSecondsAfterFinished`.
- An S3-compatible stand-in server inside kind (which one is checked at the start of this stage).
- Fake-GPU practice: install the NVIDIA device plugin's pattern by hand with a fake GPU resource.
- Kueue demo: two pretend teams ("research" and "evals") with quotas, showing borrowing and priority.
- One-off at the start of this stage: request AWS GPU quota (on-demand and Spot G-family, 4+ vCPUs each), since approval can take days.

**Python:** `boto3`, `string.Template`.

**Done when**

- Command: `wme generate` with the kind backend makes a Training Run's Samples as an Indexed Job; deleting a pod mid-run still ends with every Sample present and none duplicated.
- Tests: work-order sharing (`samples[i::N]`) and skip logic; storage layer against both backends.
- Public: the kind setup, Kueue demo and fake-GPU notes in the design doc.

**Builds on:** [Decide how Sample generation is packaged as a container Job](https://github.com/ashwini-vaddadi/world-model-evals/issues/14), [Pick the GPU-on-Kubernetes approach](https://github.com/ashwini-vaddadi/world-model-evals/issues/10), [Decide how Samples and results are stored and versioned](https://github.com/ashwini-vaddadi/world-model-evals/issues/13).

---

## Stage 10 — The EKS run

**Builds**

- Every step comes with a step-by-step EKS walkthrough in the repo.
- Guard rails first: a personal AWS account, AWS Budgets alerts at $10 and $25.
- Checks: whether eksctl/Auto Mode can skip the NAT gateway, the Auto Mode per-instance fee.
- An S3 bucket outside the cluster (30-day lifecycle) and a private ECR repository (keeps the last few images).
- `wme cloud run`: creates the cluster with `eksctl` (Auto Mode, Spot GPUs first, on-demand fallback, EKS Pod Identity for S3), runs the Indexed Job, and always deletes the cluster.
- One real Kueue queue.
- The workload: Samples for a whole DIAMOND **Training Run** (10 Checkpoints × 100 Episodes × 4 seeds = 4,000 Samples).
- The deliberate node-loss test: remove a GPU node mid-run.
- A post-run check for leftover NAT gateways, load balancers, EBS volumes and Elastic IPs.

**Done when**

- Command: `wme cloud run`, then `wme pull` registers all 4,000 Samples with nothing missing.
- Tests: none new; the per-index reports are the evidence.
- Public: the node-loss result (Samples complete, none duplicated), real cost and Samples per GPU-hour in the design doc; total spend under $50.

**Builds on:** [Pick the GPU-on-Kubernetes approach](https://github.com/ashwini-vaddadi/world-model-evals/issues/10), [Decide how Sample generation is packaged as a container Job](https://github.com/ashwini-vaddadi/world-model-evals/issues/14), [Research cheap ways to run GPU jobs on Kubernetes for a few hours](https://github.com/ashwini-vaddadi/world-model-evals/issues/8).

---

## Stage 11 — Scale-up story and interview prep

**Builds**

- The scale-up section of `docs/design.md`, written to be talked through: one scenario (20 teams, ~2M Samples a week ≈ 3.3 per second, ~200 GPUs, ~200 TB a week raw), told as what breaks first and the smallest fix, ending in a Mermaid diagram. It quotes the real numbers from stage 10 and fills the "statistics at scale" gap.
- The many-teams part and the 2-hour scoring SLO with its watched numbers.
- Five private interview cards (question, 2-minute answer, numbers to quote) in Ash's personal agent store at `world-model-evals/interview-cards.md`, never in the public repo.

**Done when**

- Command: none; you can talk through the scale-up section aloud in under 10 minutes.
- Tests: none.
- Public: the finished design doc; the cards exist privately.

**Builds on:** [Decide the scale-up story](https://github.com/ashwini-vaddadi/world-model-evals/issues/15).
