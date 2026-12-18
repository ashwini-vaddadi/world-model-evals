# Small World Model designs for a from-scratch build on an M1 Max

Research for ticket 04 ("Research small world-model designs that train on an M1 Max in hours").
Sources checked on 2026-12-17. Terms (**World Model**, **Action**, **Checkpoint**, **Sample**, **Eval Platform**) follow `GLOSSARY.md`.

## Question

Which small **World Model** designs can a Python/PyTorch beginner implement and train on an Apple M1 Max (32-core GPU, 64 GB unified memory, PyTorch MPS backend) in a few hours? For each family: what it predicts, rough size and training time, difficulty to write from scratch, what **Samples** (video rollouts) it produces, how papers evaluate it, and which MPS limitations matter.

## Short answer

- Every published family in this space works at **64×64 RGB frames** at small scale: World Models' VAE [[WM-appendix]](#src-wm-arxiv), IRIS [[IRIS-A]](#src-iris), DIAMOND on Atari and on static CS:GO/driving data [[DIAMOND-E]](#src-diamond), and STORM/DreamerV3 on Atari. Building around 64×64 is the main thing that makes "a few hours on a laptop" plausible.
- The published training times are for full reinforcement-learning (RL) agents, measured on NVIDIA GPUs over days. This project only needs the **World Model** part, trained on a fixed recorded dataset, which removes the RL loop and the controller entirely. No primary source reports M1 Max training times for any of these designs. **All M1 Max time estimates below are inferences that need a benchmark to confirm.**
- Two designs come with a published "trains in about an hour per piece" claim and very little code: **a plain convolutional next-frame predictor** (Oh et al. 2015) and **Ha & Schmidhuber's VAE + MDN-RNN** ("less than an hour of computation time on a single GPU" per model) [[WM-arxiv]](#src-wm-arxiv).
- The best-documented small design for *visual quality of video Samples on recorded data* is **DIAMOND's frame-stacking diffusion U-Net**. It beat size-matched DreamerV3 and IRIS on FID, FVD and LPIPS when all were trained on static gameplay datasets [[DIAMOND-M]](#src-diamond). Its Atari diffusion model is about 4M parameters [[DIAMOND-5.4]](#src-diamond).
- **Reconstruction-free designs (SGF 2025, JEDI 2026) are a poor fit.** They never decode back to pixels, so they produce no video Samples for the **Eval Platform** to score [[SGF]](#src-sgf) [[JEDI]](#src-jedi).
- On MPS: train in float32 first. `float64` is impossible on MPS [[MPS-notes]](#src-mps-notes). Some ops still fall back to CPU [[MPS-env]](#src-mps-env) [[MPS-issue]](#src-mps-issue). Float16 autocast exists for MPS and is optional [[autocast-cpp]](#src-autocast-cpp).

## The setting these papers assume vs. this project

Most papers below are about **model-based RL**: an agent collects data, a world model learns from it, and a policy trains "in imagination". This project only needs: given recorded frames and **Actions**, predict the next frames, then roll out a video **Sample** from each **Checkpoint**. Two papers evaluate exactly this offline setting and report video metrics. Both are worth reading first:

- DIAMOND Appendix M trains DIAMOND, DreamerV3 and IRIS "on these static datasets" (CS:GO gameplay, motorway driving) with "no reinforcement learning", and scores generated trajectories with FVD, FID and LPIPS [[DIAMOND-M]](#src-diamond).
- Oh et al. 2015 train action-conditional predictors on recorded Atari gameplay (about 500k training frames per game) and evaluate the generated video [[Oh2015]](#src-oh2015).

## Comparison table

Sizes and times are as reported by each source, on the source's hardware. "Write from scratch" is my assessment, based on the number of separately trained parts and non-standard pieces each paper describes.

| Family | Predicts | Reported size | Reported training compute | Write from scratch | Samples it produces |
| --- | --- | --- | --- | --- | --- |
| Plain conv encoder → action → decoder (Oh et al. 2015) | Next frame pixels, deterministic | Tens of millions at 210×160 (FC layers of 2048 and 11264 units; my arithmetic) [[Oh2015]](#src-oh2015) | Not reported | Easiest: one network, one MSE loss | Sharp for the controlled object, blurry or missing for small or random objects [[Oh2015]](#src-oh2015) [[SimPLe]](#src-simple) |
| VAE + MDN-RNN (Ha & Schmidhuber 2018) | Next 32/64-d latent vector as a 5-component Gaussian mixture, decoded by the VAE | VAE 4.3M + MDN-RNN 0.42M (CarRacing); VAE 4.4M + MDN-RNN 1.7M (Doom) [[WM-site]](#src-wm-site) | "Less than an hour … on a single GPU" per model [[WM-arxiv]](#src-wm-arxiv) | Easy to moderate: two models trained separately; MDN loss is the tricky bit | Blurry "dreams" decoded from a 32/64-number latent; temperature τ controls randomness [[WM-site]](#src-wm-site) |
| RSSM / DreamerV3 | Next latent state (categorical) plus reward and continue flag; decoder reconstructs frames | 12M–400M range studied; 18M on Atari 100k [[DreamerV3]](#src-dreamerv3) [[DIAMOND-H]](#src-diamond) | <1 day per Atari 100k run (DIAMOND's comparison) [[DIAMOND-H]](#src-diamond); 12 V100-hours per STORM's table [[STORM-E]](#src-storm) | Hard: many stabilising tricks (free bits, 1% uniform mix, symlog, straight-through gradients) [[DreamerV3]](#src-dreamerv3); official code is JAX, not PyTorch [[DreamerV3-repo]](#src-dreamerv3-repo) | Fastest sampling but lowest visual quality on static data (FID 106.8 on CS:GO) [[DIAMOND-M]](#src-diamond) |
| Token transformer / IRIS | Discrete image tokens of the next frame, one token at a time, plus reward/end | 30M on Atari 100k [[DIAMOND-H]](#src-diamond) | 3.5 A100-days per game [[IRIS-G]](#src-iris); 4.1 days in DIAMOND's comparison [[DIAMOND-H]](#src-diamond) | Hard: VQ-VAE with perceptual loss plus a GPT-style transformer, trained in stages [[IRIS-A]](#src-iris) | Crisp but token-limited; 16 tokens per frame can erase the player or misplace objects [[IRIS-E]](#src-iris); slow sampling (16 network calls per frame) [[DIAMOND-5.1]](#src-diamond) |
| STORM (VAE + small transformer) | Next categorical latent, plus reward/continue | 2-layer, 512-wide transformer [[STORM-C]](#src-storm); 18.8M as reported by JEDI [[JEDI]](#src-jedi) | 4.3 h on one RTX 3090 for the full RL agent [[STORM-E]](#src-storm) | Moderate–hard: DreamerV3's latent tricks with a transformer in place of the GRU [[STORM]](#src-storm) | Multi-step video predictions: 8 context frames, 56 imagined [[STORM-F]](#src-storm) |
| Diffusion / DIAMOND | Next frame pixels by denoising, conditioned on the last 4 frames and Actions | 4M diffusion U-Net (Atari); 122M frame-stack model on static CS:GO/driving; 381M CS:GO showcase [[DIAMOND-5.4]](#src-diamond) [[DIAMOND-M]](#src-diamond) | 2.9 days on one RTX 4090 for the full Atari RL run [[DIAMOND-4.1]](#src-diamond); 120k updates × batch 64 on up to 4 A6000s, 1–2 days, for static-data models [[DIAMOND-M]](#src-diamond) | Moderate: one U-Net, but EDM noise preconditioning must be right [[DIAMOND-3.1]](#src-diamond) | Best visual quality on static data (FID 9.6 / FVD 34.8 / LPIPS 0.107 on CS:GO) [[DIAMOND-M]](#src-diamond) |
| Newer: Horizon Imagination (2026) | Latent frames with a causal Diffusion Transformer (DiT), several future frames in parallel | 97M [[JEDI]](#src-jedi) | 19–27 A100-hours per Atari run [[HI]](#src-hi) | Hard: pretrained Cosmos tokenizer, DiT with 3D RoPE [[HI]](#src-hi) | Decoded video; evaluated with FVD and MSE [[HI]](#src-hi) |
| Newer: SGF (2025), JEDI (2026) | Latent features only, with no image reconstruction | JEDI 13.5M [[JEDI]](#src-jedi) | SGF 1.5 h on one A100 [[SGF]](#src-sgf); JEDI 38 A100-hours [[JEDI]](#src-jedi) | Moderate | None natively. SGF trains a separate probe decoder only for visualisation [[SGF]](#src-sgf) |

## Family details

### 1. Plain convolutional next-frame predictor (simplest baseline)

- **What it predicts.** The next frame as pixels, from either the last 4 frames stacked ("feedforward encoding") or one frame at a time through an LSTM ("recurrent encoding"). The Action enters through a multiplicative "transformation" layer between encoder and decoder [[Oh2015 §3]](#src-oh2015).
- **Architecture.** 4 conv layers + one 2048-unit FC layer, then the action transformation, then FC + 4 deconv layers back to the image [[Oh2015 §4]](#src-oh2015). SimPLe's deterministic model is the same idea with skip connections: a conv encoder-decoder whose decoder layers are multiplied by a learned action embedding [[SimPLe §4]](#src-simple).
- **Key training trick.** Feeding the model's own predictions back during training. Oh et al. use a curriculum of 1-, 3- then 5-step prediction objectives [[Oh2015 §3.4]](#src-oh2015). SimPLe uses scheduled sampling, randomly replacing input frames with the previous prediction [[SimPLe §4]](#src-simple). Without this, small errors compound in rollouts [[Oh2015 §3.4]](#src-oh2015).
- **Known weaknesses.** Small objects such as bullets are poorly predicted "because the squared error signal is small" [[Oh2015 §4]](#src-oh2015). Random events cannot be captured by a deterministic model, whose "output … was a blurred superposition of possible random object movements" [[SimPLe §6.3]](#src-simple). SimPLe found clipping the per-pixel loss "crucial" so that big background areas don't dominate [[SimPLe §4]](#src-simple).
- **Samples.** Autoregressive video: feed predictions back in for up to 100+ steps [[Oh2015 §4]](#src-oh2015).
- **How the paper evaluates.** Qualitative video, mean squared error over 100-step predictions, and usefulness for control (DQN playing on predicted frames) [[Oh2015 §4]](#src-oh2015).
- **Size/time.** Neither paper reports wall-clock time. Downscaled to 64×64 with fewer channels, this is a few-million-parameter model, which is a reasonable "first hours on a laptop" target (my inference, not measured).

### 2. Ha & Schmidhuber "World Models" (VAE + MDN-RNN)

- **What it predicts.** A conv VAE ("V") compresses each 64×64 frame to a latent `z` (32 numbers for CarRacing, 64 for Doom). An LSTM with a mixture-density output ("M") predicts `P(z_{t+1} | a_t, z_t, h_t)` as a mixture of 5 Gaussians [[WM-arxiv appendix]](#src-wm-arxiv) [[WM-site]](#src-wm-site).
- **Size.** VAE 4,348,547 and MDN-RNN 422,368 parameters (CarRacing); 4,446,915 and 1,678,785 (Doom). The controller is under 1,100 and is not needed here [[WM-site]](#src-wm-site).
- **Training.** Data: 10,000 random-policy rollouts. VAE trained for 1 epoch, MDN-RNN for 20 epochs. LSTM hidden size 256 (CarRacing) or 512 (Doom) [[WM-arxiv appendix]](#src-wm-arxiv). V and M are trained separately, and "training each model only required less than an hour of computation time on a single GPU" [[WM-arxiv §3]](#src-wm-arxiv).
- **Difficulty.** Two small, standard networks. The mixture-density loss is the only unusual piece.
- **Samples.** "Dreams": M samples a latent trajectory and the VAE decoder renders it. A temperature τ trades off randomness; at τ=0.1 Doom's monsters stop shooting because of mode collapse [[WM-arxiv §4]](#src-wm-arxiv). Visual detail is limited by the small latent ("despite losing details during this lossy compression process") [[WM-site]](#src-wm-site).
- **How the paper evaluates.** Task score of a controller trained with or inside the model (CarRacing 906 ± 21; Doom survival time), plus interactive visual demos. There are no image or video quality metrics [[WM-site]](#src-wm-site).

### 3. DreamerV3-style RSSM

- **What it predicts.** An encoder maps inputs to stochastic categorical representations. A recurrent sequence model predicts them given past actions. The model state predicts reward and continue flags and reconstructs the inputs [[DreamerV3]](#src-dreamerv3).
- **Size/time.** Scaled from 12M to 400M parameters [[DreamerV3]](#src-dreamerv3); 18M and under 1 day per Atari 100k run in DIAMOND's comparison [[DIAMOND-H]](#src-diamond). "All Dreamer agents are trained on a single Nvidia A100 GPU each" [[DreamerV3]](#src-dreamerv3).
- **Difficulty.** Stability depends on several specific tricks: free bits (clip KL below 1 nat), a 1% uniform mix in categorical distributions, symlog transforms, and straight-through gradients [[DreamerV3]](#src-dreamerv3). The author's official code requires JAX and Python 3.11+ [[DreamerV3-repo]](#src-dreamerv3-repo), so a PyTorch port would be either from scratch or a community port (not reviewed here).
- **Samples.** Long-term video predictions [[DreamerV3]](#src-dreamerv3). On static CS:GO and driving data it had the fastest sampling (266.7 Hz) but the worst visual scores (CS:GO FID 106.8, FVD 509.1). DIAMOND attributes this to its "independent, rather than joint, sampling procedure" [[DIAMOND-M]](#src-diamond).
- **How the paper evaluates.** RL returns across 150+ tasks, with qualitative video predictions [[DreamerV3]](#src-dreamerv3).

### 4. IRIS and token-based transformer world models

- **What it predicts.** A discrete autoencoder turns each 64×64 frame into K=16 tokens from a 512-word vocabulary. A GPT-like transformer (10 layers, width 256, 20 timesteps of memory) predicts the next frame's tokens one by one, plus reward and termination [[IRIS-A]](#src-iris).
- **Autoencoder.** VQGAN with the discriminator removed (a VQ-VAE plus perceptual loss) [[IRIS-A]](#src-iris).
- **Size/time.** 30M parameters [[DIAMOND-H]](#src-diamond). Ran on 8 A100s with two games per GPU, "around 7 days … an average of 3.5 days per environment" [[IRIS-G]](#src-iris).
- **Samples.** Crisp but token-limited: with 16 tokens the autoencoder "often erases the player, switches colors, and misplaces rewards". 64 tokens fixes this at more compute [[IRIS-E]](#src-iris). Sampling needs one transformer call per token, i.e. 16 network calls per frame [[DIAMOND-5.1]](#src-diamond). It is 1.5–4.2 Hz on an A6000 at static-data scale [[DIAMOND-M]](#src-diamond).
- **How the paper evaluates.** Atari 100k human-normalised score (1.046) [[IRIS]](#src-iris).
- **Newer variant.** Δ-IRIS encodes only the *change* between frames, conditioned on past frames and actions. It needs as few as 4 tokens per frame and trains "10 times faster than IRIS" [[Δ-IRIS]](#src-delta-iris).

### 5. STORM (transformer replaces the RNN)

- A categorical VAE encodes each frame. Latent and action are fused into **one** token per timestep, and a GPT-like transformer predicts the next latent distribution, reward and continuation [[STORM §3]](#src-storm).
- 2 transformer layers, width 512, 8 heads [[STORM-C]](#src-storm). The full RL agent trains in 4.3 hours on one RTX 3090 [[STORM-E]](#src-storm). This is the fastest published pixel-decoding agent in that table, but still a full RL pipeline.

### 6. Diffusion world models: DIAMOND

- **What it predicts.** The next frame in pixel space by iterative denoising. A standard 2D U-Net takes the last 4 frames concatenated channel-wise with the noisy next frame. Actions and the noise level enter through adaptive group normalisation [[DIAMOND §3.1, App. D]](#src-diamond).
- **Atari configuration.** Residual blocks [2,2,2,2] with 64 channels each, AdamW at learning rate 1e-4, batch 32, 3 Euler denoising steps, 64×64×3 frames [[DIAMOND App. D–E]](#src-diamond). The diffusion model is about 4M parameters ("from 4M for our Atari models to 381M for our CS:GO model") [[DIAMOND-5.4]](#src-diamond).
- **The one thing that matters most.** Use the EDM formulation, not plain DDPM noise prediction. With few denoising steps, "ddpm … leads to severe compounding error", while EDM "appears much more stable … even for a single denoising step" [[DIAMOND §5.1]](#src-diamond).
- **Time.** About 12 GB VRAM and 2.9 days per full Atari RL run on an RTX 4090 [[DIAMOND §4.1]](#src-diamond). The static-data comparison models (around 120M parameters) took 120k updates at batch 64, 1–2 days on up to 4 A6000s [[DIAMOND-M]](#src-diamond).
- **Samples.** Playable video. The CS:GO model produces "stable trajectories over hundreds of timesteps" but forgets state when looking at walls, because frame-stacking gives only 4 frames of memory [[DIAMOND §5.4]](#src-diamond).
- **How the paper evaluates.** Atari 100k human-normalised score (1.46) [[DIAMOND]](#src-diamond). On static data: **FVD** on 1024 real vs. 1024 generated 16-frame clips, generated from real context frames and real Actions; **FID** on individual frames; **LPIPS** between paired real and generated frames; and sampling rate in Hz [[DIAMOND-M]](#src-diamond).
- **Code.** PyTorch, Hydra configs. The README notes "on Apple Silicon you must enable CPU fallback for MPS backend with `PYTORCH_ENABLE_MPS_FALLBACK=1`" for the CS:GO play script [[DIAMOND-repo]](#src-diamond-repo).

### 7. Newer designs found (2025–2026)

- **Horizon Imagination (Feb 2026).** Latent diffusion with an action-conditioned causal DiT that denoises several future frames in parallel. It uses the Cosmos continuous tokenizer [[HI]](#src-hi). 97M parameters [[JEDI]](#src-jedi). Evaluated with FVD and MSE on 512 generated 32-frame continuations. It found that more denoising steps can improve FVD while MSE drifts further from ground truth [[HI]](#src-hi). This is a useful warning for the Eval Platform: perceptual and pixel metrics can disagree.
- **EDELINE (2025).** Adds a recurrent (state-space) memory to a DIAMOND-style diffusion predictor to fix the short-memory problem [[EDELINE]](#src-edeline).
- **JEDI (May 2026).** Latent diffusion trained end to end "rather than through reconstruction". 13.5M parameters, 38 A100-hours versus 98 for DIAMOND in its table [[JEDI]](#src-jedi).
- **SGF (Jun 2025).** No RNN, no transformer, no reconstruction: frame and action stacking with self-supervised features. 1.5 h on one A100 [[SGF]](#src-sgf).

JEDI and SGF are designed for agents, not for watching. Neither reconstructs frames, so they do not natively produce video Samples [[SGF]](#src-sgf) [[JEDI]](#src-jedi).

## How quality is evaluated in these papers

| Metric | What it measures | Used by |
| --- | --- | --- |
| Pixel MSE over k-step rollouts | Distance to ground-truth frames; punishes blur less than missing small objects | Oh et al. [[Oh2015]](#src-oh2015), Horizon Imagination [[HI]](#src-hi) |
| FID | Per-frame realism vs. real frames (Inception features), ignores time | DIAMOND App. M [[DIAMOND-M]](#src-diamond) |
| FVD | Clip-level realism, including motion (I3D video features) | DIAMOND App. M [[DIAMOND-M]](#src-diamond), Horizon Imagination [[HI]](#src-hi) |
| LPIPS | Perceptual distance between paired real/generated frames | DIAMOND App. M [[DIAMOND-M]](#src-diamond) |
| Task score of an agent trained in the model | Usefulness for control | World Models, SimPLe, IRIS, DreamerV3, STORM, DIAMOND |

Caveats from primary sources:

- FVD "increases only slightly with large temporal corruption" and is biased toward per-frame quality over motion [[FVD-bias]](#src-fvd-bias).
- Squared error under-weights small objects [[Oh2015]](#src-oh2015).
- MSE and FVD can move in opposite directions as sampling changes [[HI]](#src-hi).

The DIAMOND App. M protocol (condition on real frames, replay the real Action sequence, compare against the held-out real clip) maps directly onto "generate Samples from each Checkpoint and score them".

## PyTorch MPS limitations that matter

Current stable PyTorch is 2.16.0 (released 2026-12-17) [[pytorch-release]](#src-pytorch-release).

- **OS requirement.** The MPS notes say MPS is unavailable if "the current macOS version is not 15.0+" [[MPS-notes]](#src-mps-notes).
- **No float64.** "The MPS backend does not support `torch.float64`". This is a Metal limitation, so `PYTORCH_ENABLE_MPS_FALLBACK=1` does not help, and "a computation that genuinely requires double precision has to run on the CPU" [[MPS-notes]](#src-mps-notes). NumPy arrays default to float64, so convert to float32 before `.to("mps")`.
- **Unsupported ops.** `PYTORCH_ENABLE_MPS_FALLBACK=1` makes unsupported ops run on the CPU [[MPS-env]](#src-mps-env). The "General MPS op coverage tracking issue" is still open (updated 2026-10-08) [[MPS-issue]](#src-mps-issue), and DIAMOND's own README requires the fallback on Apple Silicon [[DIAMOND-repo]](#src-diamond-repo). Fallback means silent CPU round-trips, which cost speed.
- **Mixed precision.** Autocast has an MPS dispatch key, and its default lower-precision type for MPS is float16 (`at::kHalf, // MPS`) [[autocast-cpp]](#src-autocast-cpp).
  - Convolutions, transposed 2D convolutions, matmul/linear, LSTM cells and `scaled_dot_product_attention` run in float16.
  - Layer, group and batch norm, `exp`/`log`, `softplus` and others are forced to float32 [[autocast-cpp]](#src-autocast-cpp).
  - Python autocast accepts float16 or bfloat16 as the dtype [[autocast-py]](#src-autocast-py). `GradScaler` has an explicit MPS code path [[grad-scaler]](#src-grad-scaler).
  - The general AMP doc lists op tables only for CUDA, XPU and CPU [[AMP-doc]](#src-amp-doc).
  - Whether float16 speeds up training on the M1 GPU was not measured in any source found; treat it as an experiment after a float32 baseline works.
- **Memory.** The MPS allocator's high watermark defaults to 1.7× the device's recommended working set, and the low watermark to 1.4 on unified memory. Both are tunable through environment variables [[MPS-env]](#src-mps-env). `torch.mps.recommended_max_memory`, `current_allocated_memory` and `set_per_process_memory_fraction` are available [[torch-mps]](#src-torch-mps). The M1 Max has up to 64 GB of unified memory at up to 400 GB/s [[Apple-M1Max]](#src-apple), so memory is unlikely to limit 64×64 models. Compute is the limit.
- **Timing.** GPU work is asynchronous. `torch.mps.synchronize` exists for accurate step timing, and `torch.mps.profiler` plus `PYTORCH_MPS_LOG_PROFILE_INFO` give profiling [[torch-mps]](#src-torch-mps) [[MPS-env]](#src-mps-env).
- **Speed relative to the papers.** No primary source benchmarks these models on an M1 Max. The DIAMOND, IRIS, DreamerV3 and STORM times are for NVIDIA A100/4090/3090/V100 GPUs and include RL [[DIAMOND-H]](#src-diamond) [[STORM-E]](#src-storm). Expect the laptop to be substantially slower per step, and benchmark a few hundred steps before committing to a run length.

## What this means for "first model" and "later upgrade" (facts and trade-offs; the decision is Ash's)

**First-model candidates**

- **A. Plain conv encoder-decoder next-frame predictor** (Oh et al. / SimPLe deterministic). One network and one loss, so it is the fastest path to a working thin slice and to the first video Samples. The known failure modes (blur, missing small or random objects) are well documented [[Oh2015]](#src-oh2015) [[SimPLe]](#src-simple). That gives the Eval Platform something real to detect.
- **B. VAE + MDN-RNN.** Also small (about 5–6M parameters total) with a published "under an hour per model" figure [[WM-arxiv]](#src-wm-arxiv). It is stochastic, so it can represent random events [[WM-arxiv §4]](#src-wm-arxiv). However, it has two training stages and a mixture-density loss, and its Samples are limited by a 32/64-number latent.

**Later-upgrade candidates**

- **C. DIAMOND-style frame-stack diffusion U-Net (EDM, 64×64).** It uses the same inputs as A (stacked frames + Action → next frame), so the data pipeline and Eval Platform carry over unchanged. It has the strongest published visual metrics on static gameplay data [[DIAMOND-M]](#src-diamond) and a small (about 4M) Atari configuration [[DIAMOND-5.4]](#src-diamond). Costs: several denoising network calls per frame, EDM details to get right [[DIAMOND §5.1]](#src-diamond), and possible MPS fallbacks [[DIAMOND-repo]](#src-diamond-repo).
- **D. IRIS / STORM / DreamerV3-style latent models.** These are well documented but built for RL. On static data they scored below DIAMOND visually [[DIAMOND-M]](#src-diamond). They add more moving parts: VQ tokenizers [[IRIS-A]](#src-iris) or DreamerV3's stabilising tricks [[DreamerV3]](#src-dreamerv3), and DreamerV3's official code is JAX [[DreamerV3-repo]](#src-dreamerv3-repo).

**Why A → C looks strongest.** It keeps one problem shape (frames + Action in, next frame out) across both stages, so swapping a regression head for a diffusion head is a contained change. It also means the Eval Platform should see a measurable jump in FID/FVD/LPIPS between the two, which makes a good portfolio story. B is the natural alternative if Ash wants stochastic dreams early, at the cost of a second training stage.

## Open questions (not answered by primary sources)

- Actual M1 Max steps per second for a 64×64, ~4M-parameter U-Net and a comparable conv predictor, in float32 vs. float16 autocast. Needs a micro-benchmark.
- Which specific op triggers DIAMOND's MPS fallback (the README does not say).
- Which game and dataset to use. All the timings above assume 64×64 frames and recorded gameplay of tens of thousands to hundreds of thousands of frames [[WM-arxiv]](#src-wm-arxiv) [[Oh2015]](#src-oh2015) [[DIAMOND-M]](#src-diamond).

## Sources

- <a id="src-wm-arxiv"></a>**WM-arxiv**: Ha & Schmidhuber, "World Models", 2018, arXiv:1803.10122 — https://arxiv.org/abs/1803.10122 (appendix: ConvVAE 64×64, Nz 32/64, 1 VAE epoch, 20 MDN-RNN epochs, LSTM 256/512, 5 mixtures; §3 footnote: "less than an hour of computation time on a single GPU").
- <a id="src-wm-site"></a>**WM-site**: Interactive paper — https://worldmodels.github.io/ (parameter-count tables; CarRacing score 906 ± 21; temperature τ; 10,000 random rollouts).
- <a id="src-oh2015"></a>**Oh2015**: Oh, Guo, Lee, Lewis, Singh, "Action-Conditional Video Prediction using Deep Networks in Atari Games", NeurIPS 2015, arXiv:1507.08750 — https://arxiv.org/abs/1507.08750 (§3 architecture and curriculum; §4 data, network sizes, evaluation, small-object failure).
- <a id="src-simple"></a>**SimPLe**: Kaiser et al., "Model-Based Reinforcement Learning for Atari", ICLR 2020, arXiv:1903.00374 — https://arxiv.org/abs/1903.00374 (§4 deterministic/stochastic models, clipped loss, scheduled sampling; §6.3 blurred superposition).
- <a id="src-dreamerv3"></a>**DreamerV3**: Hafner et al., "Mastering Diverse Domains through World Models", arXiv:2301.04104 (Nature 2025) — https://arxiv.org/abs/2301.04104 (RSSM, free bits, unimix, symlog, 12M–400M, single A100).
- <a id="src-dreamerv3-repo"></a>**DreamerV3-repo**: https://github.com/danijar/dreamerv3 (README: install JAX, Python 3.11+).
- <a id="src-iris"></a>**IRIS**: Micheli, Alonso, Fleuret, "Transformers are Sample-Efficient World Models", ICLR 2023, arXiv:2209.00588 — https://arxiv.org/abs/2209.00588 (App. A hyperparameters; App. E tokens per frame; App. G compute) and https://github.com/eloialonso/iris.
- <a id="src-delta-iris"></a>**Δ-IRIS**: Micheli, Alonso, Fleuret, "Efficient World Models with Context-Aware Tokenization", arXiv:2406.19320 — https://arxiv.org/abs/2406.19320.
- <a id="src-storm"></a>**STORM**: Zhang et al., "STORM: Efficient Stochastic Transformer based World Models for Reinforcement Learning", arXiv:2310.09615 — https://arxiv.org/abs/2310.09615 (§3 architecture; App. C hyperparameters; App. E compute table; App. F video predictions).
- <a id="src-diamond"></a>**DIAMOND**: Alonso et al., "Diffusion for World Modeling: Visual Details Matter in Atari", NeurIPS 2024, arXiv:2405.12399 — https://arxiv.org/abs/2405.12399 (§3.1 EDM + U-Net; §4.1 compute; §5.1 DDPM vs EDM; §5.4 CS:GO and 4M/381M parameters; App. D–E architecture and hyperparameters; App. H Table 4 parameters/days; App. M static-data FID/FVD/LPIPS, Table 8).
- <a id="src-diamond-repo"></a>**DIAMOND-repo**: https://github.com/eloialonso/diamond (README, including the Apple Silicon `PYTORCH_ENABLE_MPS_FALLBACK=1` note).
- <a id="src-hi"></a>**HI**: "Horizon Imagination: Efficient On-Policy Rollout in Diffusion World Models", arXiv:2602.08032 — https://arxiv.org/abs/2602.08032.
- <a id="src-edeline"></a>**EDELINE**: "EDELINE: Enhancing Memory in Diffusion-based World Models via Linear-Time Sequence Modeling", arXiv:2502.00466 — https://arxiv.org/abs/2502.00466.
- <a id="src-jedi"></a>**JEDI**: "JEDI: Joint Embedding Diffusion World Model for Online Model-Based Reinforcement Learning", arXiv:2605.13013 — https://arxiv.org/abs/2605.13013 (Table 1 run times and parameter counts for JEDI, HI, DIAMOND, DreamerV3, STORM, TWM, IRIS).
- <a id="src-sgf"></a>**SGF**: Robine et al., "Simple, Good, Fast: Self-Supervised World Models Free of Baggage", arXiv:2506.02612 — https://arxiv.org/abs/2506.02612.
- <a id="src-fvd-bias"></a>**FVD-bias**: Ge et al., "On the Content Bias in Fréchet Video Distance", CVPR 2024, arXiv:2404.12391 — https://arxiv.org/abs/2404.12391.
- <a id="src-mps-notes"></a>**MPS-notes**: PyTorch 2.16 "MPS backend" notes (last updated 2026-10-07) — https://docs.pytorch.org/docs/2.16/notes/mps.html.
- <a id="src-mps-env"></a>**MPS-env**: PyTorch 2.16 "MPS Environment Variables" (last updated 2026-09-12) — https://docs.pytorch.org/docs/2.16/mps_environment_variables.html.
- <a id="src-torch-mps"></a>**torch-mps**: PyTorch 2.16 `torch.mps` API — https://docs.pytorch.org/docs/2.16/mps.html.
- <a id="src-amp-doc"></a>**AMP-doc**: PyTorch 2.16 Automatic Mixed Precision — https://docs.pytorch.org/docs/2.16/amp.html.
- <a id="src-autocast-cpp"></a>**autocast-cpp**: PyTorch source `aten/src/ATen/autocast_mode.cpp` (main, fetched 2026-12-17) — https://github.com/pytorch/pytorch/blob/main/aten/src/ATen/autocast_mode.cpp (default dtype table; `AutocastMPS` op lists).
- <a id="src-autocast-py"></a>**autocast-py**: PyTorch source `torch/amp/autocast_mode.py` — https://github.com/pytorch/pytorch/blob/main/torch/amp/autocast_mode.py.
- <a id="src-grad-scaler"></a>**grad-scaler**: PyTorch source `torch/amp/grad_scaler.py` — https://github.com/pytorch/pytorch/blob/main/torch/amp/grad_scaler.py (MPS branch in `unscale_`).
- <a id="src-mps-issue"></a>**MPS-issue**: pytorch/pytorch#77764 "General MPS op coverage tracking issue" — https://github.com/pytorch/pytorch/issues/77764.
- <a id="src-pytorch-release"></a>**pytorch-release**: https://github.com/pytorch/pytorch/releases (latest: v2.16.0, 2026-12-17).
- <a id="src-apple"></a>**Apple-M1Max**: Apple Newsroom, "Introducing M1 Pro and M1 Max", 2021-10-18 — https://www.apple.com/newsroom/2021/10/introducing-m1-pro-and-m1-max-the-most-powerful-chips-apple-has-ever-built/.
