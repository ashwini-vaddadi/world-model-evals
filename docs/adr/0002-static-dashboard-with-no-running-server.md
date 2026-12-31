# 2. A static Dashboard with no running server

Decided in [Decide the Eval Platform's overall architecture](https://github.com/ashwini-vaddadi/world-model-evals/issues/12), building on [Pick how the live demo works and where it is hosted](https://github.com/ashwini-vaddadi/world-model-evals/issues/9). Words in **bold** are defined in [`GLOSSARY.md`](../../GLOSSARY.md).

## Context

The **Dashboard** is the public face of the project: reviewers open it to see **Comparisons**, watch **Samples** side by side and read the **Recommendation**. Its content only changes when an **Evaluation** finishes, a few times a week at most. Visitors only look; they can't rate **Samples** (untrusted raters would muddy the rater-agreement statistics and attract spam) or start an **Evaluation** (nothing is always on to carry one out).

## Decision

The **Dashboard** is a build output of the **Eval Platform**, not a running part of it. `wme publish` reads the results store on the laptop, renders plain HTML, CSS, SVG charts and video files into a folder, and replaces the history-less `gh-pages` branch with it. GitHub Pages serves it at `ashwini-vaddadi.github.io/world-model-evals`. Nothing public writes data, and no server runs between **Evaluations**.

The rating page is the one interactive part, and it stays local: it runs on the laptop for a rating session only, reached by remote raters through a temporary tunnel.

## Considered options

- **A live Python service (FastAPI, Streamlit or similar on a small host).** $4–9 a month, something to keep patched and up, and nothing on the site needs it.
- **A hosted ratings endpoint.** Would let anyone rate, which brings spam and untrusted raters, and adds something public to secure.
- **Hugging Face Spaces, Cloudflare Pages or S3 + CloudFront.** A second account or deploy target for no gain at this size; the site fits well inside GitHub Pages' limits.
- **Building the site in GitHub Actions from results committed to `main`.** Would bloat the repo with videos and turn git into the results store.

## Consequences

- Hosting costs $0 and the site can't go down because of anything this project runs.
- "Live" means "rebuilt after every **Evaluation**", not "updates on its own".
- Every view must be precomputed at publish time; there is no search, filtering or on-demand chart. Zero JavaScript keeps it that way.
- Each publish rebuilds the whole site from the results store, so the store, not the site, holds the full history. `gh-pages` keeps no history and videos never enter `main`.
- Publishing needs the laptop and its results store; no one else can publish.
- Size is bounded by GitHub Pages' 1 GB site and about 100 GB a month of downloads, which is roughly a thousand published videos with room to spare.

## When to revisit

If visitors need to do something rather than look (rate, filter large numbers of **Evaluations**, start one), or if published videos approach the Pages limits. In the scale-up story ([Decide the scale-up story](https://github.com/ashwini-vaddadi/world-model-evals/issues/15)), with many teams sharing the platform, the **Dashboard** becomes an internal site with sign-in, backed by a real database.
