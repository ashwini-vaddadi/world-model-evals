# 1. No queue or workflow tool: steps hand off through the results store

Decided in [Decide the Eval Platform's overall architecture](https://github.com/ashwini-vaddadi/world-model-evals/issues/12). Words in **bold** are defined in [`GLOSSARY.md`](../../GLOSSARY.md).

## Context

An **Evaluation** is a short chain of steps: generate **Samples**, score them, ask the AI judge, compare the **Candidate** with the **Baseline**, and publish the **Dashboard**. Systems like this are usually wired together with a job queue or a workflow tool (Argo Workflows, Airflow, Temporal), and a reader will expect to find one.

This platform has one user, starts an **Evaluation** by hand a few times a week, and runs on a laptop. Only **Sample** generation ever leaves it (as a Job on kind or an Indexed Job on EKS, chosen by a setting). Anything always on would need hosting, monitoring and paying for, while sitting idle almost all the time.

## Decision

There is no job queue, no workflow tool and no always-on service. `wme evaluate --candidate <checkpoint>` runs the steps one after another in a single process. Steps never call each other: each reads its inputs from the results store (the `store/` folder for big files, one SQLite file for records) and writes its outputs back there. The next step finds what it needs in the store, not in memory handed over by the previous step.

Each step is also its own `wme` command, so it can be rerun or replaced on its own.

## Considered options

- **Argo Workflows.** The natural fit once steps run as Kubernetes Jobs, but it needs a cluster up all the time to hold the workflow, and here only one step uses Kubernetes, for a few hours in total.
- **A job queue (Celery, RQ or similar) with workers.** Adds a broker and long-lived workers to keep running for a load of a few **Evaluations** a week.
- **Airflow.** Built for schedule-driven data pipelines; **Evaluations** start on demand, not on a timetable.
- **Temporal.** Built for long-running, durable code workflows; the steps here are short, and the results store already makes them safe to repeat (see [ADR 3](0003-idempotent-steps-keyed-by-inputs.md)).
- **A watcher that starts an Evaluation when a new Checkpoint appears.** Turned down because it is an always-on service. Calling `wme evaluate` from the end of training is a later one-line change instead.
- **Steps calling each other directly.** Simpler at first, but a crash halfway would lose the in-memory hand-off, and no step could be rerun or swapped alone.

## Consequences

- Nothing to host or keep alive; the whole platform is a Python package and a folder.
- Every step can be rerun, debugged or replaced alone, because its inputs and outputs are files and records anyone can inspect.
- The results store is the only contract between steps, so its layout has to stay stable and versioned.
- Steps run one after another, with no parallelism across steps and no automatic retries; a failed step is fixed and `wme evaluate` is started again, which is safe because of [ADR 3](0003-idempotent-steps-keyed-by-inputs.md).
- SQLite has one writer, so only the laptop writes records; pods on kind or EKS write **Sample** files to storage and the laptop registers them afterwards.

## When to revisit

The scale-up story ([Decide the scale-up story](https://github.com/ashwini-vaddadi/world-model-evals/issues/15)) is where this changes. With a few teams sharing the platform, "the laptop starts everything" breaks first and a small always-on service wraps the same `wme` steps. With many teams and hundreds of **Evaluations** a week, hand-started steps and retries stop scaling and Argo Workflows runs generate → score → judge → compare → publish with retries. Because each step is already its own command that reads from and writes to a store, each one becomes a workflow task without being rewritten.
