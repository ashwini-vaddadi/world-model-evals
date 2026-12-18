# Cheap public hosting for the Eval Platform dashboard

Ticket: `06-research-cheap-dashboard-hosting` (research, AFK).
Sources read: 17 December 2026. Pricing pages change often; re-check the linked page before you pay for anything.

## Question

Where can a Python web dashboard (FastAPI serving plain HTML, no JS framework) that shows eval results and a few GB of short **Sample** videos be hosted publicly for at most $20/month? Later it may need a small write path (friends rating video pairs). Compare free tiers, paid cost at this size, sleep and cold-start behaviour, video storage and bandwidth limits, persistent storage for ratings, custom domains, Docker support and deploy-from-GitHub. Explain how the answer differs for (a) a static, precomputed site and (b) a live Python service, and which option best shows skills relevant to ML platform jobs.

## Short answer

- **Static site (a):** several options cost $0. The main constraint is the videos, not the HTML. GitHub Pages caps a published site at 1 GB, so the videos must live somewhere else. Cloudflare R2 (10 GB free, no egress fees), a Hugging Face static Space, and S3 behind CloudFront's $0 flat-rate plan all hold a few GB for free.
- **Live service (b):** $0–$10/month is realistic on Fly.io, Railway Hobby, Google Cloud Run, a Hugging Face PRO Docker Space ($9) or a $5–7 Lightsail VM. The free tiers that sleep (Render Free, Railway Free, Hugging Face CPU Basic) add a delay the first time a recruiter opens the link after a quiet period.
- **AWS changes since you last looked:** App Runner is closed to new customers. Its suggested replacement, ECS Express Mode, runs Fargate behind an Application Load Balancer. The load balancer's hourly fee alone is about $16/month, so a public ECS service goes over $20 unless you use new-account credits.
- **Pattern that fits every platform:** precompute the pages, put the videos in object storage with free or cheap egress, and keep a small live endpoint only for writing ratings.

## Assumptions used for cost estimates

These are my working numbers, not facts from any provider:

- About 5 GB of videos stored, plus a few MB of HTML and JSON results.
- About 50 GB/month of video served (for example 250 visits that each watch about 200 MB).
- Ratings: at most a few thousand rows.
- US region, Linux, x86 unless noted.
- Owning a custom domain is a separate registrar cost that I did not research.

## Per-option findings

### GitHub Pages (static only)

- **Cost:** free for public repositories on GitHub Free ([GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)).
- **Size and bandwidth:** a published site can be at most 1 GB, the recommended source-repo limit is 1 GB, and there is a soft bandwidth limit of 100 GB/month ([same page](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)). A few GB of video does not fit, so the videos must be hosted elsewhere and linked.
- **Sleep / cold start:** none; it is static hosting.
- **Ratings storage:** none (static only). The page would have to send ratings to some other service.
- **Custom domain:** supported ([About custom domains and GitHub Pages](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/about-custom-domains-and-github-pages)).
- **Docker:** not applicable.
- **Deploy from GitHub:** native. The soft limit of 10 builds per hour does not apply when you publish with a custom GitHub Actions workflow ([limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)).
- **Usage policy:** Pages must not be used mainly for commercial transactions or SaaS ([limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)). A portfolio site is not affected.

### Cloudflare Pages / Workers + R2 + D1

- **Static hosting:** Pages Free allows 500 builds/month, up to 20,000 files per site, 25 MiB maximum per file, and 100 custom domains per project. For larger files, Cloudflare's own advice is to use a public R2 bucket, optionally on a custom subdomain ([Pages limits](https://developers.cloudflare.com/pages/platform/limits/)).
- **Video storage (R2):** the free tier covers 10 GB-month of Standard storage, 1 million Class A (write) and 10 million Class B (read) operations per month, and egress is free ([R2 pricing](https://developers.cloudflare.com/r2/pricing/)).
  - Above 10 GB, Standard storage costs $0.0185/GB-month for subscriptions started on or after 1 January 2027. Pay-as-you-go subscriptions started before then keep $0.015 until 15 March 2027 ([same page](https://developers.cloudflare.com/r2/pricing/)).
  - At 5 GB stored, video hosting is $0.
- **Live Python:** Python Workers are first-class and support FastAPI. They have bindings to D1, KV, Durable Objects and R2 ([Python Workers](https://developers.cloudflare.com/workers/languages/python/)).
  - Workers Free: 100,000 requests/day and 10 ms of CPU time per invocation.
  - Workers Paid: $5/month minimum, including 10 million requests and 30 million CPU-ms; requests to static assets are free and unlimited; no egress charges ([Workers pricing](https://developers.cloudflare.com/workers/platform/pricing/)).
  - Not verified: whether a FastAPI app stays inside the 10 ms CPU limit on the free plan. Test this before relying on it.
- **Ratings storage (D1):** the Free plan includes 5 million rows read/day, 100,000 rows written/day and 5 GB total. Workers Paid includes 50 million writes/month. D1 has no egress charge ([D1 pricing](https://developers.cloudflare.com/d1/platform/pricing/)). This is far more than ratings from a few friends need.
- **Docker:** an ordinary Python Worker does not use Docker. Cloudflare Containers do run Docker images, but they need Workers Paid ($5/month). That plan includes 25 GiB-hours of memory and 375 vCPU-minutes per month, and containers can sleep when idle ([Containers pricing](https://developers.cloudflare.com/containers/pricing/)).
- **Deploy from GitHub:** Pages connects to GitHub or GitLab, deploys on every push and creates preview URLs for branches and pull requests. Workers have an equivalent called Workers Builds ([Git integration](https://developers.cloudflare.com/pages/configuration/git-integration/)).
- **Estimated cost at this size:** $0 on free plans; $5/month if you need Workers Paid or Containers.

### Hugging Face Spaces

- **Free tier:** Static Spaces are free for everyone. Gradio and Docker Spaces now require a paid plan to create: PRO ($9/month) for personal accounts ([Spaces overview](https://huggingface.co/docs/hub/spaces-overview); [pricing](https://huggingface.co/pricing)).
- **Hardware:** CPU Basic (2 vCPU, 16 GB RAM, 50 GB of non-persistent disk) has no hourly charge. The next tier, CPU Upgrade, costs $0.03/hour, about $22/month ([pricing](https://huggingface.co/pricing); [GPU Spaces](https://huggingface.co/docs/hub/spaces-gpus)). With PRO that would be about $31/month, over budget.
- **Sleep / cold start:**
  - CPU Basic Spaces sleep after 48 hours without use, and a visitor restarts them automatically. Custom sleep times and never-sleep need paid hardware ([GPU Spaces](https://huggingface.co/docs/hub/spaces-gpus)).
  - I found no official figure for how long a restart takes.
- **Video storage and bandwidth:**
  - Free accounts get "best-effort" public storage. Hugging Face asks users to use it responsibly beyond the first few GB, and PRO raises public storage to up to 10 TB ([storage limits](https://huggingface.co/docs/hub/storage-limits)).
  - The pricing page says egress and CDN are included at no extra cost ([pricing](https://huggingface.co/pricing); [Storage Buckets](https://huggingface.co/storage)).
  - Repo uploads through `git` need git-xet or Git LFS for files over 10 MB ([GitHub Actions guide](https://huggingface.co/docs/hub/spaces-github-actions)).
- **Ratings storage:** a Space's own disk is wiped on restart. Storage Buckets can be mounted into the Space read-write to keep data ([disk usage on Spaces](https://huggingface.co/docs/hub/spaces-storage)). Buckets have a free allowance; usage above it is billed per TB ([Storage Buckets docs](https://huggingface.co/docs/hub/storage-buckets)).
- **Custom domain:** PRO, Team or Enterprise only. The Space must be public or protected ([custom domain](https://huggingface.co/docs/hub/spaces-custom-domain)).
- **Docker:** Docker SDK Spaces are supported, on PRO ([Spaces overview](https://huggingface.co/docs/hub/spaces-overview)).
- **Deploy from GitHub:** the official `huggingface/hub-sync` GitHub Action mirrors a repo into a Space on push. Each push to the Space rebuilds and restarts it ([GitHub Actions guide](https://huggingface.co/docs/hub/spaces-github-actions); [Spaces overview](https://huggingface.co/docs/hub/spaces-overview)).
- **Estimated cost at this size:** $0 for a static Space; $9/month for a FastAPI Docker Space on CPU Basic (which still sleeps after 48 hours idle) with a custom domain.

### Fly.io

- **Free tier:**
  - New accounts start on the Free plan. Without a card you get $1 of credit; with a card, $5 of usage per month.
  - Limits: up to 3 Machines and 5 GB of volumes.
  - Usage over $5 moves the organization to the pay-as-you-go Developer plan automatically ([Fly.io pricing](https://fly.io/docs/about/pricing/)).
- **Paid cost:** an always-on `shared-cpu-1x` with 256 MB is $2.19 per 30 days; with 512 MB, $3.69. Volumes cost $0.15/GB-month and egress costs $0.02/GB in North America and Europe ([pricing](https://fly.io/docs/about/pricing/)).
  - Estimate: 512 MB always on ($3.69) + 10 GB volume ($1.50) + 50 GB egress ($1.00) ≈ $6.20/month. The $5 Free-plan allowance offsets part of it.
- **Sleep / cold start:**
  - Optional scale-to-zero (`auto_stop_machines`). A cold start takes "about 2 seconds or more"; resuming from `suspend` takes a few hundred milliseconds ([autostop/autostart](https://fly.io/docs/launch/autostop-autostart/)).
  - A stopped Machine is billed only for its root filesystem ($0.15/GB-month). Volumes are billed even while the Machine is stopped ([same page](https://fly.io/docs/launch/autostop-autostart/)).
- **Ratings storage:** SQLite on a persistent volume works, or Managed Postgres Developer at $4/month ([pricing](https://fly.io/docs/about/pricing/)).
- **Custom domain:** the first 10 single-hostname TLS certificates are free, and a shared IPv4 address is free ([pricing](https://fly.io/docs/about/pricing/)).
- **Docker:** native; apps deploy as container images, and builds and registry storage are currently free ([pricing](https://fly.io/docs/about/pricing/)).
- **Deploy from GitHub:** through GitHub Actions running `flyctl deploy` with a `FLY_API_TOKEN` secret ([continuous deployment guide](https://fly.io/docs/launch/continuous-deployment-with-github-actions/)).

### Render

- **Free web service:**
  - Spins down after 15 minutes without inbound traffic; waking up takes "about one minute".
  - Local files are lost on spin-down, restart and redeploy, and free services cannot attach persistent disks.
  - 750 free instance hours per month ([Deploy for Free](https://render.com/docs/free)).
- **Free Postgres:** 1 GB, and it expires 30 days after creation ([Deploy for Free](https://render.com/docs/free)). That rules it out for ratings you want to keep.
- **Paid cost:**
  - The Hobby workspace is $0 plus compute. The smallest paid instance is $7/month (512 MB). Persistent disks cost $0.25/GB-month.
  - Hobby includes 5 GB/month of bandwidth; each extra GB costs $0.15 ([Render pricing](https://render.com/pricing)).
  - Estimate: $7 + 10 GB disk ($2.50) + 45 GB extra bandwidth ($6.75) ≈ $16.25/month. Serving the videos from R2 instead would bring it to about $9.50.
- **Static sites:** free to deploy, but they count against the same 5 GB/month of included bandwidth ([Deploy for Free](https://render.com/docs/free); [pricing](https://render.com/pricing)).
- **Custom domain:** 2 included on Hobby, including on Free instances ([pricing](https://render.com/pricing); [Deploy for Free](https://render.com/docs/free)).
- **Docker:** custom Docker containers are supported ([pricing](https://render.com/pricing)).
- **Deploy from GitHub:** connect the repo and services auto-deploy on push ([pricing](https://render.com/pricing)).

### Railway

- **Free plan:**
  - $5 of usage credits per month; no card required; up to 0.5 GB RAM per service and 0.5 GB of volume.
  - Services sleep after 5–10 minutes without outbound traffic and wake on the next request.
  - Custom domains are available during the trial only ([Railway pricing](https://railway.com/pricing)).
- **Hobby ($5 minimum, includes $5 usage):**
  - Always on, 2 custom domains, volumes up to 5 GB, object storage up to 1 TB.
  - Rates: memory $0.00000386/GB-second (about $10/GB-month), CPU $0.00000772/vCPU-second, volumes $0.00000006/GB-second (about $0.16/GB-month), service egress $0.05/GB.
  - Object storage costs $0.015/GB-month with free egress ([pricing](https://railway.com/pricing)).
  - Estimate: 0.5 GB always on (≈$5.00) + light CPU (≈$1) + 5 GB of videos in a bucket (≈$0.08) ≈ $6–7/month. The 50 GB of video adds $0 if served directly from the bucket, or about $2.50 if streamed through the app.
- **Static sites:** free on every plan, but limited to 25 MiB per file and 1 GiB per release ([pricing](https://railway.com/pricing)).
- **Docker / GitHub:** supports deploying from a GitHub repo, from a Docker image, and with a custom Dockerfile ([pricing](https://railway.com/pricing)).

### Google Cloud Run

- **Free tier (request-based billing):** each month, 180,000 vCPU-seconds, 360,000 GiB-seconds and 2 million requests are free ([Cloud Run pricing](https://cloud.google.com/run/pricing)). Outbound internet traffic has 1 GiB/month free within North America ([same page](https://cloud.google.com/run/pricing)).
- **Sleep / cold start:**
  - By default Cloud Run scales to zero and you pay nothing while idle.
  - Setting minimum instances keeps containers warm to avoid slow starts, billed at an idle rate ([min instances](https://cloud.google.com/run/docs/configuring/min-instances)).
  - The idle rate is $0.0000025 per vCPU-second and per GiB-second ([pricing](https://cloud.google.com/run/pricing)). One always-warm 1 vCPU / 0.5 GiB instance comes to about $9.70/month before the free tier (my arithmetic).
- **Video storage:** Cloud Storage's Always Free tier gives 5 GB-month of Standard storage and 100 GB/month of egress from North America, in `us-west1`, `us-central1` and `us-east1` ([Cloud Storage pricing](https://cloud.google.com/storage/pricing)). Above that, internet egress is $0.12/GiB for the first 10 TiB ([same page](https://cloud.google.com/storage/pricing)).
- **Ratings storage:** the container filesystem does not persist. A Google database or storage service would be needed; I did not price those.
- **Custom domain:** there are three options ([mapping custom domains](https://cloud.google.com/run/docs/mapping-custom-domains)):
  - A global external Application Load Balancer (the recommended route; its cost was not researched).
  - Firebase Hosting.
  - Cloud Run domain mapping. This is still in Preview, Google says it is "not production-ready" because of latency issues, and it is available only in some regions (including `us-central1`, `us-east1` and `us-west1`).
- **Docker:** native; Cloud Run runs containers.
- **Deploy from GitHub:** connect a repo through Cloud Build or Developer Connect, and pushes trigger deploys ([continuous deployment](https://cloud.google.com/run/docs/continuous-deployment)). Builds store images in Artifact Registry, which has its own free tier ([pricing](https://cloud.google.com/run/pricing)).
- **Estimated cost at this size:** probably $0 with scale-to-zero, if traffic stays inside the free tiers and you accept cold starts and the Preview domain mapping.

### AWS

- **App Runner: closed to new customers.** "AWS App Runner is no longer open to new customers"; AWS recommends Amazon ECS Express Mode instead ([availability change](https://docs.aws.amazon.com/apprunner/latest/dg/apprunner-availability-change.html)). If Ash's account already uses App Runner, prices are $0.007/GB-hour provisioned plus $0.064/vCPU-hour while active ([App Runner pricing](https://aws.amazon.com/apprunner/pricing/)).
- **ECS Express Mode / Fargate:**
  - Express Mode itself is free. You pay for the Fargate tasks, an Application Load Balancer, CloudWatch and data transfer. It can be created from CloudFormation ([ECS Express Mode](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/express-service-overview.html)).
  - Fargate on Linux/x86 in us-east-1 costs $0.000011244 per vCPU-second and $0.000001235 per GB-second, and 20 GB of ephemeral storage is included ([Fargate pricing](https://aws.amazon.com/fargate/pricing/)). A 0.25 vCPU / 0.5 GB task running all month is about $8.90 (my arithmetic).
  - An Application Load Balancer costs $0.0225/hour (about $16.20/month) plus $0.008 per LCU-hour (LCU = load balancer capacity unit, AWS's billing unit for traffic) ([ELB pricing](https://aws.amazon.com/elasticloadbalancing/pricing/)).
  - Every public IPv4 address costs $0.005/hour, about $3.60/month each ([VPC pricing](https://aws.amazon.com/vpc/pricing/)).
  - Total: roughly $30+/month, over budget. Exception: a new AWS account gets up to $200 in credits for 6 months ([AWS Free Tier](https://aws.amazon.com/free/)).
- **Lightsail:**
  - VM bundles with a public IPv4 address: $5 (0.5 GB RAM, 20 GB SSD, 1 TB transfer) or $7 (1 GB, 40 GB SSD, 2 TB transfer). A static IP and DNS management are included.
  - Lightsail Containers: Nano costs $7/month (0.25 vCPU, 512 MB) with 500 GB of transfer.
  - Lightsail object storage: $1/month for 5 GB storage and 25 GB transfer, or $3 for 100 GB and 250 GB.
  - Source for all of the above: [Lightsail pricing](https://aws.amazon.com/lightsail/pricing/).
  - On the VM, the app runs all the time with no sleep, and ratings can sit in SQLite on the SSD. The setup work is yours: Docker, TLS certificates and the GitHub deploy pipeline (my inference, since it is a plain VM).
- **S3 + CloudFront (static):**
  - CloudFront's flat-rate Free plan is $0/month with no overage charges. It includes 1 million requests, 100 GB transfer, 5 GB of S3 storage, a TLS certificate, Route 53 DNS, WAF and edge compute.
  - The Pro plan is $15/month with 10 million requests, 50 TB transfer and 50 GB of S3 ([CloudFront pricing](https://aws.amazon.com/cloudfront/pricing/)).
  - Pay-as-you-go CloudFront has an always-free 1 TB of transfer and 10 million requests per month ([pay-as-you-go pricing](https://aws.amazon.com/cloudfront/pricing/pay-as-you-go/)).
  - At 5 GB of videos and 50 GB/month served, the Free plan covers it, but 5 GB of S3 storage is exactly the limit. I could not read S3 Standard per-GB prices because the [S3 pricing page](https://aws.amazon.com/s3/pricing/) loads its table with a script.
  - Ratings would need separate serverless pieces (for example Lambda plus DynamoDB); I did not price those.

## Comparison table

Costs are for the assumptions above (5 GB of videos, about 50 GB/month served).

| Option | Static (a) | Live Python (b) | Sleeps? | Video at 5 GB | Ratings store | Custom domain | Docker | GitHub deploy |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GitHub Pages | $0 | no | no | no (1 GB site cap) | no | yes | n/a | native |
| Cloudflare Pages/Workers + R2 + D1 | $0 | $0–5 | no | $0, free egress | D1, free | yes | Containers on $5 plan | native |
| HF Spaces | $0 (static) | $9 (PRO) | after 48 h idle (CPU Basic) | free, egress included | mounted Bucket | PRO only | PRO | GitHub Action |
| Fly.io | n/a | ≈$4–6 | optional (~2 s start) | volume $0.15/GB, egress $0.02/GB | SQLite volume / $4 Postgres | yes, certs free | native | GitHub Action |
| Render | $0 (5 GB/month bandwidth) | $7–16 | Free: 15 min idle, ~1 min wake | bandwidth $0.15/GB after 5 GB | paid disk / paid Postgres | yes (2) | yes | native |
| Railway Hobby | $0 static | ≈$6–7 | no (Free plan sleeps) | bucket $0.015/GB, free egress | volume ≤5 GB / Postgres | yes (2) | yes | native |
| Google Cloud Run + GCS | n/a | ≈$0 cold, ≈$10 warm | scale to zero by default | 5 GB + 100 GB egress free | separate service (not priced) | Preview mapping, Firebase or load balancer | native | Cloud Build |
| AWS Lightsail | n/a | $5–7 | no | on the VM disk, 1–2 TB transfer | SQLite on SSD | yes (you set up TLS) | you install it | you build it |
| AWS S3 + CloudFront | $0 (Free plan) | n/a | no | 5 GB S3 included, 100 GB transfer | needs Lambda/DynamoDB | yes, TLS included | n/a | you build it |
| AWS ECS Express (Fargate + ALB) | n/a | ≈$30+ | no | S3/CloudFront | any | yes | native | GitHub Action |
| AWS App Runner | n/a | closed to new customers | — | — | — | — | — | — |

## How the answer changes: static vs. live

**(a) Static, precomputed site.** The eval pipeline writes HTML and JSON, and the videos go to object storage. Bandwidth and file-size caps then matter more than compute:

- GitHub Pages has a 1 GB site cap, so the videos cannot live there.
- Cloudflare Pages and Railway static sites have a 25 MiB per-file cap.
- Render's free static sites include only 5 GB/month of bandwidth.

Cloudflare Pages + R2, a Hugging Face static Space, and S3 + CloudFront's Free plan all cost $0 at this size. There is nothing to cold-start, so a recruiter's first click is fast.

**(b) Live Python service.** You now need compute that either stays on (costs money) or sleeps (first-visit delay):

- Fly.io, Railway Hobby and Lightsail stay on for about $4–7.
- Cloud Run and Fly.io scale-to-zero are about $0 but cold-start (Fly.io documents about 2 seconds).
- Render Free and Hugging Face CPU Basic sleep for longer: Render documents about a minute to wake after 15 minutes idle; Hugging Face sleeps after 48 hours idle and does not document the restart time.

Ratings also need storage that survives restarts. Several platforms reset the local disk on restart: Render Free, Hugging Face (without a mounted Bucket) and Cloud Run.

**Hybrid (my inference, not a provider claim).** Most of the site can be static, with a single small write endpoint for ratings, for example a Cloudflare Worker with D1, or a tiny Fly.io app with SQLite. The pages and videos then never cold-start, and only the rating form depends on live compute.

## Which option best shows ML-platform skills

This is judgement, not a sourced fact. The decision is Ash's.

- **AWS (S3 + CloudFront, CloudFormation, ECS):** closest to what ML platform teams run, and it uses skills Ash already has. Within $20, the realistic AWS shapes are S3 + CloudFront (static) or Lightsail (live). A public ECS service needs an ALB that alone uses most of the budget. App Runner is no longer an option for new customers.
- **Hugging Face Spaces:** the place ML recruiters and engineers already browse. A Space sits next to model and dataset repos and signals familiarity with the ML ecosystem. It shows less infrastructure work.
- **Google Cloud Run:** shows containerised, scale-to-zero serving on a major cloud at about $0. The custom-domain story is awkward (a Preview feature, Firebase, or a load balancer).
- **Fly.io / Railway / Render:** cheap and quick. They show "can ship a containerised service" but less cloud-platform depth.
- **Cloudflare:** cheapest for video because egress is free. Python Workers are less common in ML job descriptions.

A combination is possible within budget. Examples: infrastructure in CloudFormation for S3 + CloudFront plus a Hugging Face Space that links to it; or a Docker image that deploys to Fly.io or Cloud Run, built from a GitHub Actions pipeline.

## Open questions not resolved here

- How long a Hugging Face CPU Basic Space takes to restart after sleeping (no official figure found).
- Whether a FastAPI Python Worker stays within the 10 ms CPU limit on the Workers Free plan.
- S3 Standard per-GB price today (the page did not render in text), and the cost of a Lambda + DynamoDB ratings endpoint on AWS.
- Google Cloud load balancer cost for a production custom domain on Cloud Run, and Firestore or Cloud SQL cost for ratings.
- Cost of registering a custom domain.
