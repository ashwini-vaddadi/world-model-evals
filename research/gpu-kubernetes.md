# Running batch GPU jobs on a real Kubernetes cluster for about $50

Research for ticket `07-research-cheap-gpu-kubernetes` (World Model Evals).
Prices and terms were read from official pages on **17 Dec 2026**. They change often; re-check the linked page before spending money.

Regions used for list prices, unless a row says otherwise: GCP `us-central1` (Iowa, the default region on Google's pricing pages), AWS `us-east-1`, Azure `eastus`.

## TL;DR

- Compute is not the risk here. One small GPU (T4, L4, RTX 4000 Ada, A10 class) costs roughly **$0.50–$0.80/hour on demand**, so a 4-hour run costs about **$2–$6**, including the control plane. The risk is **forgetting to delete things**. A forgotten single-GPU node costs about **$400–$600/month**.
- **Real hurdle on the hyperscalers: GPU quota.** New AWS accounts start with **0 vCPUs** for G-family instances. GCP and Azure free-trial accounts **cannot use GPUs or request quota increases** until you upgrade to a paid account. Ask for quota days before the run.
- **Strongest options for this project:** GKE Autopilot (L4 or T4), EKS (g6.xlarge or g4dn.xlarge), DigitalOcean Kubernetes (RTX 4000 Ada), and Akamai/Linode LKE (RTX 4000 Ada). Civo and Nebius are workable second-tier options.
- **Not viable at this budget or shape:** CoreWeave (sales approval, nodes sold as 8 GPUs), Lambda (managed Kubernetes only on 16+ GPU clusters), RunPod (no Kubernetes API as of its Dec 2026 docs), and Vast.ai (no managed Kubernetes).
- **On the M1 Max you can practise everything except the GPU itself:** kind, k3d, minikube, OrbStack, or Docker Desktop, plus Jobs, Indexed Jobs, Kueue, JobSet, and Argo. macOS does not pass GPUs through to Linux containers, so in-cluster jobs run on CPU.
- **Worth learning, in priority order:** Job and Indexed Job (with the failure and cleanup fields), GPU requests with node selectors and tolerations, what the NVIDIA device plugin and GPU Operator do, then Kueue. JobSet, Argo Workflows, and CronJob are optional for this project.

---

## 1. Providers that can run GPU batch jobs on real Kubernetes

### 1.1 Hyperscalers

#### Google Kubernetes Engine (GKE)

| Item | Fact | Source |
|---|---|---|
| Control-plane fee | $0.10 per cluster per hour, for Autopilot and Standard alike | [GKE pricing](https://cloud.google.com/kubernetes-engine/pricing) |
| GKE free tier | $74.40/month in credits per billing account, which equals one free Autopilot or zonal cluster. Regional clusters and compute are not covered. | [GKE pricing](https://cloud.google.com/kubernetes-engine/pricing) |
| Autopilot GPU billing | Pods that request GPUs use **node-based billing**: Compute Engine price for the whole node plus an Autopilot premium. | [GKE pricing](https://cloud.google.com/kubernetes-engine/pricing) |
| Autopilot premiums (us-central1, on demand / Spot) | L4 GPU $0.067 / $0.02; T4 GPU $0.042 / $0.017; accelerator vCPU $0.003 / $0.0011; accelerator memory $0.00035 / $0.00013 per GiB-hour | [GKE pricing](https://cloud.google.com/kubernetes-engine/pricing) |
| L4 VM (g2-standard-4: 1×L4, 4 vCPU, 16 GiB) | $0.7068/h on demand, $0.4230/h Spot | [Accelerator-optimized pricing](https://cloud.google.com/products/compute/pricing/accelerator-optimized) |
| T4 GPU (attached to an N1 VM) | $0.35/h on demand; Spot T4 $0.21/h. n1-standard-4 is $0.19/h on demand and $0.097/h Spot. | [Accelerator-optimized pricing](https://cloud.google.com/products/compute/pricing/accelerator-optimized), [Spot VM pricing](https://cloud.google.com/spot-vms/pricing), [General-purpose pricing](https://cloud.google.com/products/compute/pricing/general-purpose) |
| Spot discounts | 60–91% off; prices can change up to once a day (Compute Engine) or once every 30 days (GKE page) | [Spot VM pricing](https://cloud.google.com/spot-vms/pricing), [GKE pricing](https://cloud.google.com/kubernetes-engine/pricing) |
| Billing granularity | Per second, with a 1-minute minimum | [VM pricing](https://cloud.google.com/compute/vm-instance-pricing) |
| T4 end of life | NVIDIA T4 on GCP reaches end of support on 1 Aug 2027 | [Compute Engine quotas](https://cloud.google.com/compute/resource-usage) |
| New-account credit | $300 Welcome credit valid for 90 days | [Free Trial docs](https://cloud.google.com/free/docs/free-cloud-features) |
| **Free-trial GPU block** | A non-billable Free Trial account **cannot add GPUs or request quota increases**. Upgrading to a Paid account unlocks GPUs, and you **keep the remaining $300 credit** until day 90. | [Free Trial docs](https://cloud.google.com/free/docs/free-cloud-features) |
| GPU quota | "By default, Free Trial accounts don't receive GPU quota." After you upgrade, request quota for the GPU model in the region **and** the global `GPUs (all regions)` quota. "If you have an established billing account, your project automatically receives quota after you submit the quota request." | [GKE GPUs (Standard)](https://cloud.google.com/kubernetes-engine/docs/how-to/gpus), [Compute Engine quotas](https://cloud.google.com/compute/resource-usage) |
| Drivers | Autopilot installs NVIDIA drivers automatically. You request a GPU with `nodeSelector: cloud.google.com/gke-accelerator: nvidia-l4` (or `nvidia-tesla-t4`) and `limits: nvidia.com/gpu: 1`. | [Autopilot GPUs](https://cloud.google.com/kubernetes-engine/docs/how-to/autopilot-gpus) |

**Effective Autopilot price per GPU node** (Compute Engine price + Autopilot premiums; my arithmetic from the rows above):
- L4 (g2-standard-4) on demand: 0.7068 + 0.067 + 4×0.003 + 16×0.00035 ≈ **$0.79/h**. Spot ≈ 0.423 + 0.02 + 4×0.0011 + 16×0.00013 ≈ **$0.45/h**.
- T4 (n1-standard-4 + T4) on demand: 0.19 + 0.35 + 0.042 + 4×0.003 + 15×0.00035 ≈ **$0.60/h**. Spot ≈ **$0.33/h**.
- Autopilot picks the machine type closest to your Pod requests and bills the whole node, so keep requests small enough to fit g2-standard-4 or n1-standard-4 ([GKE pricing](https://cloud.google.com/kubernetes-engine/pricing)).

**Setup outline:** create a GCP account, upgrade to Paid, create a project, request L4 or T4 quota plus the global GPU quota, then `gcloud container clusters create-auto ...`. After that, `kubectl apply` a Job that sets the GPU nodeSelector and limit, and delete the cluster when done.

#### Amazon EKS

| Item | Fact | Source |
|---|---|---|
| Control-plane fee | $0.10 per cluster per hour (standard support); $0.60/h in extended support | [EKS pricing](https://aws.amazon.com/eks/pricing/) |
| EKS Auto Mode | Adds a per-instance management fee on top of EC2, billed per second | [EKS pricing](https://aws.amazon.com/eks/pricing/) |
| g4dn.xlarge (1×T4, 4 vCPU, 16 GiB) | $0.526/h on demand; Spot about $0.22/h (us-east-1) | On demand: AWS price-list data behind [EC2 On-Demand pricing](https://aws.amazon.com/ec2/pricing/on-demand/). Spot: the feed behind [EC2 Spot pricing](https://aws.amazon.com/ec2/spot/pricing/), which updates every 5 minutes. |
| g6.xlarge (1×L4, 4 vCPU, 16 GiB) | $0.8048/h on demand; Spot about $0.105/h (us-east-1, 17 Dec 2026) | Same sources as above; G6 specs: [G6 page](https://aws.amazon.com/ec2/instance-types/g6/) |
| g5.xlarge (1×A10G) | $1.006/h on demand; Spot about $0.50/h | Same sources as above |
| **GPU quota** | "Running On-Demand G and VT instances" defaults to **0 vCPUs**, and "All G and VT Spot Instance Requests" also defaults to **0**. Both are adjustable on request. | [EC2 instance quotas](https://docs.aws.amazon.com/ec2/latest/instancetypes/ec2-instance-quotas.html) |
| New-account credit | Up to $200: $100 at sign-up plus up to $100 earned, on both the Free and Paid plans. The Free plan is limited to "select services" and closes after 6 months. | [AWS Free Tier](https://aws.amazon.com/free/), [Choosing a plan](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html) |
| Hidden extras | eksctl creates a dedicated VPC with a **single NAT gateway by default**. A NAT gateway costs $0.045/h plus $0.045 per GB processed, so pulling a large CUDA image through it adds up. | [eksctl VPC config](https://eksctl.io/usage/vpc-configuration/), [VPC pricing](https://aws.amazon.com/vpc/pricing/) |
| Drivers | EKS-optimized AL2023/Bottlerocket NVIDIA AMIs include the driver and container toolkit but **not** the NVIDIA device plugin, which you install yourself. EKS Auto Mode includes the drivers **and** the device plugin. | [EKS accelerated AMIs](https://docs.aws.amazon.com/eks/latest/userguide/ml-eks-optimized-ami.html), [EKS Auto Mode accelerated](https://docs.aws.amazon.com/eks/latest/userguide/auto-accelerated.html) |

Notes:
- The $100–$200 credit only applies to new AWS customers. If you use an existing account, assume you pay full price.
- I did not confirm whether a **Free-plan** account can launch G instances. The docs say the Free plan excludes services "that could possibly deplete your credits" and is limited to select services. Assume you need the Paid plan for GPU work.
- EKS is the closest match to the AWS skills (CloudFormation, ECS) you already have.

**Setup outline:** request a G-family vCPU quota of at least 4 (a support case or Service Quotas request; approval time is not published). Then create the cluster with `eksctl create cluster` or Auto Mode, add a GPU node group or NodePool, install the NVIDIA device plugin (skip this with Auto Mode), run the Job, and finish with `eksctl delete cluster`. Afterwards, check that no NAT gateways, load balancers, or EBS volumes are left behind.

#### Azure Kubernetes Service (AKS)

| Item | Fact | Source |
|---|---|---|
| Control-plane fee | Free tier: free, no SLA, recommended for fewer than 10 nodes. Standard tier: $0.10/h. AKS Automatic: $0.16/h for the hosted control plane plus per-VM fees (GPU-accelerated $0.036/h). | [AKS pricing](https://azure.microsoft.com/en-us/pricing/details/kubernetes-service/), [AKS tiers](https://learn.microsoft.com/en-us/azure/aks/free-standard-pricing-tiers), [Azure Retail Prices API](https://prices.azure.com/api/retail/prices) |
| NC4as_T4_v3 (1×T4, 4 vCPU) | $0.526/h on demand; Spot about $0.18/h (eastus) | [Azure Retail Prices API](https://prices.azure.com/api/retail/prices) |
| NV6ads_A10_v5 | $0.454/h, but this size is a **fractional** A10 (1/6 of a GPU) | [Azure Retail Prices API](https://prices.azure.com/api/retail/prices) |
| New-account credit | $200 credit, usable within 30 days | [Azure free account](https://azure.microsoft.com/en-us/pricing/purchase-options/azure-account) |
| **Quota block** | "Free Azure trial subscriptions aren't eligible for limit or quota increases." You must upgrade to pay-as-you-go first, then request GPU-family vCPU quota. | [Azure subscription limits](https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits), [VM-family quota requests](https://learn.microsoft.com/en-us/azure/quotas/per-vm-quota-requests) |
| Drivers | AKS-managed GPU node pools (recommended) install the driver, device plugin, and DCGM exporter for you | [AKS NVIDIA GPU](https://learn.microsoft.com/en-us/azure/aks/use-nvidia-gpu) |

### 1.2 GPU clouds and smaller clouds with managed Kubernetes

| Provider | Kubernetes? | Smallest suitable GPU and on-demand price | Control plane | Credits and onboarding | Sources |
|---|---|---|---|---|---|
| **DigitalOcean (DOKS)** | Yes; GPU node pools | RTX 4000 Ada (20 GB) **$0.76/h**; L40S (48 GB) $1.57/h. Billed per second with a 5-minute minimum. Spot pools exist for some GPUs. | **Free** (HA is $40/mo) | The pricing FAQ's credit example is $5 for 90 days; promotional amounts vary. No GPU quota approval is documented, but GPU Droplets can occasionally take hours to provision. | [DOKS pricing](https://www.digitalocean.com/pricing/kubernetes), [GPU Droplet pricing](https://www.digitalocean.com/pricing/gpu-droplets), [DOKS GPU nodes](https://docs.digitalocean.com/products/kubernetes/details/supported-gpus/), [Add node pools](https://docs.digitalocean.com/products/kubernetes/how-to/add-node-pools/) |
| **Akamai / Linode (LKE)** | Yes; GPU node pools on standard LKE | RTX 4000 Ada x1 Small (4 vCPU, 16 GB) **$0.52/h**. Billing is rounded **up to the hour**. Regions: Chicago, Seattle, Frankfurt 2, Paris, Osaka, Singapore. | **Free** (no per-cluster fee) | A **$100 deposit** may be required for GPUs on new accounts (under 90 days old or under $100 spent). You install the NVIDIA device plugin or GPU Operator yourself. | [Akamai pricing](https://www.linode.com/pricing/), [GPU pricing](https://www.akamai.com/cloud/pricing/gpu), [GPUs on LKE](https://techdocs.akamai.com/cloud-computing/docs/gpus-on-lke), [GPU Linodes](https://techdocs.akamai.com/cloud-computing/docs/gpu-compute-instances) |
| **Civo** | Yes; GPUs "on Compute and Kubernetes" | A100 40GB **$1.09/h**; L40S $1.29/h (on demand) | **Free** | **$250 free credit for the first month** for new customers. I did not verify whether the credit covers GPUs. | [Civo pricing](https://www.civo.com/pricing) |
| **Nebius** | Yes; Managed Kubernetes is free | L40S from **$1.55/h** on demand (preemptible from $0.74/h); RTX PRO 6000 $1.80/h | **Free** | Free trial **suspended since 13 Jul 2026**. The Builder Program gives $25 in credits. New accounts start on "default" quota tiers (GPU values not published on the quota page). Drivers are preinstalled through node-group presets. | [Nebius prices](https://nebius.com/prices), [Free trial notice](https://docs.nebius.com/signup-billing/free-trial), [Builder Program](https://dev.nebius.com/builders), [Compute quotas](https://docs.nebius.com/compute/resources/quotas-limits), [Changelog](https://nebius-ai-cloud.mintlify.app/changelog), [K8s GPU setup](https://docs.nebius.com/kubernetes/gpu/set-up) |
| **Vultr (VKE)** | Yes; GPU node pools possible; NVIDIA GPU Operator is in the app catalog | GPUs "starting at $0.471/GPU/hr" (exact plan prices not captured) | **Free** | Not researched in depth | [Vultr pricing](https://www.vultr.com/pricing/), [VKE node pools](https://docs.vultr.com/products/compute/kubernetes/management/node-pool/add) |
| CoreWeave (CKS) | Yes | Sold as whole nodes: 8×L40 at $21.20/h on demand ($7.52 Spot); 1×GH200 at $6.50/h | Not stated on the pricing page | **Sales approval required:** "When CoreWeave approves your organization, the CoreWeave Sales team sends an invitation email." | [CoreWeave pricing](https://www.coreweave.com/pricing), [Get started](https://docs.coreweave.com/get-started) |
| Lambda | Only on 1-Click Clusters | Managed Kubernetes runs on 1-Click Clusters of **16+ GPUs** (H100/B200), with a minimum term of **2 weeks** on the pricing page. Single instances (A10 $1.29/h) do not include Kubernetes. | n/a | Reserved by invoice | [Lambda pricing](https://lambda.ai/pricing), [Lambda MK8s](https://docs.lambda.com/managed-kubernetes/), [1CC docs](https://docs.lambda.com/public-cloud/1-click-clusters/) |
| RunPod | **No** (as of Dec 2026 docs): "Runpod doesn't expose a Kubernetes API." A webinar page announces managed Kubernetes for 4 Feb 2027. | n/a | n/a | n/a | [RunPod: migrate from CoreWeave](https://docs.runpod.io/migrate/coreweave), [RunPod webinar](https://www.runpod.io/webinars/kubernetes) |
| Vast.ai | **No** managed Kubernetes. You could install Kubernetes yourself on beta VMs, which run on consumer GPUs only. | n/a | n/a | n/a | [Vast.ai VMs](https://docs.vast.ai/guides/instances/virtual-machines) |

### 1.3 Estimated total cost of a ~4-hour run

Assumptions: 1 GPU node busy for 4 hours, and the cluster up for 6 hours in total (setup, debugging, teardown). Storage, egress, and taxes are excluded unless noted. All figures are my arithmetic from the prices above.

| Option | GPU (4 h) | Control plane (6 h) | Other | Estimated total |
|---|---|---|---|---|
| GKE Autopilot, L4, on demand | 4 × $0.79 ≈ $3.16 | $0.60, offset by the $74.40/mo free tier | — | **≈ $3–5** (could come from the $300 credit after upgrading) |
| GKE Autopilot, L4, Spot | 4 × $0.45 ≈ $1.80 | covered as above | preemption risk | **≈ $2–3** |
| GKE Autopilot, T4, on demand | 4 × $0.60 ≈ $2.40 | covered as above | — | **≈ $2.5–4** |
| EKS, g6.xlarge (L4), on demand | 4 × $0.80 ≈ $3.22 | $0.60 | NAT about $0.27 + $0.045/GB; a small CPU node for system pods | **≈ $4.5–6.5** |
| EKS, g4dn.xlarge (T4), on demand | 4 × $0.53 ≈ $2.10 | $0.60 | as above | **≈ $3.5–5** |
| EKS, g6.xlarge Spot (≈$0.105 today) | ≈ $0.42 | $0.60 | as above | **≈ $1.5–3** (price fluctuates) |
| AKS free tier, NC4as_T4_v3 | 4 × $0.526 ≈ $2.10 | $0 | small system node pool | **≈ $2.5–4** |
| DOKS, RTX 4000 Ada | 4 × $0.76 ≈ $3.04 | $0 | a small CPU node | **≈ $3.5–5** |
| LKE, RTX 4000 Ada Small | 4 × $0.52 ≈ $2.08 (hourly rounding) | $0 | a small CPU node; possible $100 deposit | **≈ $2.5–4** |
| Civo, A100 40GB | 4 × $1.09 ≈ $4.36 | $0 | — | **≈ $4.5–6** (maybe covered by the $250 credit) |

Even running 4 GPUs in parallel for 4 hours stays under about $15 on any row. The $50 budget mainly buys slack for mistakes.

**Cost of forgetting to tear down** (one GPU node left running for 730 hours): GKE L4 ≈ $577; EKS g6.xlarge ≈ $588, plus $73 for the control plane and $33 for the NAT gateway; DOKS RTX 4000 Ada ≈ $555; LKE RTX 4000 Ada ≈ $380.

### 1.4 Guarding against surprise bills

What each platform actually provides:
- **GCP:** budgets are alerts only. "Setting an alerts-only budget doesn't automatically cap ... usage or spending," and alerts can take hours to arrive ([Budgets](https://cloud.google.com/billing/docs/how-to/budgets)). The new **spend-cap budgets** apply only to the Gemini API, Vertex/Agent Platform, Cloud Run, and Cloud Run functions, **not GKE or Compute Engine** ([Spend caps](https://docs.cloud.google.com/billing/docs/how-to/budgets-spend-caps)). A documented, if blunt, option is a Pub/Sub-triggered function that **disables billing on the project** when the budget is hit. It shuts down all resources, and costs that are reported late can still overshoot ([Disable billing with notifications](https://cloud.google.com/billing/docs/how-to/disable-billing-with-notifications)).
- **AWS:** budget actions can run automatically at a threshold. They can apply a deny IAM policy or SCP, or target specific EC2 instances ([Budget actions](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-controls.html)).
- **Azure:** budgets only notify ("Resources aren't affected, and your consumption isn't stopped"). Cost data lags 8–24 hours, and budgets are evaluated every 24 hours ([Azure budgets](https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets)).
- **DigitalOcean:** billing alerts by email when monthly spend exceeds a threshold. Powered-off GPU Droplets **are still billed** ([GPU Droplet pricing FAQ](https://www.digitalocean.com/pricing/gpu-droplets)). Akamai also bills powered-off VMs ([Akamai pricing FAQ](https://www.linode.com/pricing/)).

Practical guards that come from the sources above:
1. Set a budget at about $20 with 50/80/100% alerts on day one. Because alerts lag by hours, treat them as a backstop, not a cap.
2. Put limits on every Job: `activeDeadlineSeconds` kills a runaway Job, and `ttlSecondsAfterFinished` deletes finished Jobs and their Pods ([Job docs](https://kubernetes.io/docs/concepts/workloads/controllers/job/)). Neither one deletes nodes or the cluster.
3. Use platforms that scale GPU nodes on demand (GKE Autopilot provisions a GPU node for a pending GPU Pod; DOKS can scale a GPU pool to 0), then **delete the whole cluster** at the end.
4. After teardown, check for leftovers: load balancers, persistent volumes or disks, NAT gateways (EKS), and reserved IPs. On GCP and Azure, deleting the whole project or resource group is the simplest full cleanup.
5. A cheap guard of my own (an assumption, not from a vendor doc): script both cluster creation and deletion in the same file, and set a calendar reminder for "delete cluster" at the planned end time.

---

## 2. Free practice on the Apple M1 Max

| Tool | What it is | Notes | Source |
|---|---|---|---|
| kind | Kubernetes nodes run as Docker containers, bootstrapped with kubeadm | Multi-node and HA clusters; CNCF-conformant; works on macOS | [kind](https://kind.sigs.k8s.io/) |
| k3d | Runs k3s (a lightweight distribution) in Docker | Single- or multi-node clusters | [k3d](https://k3d.io/stable/) |
| minikube | Local cluster with several drivers | **GPU support requires Linux** with NVIDIA drivers | [minikube NVIDIA](https://minikube.sigs.k8s.io/docs/tutorials/nvidia/) |
| OrbStack | Built-in single-node Kubernetes | Locally built images are usable immediately; services reachable from the Mac. Use kind or k3d inside it for multi-node clusters. | [OrbStack Kubernetes](https://docs.orbstack.dev/kubernetes/) |
| Docker Desktop Kubernetes | kubeadm provisioner (single node) or kind provisioner (multi-node, version selectable) | Clusters don't auto-upgrade; reset to upgrade | [Docker Desktop Kubernetes](https://docs.docker.com/desktop/use-desktop/kubernetes/) |

**Limits:**
- **No GPU passthrough on macOS.** Docker's `--gpus` passthrough to Linux containers "is only available on Windows with the WSL 2 backend" ([Docker GPU](https://docs.docker.com/desktop/features/gpu/)). PyTorch's `mps` device runs on macOS through Metal ([PyTorch MPS](https://docs.pytorch.org/docs/stable/notes/mps.html)), so it works on the host, not inside Linux containers in a local cluster. In-cluster jobs on the Mac run on CPU.
- **CPU architecture.** The M1 is arm64, while the cloud GPU nodes above are x86_64 (for example, the EKS NVIDIA AMIs for g4dn and g6 are x86_64; [EKS accelerated AMIs](https://docs.aws.amazon.com/eks/latest/userguide/ml-eks-optimized-ami.html)). Build multi-platform images with `docker buildx` ([Docker multi-platform builds](https://docs.docker.com/build/building/multi-platform/)), or the cloud nodes won't be able to run them.
- **CUDA code paths go untested locally.** Write the generation script to pick `cuda`, then `mps`, then `cpu`.

**What you can rehearse for free:**
- Writing the sample-generation Job: an Indexed Job that reads `JOB_COMPLETION_INDEX` to pick its shard of seeds or prompts, loads a checkpoint from a volume or object store, and writes videos out. Use a tiny model on CPU.
- Failure handling: `backoffLimitPerIndex`, `podFailurePolicy`, `activeDeadlineSeconds`, `ttlSecondsAfterFinished`.
- GPU scheduling *syntax* with a fake resource: you can advertise an extended resource on a node by patching its status ([Extended resources](https://kubernetes.io/docs/tasks/administer-cluster/extended-resource-node/)). You can also practise the `nvidia.com/gpu` limits, node selectors, taints, and tolerations you'll need in the cloud.
- Installing and using Kueue, JobSet, or Argo Workflows on kind (JobSet's own E2E tests run on kind; [JobSet](https://jobset.sigs.k8s.io/docs/overview/)).

---

## 3. Batch tooling on Kubernetes

| Tool | What it does | Relevance to this project | Source |
|---|---|---|---|
| **Job** | Runs Pods until a given number succeed; handles retries (`backoffLimit`, default 6), deadlines (`activeDeadlineSeconds`), and TTL cleanup (`ttlSecondsAfterFinished`) | **Must learn.** Core primitive for "load checkpoint, generate videos, exit" | [Job](https://kubernetes.io/docs/concepts/workloads/controllers/job/) |
| **Indexed Job** | `completionMode: Indexed` gives each Pod an index from 0 to completions−1, exposed as `JOB_COMPLETION_INDEX` (stable since v1.24). `backoffLimitPerIndex` (stable since v1.33) retries each index independently. | **Must learn.** Clean way to shard N samples across GPUs | [Job](https://kubernetes.io/docs/concepts/workloads/controllers/job/) |
| `podFailurePolicy` | Handle failures by exit code or Pod condition; for example, `Ignore` failures with condition `DisruptionTarget` (preemption or eviction) so they don't count as retries. Requires `restartPolicy: Never`. | **Learn.** Matters on Spot GPUs | [Job](https://kubernetes.io/docs/concepts/workloads/controllers/job/) |
| CronJob | Creates Jobs on a repeating schedule | Low priority (useful later for nightly evals) | [CronJob](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/) |
| **GPU scheduling + NVIDIA device plugin** | The device plugin exposes `nvidia.com/gpu`. GPUs go in `limits` (requests must equal limits if set). Use node labels and selectors for GPU types. | **Must understand.** Usually preinstalled on managed services (GKE Autopilot, EKS Auto Mode, AKS-managed pools, DOKS when enabled); you install it yourself on LKE, Vultr, or EKS with plain AMIs. | [Schedule GPUs](https://kubernetes.io/docs/tasks/manage-gpus/scheduling-gpus/), [NVIDIA k8s-device-plugin](https://github.com/NVIDIA/k8s-device-plugin) |
| NVIDIA GPU Operator | Operator that manages the driver, container toolkit, device plugin, GPU Feature Discovery labels, and DCGM monitoring | **Know what it is.** Install it only where the platform doesn't (LKE, Vultr); disable its driver install on EKS NVIDIA AMIs | [GPU Operator](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/overview.html), [EKS accelerated AMIs](https://docs.aws.amazon.com/eks/latest/userguide/ml-eks-optimized-ami.html), [GPUs on LKE](https://techdocs.akamai.com/cloud-computing/docs/gpus-on-lke) |
| Dynamic Resource Allocation (DRA) | Newer alternative to device plugins on Kubernetes 1.36+ | Awareness only. DOKS 1.37+ asks you to pick DRA or the device plugin, and EKS Auto Mode supports both. | [DOKS GPU nodes](https://docs.digitalocean.com/products/kubernetes/details/supported-gpus/), [EKS Auto Mode accelerated](https://docs.aws.amazon.com/eks/latest/userguide/auto-accelerated.html) |
| **Kueue** | Job queueing and quota: decides when a job waits, is admitted, or is preempted. Fair sharing, priorities, resource flavours (e.g. Spot vs on-demand fallback). Integrates with batch Job (stable) and JobSet. | **Worth learning next.** It is the standard answer to "large batch GPU workloads on Kubernetes," and it runs on kind. | [Kueue overview](https://kueue.sigs.k8s.io/docs/overview/) |
| JobSet | Manages a group of Jobs as a unit, for multi-template distributed training: leader and workers, headless services, group failure and success policies | Optional. Sample generation is embarrassingly parallel, so Indexed Job is enough. JobSet matters for multi-node training. | [JobSet](https://jobset.sigs.k8s.io/docs/overview/) |
| Argo Workflows | CRD workflow engine: each step is a container; steps chain as a sequence or DAG; Python SDK (Hera) | Optional. Good fit if you want a "generate → score → report" pipeline later | [Argo Workflows](https://argo-workflows.readthedocs.io/en/latest/) |

**Suggested learning order (a judgement, not a source claim):** Job, then Indexed Job with the failure and cleanup fields, then GPU limits with selectors and tolerations on a managed cluster, then Kueue (one queue, plus a Spot flavour with on-demand fallback). After that, optionally Argo Workflows for the eval pipeline. JobSet and CronJob can wait.

---

## 4. Strongest options compared (facts and trade-offs; the decision is yours)

| | GKE Autopilot (L4/T4) | EKS (g6/g4dn) | DigitalOcean DOKS (RTX 4000 Ada) | Akamai LKE (RTX 4000 Ada) |
|---|---|---|---|---|
| Price per GPU-hour (on demand) | ≈ $0.79 (L4) / ≈ $0.60 (T4) | $0.80 (L4) / $0.53 (T4) | $0.76 | $0.52 |
| Control plane | $0.10/h, effectively free via the $74.40/mo free tier | $0.10/h | Free | Free |
| Free credit | $300 (90 days), but you must **upgrade to Paid** before using GPUs | $100–200 for **new** accounts only | Small or variable | Promotional (FAQ example: $100 for 60 days); possible $100 GPU deposit |
| Quota hurdle | GPU quota request after upgrading (auto-approved for established billing accounts) | G-family vCPU quota starts at **0**; request needed | None documented | None documented beyond the possible deposit |
| GPU software | Fully automatic | Auto Mode: automatic. AMIs: install the device plugin yourself. | Drivers preinstalled; enable the device plugin or DRA flag | Install the device plugin or GPU Operator yourself |
| Setup complexity | Low | Medium–high (VPC, IAM, NAT, node groups) | Low | Low–medium |
| Teardown risk | Low–medium: GPU nodes are created per Pod and the cluster fee is covered; still delete the cluster | Higher: control plane, NAT, and node groups all bill until deleted | Medium: GPU pool bills until scaled to 0 or deleted | Medium: hourly rounding; bills until deleted |
| Recognition by your target job postings | High | High (and matches your AWS background) | Lower | Lower |
| Estimated 4-hour total | ≈ $3–5 | ≈ $4.5–6.5 on demand, ≈ $1.5–3 Spot | ≈ $3.5–5 | ≈ $2.5–4 |

Second tier: **Civo** (A100 40GB at $1.09/h; the $250 first-month credit may cover the whole run, but check that it applies to GPUs) and **AKS** (cheap T4 at $0.526/h, but it needs a pay-as-you-go upgrade plus a quota request). **Nebius** is a good GPU cloud, but it no longer offers a free trial and its smallest GPU costs $1.55/h.

## Open questions and caveats

- GPU quota approval times on AWS, GCP, and Azure are not published. Request quota several days before the run.
- I did not verify whether Civo's $250 credit or Akamai's promotional credit applies to GPU plans.
- Nebius default-tier GPU quota values and Vultr exact GPU plan prices were not captured.
- AWS Spot prices come from the live feed behind AWS's Spot pricing page and change constantly. g6.xlarge Spot at about $0.105/h was the 17 Dec 2026 snapshot.
- The GCP Spot and on-demand figures are for the region the pricing page shows by default (Iowa). Other regions differ.
