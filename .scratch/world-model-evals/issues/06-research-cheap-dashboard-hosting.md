# Research cheap public hosting for a Python dashboard

Type: research (AFK)
Status: resolved
Blocked by: none
Part of: [map](../map.md)

## Question

Where can a Python web dashboard (for example FastAPI serving plain HTML) plus a few GB of videos and results be hosted publicly for at most $20/month? Compare options such as Hugging Face Spaces, Fly.io, Render, Railway, Cloudflare Pages + R2, GitHub Pages (static), and AWS (App Runner, Lightsail, S3 + CloudFront): free tiers, sleep/cold-start behaviour, storage limits, custom domains, and whether a static (precomputed) site vs. a live service changes the answer.

## Answer

Findings: branch `research/dashboard-hosting`, file `research/dashboard-hosting.md` (commit a8774c3), cited to official pages read 2026-12-17.

- **Static site (precomputed results):** $0 on Cloudflare Pages + R2, a Hugging Face static Space, or S3 + CloudFront's free plan. Videos must live in object storage: GitHub Pages caps a site at 1 GB, and Cloudflare Pages caps each file at 25 MiB.
- **Live Python service:** within budget on Fly.io (~$4–6), Railway Hobby (~$6–7), Lightsail ($5–7), Cloud Run (~$0 if it sleeps; simple custom domains still in Preview), or a Hugging Face PRO Docker Space ($9). Free tiers sleep (Render ~1 minute to wake).
- **AWS caveat:** App Runner is closed to new customers. Its replacement, ECS Express Mode, needs a ~$16/month load balancer, so ~$30+ total, which is over budget.
- **Ratings storage:** needs a disk that survives restarts (Cloudflare D1, SQLite on a Fly.io volume or Lightsail disk, a mounted Hugging Face bucket).
- **Middle ground:** a mostly static site plus one tiny live endpoint for saving ratings.
- **Still unknown:** how long a sleeping Hugging Face Space takes to restart, and the costs of S3 storage per GB, an AWS ratings endpoint, and a domain.
