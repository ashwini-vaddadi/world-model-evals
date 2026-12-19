# Set up tools and the public GitHub repo

Type: task (HITL)
Status: open
Blocked by: none
Assignee: Ash
Part of: [map](../map.md)

## Question

What has to be in place before any building or planning on GitHub can start? Done when:

1. You can sign in to GitHub as `ashwini-vaddadi` (reset the password by email if needed, and turn on two-factor sign-in).
2. `uv` (a modern Python tool manager) and Python 3.12 are installed, replacing the old built-in Python 3.9 for this project.
3. The GitHub command-line tool `gh` is installed and signed in.
4. The public repo `world-model-evals` exists and this folder is pushed to it.
5. This map and its tickets have been moved into GitHub issues (the map labelled `wayfinder:map`, tickets as its sub-issues with `wayfinder:<type>` labels and native blocking links), and any `research/<name>` branches are pushed.

The answer records what was done and any facts later tickets need (repo URL, tool versions).

## Comments

**Progress (2026-12-18):** step 2 done and step 3 half done. Installed with Homebrew: `uv` 0.14.0 and `gh` 2.108.0. Installed Python 3.12.16 through `uv` and pinned it for this folder in `.python-version`. Still waiting on Ash: GitHub sign-in with two-factor sign-in turned on (step 1), then `gh auth login` (the rest of step 3). Steps 4 and 5 can run after that. The `research/*` branches exist locally but haven't been pushed.
