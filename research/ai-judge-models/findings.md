# Cheap current vision models for the AI judge

Researched 2026-12-30 for [Research cheap current vision models for the AI judge](https://github.com/ashwini-vaddadi/world-model-evals/issues/24). This branch is never merged.

Everything here is **cited** from official model docs, official pricing pages, model cards and papers, as they read on 2026-12-30. Nothing was run. The costs are **worked out** from the published token rules. They are estimates to check with each API's token counter before real use.

## Short answer

Several current API models can judge a pair of 64×64 clips cheaply. **One Evaluation (50 pairs) costs between about half a cent and a few dollars**, depending mostly on the model and on *how the frames are sent*, not on the clip length.

- **Cheapest credible API options, about $0.01–$0.05 per Evaluation:** OpenAI GPT-6 Luna, Anthropic Claude Haiku 5.5, Google Gemini 3.5 Flash-Lite, and Qwen4-35B-A3B on Qwen Cloud (about $0.005–$0.01). All four take **images**. Only Gemini and Qwen also take **video**.
- **Mid-price, stronger models, about $0.15–$0.40 per Evaluation:** GPT-6.1 Terra, GPT-6.2 Sol, Claude Sonnet 5.6, Gemini Helium, Grok 4.7.
- **Local and free:** Qwen4-35B-A3B and Gemma 4 run on Apple Silicon and fit easily in 64 GB, but small open models have the weakest track record as judges.
- **Evidence of agreeing with people:** frontier models (the biggest, priciest ones) rank *video generators* nearly the way humans do. **No published study tests these cheap models on tiny, synthetic game clips.** Cheap models flip their answer when A and B swap places far more often than big ones do. Humans themselves agree only about 67–80% of the time on video pairs. So the project's own 50-pair check against human picks is the real test.

## Words used here

- **Vision-language model (VLM):** an AI model that reads images (and sometimes video) plus text, and answers in text. Also called a multimodal model, or MLLM/LMM in papers.
- **Token:** the unit APIs count and bill. Text is split into tokens of about 4 characters. Images and video frames are also turned into tokens, and each provider has its own rule for how many.
- **Input / output tokens:** what you send (prompt, images) and what the model writes back. Output usually costs 5–10× more per token.
- **Reasoning ("thinking") tokens:** hidden working-out that some models write before answering. It is billed as output, so it can cost more than the answer itself. Most APIs let you turn it down or off.
- **Native video input:** you upload an MP4 file and the API picks frames out of it itself.
- **Image list:** you send the frames yourself as separate images.
- **Contact sheet (grid image):** many small frames pasted into one big image, like a photographer's proof sheet. A 16×16 grid of 64×64 frames is one 1024×1024 image holding all 256 frames of a clip.
- **Frame-rate sampling (fps):** how many frames per second of video the API actually looks at. "1 fps" means one frame per second of playback, and the rest are skipped.
- **Patch / tile:** the small square pieces an API cuts an image into. Each piece costs a fixed number of tokens.
- **Upscaling:** stretching a small image to a bigger size by filling in pixels in between.
- **Batch API:** send many requests together and get answers within hours, usually at 50% off.
- **Position bias:** a judge preferring whichever clip is shown first (or second), regardless of quality.
- **Order-consistency:** the share of pairs where a judge gives the same answer after A and B swap places.
- **Rank correlation (Spearman ρ, Kendall τ):** how closely two rankings of the same things match. 1 means identical order, 0 means unrelated. Papers often report this for whole *video models*, which is easier than agreeing on each *pair*.
- **Per-pair agreement (accuracy):** the share of individual pairs where the judge picked the same answer as the human. This is what the project's 70% check measures.

## How each API takes video or frames

Our numbers: one clip is 256 frames of 64×64 RGB, and one pair is two clips (512 frames).

### Google Gemini

- **Native video: yes.** Upload an MP4 with the Files API (up to 2 GB) or send it inline in requests under about 20–100 MB ([video understanding](https://ai.google.dev/gemini-api/docs/video-understanding)).
- **Sampling:** the default "static" mode takes **1 frame per second**, which "may miss details in videos with rapid motion". You can set `fps` anywhere above 0 and up to 24, and clip to a time range. Gemini Helium defaults to "auto", which sends short videos through static mode ([same page](https://ai.google.dev/gemini-api/docs/video-understanding)).
- **Tokens per frame (Gemini 3 and 4 models):** video frames cost **70 tokens** at low or medium resolution, or **280 at high**. Images cost a fixed **280 / 560 / 1,120** tokens at low / medium / high, and the default is 1,120 ([media resolution](https://ai.google.dev/gemini-api/docs/media-resolution)). The cost is a budget per image or frame, so **a 64×64 image costs the same as a large one**.
- **The docs disagree in places.** The token-counting page still gives the older rule: "Images ≤384 pixels in both dimensions count as 258 tokens", and video ≈ 263 tokens per second ([tokens](https://ai.google.dev/gemini-api/docs/tokens)). The video page says 66 or 258 tokens per frame plus 32 audio tokens per second. The estimates below use the newer media-resolution table. Use `count_tokens` to check before relying on it.
- **Limits:** up to 3,600 images per request ([image understanding](https://ai.google.dev/gemini-api/docs/image-understanding)). Prompts sent with a single video should put the text after the video.
- **What this means for 64×64 clips:** sending 512 separate frames is wasteful (512 × 280 = 143,360 tokens per pair). Two contact sheets cost 2 × 1,120 = 2,240. Native video costs 70 tokens per sampled frame, so for all 256 frames encode the MP4 so that `fps` × duration = 256, for example 24 fps for 10.7 s.

### Gemini Decision 2 (a special Google judging model)

- It is built for "yes/no, choice, and score evaluations across text, images, video". It returns calibrated probabilities for each option and **writes zero output tokens**. Input costs **$0.10 per million tokens** ([pricing](https://ai.google.dev/gemini-api/docs/pricing), [Decisions API](https://ai.google.dev/gemini-api/docs/decisions)).
- It takes two videos in one request, and the docs show a "which clip…" choice question across "Clip A" and "Clip B" ([Decisions API](https://ai.google.dev/gemini-api/docs/decisions)).
- **Catch:** it cannot write the one-sentence reason the judge is meant to give first. It has no Batch API, no caching, and a 262,144-token limit per request ([same page](https://ai.google.dev/gemini-api/docs/decisions)).

### OpenAI

- **Native video: only GPT-6.3 Astra**, the most expensive model, through a `video_read` tool. The model chooses which time ranges, frame rate and frame size to inspect, and you pay for the frames it reads ([video understanding](https://developers.openai.com/api/docs/guides/tools-video-understanding), [pricing](https://platform.openai.com/docs/pricing)).
- **GPT-6 Luna takes images only**: "Video input not supported" ([GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna)). For all cheaper models, send an image list or contact sheets.
- **Token rule for current models:** the image is covered with **32×32-pixel patches**, and **smaller images are never enlarged**. The patch count is multiplied by a model multiplier, which is **1.2** for the GPT-5.x and GPT-6 Astra families ([images and vision](https://platform.openai.com/docs/guides/images-vision)). So a **64×64 frame = 2×2 = 4 patches × 1.2 → 5 tokens**. A 1024×1024 sheet = 1,024 patches → 1,229 tokens.
- That page names `gpt-6-astra` and `gpt-5.6-sol/terra/luna` but does not yet list `gpt-6-luna`, `gpt-6.1-terra` or `gpt-6.2-sol`. The 1.2× patch rule for those is an **assumption** to check in the API's `usage` field.
- **Limits:** up to 1,500 images and 512 MB per request ([images and vision](https://platform.openai.com/docs/guides/images-vision)).
- **What this means for 64×64 clips:** with OpenAI, sending every frame as its own image costs about the same as contact sheets (same pixels → same patches), around 2,500 tokens per pair.

### Anthropic Claude

- **No video input.** "All current models support text and image input, text output" ([models overview](https://docs.anthropic.com/en/docs/about-claude/models/overview)).
- **Token rule:** **28×28-pixel patches**, so tokens = ⌈width/28⌉ × ⌈height/28⌉. Large images are shrunk. Every image is then padded up to a multiple of 28 with empty pixels ([vision](https://docs.anthropic.com/en/docs/build-with-claude/vision), [resize rule](https://platform.claude.com/docs/en/build-with-claude/vision-coordinates)). So a **64×64 frame = 3×3 = 9 tokens**, partly empty padding, and a 1024×1024 sheet = 37×37 = 1,369 tokens.
- **Limits:** 600 images per request, or 100 on 200k-context models. Above 20 images, each image must be at most 3,000 px per side ([vision](https://docs.anthropic.com/en/docs/build-with-claude/vision)).
- **Warning in the docs:** Claude "might hallucinate or make mistakes when interpreting low-quality, rotated, or very small images under 200 pixels" ([vision, Limitations](https://docs.anthropic.com/en/docs/build-with-claude/vision)). That argues for contact sheets, or for enlarging frames ourselves, over sending 64×64 images one by one.

### xAI Grok

- **Images only.** The minimum size is 8 px per side and 512 pixels in total, so 64×64 is accepted. There is no fixed image count limit ([image understanding](https://docs.x.ai/docs/guides/image-understanding)). The current API lists one general model, Grok 4.7, at $2.00 in / $6.00 out ([models](https://docs.x.ai/docs/models)).
- **No official token formula** is on the current docs. The response's `usage` field reports image tokens. The 448×448-tile rule (256 tokens per tile, up to 1,792 per image) that circulates online could not be traced to a current xAI page, so the Grok estimate below is **unverified**.

### Qwen (Alibaba) on Qwen Cloud

- **Native video and image lists both work.** An image list is sent as a `"video"` with an `fps` value that tells the model the time between frames. The default sampling is **2 fps**, settable from 0.1 to 10 ([Qwen Cloud vision guide](https://docs.qwencloud.com/developer-guides/multimodal/vision)).
- **Token rule:** each token covers **32×32 pixels**, plus 2 extra tokens. The minimum is 4×32×32 = 4,096 pixels, which is exactly 64×64, so **our frames are not upscaled**. For video, two frames in a row share tokens: tokens = ⌈frames/2⌉ × (h/32) × (w/32) + 2 ([same guide](https://docs.qwencloud.com/developer-guides/multimodal/vision)). So **one 256-frame clip = 128 × 4 + 2 = 514 tokens**.
- **Limits:** image lists take 4–8,000 images for the Qwen 3.5–4-Max series, but "other models" are limited to 4–80 images. Qwen4-35B-A3B isn't named in that list, so it may need subsampling ([same guide](https://docs.qwencloud.com/developer-guides/multimodal/vision)).

### Open models run locally on the M1 Max

- **Qwen4-35B-A3B** was released 2026-12-04 under Apache-2.0. It takes text, images and video. It has 35B parameters with about 3B active per token, plus about 20B n-gram embedding parameters ([model card](https://huggingface.co/Qwen/Qwen4-35B-A3B)). It runs on Apple Silicon through oMLX (with image input), and 4-bit and GGUF versions exist. Video is sampled at 2 fps, and the image encoder merges 2×2 groups of 16×16 patches ([Hugging Face launch post, written with the Qwen team](https://huggingface.co/blog/qwen4)).
- **Gemma 4** (Google, open weights) comes in E2B, E4B, 12B, 26B A4B and 31B sizes. All sizes take images. It "can process videos as frames", up to **60 seconds at one frame per second**, with per-image token budgets of 70 to 1,120 ([model card](https://ai.google.dev/gemma/docs/core/model_card_4)). Approximate 4-bit memory: **E4B 4.5 GB, 12B 6.7 GB, 26B A4B 14.4 GB, 31B 17.5 GB**, plus the context ([overview](https://ai.google.dev/gemma/docs/core)). All fit in 64 GB.
- The 60-frame limit means a 256-frame clip needs subsampling or contact sheets.
- Speed on this laptop was **not measured**.

## Cost per pair and per Evaluation (worked out)

**Assumptions:** 256 frames per clip, two clips per pair, 300 text tokens of instructions per pair, and 60 output tokens (one-sentence reason + answer). There are no reasoning tokens unless noted, and prices are list prices for standard, non-batch requests. One Evaluation = 50 pairs.

**Formula:** cost = 50 × [(image tokens + 300) × input price + 60 × output price] ÷ 1,000,000.

**Worked example (GPT-6 Luna, every frame sent as an image):**
- Image tokens per pair = 512 frames × 5 = 2,560.
- Input = 50 × (2,560 + 300) = 143,000 tokens × $0.10/M = **$0.0143**.
- Output = 50 × 60 = 3,000 tokens × $0.50/M = **$0.0015**.
- Total ≈ **$0.016**.

**Worked example (Gemini 3.5 Flash-Lite):**
- Native video with all 256 frames: 2 × 256 × 70 = 35,840 tokens per pair.
- Input = 50 × 36,140 = 1,807,000 tokens × $0.30/M = $0.54, plus output 3,000 × $2.50/M = $0.0075. Total ≈ **$0.55**.
- Two contact sheets instead: 2 × 1,120 = 2,240 tokens per pair, about **$0.046**.

| Model (price in / out per 1M tokens) | Input type used | Image tokens per pair | ≈ Cost per 50-pair Evaluation | Local or API | Notes |
| --- | --- | --- | --- | --- | --- |
| Qwen4-35B-A3B on Qwen Cloud ($0.06 / $0.36) | image list as video, all frames | 1,028 | **$0.005** | API | Cheapest. Same weights run locally. May be capped at 80 frames per list. Data goes to Alibaba Cloud. [price](https://docs.qwencloud.com/models/qwen4-35b-a3b) |
| Gemini Decision 2 ($0.10 / no output) | 2 contact sheets | 2,240 | **$0.013** | API | No reason text, no batch. Video with all frames ≈ $0.18. [price](https://ai.google.dev/gemini-api/docs/pricing) |
| GPT-6 Luna ($0.10 / $0.50) | every frame, or 2 sheets | ≈2,500 | **$0.016** | API | Images only. Default reasoning is "medium": +500 reasoning tokens per pair adds $0.0125. [model](https://developers.openai.com/api/docs/models/gpt-6-luna) |
| Claude Haiku 5.5 ($0.10 / $0.50) | 2 contact sheets | 2,738 | **$0.017** | API | Images only. Every frame separately: 4,608 tokens, $0.026, but under 200 px is a documented weak spot. [price](https://docs.anthropic.com/en/docs/about-claude/pricing) |
| Gemini 3.5 Flash-Lite ($0.30 / $2.50) | 2 contact sheets | 2,240 | **$0.046** | API | Native video: all frames ≈ $0.55, every 4th frame ≈ $0.15. [price](https://ai.google.dev/gemini-api/docs/pricing) |
| GPT-6.1 Terra ($1 / $5) | every frame | 2,560 | $0.16 | API | Images only. |
| Gemini Helium ($1.50 / $7.50) | 2 contact sheets | 2,240 | $0.21 | API | Native video, all frames ≈ $2.73. Gemini 3.8 Flash has the same price from 2027-01-01. |
| GPT-6.2 Sol ($2 / $10) | every frame | 2,560 | $0.32 | API | Images only. |
| Claude Sonnet 5.6 ($2 / $10) | 2 contact sheets | 2,738 | $0.33 | API | Images only. |
| Grok 4.7 ($2 / $6) | 2 contact sheets | ≈3,584 (unverified) | ≈$0.41 | API | No official token rule. No video-judge evidence found. |
| GPT-6.3 Astra ($8 / $40) | native video or frames | ≈2,560+ | $1.26 + reasoning (+$1 per 500 reasoning tokens per pair) | API | The only OpenAI model with video input. Top of the Dec 2026 benchmark below. |
| Qwen4-35B-A3B, local | video or image list | n/a | $0 (electricity) | Local (oMLX) | Speed not measured. Weakest published judge evidence for small open models. |
| Gemma 4 12B / 26B A4B, local | contact sheets (60-frame cap) | n/a | $0 | Local | 6.7 / 14.4 GB at 4-bit. No judge evidence found. |

**Things that change these numbers:**

- **Swapping A/B and asking twice** (the usual fix for position bias, see below) **doubles every cost**.
- **Batch API is 50% off** on Gemini, OpenAI and Anthropic ([Gemini](https://ai.google.dev/gemini-api/docs/pricing), [OpenAI Luna](https://developers.openai.com/api/docs/models/gpt-6-luna), [Anthropic](https://docs.anthropic.com/en/docs/about-claude/pricing)). Decision 2 has no batch option.
- **Reasoning tokens** can be the biggest cost on mid and top models. Gemini bills "thinking tokens" as output ([pricing](https://ai.google.dev/gemini-api/docs/pricing)).
- **Price dates:** Gemini 3.8 Flash and 3.6 Flash **double on 2027-01-01** ($0.75 → $1.50 input). Gemini 3.1 Flash-Lite ($0.25) shuts down 2027-05-07. Gemini 2.5 Flash-Lite ($0.10) is only open to accounts that already used Gemini 2.5 ([deprecations](https://ai.google.dev/gemini-api/docs/deprecations)). That is why the table uses 3.5 Flash-Lite as Google's cheap general model.
- Every option is far below the $20/month hosting budget, even at 10 Evaluations a month and double-asking. Only GPT-6.3 Astra with reasoning, or Gemini Helium with full native video, reaches a few dollars per Evaluation.

## Does it agree with people? (published evidence)

### Agreement on whole video models (rankings)

- **Benchmarking Video Reward Models Against Human Preference (Dec 2026)**:
  - Setup: 2,883 blinded side-by-side "battles" with A/B positions randomized. Judge rankings of 50 generators were compared with human Elo leaderboards.
  - Results: **GPT-6.3 Astra ρ = 0.862** and **Gemini 4 Neon ρ = 0.842**, well ahead of the best trained open reward model (ρ ≈ 0.54). Astra and Neon agreed with each other on 84.5% of battles.
  - The judges almost never said "Tie" (0.0–0.3%).
  - All judges struggled to separate the 15 best generators.
  - ([arXiv 2612.24019](https://arxiv.org/abs/2612.24019))
- **RAVEN-Eval (Aug 2026)** asked 13 AI judges to compare video pairs twice, with the order swapped. Agreement with an expert human ranking (rank correlation, text-to-video tasks) and the share of pairs with the same answer after swapping:

  | Judge | Agreement with expert ranking | Same answer after swap |
  | --- | --- | --- |
  | Claude Opus 4.6 | 0.853 | 84.8% |
  | Gemini 3.1 Pro | 0.808 | 68.9% |
  | Gemini 3.1 Flash-Lite | 0.742 | 52.2% |
  | GPT-5.4 Mini | 0.701 | 48.6% |
  | Claude Haiku 4.5 | 0.654 | 40.5% |
  | GPT-5.6 Luna | 0.592 | 20.6% |
  | Qwen3.6-27B (open) | 0.423 | 9.9% |

  **Cheap and small models were last and flipped most often.** The human experts agreed with each other at Krippendorff's α = 0.714 ([arXiv 2608.09111](https://arxiv.org/abs/2608.09111)).
- **World-model benchmarks** report strong ranking agreement with checklist-style AI judges:
  - LongWM-Bench: Gemini 3.1 Pro Kendall τ = 0.911 vs human ranking; the annotators agreed with each other at τ = 0.941 ([arXiv 2611.36088](https://arxiv.org/abs/2611.36088)).
  - WorldExam: ρ = 0.86 over 800 items, judged from 10 frames ([arXiv 2608.02603](https://arxiv.org/abs/2608.02603)).
  - These are realistic-looking video, not tiny synthetic sprites.

### Agreement on single pairs (what our 70% check measures)

- **GenAI-Bench (2024):**
  - Task: four-way labels on short text-to-video pairs (A better, B better, both good, both bad).
  - Results: **GPT-4o matched people 48.5%** and Gemini 1.5 Pro 46.2%, against 25% for random guessing. Older open models were near or below random ([arXiv 2406.04485](https://arxiv.org/abs/2406.04485)).
- **MLLM-as-a-Judge (2024):**
  - Task: image-based pair comparisons.
  - Results: GPT-4V matched people **63.6% with a Tie option and 77.3% without**. Smaller open models showed strong position bias ([arXiv 2402.04788](https://arxiv.org/abs/2402.04788)).
- **VideoAlign (2025):**
  - Task: modern text-to-video pairs.
  - Results: a model trained specially on 182k human labels reached **61% with ties and 74% without** ([arXiv 2501.13918](https://arxiv.org/abs/2501.13918)).
- **Humans also disagree:**
  - WorldJen: 7 annotators on blinded video pairs agreed **66.9%** of the time, and their AI judge still reproduced the human tiers of 6 models ([arXiv 2605.03475](https://arxiv.org/abs/2605.03475)).
  - Text-judge precedent: GPT-4 and humans agreed over 80%, the same as human–human ([arXiv 2306.05685](https://arxiv.org/abs/2306.05685)).
  - So **70% per-pair agreement is near the human–human level** on video, and including "Tie" lowers every number.

### Position bias

- **LLM judges often favour the first answer.** In the original study, even GPT-4 gave the same verdict after a swap only 65% of the time ([arXiv 2306.05685](https://arxiv.org/abs/2306.05685)).
- **The standard fix is to ask twice with A and B swapped**, and count disagreement as a Tie. RAVEN-Eval and GenArena both do this ([arXiv 2608.09111](https://arxiv.org/abs/2608.09111), [arXiv 2602.06013](https://arxiv.org/abs/2602.06013)).
- The project already randomizes left/right, which hides bias in the average but not on single pairs.

### Known weaknesses on low-resolution and synthetic content

- **Simple shapes trip up VLMs.** On "BlindTest" (do two circles overlap, how many times do lines cross), four frontier VLMs averaged **58% accuracy**. They failed most "when geometric primitives overlap or are close" ([arXiv 2407.06581](https://arxiv.org/abs/2407.06581)). Our game is exactly this: a player, ball and coin touching.
- **Game world models specifically (Upshot, Dec 2026):**
  - Claude Fable 5.1 read Street Fighter and Pong game videos correctly.
  - But a pass/fail verdict "carries no size": it passed strikes that did a fifth of the real damage as often as ones that did four fifths.
  - The open Qwen3.6-27B reported health drops in 16 of 23 game videos that had none.
  - ([arXiv 2612.09260](https://arxiv.org/abs/2612.09260))
- **Small images:**
  - Anthropic's docs flag mistakes on images under 200 px ([vision](https://docs.anthropic.com/en/docs/build-with-claude/vision)).
  - Gemini's default 1 fps sampling "may miss details" in fast motion ([video understanding](https://ai.google.dev/gemini-api/docs/video-understanding)).
  - WorldJen notes that VQA benchmarks relying on "low-resolution auditors" miss temporal failures ([arXiv 2605.03475](https://arxiv.org/abs/2605.03475)).
- **No published study evaluates any of these models on 64×64, 256-frame synthetic clips.** All the evidence above is on larger, realistic videos or on still images.

## What this means for the decision

This lays out the options. The choice is made later with the human.

1. **Cost is not the deciding factor.** Every cheap option is under $0.05 per Evaluation, even doubled for swapping. The mid-tier models are under $0.50. Money only matters for GPT-6.3 Astra with reasoning, or full-frame native video on pricier Gemini models.
2. **How frames are sent matters as much as which model:**
   - **Contact sheets** (two images per pair) are cheap on every API. They give the model the whole clip at once and avoid each API's small-image weak spots. They lose the sense of motion timing unless frames are labelled in order.
   - **An image list of every frame** is cheap on OpenAI, Claude and Qwen, but very expensive on Gemini, which charges per image.
   - **Native video** keeps timing. It is available on Gemini, Qwen and GPT-6.3 Astra, and costs scale with frames sampled. Gemini's default 1 fps would skip most of a 256-frame clip unless `fps` is raised.
3. **Option groups:**
   - **(a) Cheapest API judges:** GPT-6 Luna, Claude Haiku 5.5, Gemini 3.5 Flash-Lite, Qwen4-35B-A3B on Qwen Cloud. Pennies per Evaluation, but the published evidence says small models flip on A/B swaps most often.
   - **(b) Mid-tier models:** Gemini Helium, GPT-6.1 Terra or 6.2 Sol, Claude Sonnet 5.6. Tens of cents per Evaluation, with better records in the 2026 studies.
   - **(c) Gemini Decision 2:** very cheap, with calibrated A/B/Tie probabilities, but no one-sentence reason, which conflicts with the planned "reason first" answer.
   - **(d) Local open models:** Qwen4-35B-A3B or Gemma 4. Free and private, but untested as judges at this size, speed unmeasured, and the weakest published results.
4. **The 70% threshold sits close to how often humans agree with each other on video pairs** (about 67–80% in the studies above). Including "Tie" makes agreement harder for everyone.
5. **Whichever model is chosen, the project's own 50-pair human check is the only real evidence** for 64×64 synthetic game clips. Asking each pair twice with A and B swapped is a cheap way to catch position bias.
6. **Token counts above come from docs that sometimes disagree** (Gemini's two image rules, OpenAI's table lagging its newest model names, xAI giving no formula). One real call per candidate, reading the `usage` field, would confirm them.
