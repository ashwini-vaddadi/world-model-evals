# Training speed on the M1 Max

Measured 2026-12-20 for [Time training speed on the M1 Max](https://github.com/ashwini-vaddadi/world-model-evals/issues/11). Throwaway measurement code ([`bench.py`](bench.py)), raw numbers in [`results.json`](results.json). Never merged.

## Setup

- **Machine:** Apple M1 Max, 32-core GPU, 64 GB memory, macOS 27.2.1, PyTorch 2.16.0, MPS backend (PyTorch's way of running on the Mac GPU).
- **Data:** random numbers shaped like the real thing: 4 past 64×64 RGB frames plus their **Actions** (5 possible) in, the next frame out. 32-bit floats throughout.
- **Models:**
  - **Conv predictor** (4.1M parameters): Oh et al. (2015) style. Convolutions shrink the frames to a small summary, the Action is multiplied in, and transposed convolutions grow it back into a frame.
  - **DIAMOND-style U-Net** (3.3M parameters): the Atari-sized denoiser: 4 levels of 64 channels, 2 blocks per level, no attention, the noise level and Actions fed in via adaptive group norm, EDM noise scaling.
- **Timing:** 20 warm-up steps, then 300 timed training steps (forward, backward, AdamW update), waiting for the GPU to finish before stopping the clock.
- **CPU fallback check:** run with `PYTORCH_ENABLE_MPS_FALLBACK` unset, so any operation the GPU can't do would have crashed the run. None did, and no warnings came up: **nothing falls back to the CPU** for either model.

## Results

| Model | Device | Batch | Steps/sec | ms/step | GPU memory |
| --- | --- | --- | --- | --- | --- |
| Conv predictor | MPS | 32 | 52.0 | 19 | 0.2 GB |
| Conv predictor | MPS | 64 | 22.2 | 45 | 1.2 GB |
| Conv predictor | CPU | 32 | 12.3 | 81 | – |
| DIAMOND U-Net | MPS | 32 | 5.2 | 192 | 2.3 GB |
| DIAMOND U-Net | MPS | 64 | 2.5 | 397 | 5.3 GB |
| DIAMOND U-Net | CPU | 32 | 0.8 | 1,289 | – |

- The GPU is about 4× faster than the CPU for the conv predictor and about 7× faster for the U-Net.
- Doubling the batch to 64 does **not** process more examples per second (the conv predictor even gets slower), so **batch 32 is the setting to use**.
- The U-Net is about 10× slower per step than the conv predictor despite having fewer parameters: it works at full 64×64 resolution through many layers, while the conv predictor shrinks the frames immediately.

## Projected training time (batch 32)

The chosen dataset is 1,000 **Episodes** × 256 steps, so about 250,000 training examples (fewer after the train/test split). One **epoch** (one pass over all of them) is about 7,900 steps.

| Model | One epoch | 100k steps | 400k steps |
| --- | --- | --- | --- |
| Conv predictor | ~2.5 min | ~0.5 h | ~2 h |
| DIAMOND U-Net | ~25 min | ~5.3 h | ~21 h |

How many steps each model really needs isn't measured here; it's settled when the model is trained. Even so, the conv predictor gives a usable thin-slice model in well under an hour, and the U-Net fits in an overnight run, or several, at ~5 hours per 100k steps.

## Bonus: generating Samples with the U-Net

An autoregressive rollout (predict a frame, feed it back in, repeat) with 3 denoising steps per frame, DIAMOND's Atari setting:

- One rollout at a time: **67 frames/sec**.
- 16 rollouts at once: **203 frames/sec** in total, so 16 **Samples** of 256 frames take about 20 seconds.

So generating **Samples** locally is cheap. The cloud GPU run is there to learn the skill, not because it's needed.

## Caveats

- Random data hides the cost of loading real `.npz` files; a real data loader could slow training if it isn't kept ahead of the GPU.
- 300 steps is about a minute of the U-Net. Long runs may slow down if the laptop gets hot (thermal throttling); watch steps/sec on the first overnight run.
- Mixed precision (16-bit) and `torch.compile` weren't tried; they're possible speed-ups later, starting in 32-bit as the research advised.
