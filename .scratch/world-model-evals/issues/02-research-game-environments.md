# Research simple game environments for a tiny world model

Type: research (AFK)
Status: resolved
Blocked by: none
Part of: [map](../map.md)

## Question

Which simple game environments could a tiny **World Model** learn from on an M1 Max, and how do existing options (for example Gymnasium, Atari via ALE, MiniGrid, Procgen, Crafter) compare with writing our own small game? For each, what do the screens look like (size, colors), what are the **Actions**, how easy is it to record screens and actions as a dataset, does it run on Apple Silicon, what's the licence, and has it been used in published world-model work?

## Answer

Findings: branch `research/game-environments`, file `research/game-environments.md` (commit b254a18), cited to official docs, source code and papers; each candidate was installed and run on this Mac.

- **Runs on Apple Silicon:** Gymnasium (CartPole, CarRacing), Atari via ALE, MiniGrid, Crafter, Craftax (JAX, CPU only on Mac). **Procgen does not install** (no release since 2022, no Apple Silicon build).
- **Usual frame size is 64×64 colour,** which Crafter and MiniGrid produce directly; Atari's 210×160 must be shrunk.
- **Recording data is easy everywhere:** a short loop saves (frame, **Action**) pairs; random-action data works surprisingly well but doesn't explore far.
- **True game state matters most for automatic scores:** MiniGrid, Crafter, Craftax and a home-made game expose positions, maps and inventory; Atari only exposes 128 bytes of console memory.
- **Strongest candidates:**
  - **MiniGrid:** maintained, pure Python, flat colours, full true state; but not used in world-model papers and visually plain.
  - **Crafter / Craftax-Classic:** used in published work, rich true state, and tinywmcraft (Oct 2026, JAX/NVIDIA) offers a ready scoring design; but hard for a tiny model, and Crafter is unmaintained and slow.
  - **One simple Atari game** (Pong, Breakout, Freeway): best-known benchmark, fast; but sticky actions must be turned off, state is hard to read, the licence is GPL, and publishing game footage is legally unclear.
  - **Our own small game:** full control over size, colours, randomness and true state, no licence issues, clearest evaluation story; but it takes time to build and has no published results to compare against.
