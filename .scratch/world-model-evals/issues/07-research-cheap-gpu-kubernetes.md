# Research cheap ways to run GPU jobs on Kubernetes for a few hours

Type: research (AFK)
Status: open
Blocked by: none
Part of: [map](../map.md)

## Question

How can a batch GPU job (sample generation from a PyTorch model) run on a real Kubernetes cluster for a few hours within a one-off budget of about $50? Compare managed and GPU-cloud options (for example GKE, EKS, AKS, CoreWeave, Lambda, RunPod, Vast.ai, Nebius) on GPU-hour price, control-plane fees, free credits, setup steps, and teardown risk. Also: what can be practised for free on a laptop first (kind, k3d, minikube on Apple Silicon), and what are the standard tools for batch jobs on Kubernetes (Job, Indexed Job, Kueue, the NVIDIA device plugin)?
