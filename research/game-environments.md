# Game environments for a tiny World Model on an M1 Max

Research for ticket `02-research-game-environments` (World Model Evals). Checked on 17 Dec 2026.

**Question.** Which simple game environments could a tiny **World Model** learn from on an M1 Max, and how do the existing options compare with writing our own small game in Python? For each option: what the screens look like, what the **Actions** are, how easy it is to record screens and actions as a dataset, whether it runs on Apple Silicon, its licence, its maintenance status, whether published world-model work has used it, and whether it exposes the true game state, which makes automatic scores easier to write later.

This note gives facts and trade-offs. Choosing an environment is the user's decision.

## Summary

- **Installs and runs on this Mac (arm64, Python 3.13):** Gymnasium classic control and Box2D, Atari via ALE, MiniGrid, Crafter and Craftax all installed with `pip` and ran ([local test](#appendix-local-smoke-test)).
- **Doesn't install:** Procgen. Its last release was in January 2022, it only ships Intel/x86 builds up to Python 3.10, and it needs the old `gym<1.0` and `numpy<2` ([S17](#sources)). A pull request to fix Apple Silicon builds has been open since July 2026 ([S18](#sources)).
- **Standard image size:** the big world-model papers all train on **64×64 RGB frames**. World Models resized CarRacing and Doom frames to 64×64 ([S26](#sources)), and IRIS and DIAMOND both model Atari at 64×64 ([S29](#sources)). Crafter and MiniGrid can produce 64×64 frames directly ([S19](#sources), [S12](#sources)). Atari's native 210×160 frames have to be resized.
- **Most published world-model work:** Atari, through the Atari 100k benchmark, used by IRIS, DIAMOND and DreamerV3 ([S28](#sources), [S29](#sources), [S27](#sources)). Crafter comes next, used by DreamerV3 and Δ-IRIS ([S27](#sources), [S30](#sources)). The closest match to this project is **tinywmcraft** (Oct 2026): a 14M-parameter world model of Craftax-Classic trained in under 10 minutes on one A100, with a frozen evaluation script ([S33](#sources)). It is a small, new, non-peer-reviewed project.
- **Simplest true game state for automatic scores:** MiniGrid (grid, agent position and direction), Crafter (semantic map, inventory, achievements in `info`), Craftax (the whole state as one object), and your own game (everything). Atari only exposes 128 bytes of RAM. Turning that into object positions needs per-game reverse engineering, which the OCAtari project provides for many games ([S35](#sources)).
- **Recording a dataset is easy everywhere:** each step returns a NumPy image, so the work is a loop that saves `(frame, action)` pairs. Crafter has a built-in recorder ([S19](#sources)). GameNGen found that data from a random policy "works surprisingly well" but doesn't explore far ([S31](#sources)), and World Models trained on random rollouts ([S31](#sources), [S26](#sources)).
- **Writing our own game** gives full control over resolution, colours, randomness and true state. Nothing to install, any licence you like. The costs are the time to write it, and that it has no published results to compare against.
- **Licences:** most options are MIT or Apache-2.0. ALE is GPL-2.0-only ([S9](#sources)). That mainly matters if you change and redistribute ALE itself. Separately, the Atari ROMs now ship inside the `ale-py` package ([S10](#sources)), but the ALE pages I read don't state the ROMs' own licence terms. See [Open questions](#open-questions).

## How this was checked

- **Package facts** (version, release date, licence, whether Apple Silicon wheels exist) come from the PyPI JSON API for each package. **Maintenance** facts (last push, archived or not) come from the GitHub API, read on 17 Dec 2026.
- **Screen and action facts** come from the official docs and the environments' source code.
- **Published use** comes from the papers themselves on arXiv.
- **Local test:** each environment was installed into a fresh Python 3.13 virtual environment on this machine (arm64, macOS 27.2.1) and stepped with random actions. The script measured frame shape, colours per frame, steps per second and true-state access. Speeds are single sandboxed runs that include rendering, so treat them only as a rough guide. I couldn't confirm this machine is the M1 Max itself, only that it is Apple Silicon.

## At a glance

| Option | Frame (native) | Actions | Apple Silicon (tested here) | Licence | Latest release | Used in world-model papers | True state |
|---|---|---|---|---|---|---|---|
| Gymnasium CartPole | 600×400 RGB render | 2 | Yes | MIT | 1.4.0, Oct 2026 | Not in the four named papers | 4 numbers |
| Gymnasium CarRacing | 96×96 RGB | 5 discrete or 3 continuous | Yes | MIT | 1.4.0, Oct 2026 | World Models | Partial (car physics object) |
| Atari (ALE) | 210×160 RGB | 3–18 (per game) | Yes | GPL-2.0 | 0.12.1, Aug 2026 | IRIS, DIAMOND, DreamerV3, Δ-IRIS | 128-byte RAM |
| MiniGrid | Any; 64×64 at 8 px tiles on 8×8 grid | 7 | Yes | Apache-2.0 (see note) | 3.3.0, Dec 2026 | Not in the four named papers | Full grid and agent |
| Procgen | 64×64 RGB | 15 | **No** (no arm64 build) | MIT | 0.10.7, Jan 2022 | DreamerV3, Genie | Not exposed via API |
| Crafter | 64×64 RGB | 17 | Yes | MIT | 1.8.3, Dec 2023 | DreamerV3, Δ-IRIS | Semantic map, inventory |
| Craftax-Classic | 63×63 RGB (float) | 17 | Yes, CPU only | MIT | 1.7.0, Oct 2026 | tinywmcraft (2026) | Whole state object |
| Own game | Whatever you choose | Whatever you choose | Yes | Yours | — | — | Everything |

Sources for each cell are in the sections below.

## Option by option

### Gymnasium classic control (CartPole etc.) and Box2D (CarRacing)

- **Screens.** CartPole's observation is 4 numbers, not an image ([S2](#sources)). With `render_mode="rgb_array"` it draws a 600×400 picture at 50 fps ([S3](#sources)). The local test counted 44 colours in one frame, mostly from anti-aliasing. CarRacing's observation is a 96×96 RGB top-down image ([S4](#sources)).
- **Actions.** CartPole has 2: push left or push right ([S2](#sources)). CarRacing has 5 discrete actions (nothing, right, left, gas, brake) or 3 continuous ones ([S4](#sources)).
- **Recording.** Call `env.render()` (CartPole) or save the observation (CarRacing) after each step. Local speed was about 780 steps/s for CartPole and 105 for CarRacing, both including rendering.
- **Apple Silicon.** Gymnasium is pure Python, and its render extras use `pygame-ce`, which ships Apple Silicon wheels ([S1](#sources), [S6](#sources), [S37](#sources)). Box2D needs SWIG and a source build only on Python 3.14 or newer ([S5](#sources)). It installed cleanly on Python 3.13 here.
- **Licence and maintenance.** MIT. 1.4.0 released 5 Oct 2026. Repository last pushed 8 Dec 2026 ([S1](#sources), [S38](#sources)).
- **Published world-model use.** World Models used CarRacing and resized frames to 64×64 ([S26](#sources)). I didn't find CartPole as a pixel world-model benchmark in the papers checked.
- **True state.** CartPole's `env.unwrapped.state` holds cart position, cart velocity, pole angle and angular velocity ([S2](#sources)). This makes scoring a predicted frame easy: measure the cart and pole in the image and compare. CarRacing's state lives in Box2D physics objects and isn't documented as an observation.

### Atari 2600 via the Arcade Learning Environment (ALE)

- **Screens.** 210×160 RGB, or grayscale, or the 128-byte console RAM ([S7](#sources)). The local test counted 5 colours per frame in Pong, 9 in Breakout and 15 in Freeway.
- **Actions.** Up to 18 joystick combinations. By default each game uses a smaller set ([S7](#sources)). Locally that was 6 for Pong, 4 for Breakout and 3 for Freeway.
- **Gotchas for an action-conditioned model.** The `ALE/…-v5` defaults are frameskip 4 and **sticky actions with probability 0.25**: a quarter of the time, the previous action runs instead of the one you sent ([S7](#sources)). So the action you record won't always match what happened unless you set `repeat_action_probability=0`. Some games, such as Breakout, stay frozen until FIRE is pressed ([S7](#sources)).
- **Recording.** The observation is the frame. Locally it ran at about 2,000–3,800 steps/s. ALE also includes a C++ vectorised environment ([S8](#sources)).
- **Apple Silicon.** `ale-py` 0.12.1 ships macOS arm64 wheels ([S9](#sources)), and the README lists macOS as tested ([S8](#sources)).
- **Licence and maintenance.** GPL-2.0-only ([S9](#sources)). 0.12.1 released 16 Aug 2026. Repository last pushed 14 Dec 2026 ([S38](#sources)). Since v0.9.0 the ROMs are bundled in the pip package ([S10](#sources)).
- **Published world-model use.** This is the main benchmark:
  - IRIS: Atari 100k, 26 games ([S28](#sources)).
  - DIAMOND: Atari 100k at 64×64. Each run took about 2.9 days on one RTX 4090 ([S29](#sources)).
  - DreamerV3: Atari 57 and Atari 100k ([S27](#sources)).
  - Δ-IRIS: Atari 100k in its appendix ([S30](#sources)).
- **True state.** Only the 128-byte RAM, plus `lives` and frame counters in `info` (local test). OCAtari maps RAM to object positions using reverse engineering, for many games ([S35](#sources)). Its last PyPI release was March 2025, shipped as a source package only (PyPI metadata).

### MiniGrid

- **Screens.** The default observation is **not pixels**: it's a 7×7×3 array of (object, colour, state) codes for the agent's partial view ([S12](#sources)). The pixel wrappers (`RGBImgObsWrapper`, `RGBImgPartialObsWrapper`) draw tiles at 32 px by default ([S12](#sources), [S13](#sources)), and the tile size is adjustable. With `tile_size=8` on an 8×8 room, the frame is exactly **64×64**. The local test counted 23 colours. The palette is six flat colours: red, green, blue, purple, yellow and grey ([S13](#sources)).
- **Actions.** 7: turn left, turn right, forward, pickup, drop, toggle, done. Some are unused in simple rooms ([S11](#sources)).
- **Recording.** Trivial. About 2,200 steps/s locally.
- **Apple Silicon.** Pure Python ([S15](#sources)). Ran locally.
- **Licence and maintenance.** The repository's `LICENSE` file is **Apache-2.0** ([S14](#sources)), but the PyPI classifier says MIT ([S15](#sources)). Worth checking if the licence matters. 3.3.0 released 1 Dec 2026, needs Python 3.11 or newer. Repository pushed 17 Dec 2026 ([S15](#sources), [S38](#sources)).
- **Published world-model use.** None of World Models, DreamerV3, IRIS or DIAMOND use MiniGrid. The Craftax paper calls MiniGrid "not complex enough to pose a significant challenge" for RL ([S23](#sources)). For a tiny world model, that simplicity may be a feature.
- **True state.** Excellent. `env.unwrapped.grid.encode()`, `agent_pos` and `agent_dir` give the full world (local test, [S13](#sources)). Tiles are flat-coloured squares, so a predicted frame can be decoded back to a grid by colour matching and compared cell by cell.

### Procgen

- **Screens.** 64×64 RGB, 16 procedurally generated games ([S16](#sources)).
- **Actions.** `Discrete(15)` button combinations ([S16](#sources)).
- **Apple Silicon.** **No.** The last PyPI release (0.10.7, 24 Jan 2022) has wheels only for macOS x86_64, Linux x86_64 and Windows, up to Python 3.10. It also requires `gym<1.0` and `numpy<2` ([S17](#sources)). `pip install procgen` failed locally. The README lists only macOS 10.14 and 10.15 ([S16](#sources)). An "Apple Silicon Support" issue (#69, 2021) and a fix-the-build pull request (#107, July 2026) are both still open ([S18](#sources)). Running under Rosetta with an x86 Python 3.10 might work, but I didn't test it.
- **Licence and maintenance.** MIT ([S38](#sources)). The README says "Maintenance (expect bug fixes and minor updates)" ([S16](#sources)), but there's been no release since 2022. The only 2026 commit pins CI workflow references ([S38](#sources)).
- **Published world-model use.** DreamerV3 used it ([S27](#sources)). Genie's small reproducible case study collected 10M CoinRun transitions with a random policy ([S32](#sources)).

### Crafter

- **Screens.** 64×64 RGB by default. The world is a 64×64 tile area, shown through a 9×9 local view ([S19](#sources), [S20](#sources)). The local test counted 74 colours, so it has textures, not flat colours.
- **Actions.** 17 discrete actions: move, do/collect, sleep, place table/rock/furnace/plant, and craft pickaxes or swords ([S19](#sources)).
- **Recording.** `crafter.Recorder(..., save_episode=True)` saves episodes to disk ([S19](#sources)). Speed was about 190 steps/s locally (pure Python).
- **Apple Silicon.** Pure Python. It ships only as a source package and depends on numpy, imageio, pillow, opensimplex and ruamel.yaml ([S21](#sources), [S20](#sources)). It installed and ran locally on Python 3.13 with numpy 2.5. Gym is an optional import ([S20](#sources)).
- **Licence and maintenance.** MIT. 1.8.3 released 13 Dec 2023. Repository last pushed 23 Jan 2024 ([S21](#sources), [S38](#sources)). The README says "Stable release" ([S19](#sources)). An issue asking for Gymnasium support has been open since January 2024 ([S22](#sources)). In practice it's finished and unmaintained.
- **Published world-model use.**
  - DreamerV3 is on the Crafter scoreboard ([S19](#sources)).
  - Δ-IRIS made Crafter its main benchmark ([S30](#sources)).
  - The Craftax paper calls Crafter too slow for large-scale RL ([S23](#sources)). That doesn't matter much for recording a dataset of a few hundred thousand frames.
- **True state.** Good. `info` includes `inventory`, `achievements`, `semantic` (a 64×64 map of block and creature IDs), `player_pos`, `reward` and `discount` ([S20](#sources), local test). Crafter also defines 22 named achievements and a score ([S19](#sources)). These could be checked on generated videos once a frame is decoded back to tiles.

### Craftax and Craftax-Classic

- **What it is.** Craftax-Classic is a JAX rewrite of Crafter that runs "up to 250x faster". Craftax is a harder extension with 9 floors and 43 actions ([S23](#sources)).
- **Screens.** Craftax-Classic is 63×63×3, "in line with the original Crafter". Craftax is 110×130×3. Both also offer symbolic observations ([S23](#sources)). Locally, frames came back as float32 values from 0 to 1.
- **Actions.** 17 for Craftax-Classic, 43 for Craftax ([S23](#sources)).
- **Apple Silicon.** Craftax is pure Python on top of JAX ([S24](#sources)). JAX's install table lists Apple GPU support as "experimental", and the Mac GPU section says "JAX is not supported on Mac/OSX GPU; instead use the standard CPU installation" ([S25](#sources)). Locally it ran on CPU at about 49 steps/s for one environment, and about 870 environment steps/s with 256 environments batched using `jax.vmap`. The first run spends about a minute building textures.
- **Licence and maintenance.** MIT. 1.7.0 released 27 Oct 2026 ([S24](#sources), [S38](#sources)).
- **Published world-model use.** tinywmcraft (Oct 2026) trains a 13.9M-parameter pixel world model of Craftax-Classic on 500k transitions. It has a frozen `eval.py` that scores gFVD plus "logic", "memory", "reward" and "done" probes, which read generated frames "with the game's own textures" ([S33](#sources)). Its training code uses JAX/Pallas kernels and an A100 ([S33](#sources)), so it isn't a drop-in for PyTorch on MPS. The repository has 8 stars and is not peer-reviewed ([S33](#sources)).
- **True state.** Excellent. The whole environment state is one object (for example `state.player_position` and `state.map`), which the Craftax paper points out explicitly ([S23](#sources), local test).
- **Beginner cost.** It means learning a second framework (JAX) alongside PyTorch, even if JAX is only used to generate data.

### Others noted, not tested locally

- **ViZDoom.** Version 1.3.3 (Nov 2026) ships macOS arm64 wheels for macOS 15+, MIT per its PyPI classifier ([S36](#sources)). Used in World Models (Take Cover) and GameNGen, which gave its agent 160×120 frames ([S26](#sources), [S31](#sources)). It's 3D and visually much harder than the 2D options.
- **tolo-wm** (created 9 Dec 2026, MIT, 0 stars). A world-model scoring kit for a deterministic browser game, with "exact ground truth from the engine", results at 128×72, and a 3.9M-parameter baseline ([S34](#sources)). Too new to judge, but it's a recent example of the "own game with engine ground truth" approach.

## Writing our own small game

**What it would look like.** For example, a grid or top-down game of about 100–300 lines, drawn straight into a NumPy array at 64×64, with 4–6 actions. `pygame-ce` (LGPL-2.1, with Apple Silicon universal2 wheels, 2.5.8 released Aug 2026) is optional for a playable window ([S37](#sources)).

**Pros:**

- Every true-state variable is available by design, including some that make good automatic scores: positions, score, a "did this action change anything" flag, and objects that leave and re-enter the view (a memory test, like tinywmcraft's "memory" probe ([S33](#sources))).
- You control how random it is. For example, you can make it deterministic so action effects are learnable, then add randomness later.
- You control the colours: flat colours make it easy to decode a predicted frame back to game state.
- No installation or licence problems, and you can publish the dataset and game freely.
- As a portfolio piece it shows the whole pipeline end to end. WAM-Mini makes the same argument for a purpose-built environment: action labels are "nearly free" and it's a cheap end-to-end test ([S39](#sources)). It also warns that results on a deliberately simple environment may not carry over to complex ones ([S39](#sources)).

**Cons:**

- Time to design, write and debug a game, which is significant for someone new to Python.
- No published numbers to compare against.
- Reviewers may see a toy game as less convincing than a known benchmark.
- It's easy to accidentally make a game too easy (the model just copies the last frame) or too hard.

## Automatic scores: what each option gives you

| Option | What you can check on a predicted frame without a learned judge |
|---|---|
| Own game | Anything: decode the frame by colour, then compare to engine state exactly. |
| MiniGrid | Decode the frame to a grid by matching tile colours, then compare to `grid.encode()`, `agent_pos` and `agent_dir`. |
| Crafter / Craftax-Classic | Match frame patches against the game's textures to get a semantic map, then compare to `info["semantic"]` (Crafter) or `state.map` (Craftax). Inventory and achievements can be checked too. tinywmcraft already does texture-based probes ([S33](#sources)). |
| CartPole | Measure cart x and pole angle from the frame, then compare to `env.unwrapped.state`. |
| Atari | Per game: RAM through OCAtari object extraction ([S35](#sources)), or hand-written detectors (for example ball and paddle position in Pong). |
| CarRacing, Procgen | Little true state exposed. You'd rely on pixel metrics (PSNR, LPIPS, FVD) and judges. |

GameNGen's experience is relevant to any option: per-frame PSNR and LPIPS keep getting worse as generated and real trajectories drift apart, "but per-frame metrics are limited in their ability to capture this", so it also reported FVD ([S31](#sources)).

## The strongest candidates, with trade-offs

These look strongest for a tiny model on an M1 Max, written by a Python beginner, with evaluation as the main goal:

1. **MiniGrid**
   - *For:* maintained (Dec 2026 release), pure Python, produces 64×64 directly, flat colours, full true state. The easiest to decode and score automatically.
   - *Against:* no track record in world-model papers. Partially observable from the agent's view; the full-view wrapper avoids this. Turn-based, with few moving parts, so samples look plain. Licence metadata disagrees between the `LICENSE` file and PyPI.
2. **Crafter (or Craftax-Classic for speed)**
   - *For:* native 64×64, used by DreamerV3 and Δ-IRIS. tinywmcraft shows a 14M-parameter model can learn Craftax-Classic and supplies a ready-made scoring design. Rich true state.
   - *Against:* much richer visuals and rules, so a tiny model on MPS may produce blurry results. tinywmcraft's best score is 0.562 out of 1 after an A100 run ([S33](#sources)). Crafter itself has had no release since 2023 and runs at about 190 steps/s. Craftax means adding JAX, and only on CPU on a Mac.
3. **Atari via ALE (one simple game, such as Pong, Breakout or Freeway)**
   - *For:* the best-known world-model benchmark (IRIS, DIAMOND, DreamerV3). Actively maintained, arm64 wheels, fast, few colours per frame.
   - *Against:* frames must be resized from 210×160. Sticky actions are on by default. True state only via RAM or OCAtari. GPL-2.0, and the ROM terms for publishing videos are an open question.
4. **Own small game**
   - *For:* full control over difficulty, colours, randomness and true state. No dependencies or licence questions. The clearest story for an evaluation-focused portfolio.
   - *Against:* build time. No external comparison point, though MiniGrid or Atari could later serve as a "second environment" for that.

**Not recommended right now:**

- **Procgen:** doesn't install on Apple Silicon or current Python.
- **CartPole:** frames are 600×400 and visually trivial.
- **CarRacing:** usable and has World Models history, but its true state is harder to read and it was the slowest locally.

## Open questions

- **Atari ROM terms.** The ALE docs I read say the ROMs are bundled but don't state their licence. If the public portfolio will publish Atari frames or datasets, this needs checking, ideally with someone qualified. It isn't something this note can settle.
- **MiniGrid licence.** Apache-2.0 in the repository's `LICENSE` versus MIT on PyPI. Ask upstream if it matters.
- **Speed on the M1 Max itself.** The local numbers come from this arm64 Mac inside a sandbox. Re-run the appendix script on the target machine.
- **Procgen under Rosetta.** Untested. Only worth trying if Procgen becomes important.

## Sources

- S1. Gymnasium on PyPI (1.4.0, 2026-10-05, MIT, pure-Python wheel). <https://pypi.org/project/gymnasium/>
- S2. Gymnasium docs, Cart Pole. <https://gymnasium.farama.org/environments/classic_control/cart_pole/>
- S3. Gymnasium source, `cartpole.py` (600×400 screen, 50 fps). <https://github.com/Farama-Foundation/Gymnasium/blob/main/gymnasium/envs/classic_control/cartpole.py>
- S4. Gymnasium docs, Car Racing. <https://gymnasium.farama.org/environments/box2d/car_racing/>
- S5. Gymnasium docs, Box2D (SWIG note). <https://gymnasium.farama.org/environments/box2d/>
- S6. Gymnasium `pyproject.toml` (extras use `pygame-ce`). <https://github.com/Farama-Foundation/Gymnasium/blob/main/pyproject.toml>
- S7. ALE docs, Environments (spaces, sticky actions, FIRE-to-start). <https://ale.farama.org/environments/>
- S8. ALE README. <https://github.com/Farama-Foundation/Arcade-Learning-Environment>
- S9. ale-py on PyPI (0.12.1, 2026-08-16, GPL-2.0-only, macOS arm64 wheels). <https://pypi.org/project/ale-py/>
- S10. ALE release notes, v0.9.0 (ROMs bundled) and v0.12.1. <https://ale.farama.org/release_notes/index.html>
- S11. MiniGrid docs, Empty environment (action list). <https://minigrid.farama.org/environments/minigrid/EmptyEnv/>
- S12. MiniGrid docs, Wrapper (observation format, RGB wrappers). <https://minigrid.farama.org/api/wrapper/>
- S13. MiniGrid source, `minigrid/core/constants.py` (`TILE_PIXELS = 32`, colours) and `minigrid_env.py`. <https://github.com/Farama-Foundation/Minigrid/tree/master/minigrid>
- S14. MiniGrid `LICENSE` (Apache-2.0). <https://github.com/Farama-Foundation/Minigrid/blob/master/LICENSE>
- S15. minigrid on PyPI (3.3.0, 2026-12-01, MIT classifier, Python ≥3.11). <https://pypi.org/project/minigrid/>
- S16. Procgen README. <https://github.com/openai/procgen>
- S17. procgen on PyPI (0.10.7, 2022-01-24, wheel list, requirements). <https://pypi.org/project/procgen/>
- S18. Procgen issue #69 "Apple Silicon Support" and PR #107 "Fix building from source on Apple Silicon (arm64) and recent Clang" (both open). <https://github.com/openai/procgen/issues/69>, <https://github.com/openai/procgen/pull/107>
- S19. Crafter README. <https://github.com/danijar/crafter>
- S20. Crafter source, `crafter/env.py` and `setup.py`. <https://github.com/danijar/crafter/blob/main/crafter/env.py>
- S21. crafter on PyPI (1.8.3, 2023-12-13, source package only). <https://pypi.org/project/crafter/>
- S22. Crafter issue #25 "Add support for latest gymnasium" (open). <https://github.com/danijar/crafter/issues/25>
- S23. Matthews et al., "Craftax: A Lightning-Fast Benchmark for Open-Ended Reinforcement Learning", arXiv:2402.16801. <https://arxiv.org/abs/2402.16801>
- S24. craftax on PyPI (1.7.0, 2026-10-27, MIT). <https://pypi.org/project/craftax/>
- S25. JAX installation docs (supported platforms; Mac GPU). <https://docs.jax.dev/en/latest/installation.html>
- S26. Ha & Schmidhuber, "World Models", arXiv:1803.10122. <https://arxiv.org/abs/1803.10122>
- S27. Hafner et al., "Mastering Diverse Domains through World Models" (DreamerV3), arXiv:2301.04104. <https://arxiv.org/abs/2301.04104>
- S28. Micheli et al., "Transformers are Sample-Efficient World Models" (IRIS), arXiv:2209.00588. <https://arxiv.org/abs/2209.00588>
- S29. Alonso et al., "Diffusion for World Modeling: Visual Details Matter in Atari" (DIAMOND), arXiv:2405.12399. <https://arxiv.org/abs/2405.12399>
- S30. Micheli et al., "Efficient World Models with Context-Aware Tokenization" (Δ-IRIS), arXiv:2406.19320. <https://arxiv.org/abs/2406.19320>
- S31. Valevski et al., "Diffusion Models Are Real-Time Game Engines" (GameNGen), arXiv:2408.14837. <https://arxiv.org/abs/2408.14837>
- S32. Bruce et al., "Genie: Generative Interactive Environments", arXiv:2402.15391. <https://arxiv.org/abs/2402.15391>
- S33. tinywmcraft site, benchmark rules and repository (MIT, created 2026-10-13). <https://maharishiva.github.io/tinywmcraft/>, <https://maharishiva.github.io/tinywmcraft/benchmark.html>, <https://github.com/Maharishiva/tinywmcraft>
- S34. tolo-wm repository (MIT, created 2026-12-09). <https://github.com/tolodotone/tolo-wm>
- S35. OCAtari README. <https://github.com/k4ntz/OC_Atari>
- S36. vizdoom on PyPI (1.3.3, 2026-11-22, macOS arm64 wheels). <https://pypi.org/project/vizdoom/>
- S37. pygame-ce on PyPI (2.5.8, 2026-08-09, LGPL, universal2 wheels). <https://pypi.org/project/pygame-ce/>
- S38. GitHub repository metadata (last push, licence, archived flag) via `api.github.com/repos/<owner>/<repo>`, read 2026-12-17, for Gymnasium, ALE, MiniGrid, Procgen, Crafter, Craftax, DreamerV3, DIAMOND, IRIS and OC_Atari.
- S39. Tardy, "WAM-Mini: A Fully Configurable Causal Environment for Training Local World Action Models". <https://christardy.com/wam-mini.pdf>

## Appendix: local smoke test

Environment: fresh virtual environment, Python 3.13.18, arm64, macOS 27.2.1. Packages: gymnasium 1.4.0, Box2D 2.3.10, ale-py 0.12.1, minigrid 3.3.0, crafter 1.8.3, craftax 1.7.0, jax 0.12.1, numpy 2.5.5, pygame-ce 2.5.8. Each environment was stepped with uniformly random actions. Run headless with `SDL_VIDEODRIVER=dummy`.

```text
CartPole-v1: frame (400, 600, 3) uint8, unique colours in last frame=44, 779 steps/s incl. render. action_space=Discrete(2)
   true state via env.unwrapped.state: [-0.0556852  -0.95758877  0.12873237  1.63678945]
CarRacing-v3: frame (400, 600, 3) uint8, unique colours in last frame=459, 105 steps/s incl. render. action_space=Discrete(5)
ALE/Pong-v5: frame (210, 160, 3) uint8, unique colours=5, 3,808 steps/s. Discrete(6) ['NOOP','FIRE','RIGHT','LEFT','RIGHTFIRE','LEFTFIRE'] RAM bytes=(128,)
ALE/Breakout-v5: frame (210, 160, 3) uint8, unique colours=9, 2,555 steps/s. Discrete(4) ['NOOP','FIRE','RIGHT','LEFT']
ALE/Freeway-v5: frame (210, 160, 3) uint8, unique colours=15, 2,050 steps/s. Discrete(3) ['NOOP','UP','DOWN']
MiniGrid-DoorKey-8x8 (full RGB, tile_size=8): frame (64, 64, 3) uint8, unique colours=23, 2,210 steps/s. Discrete(7); agent_pos, agent_dir, grid.encode() (8, 8, 3) available
Crafter: frame (64, 64, 3) uint8, unique colours=74, 190 steps/s. n_actions=17; info keys=['achievements','discount','inventory','player_pos','reward','semantic'], semantic=(64, 64)
Craftax-Classic-Pixels: devices=[CpuDevice(id=0)] frame (63, 63, 3) float32 in [0,1], 49 steps/s (single env, CPU); 870 env-steps/s with 256 envs via jax.vmap
Procgen: pip install failed: "No matching distribution found for procgen"
```

Note: the CarRacing line reports the 600×400 `render()` window, not the 96×96 observation the docs describe ([S4](#sources)).

Recording code is the same shape for every option:

```python
frames, actions = [], []
obs, info = env.reset(seed=0)
for t in range(N):
    a = env.action_space.sample()          # or a scripted / trained policy
    frames.append(obs); actions.append(a)
    obs, reward, terminated, truncated, info = env.step(a)
    if terminated or truncated:
        obs, info = env.reset()
np.savez_compressed("episode.npz", frames=np.stack(frames), actions=np.array(actions))
```
