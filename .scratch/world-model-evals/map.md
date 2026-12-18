# Map: World Model Evals portfolio project

Label: wayfinder:map

## Destination

A staged build plan for a public portfolio project, with every decision locked: a tiny **World Model** trained from scratch on an M1 Max, plus the **Eval Platform** that generates **Samples** from its **Checkpoints**, scores them (automatic scores, human ratings, AI judge), compares them with proper statistics, and shows a keep-or-drop answer on a live dashboard. Each stage names what it builds, which job-gap it teaches, and how you know it's done.

## Notes

- **Who and why:** Ash, an ML Platform / backend engineer and Python beginner, building this to close gaps for ML Platform / Evals roles, e.g. at video and world-model companies, and as a first step toward working on world models.
- **Plan, don't do:** this map ends at the plan. Building happens stage by stage after.
- **System design is a learning goal, both ways:** design this project's architecture properly (parts, connections, storage, failure handling, a design doc and diagram in the repo), and practise explaining how it would change at frontier scale in interviews.
- **Explain in very simple language** in every session. Define each new term the first time it appears.
- **Build order: thin slice first.** A rough version of every stage end to end early, then deepen each one.
- **Separate from the day job:** reuse ideas (golden-answer drift checks, fixed-time load sending, confidence intervals), never employer code, data, or internal details.
- **Learn Python inside the project:** introduce each concept (classes, typing, tests, packaging) only when a stage needs it.
- **Python everywhere where possible**, including the web pages (plain HTML, no JavaScript framework).
- **Time and money:** about 20 hours a week, no deadline. Hosting at most $20/month. A one-off of up to $50 for a few hours of real cloud GPUs on Kubernetes near the end.
- **Hardware:** Apple M1 Max, 32-core GPU, 64 GB memory, 1 TB storage. All model training happens locally.
- **Human raters:** Ash plus one or two friends or family members (about 30 minutes each). Backup: Ash rates the same videos twice a week apart.
- **Where the map lives:** public GitHub repo `ashwini-vaddadi/world-model-evals`, as GitHub issues. Until the setup ticket is done, it lives here as files in `.scratch/world-model-evals/`.
- **Skills every session should consult:** grilling and domain-modeling for discussions; keep `GLOSSARY.md` up to date.

## Decisions so far

<!-- one line per closed ticket: gist + link -->

- [Research cheap public hosting for a Python dashboard](issues/06-research-cheap-dashboard-hosting.md): static site + object storage is $0 (Cloudflare, Hugging Face, S3 + CloudFront); a live service is $4–9/month (Fly.io, Railway, Lightsail, Hugging Face PRO); App Runner is closed and ECS is over budget.
- [Research small world-model designs that train on an M1 Max in hours](issues/04-research-small-world-model-designs.md): 64×64 frames; plain conv next-frame predictor first, DIAMOND-style diffusion U-Net as the upgrade (same inputs and outputs); papers score rollouts with FVD, FID and LPIPS; M1 Max times unmeasured.
- [Research simple game environments for a tiny world model](issues/02-research-game-environments.md): four strong candidates (MiniGrid, Crafter/Craftax-Classic, one simple Atari game, our own small game); all but Procgen run on Apple Silicon; true game state is the key to automatic scores.
- [Research cheap ways to run GPU jobs on Kubernetes for a few hours](issues/07-research-cheap-gpu-kubernetes.md): a 4-hour single-GPU run is ~$2–7 on GKE Autopilot, EKS, DigitalOcean or Akamai; the risks are GPU quota and forgetting to tear down; practise CPU-only on kind/k3d locally first.

## Not yet specified

- **Automatic scores:** which measurements say a predicted video is "good" (pixel closeness, staying consistent over long rollouts, obeying the **Action**). Papers use FVD, FID and LPIPS against real rollouts (see the world-model research); the final set depends on the game and the model design.
- **Human ratings:** how videos are shown to raters (side-by-side pairs vs. a score), how many, and how agreement between raters is measured.
- **AI judge:** which vision AI model grades **Samples**, what it costs, and how we check it agrees with humans.
- **Storage and versioning:** where **Samples** and results live (local disk, cloud storage) and how each result is tied to the exact **Checkpoint**, data and code that made it.
- **Statistics:** how two **Checkpoints** are compared fairly, how confident the answer is, and when it's trustworthy enough to act on.
- **Dashboard and command-line tool:** what a visitor or a "researcher" sees and can do.
- **Containers and batch jobs:** how sample generation is packaged and run as batch jobs (laptop Kubernetes first, then real GPUs).
- **Scale-up story:** how the design would change at frontier scale (thousands of **Checkpoints**, millions of **Samples**, many research teams sharing the platform): what breaks first, what gets added (sharding, caching, queues, quotas), written as a section of the design doc and practised as spoken interview answers. Becomes specifiable once the architecture is decided.
- **Stage list:** the final staged plan itself, with each stage's job-gap and "done" check. Firms up as the decisions above land.

## Out of scope

<!-- work ruled beyond the destination -->
