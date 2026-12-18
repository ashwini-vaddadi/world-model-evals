# Research cheap ways to run GPU jobs on Kubernetes for a few hours

Type: research (AFK)
Status: resolved
Blocked by: none
Part of: [map](../map.md)

## Question

How can a batch GPU job (sample generation from a PyTorch model) run on a real Kubernetes cluster for a few hours within a one-off budget of about $50? Compare managed and GPU-cloud options (for example GKE, EKS, AKS, CoreWeave, Lambda, RunPod, Vast.ai, Nebius) on GPU-hour price, control-plane fees, free credits, setup steps, and teardown risk. Also: what can be practised for free on a laptop first (kind, k3d, minikube on Apple Silicon), and what are the standard tools for batch jobs on Kubernetes (Job, Indexed Job, Kueue, the NVIDIA device plugin)?

## Answer

Findings: branch `research/gpu-kubernetes`, file `research/gpu-kubernetes.md` (commit 14eddb5), cited to official pricing pages and Kubernetes and vendor docs.

- **Cost:** one small GPU (T4, L4 or RTX 4000 Ada) is ~$0.50–0.80/hour; a 4-hour run on managed Kubernetes is ~$2–7 in total, well inside $50.
- **Real risks:**
  - **GPU quota:** new AWS accounts start at 0; Google Cloud and Azure free trials can't use GPUs until upgraded to a paid account.
  - **Forgotten clusters:** one idle GPU node costs ~$380–600/month. Budget alerts can arrive late and don't stop spending, so delete the whole cluster when done.
- **Strongest options (estimated 4-hour total):** GKE Autopilot (~$3–5, drivers installed automatically), EKS (~$4.5–6.5, matches AWS experience, most setup), DigitalOcean DOKS (~$3.5–5, simplest, no quota approval documented), Akamai LKE (~$2.5–4, cheapest, GPU drivers installed by hand).
- **Not a fit:** CoreWeave (sales approval, 8-GPU nodes), Lambda (16+ GPUs), RunPod (no Kubernetes yet), Vast.ai (no managed Kubernetes).
- **Free practice on the M1 Max:** kind, k3d, OrbStack or Docker Desktop run real Kubernetes with CPU-only Jobs. Container images must be built for x86 too (`docker buildx`).
- **What to learn, in order:** Job → Indexed Job → requesting `nvidia.com/gpu` (node selectors, tolerations) → Kueue. Know what the NVIDIA device plugin and GPU Operator do. Use `activeDeadlineSeconds` and `ttlSecondsAfterFinished` as job safety limits.
- **Unverified:** quota approval times, and whether promotional credits (Civo, Akamai) cover GPUs.
