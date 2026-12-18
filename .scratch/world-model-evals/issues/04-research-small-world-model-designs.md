# Research small world-model designs that train on an M1 Max in hours

Type: research (AFK)
Status: resolved
Blocked by: none
Part of: [map](../map.md)

## Question

Which small **World Model** designs can a beginner implement in PyTorch and train on an Apple M1 Max (32-core GPU, 64 GB memory, PyTorch MPS backend) in a few hours? Compare families such as Ha & Schmidhuber "World Models" (VAE + recurrent dynamics), DreamerV3-style latent models, IRIS / token-based transformers, and small diffusion world models such as DIAMOND: what each predicts, rough size and training time, how hard it is to write from scratch, what kind of **Samples** it produces, and which known MPS limitations matter.

## Answer

Findings: branch `research/world-model-designs`, file `research/world-model-designs.md` (commit 1fc9dd9), cited to papers, official repos and PyTorch docs.

- **Frame size:** every small design in the papers works at 64×64.
- **Only the world model is needed:** the papers also train a game-playing agent; this project trains just "frames + **Action** → next frame" on recorded play, which is much cheaper.
- **Strongest first model: plain conv next-frame predictor** (Oh et al. 2015): one network, one loss, fastest to a thin slice. Known weaknesses: blurriness, misses small/random objects, long rollouts need training on its own predictions.
- **Alternative first model: VAE + MDN-RNN** (Ha & Schmidhuber): ~5–6M parameters, under an hour per model on one GPU in the paper, handles randomness, but two stages and blurry rollouts.
- **Strongest upgrade: DIAMOND-style diffusion U-Net** (~4M parameters for Atari): beat size-matched DreamerV3 and IRIS on FID, FVD and LPIPS on recorded gameplay. Must use the EDM noise formulation, since plain DDPM drifts. Same inputs and outputs as the conv predictor, so the pipeline and **Eval Platform** carry over.
- **Weaker fits:** DreamerV3 (official code is JAX), IRIS, STORM (more parts, lower visual scores). SGF and JEDI produce no video at all.
- **How papers score rollouts:** start from real frames, replay the real **Actions**, and compare to the real clip with FVD, FID and LPIPS. Pixel error under-weights small objects; FVD favours single-frame quality over motion.
- **MPS gotchas:** needs macOS 15+; no 64-bit floats (convert NumPy arrays to 32-bit); some operations fall back to the CPU; start in 32-bit.
- **Gap:** no M1 Max training times are published anywhere, so they are measured in [Time training speed on the M1 Max](10-time-training-speed-on-m1-max.md).
