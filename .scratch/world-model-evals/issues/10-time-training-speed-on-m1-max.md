# Time training speed on the M1 Max

Type: task (AFK)
Status: open
Blocked by: 01
Part of: [map](../map.md)

## Question

How fast does a small **World Model** actually train on this M1 Max with PyTorch's MPS backend? No published source reports M1 Max timings. Time a few hundred training steps on random 64×64 frames for a plain conv next-frame predictor (about 1–5M parameters) and a DIAMOND-sized diffusion U-Net (about 4M parameters), in 32-bit, and note any operations that fall back to the CPU. The answer records steps per second and a projected hours-to-train for each, so the world-model design can be picked against real numbers. This is throwaway measurement code, not project code.
