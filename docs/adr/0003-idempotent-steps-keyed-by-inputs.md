# 3. Every step is idempotent, with each piece of work keyed by its inputs

Decided in [Decide the Eval Platform's overall architecture](https://github.com/ashwini-vaddadi/world-model-evals/issues/12). Words in **bold** are defined in [`GLOSSARY.md`](../../GLOSSARY.md).

## Context

With no queue or workflow tool ([ADR 1](0001-no-queue-or-workflow-tool.md)), nothing tracks which steps of an **Evaluation** have finished or retries the ones that failed. Steps will crash, be interrupted by hand, or lose a Spot GPU node halfway through **Sample** generation on EKS. The fix is always the same: start `wme evaluate` again. That is only safe if repeating a step never redoes finished work or counts anything twice. Some of the work also costs money (AI judge calls) or can't be redone at all (**Human Ratings**).

## Decision

Every step is idempotent, on the laptop and in the cloud alike:

- **Every piece of work has a fixed key built from its inputs**, settings included. For example, a **Sample** is keyed by **Checkpoint**, **Eval Set** **Episode** and generation settings; a **Score** by **Sample**, **Scorer** name and **Scorer** version. Code that should invalidate old work carries a hand-bumped version that is part of the key. A step skips keys that already exist.
- **Files are written, then renamed.** Each file (or folder) is written under a temporary name and renamed only once complete, so a crash never leaves a half-written file under its real name.
- **Records are unique by key.** Each SQLite table's primary key is the work key; for example a **Human Rating** is unique by rater and pair, and AI judge calls are cached by key so a repeat doesn't pay the API twice.

The git commit is recorded on every piece of work but is not part of any key, so unrelated commits don't force everything to be redone.

## Considered options

- **Track progress with status flags** ("generation done", "scoring done") per **Evaluation**. A crash between doing the work and setting the flag either loses work or duplicates it, and flags say nothing about whether settings changed since.
- **Keys made from a random ID or timestamp per attempt.** Cheap to write, but every repeat produces new work and a second copy of every **Score**.
- **Wipe and redo the whole Evaluation on failure.** Simple, but wastes GPU time, pays the AI judge again, and can't apply to **Human Ratings**.
- **Content-hash the code itself into the key.** Fully automatic, but any edit (even a comment) would invalidate every **Sample** and **Score**. Hand-bumped versions were chosen to keep that decision deliberate.

## Consequences

- An interrupted or repeated `wme evaluate` picks up where it stopped, with no duplicates; this is what makes the Spot node-loss test on EKS pass.
- Per-**Checkpoint** work (**Samples**, **Scores**) is done once and reused by every **Evaluation** that **Checkpoint** takes part in, so new **Evaluations** stay cheap.
- Kubernetes pods can retry freely: they skip **Samples** already in storage.
- Forgetting to bump a version after a meaningful code change silently reuses stale work. This is the main risk, and it is a review habit, not something the code enforces.
- Every step needs a clear definition of its inputs, and every new kind of work needs its key designed up front.

## When to revisit

The keys themselves are meant to outlast this build: in the scale-up story ([Decide the scale-up story](https://github.com/ashwini-vaddadi/world-model-evals/issues/15)) they become a company-wide cache where the same key means reuse instead of recompute. What would change is the hand-bumped version, if stale reuse starts causing real mistakes; moving to automatic code fingerprints would trade it for more recomputing.
