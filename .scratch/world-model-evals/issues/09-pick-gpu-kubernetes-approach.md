# Pick the GPU-on-Kubernetes approach

Type: grilling (HITL)
Status: open
Blocked by: 07
Part of: [map](../map.md)

## Question

Which laptop Kubernetes setup is used for practice, and which cloud provider and batch-job tooling will run the one-off real-GPU stage within about $50?

## Comments

**What Runway uses (looked up 2026-12-18):** multi-cloud, all on Kubernetes. No public source says which cloud runs evals.

- AWS: preferred cloud since 2023 ([announcement](https://runway.com/news/scaling-our-in-house-research-infrastructure-with-aws)); Kubernetes clusters named like `prod-aws1`, managed with Terraform (July 2023 blog post "Upgrading Kubernetes: 10 Learnings from the Trenches", no longer online; [Runway's LinkedIn announcement](https://www.linkedin.com/posts/runwayml_upgrading-kubernetes-10-learnings-from-the-activity-7085605603946938368-Lthw)); inference queues on SQS with CloudWatch metrics as of July 2026 ([Borrowing the Night](https://runway.com/news/engineering/borrowing-the-night-reclaiming-idle-inference-gpus-for-research)).
- CoreWeave: GPU cloud partner since Dec 2025 for large-scale training and inference on GB300 NVL72, plus W&B Models and CoreWeave object storage ([CoreWeave release](https://coreweave.com/news/coreweave-announces-agreement-to-power-runways-next-generation-ai-video-models)).
- Google Cloud: 2023 partnership for H100 VMs and GKE ([press release](https://www.googlecloudpresscorner.com/2023-08-29-Runway-to-Make-Content-Creation-More-Accessible-with-Google-Clouds-Generative-AI)); current use unknown.
- Kueue on Kubernetes for sharing GPUs between teams ([No Idle GPUs, Apr 2026](https://runway.com/news/engineering/no-idle-gpus-managing-research-compute-at-runway)). Runway's public job postings mention "multiple clouds" with "Kubernetes native and home-grown tooling".
- CoreWeave itself is out of budget for this project (sales approval, whole 8-GPU nodes; see the GPU-on-Kubernetes research).
