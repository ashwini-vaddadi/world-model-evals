# Running FVD, FID and LPIPS on 64×64 clips on the M1 Max

Researched and measured 2026-12-25 for [Research running FVD, FID and LPIPS on 64×64 clips on the M1 Max](https://github.com/ashwini-vaddadi/world-model-evals/issues/16). Throwaway measurement code is in [`bench.py`](bench.py), with raw numbers in [`results-timing.json`](results-timing.json) and [`results-samples.json`](results-samples.json). This branch is never merged.

Each claim is marked as either **measured** (run on this laptop) or **cited** (taken from the linked paper, repo or docs).

## Short answer

Yes. All three scores run on the M1 Max GPU (MPS, PyTorch's way of using the Mac GPU), and scoring 100 **Samples** takes a few minutes. There are three catches:

1. **Several packages are broken on today's versions** (PyTorch 2.16, SciPy 1.18). Each one has a small workaround, listed below.
2. **FID and FVD are biased with few Samples.** With 16 Samples they read clearly above zero even when comparing real clips to other real clips. They only work for comparing two **Checkpoints** scored on the *same* number of Samples.
3. **LPIPS fits this project best.** It was trained on 64×64 image patches, it compares each predicted frame with its matching real frame, and it is stable even with 4 Samples.

## Words used here

- **Pretrained network:** a neural network someone else already trained, here on photos or YouTube videos. We use it only to turn each frame or clip into a list of numbers (**features**) that describe what it "looks like".
- **Distribution score:** compares a *pile* of generated frames with a *pile* of real frames as groups. It doesn't care which real frame goes with which generated one. FID, FVD, KID and KVD are distribution scores.
- **Paired score:** compares each generated frame with *its own* matching real frame (same Episode, same time step), then averages. LPIPS, SSIM, PSNR and MSE are paired scores. Our **Samples** always have a matching real clip, so we can use paired scores. Many video-generation papers can't.
- **Fréchet distance:** fit a bell curve (mean and spread) to each pile of features and measure how far apart the two bell curves are. 0 means identical. FID and FVD are both Fréchet distances.
- **Kernel distance (MMD):** another way to measure how far apart two piles of features are, without assuming bell-curve shapes. KID and KVD use it.
- **Bias:** with few Samples, a score's *average* value is wrong in a consistent direction. Here, FID and FVD read too high.
- **Upscaling:** stretching a 64×64 frame to the bigger size a pretrained network expects (299×299 or 224×224), by smoothly filling in pixels in between.

## The three paper scores at a glance

| | FID | FVD | LPIPS |
| --- | --- | --- | --- |
| What it compares | single frames, as a pile | 16-frame clips, as a pile | each frame with its real twin |
| Pretrained network | Inception-v3 (ImageNet photos) | I3D (Kinetics-400 YouTube action videos) | AlexNet (ImageNet) + small learned layer |
| Network licence | Apache 2.0 | Apache 2.0 (original); PyTorch copies vary, see below | AlexNet weights from torchvision (ImageNet terms); learned layer BSD-2 |
| Input size | 299×299 (we upscale 4.7×) | 224×224 × 16 frames (we upscale 3.5×) | any size; trained on **64×64** patches (no upscaling) |
| Runs on MPS? | network yes; final maths on CPU | yes | yes |
| Samples for a stable number | thousands of frames; biased below that | ~4,000+ clips in a paper study; biased below that | stable at 4 Samples in our toy test |
| Time, 100 Samples (MPS, measured) | ~2 min per pile | ~1.5 min per pile | ~1 s |

## FID (Fréchet Inception Distance)

**What it is.** Run every frame through Inception-v3, a photo classifier, and keep 2,048 features per frame. Then take the Fréchet distance between the real pile and the generated pile. It was introduced in [Heusel et al. 2017](https://arxiv.org/abs/1706.08500) (cited).

**Pretrained network and licence (cited).** Inception-v3, the TensorFlow `2015-12-05` weights. All maintained PyTorch packages reuse a port of these exact weights. They were "originally shared under Apache 2.0 license on the TensorFlow Models repository" ([clean-fid README, Licenses](https://github.com/GaParmar/clean-fid#licenses)). pytorch-fid's port is Apache 2.0 ([pytorch-fid README](https://github.com/mseitzer/pytorch-fid#license)), and torch-fidelity's is also Apache 2.0 ([LICENSE](https://github.com/toshas/torch-fidelity/blob/master/LICENSE.md)). One exception is clean-fid's default TorchScript wrapper of the network (TorchScript is an older PyTorch file format for saved models). It is under the NVIDIA Source Code License, which is non-commercial (same README).

**Packages.**
- [`torchmetrics`](https://github.com/Lightning-AI/torchmetrics) `FrechetInceptionDistance` (Apache 2.0). It uses torch-fidelity's Inception and needs `pip install torchmetrics[image]`. It resizes to 299×299 itself (cited: [source](https://github.com/Lightning-AI/torchmetrics/blob/master/src/torchmetrics/image/fid.py)).
- [`pytorch-fid`](https://github.com/mseitzer/pytorch-fid) (Apache 2.0, last release 0.3.0). It is the reference PyTorch port of the original TensorFlow code.
- [`clean-fid`](https://github.com/GaParmar/clean-fid) (MIT). It fixes a resizing problem (see below) and also computes KID.

**Does it run on MPS? (measured, PyTorch 2.16.0, macOS 27.2.1)**
- **torchmetrics 1.9.0 fails on MPS.** It keeps its running totals in 64-bit numbers, and the Mac GPU has no 64-bit numbers. The error was `TypeError: Cannot convert a MPS Tensor to float64 dtype`. It works on the CPU, about 3× slower.
- **pytorch-fid's Inception network runs on MPS** at **208 frames/sec** (CPU: 67 frames/sec). However, its final Fréchet step **crashes with SciPy 1.18.1**, the version `uv` installs today, because SciPy removed the `disp=` argument that pytorch-fid passes. Pinning `scipy<1.18` fixes it (tested with 1.17.1). Writing the 5-line Fréchet formula yourself also works, as `bench.py` does.
- **clean-fid 0.1.35 fails twice.** Its default mode loads the network with `torch.jit.load`, which PyTorch 2.16 no longer has. It also hits the same SciPy crash.
- **Working recipe:** compute features on MPS with pytorch-fid's `InceptionV3`, move them to the CPU, and do the Fréchet maths in 64-bit on the CPU (~8 s for 25,600 frames, measured).

**Input size and what upscaling does.** Inception expects 299×299 photos, so our 64×64 frames get stretched about 4.7× (cited: all three packages resize to 299). This has three consequences:
- The network was trained on photos of real objects. Flat-coloured squares on a plain background look nothing like its training data. The score is still a fair distance between two piles that were processed *the same way*, but it is **not comparable with FID numbers in papers** on other datasets.
- **The resize method changes the number.** [Parmar et al. 2022 (clean-fid)](https://arxiv.org/abs/2104.11222) showed that different libraries' "bicubic" resizes alone can shift FID by 6 or more on FFHQ (cited). So use one package and one resize, pinned, for every evaluation, and never mix packages.

**How many frames for a stable number (cited).**
- pytorch-fid warns that the default 2,048-feature version needs **at least 2,048 images**. With fewer, the spread estimate is mathematically broken ([README](https://github.com/mseitzer/pytorch-fid#using-different-layers-for-feature-maps)). Our 16 Samples × 256 frames = 4,096 frames clears this, but frames from the same Episode look alike, so the real variety is smaller. StyleGAN-V makes the same point about frames from one clip ([Skorokhodov et al. 2022](https://arxiv.org/abs/2112.14683), appendix).
- [Chong & Forsyth 2020](https://arxiv.org/abs/1911.07023) proved FID is **biased**: with finite samples it reads too high, and *the size of the error depends on the model being scored*. So two models can swap order just from that error, even at the same sample size (cited).
- **Measured on toy frames** (see "Small-sample test" below): two piles of *real* frames, which should score 0, gave FID **12.4** with 4 Samples, **3.1** with 16, **0.86** with 64 and **0.59** with 100.

## FVD (Fréchet Video Distance)

**What it is.** It is FID for clips. A video network, I3D, turns each 16-frame clip into 400 features, then you take the Fréchet distance between the real and generated piles ([Unterthiner et al. 2018](https://arxiv.org/abs/1812.01717), cited). The same paper also defines **KVD**, the kernel version.

**Pretrained network and licence (cited).**
- I3D was trained on Kinetics-400, a set of human-action clips from YouTube. The reference code loads `deepmind/i3d-kinetics-400/1` from TF-Hub ([google-research FVD code](https://github.com/google-research/google-research/blob/master/frechet_video_distance/frechet_video_distance.py), Apache 2.0). DeepMind's original I3D repo is Apache 2.0 ([kinetics-i3d](https://github.com/google-deepmind/kinetics-i3d)).
- The PyTorch copies people actually use come in two versions:
  - **StyleGAN-V's `i3d_torchscript.pt`** is an exact TorchScript conversion of the TF-Hub model ([StyleGAN-V README, Evaluation](https://github.com/universome/stylegan-v#evaluation); code comment in [`frechet_video_distance.py`](https://github.com/universome/stylegan-v/blob/master/src/metrics/frechet_video_distance.py)). The StyleGAN-V repo has **no licence file**. Its README says it is "likely to be restricted by the NVidia license" (non-commercial).
  - **VideoGPT's `i3d_pretrained_400.pt`** is a plain PyTorch weights file. It is used through the `pytorch-i3d` model code (Apache 2.0, [piergiaj/pytorch-i3d](https://github.com/piergiaj/pytorch-i3d)), and the [VideoGPT](https://github.com/wilson1yan/VideoGPT) repo is MIT.
  - Both files are mirrored in [npurson/fid-metrics releases](https://github.com/npurson/fid-metrics/releases/tag/v1.0) (MIT). The mirrored TorchScript file is byte-identical to StyleGAN-V's Dropbox file (same SHA-256, measured).
- For a personal, non-commercial portfolio, any of these is fine.

**Packages (cited).**
- **There is no FVD in torchmetrics and no FVD on PyPI from the original authors.**
- **StyleGAN-V's metric code** is the de facto standard. DIAMOND used it: "FVD … as implemented by Skorokhodov et al. (2022)" ([DIAMOND](https://arxiv.org/abs/2405.12399), appendix M.3). It lives inside a whole training repo, not a pip package.
- **[common_metrics_on_video_quality](https://github.com/JunyaoHu/common_metrics_on_video_quality)** wraps both I3D versions plus SSIM, PSNR and LPIPS for `[clips, frames, 3, H, W]` tensors. Its demo even uses 64×64 clips. It is still updated (2026), but it is **not a pip package and has no licence**, so read it for reference rather than copying it.
- **[`cd-fvd`](https://github.com/songweige/content-debiased-fvd)** (MIT, on PyPI) computes FVD with I3D or VideoMAE-v2 features (see "Lighter or better alternatives").

**Does it run on MPS? (measured)**
- **Both I3D versions run on MPS**, at **17.3 clips/sec** (16 frames each, upscaled to 224×224). On the CPU it is 6.2 clips/sec.
- **The StyleGAN-V TorchScript file needs a workaround.** `torch.jit.load` is gone from PyTorch 2.16's public interface, so it only loads through the private `torch.jit._serialization.load`, with a deprecation warning ("switch to `torch.export`"). One more tensor-layout fix (`.contiguous()`) is needed before passing clips in. Expect this to break in a future PyTorch.
- **The VideoGPT weights load with plain `torch.load`** and no workaround. common_metrics says the two versions give "almost identical" results (cited). **This is the safer choice for the project.**

**Input size and what upscaling does.**
- I3D expects 224×224 clips, so our frames get stretched 3.5×.
- This is *standard practice*: the FVD paper itself scored the 64×64 BAIR robot-pushing videos, with 16-frame clips (2 context frames + 14 predicted) and 256 real clips (cited).
- The same caution as FID applies. I3D learned human actions from YouTube, so the absolute number only means something when comparing our own Checkpoints with each other.

**Two known weaknesses (cited).**
- **Content bias.** FVD cares much more about how each frame looks than about motion. It "increases only slightly with large temporal corruption" ([Ge et al. 2024](https://arxiv.org/abs/2404.12391)), and StyleGAN-V found it misses frozen or collapsed motion (appendix).
- **Sample hunger.** [Luo et al. 2024 (JEDi)](https://arxiv.org/abs/2410.05203) measured that FVD needed about **4,350–4,700 clips** to settle within 5% of its 5,000-clip value. They also showed I3D features are far from bell-shaped.
- **Measured on toy frames:** real-vs-real FVD was **62.5** with 4 Samples, **15.0** with 16, **4.8** with 64 and **3.4** with 100. When the frame order inside each clip was shuffled (frames unchanged, motion destroyed), FVD rose to **53** at 100 Samples, so on this simple game it *does* notice broken motion. That rise was still 5× smaller than the rise from a slight blur (**277**).

**Clips from 256-frame Samples.**
- I3D needs at least ~10 frames (common_metrics notes), and the standard is 16 (DIAMOND: 1,024 real vs 1,024 generated 16-frame clips).
- We can cut each Sample into about 16 back-to-back 16-frame windows, 15 if we drop the 4 real starting frames. That gives ~1,500–1,600 clips from 100 Samples.
- Windows from one Episode look alike, so they count for less than 1,600 independent clips.
- Scoring early windows separately from late ones (e.g. frames 4–19 vs 240–255) would show how the World Model drifts over time.

## LPIPS (Learned Perceptual Image Patch Similarity)

**What it is.** Run both frames, predicted and real, through a small image network. Compare their features layer by layer, using weights that were tuned so the score agrees with which image people judged closer. 0 means identical, and higher means more different ([Zhang et al. 2018](https://arxiv.org/abs/1801.03924), cited).

**Pretrained network and licence (cited).**
- The backbone is AlexNet by default (VGG and SqueezeNet are options), with ImageNet weights from torchvision. The torchvision code is BSD-3, but the docs warn that pretrained weights "may have their own licenses … derived from the dataset" ([torchvision docs](https://github.com/pytorch/vision/blob/main/docs/source/models.rst)). ImageNet's terms are non-commercial research, which is fine here.
- The small learned layers ship inside the `lpips` package under BSD-2 ([PerceptualSimilarity](https://github.com/richzhang/PerceptualSimilarity)).

**Packages.**
- [`lpips`](https://pypi.org/project/lpips/) (the authors' package, 0.1.4).
- `torchmetrics` `LearnedPerceptualImagePatchSimilarity` (wraps the same weights).

**Does it run on MPS? (measured)**
- Yes, fast: **19,750 frame pairs/sec** on MPS, about 10× the CPU's 1,909.
- **But the weights won't load by default on PyTorch 2.16.** The package's weight files use the pre-2020 file format, which PyTorch ≥ 2.6 refuses to load by default as a safety measure. This affects `lpips` (alex, vgg and squeeze) and the torchmetrics copy alike.
- **Fix:** set `TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1` just while creating the model (as `bench.py` does). Or load the file once with `weights_only=False` and re-save it in the new format. These are the authors' own files, so this is safe.

**Input size (cited).** The authors' example uses `torch.zeros(1,3,64,64)` with values scaled to [-1, 1] ([README, Quick start](https://github.com/richzhang/PerceptualSimilarity#quick-start)). The human-judgement dataset behind it (BAPPS) is entirely **64 × 64 patches** (paper, Table 1). So our frames are exactly the size it was built for, and **no upscaling is needed**.

**Stability (measured, toy frames).**
- LPIPS is a paired score averaged over every frame, so it is stable with very few Samples.
- Comparing real clips with a slightly blurred copy, the mean was 0.098 with 4 Samples and 0.089 with 100. The Sample-to-Sample spread of that mean was ±0.003 at 4 Samples and ±0.0007 at 100.
- DIAMOND reports LPIPS between each real/generated frame pair this way (appendix M.3, cited).

**Weakness.** It judges each frame alone, so it says nothing direct about motion. On a plain background, most of each frame is background, so a missing 4-pixel ball moves the average only a little.

## Small-sample test on toy game frames (measured)

The real game isn't built yet, so `bench.py` draws a stand-in: a 64×64 plain background with a 6×6 player square doing a random walk, a 4×4 ball bouncing off walls, and a 4×4 coin that respawns. It runs for 256 frames per Episode. This tests how the scores *behave* and is not a forecast of real values. Each row uses one random draw, so the spread of FID and FVD across draws wasn't measured.

| Samples | Real vs other real: FID | FVD | Real vs blurred (σ=1 px): FID | FVD | Real vs shuffled motion: FID | FVD |
| --- | --- | --- | --- | --- | --- | --- |
| 4 | 12.4 | 62.5 | 100.6 | 375 | 12.4 | 79.0 |
| 16 | 3.1 | 15.0 | 98.6 | 298 | 3.1 | 62.4 |
| 64 | 0.86 | 4.8 | 97.4 | 283 | 0.86 | 53.5 |
| 100 | 0.59 | 3.4 | 97.3 | 277 | 0.59 | 53.1 |

What this shows:
- **The bias is real and large at 4–16 Samples.** "Perfect" scores 12 FID / 62 FVD at 4 Samples, and the blurred FVD also reads 35% higher at 4 than at 100 Samples.
- **Big differences still show up at 16 Samples**, such as blur (FID ~99 vs a floor of ~3). Small differences between two similar Checkpoints could hide inside the bias.
- **FID is blind to motion by design.** Shuffling frames leaves it unchanged. FVD catches the shuffle, but less strongly than it catches blur.
- **KID and KVD**, the kernel versions, are designed to be unbiased ([Bińkowski et al. 2018](https://arxiv.org/abs/1801.01401), cited). Their real-vs-real values also shrank toward 0 here (KID 0.0073 → 0.0001), all in `results-samples.json`.

## Time for 16–100 Samples of 256 frames (measured)

Rates come from `results-timing.json` (random 64×64 frames, MPS unless marked). "Per pile" means one side, generated *or* real. The real-clip features for the fixed **Eval Set** only need computing once and can be cached, so later evaluations pay for the generated side only.

| Step | 16 Samples | 100 Samples | Basis |
| --- | --- | --- | --- |
| FID features (4,096 / 25,600 frames) | ~20 s | ~2.1 min | 208 frames/s |
| FID features on CPU instead | ~61 s | ~6.4 min | 67 frames/s |
| Fréchet maths, 2,048 features (CPU) | ~8 s | ~8 s | measured at 25,600 frames |
| FVD features (256 / 1,600 clips of 16 frames) | ~15 s | ~1.5 min | 17.3 clips/s |
| FVD features on CPU instead | ~41 s | ~4.3 min | 6.2 clips/s |
| LPIPS, every frame paired | ~0.2 s | ~1.3 s | 19,750 pairs/s |
| SSIM + PSNR + MSE, every frame | ~0.1 s | ~0.7 s | 34,800 pairs/s |

Cross-check (measured): computing FID + FVD features for 100 toy Episodes took **223 s** end to end on MPS, which matches the rates above (123 s + 92 s). So **a full evaluation of 100 Samples is about 4 minutes** once real features are cached (about 7–8 minutes the first time). **16 Samples take under a minute.** Downloads are one-off: Inception 96 MB, I3D 51 MB, AlexNet 244 MB (measured file sizes).

## Lighter or better alternatives for small, synthetic video

Paired, per-frame scores (cheap, stable with few Samples, no pretrained network):
- **MSE (mean squared error):** average of (predicted pixel − real pixel)². It is the training loss, so it's easy to read, but it rewards blur and barely notices small objects.
- **PSNR (peak signal-to-noise ratio):** MSE on a log scale, in decibels (higher is better). The FVD paper used it as a baseline (cited).
- **SSIM (structural similarity):** compares local brightness, contrast and structure between two images; 1 means identical ([Wang et al. 2004](https://doi.org/10.1109/TIP.2003.819861)). Our toy test shows a weakness on plain backgrounds. A clearly blurred frame still scored **0.98**, because most pixels are unchanged background (measured).
- All three are in torchmetrics (`torchmetrics.functional.image`) and ran on MPS at ~35,000 frame pairs/sec (measured). common_metrics also computes them over time.
- **Per-time-step curves:** plot LPIPS or MSE against frame number (1 → 256) to see *when* a rollout drifts away from the real clip. It is free once per-frame scores exist.

Distribution scores built to handle few samples:
- **KID (Kernel Inception Distance)** and **KVD (Kernel Video Distance):** same features as FID and FVD, but measured with an unbiased kernel distance instead of bell curves ([Bińkowski et al. 2018](https://arxiv.org/abs/1801.01401); KVD in [Unterthiner et al. 2018](https://arxiv.org/abs/1812.01717), cited). torchmetrics has `KernelInceptionDistance`, and clean-fid has `compute_kid`. Our own KID took 2.8 s for 25,600 frames on the CPU (measured). **Best fit when Samples are few.**
- **JEDi:** V-JEPA video features with a kernel distance. The authors report it needs only ~16% of FVD's samples to settle (`pip install videojedi`, Apache 2.0 code; [Luo et al. 2024](https://arxiv.org/abs/2410.05203)). V-JEPA's weights are **CC BY-NC 4.0** (non-commercial) per the [jepa repo LICENSE](https://github.com/facebookresearch/jepa/blob/main/LICENSE). Not timed on MPS.
- **Content-debiased FVD:** FVD with self-supervised VideoMAE-v2 features instead of I3D, so it is more sensitive to motion (`pip install cd-fvd`, MIT; [Ge et al. 2024](https://arxiv.org/abs/2404.12391)). It needs a large ViT, which will be much slower than I3D on MPS (not timed).
- **FVMD (Fréchet Video Motion Distance):** tracks key points and compares their motion statistics, aimed purely at motion ([Liu et al. 2024](https://arxiv.org/abs/2407.16124); [code](https://github.com/DSL-Lab/FVMD-frechet-video-motion-distance), Apache 2.0). Not tried.

Specific to this project:
- The game records **True State**, the real positions of the player, ball and coin in every frame. So object-level checks are possible, like "is the ball in the predicted frame where the true ball is?" No pretrained network or paper can do this. How to find objects in predicted frames, for example by colour, is a separate design question.

## What this suggests for the Eval Platform (for a later decision ticket)

- **Main automatic score:** LPIPS (AlexNet), per frame, on MPS, plus MSE/PSNR and a per-time-step curve. These are cheap, stable with 16 Samples, and native to 64×64.
- **Paper scores for comparability with papers' *method*, not their numbers:**
  - FID with pytorch-fid's network on MPS + our own Fréchet maths, with SciPy pinned or our own formula.
  - FVD with the VideoGPT I3D weights on MPS, using 16-frame windows.
  - Always score both Checkpoints on the **same number** of Samples.
  - Show the real-vs-real floor next to every value.
  - Report KID/KVD alongside them.
- **Pin exact versions** of torch, scipy and each metric package, plus file hashes of the weights. Every package tried here needed a workaround on today's versions.

## Caveats

- Timings use random or toy frames, so real Samples should time the same, but the toy *score values* won't match the real game.
- Each FID/FVD row in the small-sample test is a single draw. How much the numbers wobble between draws, and confidence intervals, belong to the Statistics decision.
- Half precision (16-bit), larger batches and `torch.compile` weren't tried for the feature networks.
- JEDi, content-debiased FVD and FVMD were read about, not run.
