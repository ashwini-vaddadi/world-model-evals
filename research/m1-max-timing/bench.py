# /// script
# requires-python = ">=3.12"
# dependencies = ["torch"]
# ///
"""Throwaway benchmark: how fast do two tiny world models train on this Mac's GPU (MPS)?

Not project code. Random data, 32-bit floats, 64x64 RGB frames, 4 context frames,
5 Actions.
Run with: uv run bench.py
"""

import json
import math
import platform
import time
import warnings

import torch
import torch.nn as nn
import torch.nn.functional as F

CONTEXT = 4
ACTIONS = 5
SIZE = 64
WARMUP_STEPS = 20
TIMED_STEPS = 300


class ConvPredictor(nn.Module):
    """Oh et al. (2015)-style: encode past frames, mix in the Action multiplicatively, decode the next frame."""

    def __init__(self, hidden=256):
        super().__init__()
        chans = [3 * CONTEXT, 64, 128, 128, 256]
        self.enc = nn.Sequential(*[
            layer
            for c_in, c_out in zip(chans, chans[1:])
            for layer in (nn.Conv2d(c_in, c_out, 4, 2, 1), nn.ReLU())
        ])
        self.to_hidden = nn.Linear(256 * 4 * 4, hidden)
        self.enc_factor = nn.Linear(hidden, hidden, bias=False)
        self.act_factor = nn.Embedding(ACTIONS, hidden)
        self.dec_factor = nn.Linear(hidden, hidden)
        self.from_hidden = nn.Linear(hidden, 256 * 4 * 4)
        rchans = chans[::-1][:-1] + [3]
        dec = []
        for i, (c_in, c_out) in enumerate(zip(rchans, rchans[1:])):
            dec.append(nn.ConvTranspose2d(c_in, c_out, 4, 2, 1))
            if i < len(rchans) - 2:
                dec.append(nn.ReLU())
        self.dec = nn.Sequential(*dec)

    def forward(self, context, action):
        h = self.to_hidden(self.enc(context).flatten(1))
        h = self.dec_factor(self.enc_factor(h) * self.act_factor(action))
        return self.dec(F.relu(self.from_hidden(h)).view(-1, 256, 4, 4))


class AdaGroupNorm(nn.Module):
    def __init__(self, channels, cond_dim):
        super().__init__()
        self.norm = nn.GroupNorm(32, channels, affine=False)
        self.scale_shift = nn.Linear(cond_dim, 2 * channels)

    def forward(self, x, cond):
        scale, shift = self.scale_shift(cond)[:, :, None, None].chunk(2, dim=1)
        return self.norm(x) * (1 + scale) + shift


class ResBlock(nn.Module):
    def __init__(self, c_in, c_out, cond_dim):
        super().__init__()
        self.norm1 = AdaGroupNorm(c_in, cond_dim)
        self.conv1 = nn.Conv2d(c_in, c_out, 3, padding=1)
        self.norm2 = AdaGroupNorm(c_out, cond_dim)
        self.conv2 = nn.Conv2d(c_out, c_out, 3, padding=1)
        self.skip = nn.Conv2d(c_in, c_out, 1) if c_in != c_out else nn.Identity()

    def forward(self, x, cond):
        h = self.conv1(F.silu(self.norm1(x, cond)))
        h = self.conv2(F.silu(self.norm2(h, cond)))
        return h + self.skip(x)


class DiamondUNet(nn.Module):
    """DIAMOND Atari-sized denoiser: channels [64]*4, 2 blocks per level, no attention, EDM preconditioning."""

    def __init__(self, channels=(64, 64, 64, 64), depth=2, cond_dim=256):
        super().__init__()
        self.register_buffer("freqs", torch.randn(cond_dim // 2) * 16)
        self.act_emb = nn.Embedding(ACTIONS, cond_dim // CONTEXT)
        self.cond_mlp = nn.Sequential(nn.Linear(2 * cond_dim, cond_dim), nn.SiLU(), nn.Linear(cond_dim, cond_dim))
        self.conv_in = nn.Conv2d(3 + 3 * CONTEXT, channels[0], 3, padding=1)
        self.down = nn.ModuleList()
        self.downsample = nn.ModuleList()
        skip_chans = []
        c = channels[0]
        for i, ch in enumerate(channels):
            blocks = nn.ModuleList()
            for _ in range(depth):
                blocks.append(ResBlock(c, ch, cond_dim))
                c = ch
                skip_chans.append(c)
            self.down.append(blocks)
            self.downsample.append(nn.Conv2d(c, c, 3, 2, 1) if i < len(channels) - 1 else nn.Identity())
        self.mid = ResBlock(c, c, cond_dim)
        self.up = nn.ModuleList()
        self.upsample = nn.ModuleList()
        for i, ch in reversed(list(enumerate(channels))):
            blocks = nn.ModuleList()
            for _ in range(depth):
                blocks.append(ResBlock(c + skip_chans.pop(), ch, cond_dim))
                c = ch
            self.up.append(blocks)
            self.upsample.append(nn.Upsample(scale_factor=2) if i > 0 else nn.Identity())
        self.norm_out = nn.GroupNorm(32, c)
        self.conv_out = nn.Conv2d(c, 3, 3, padding=1)

    def forward(self, noisy, c_noise, context, actions):
        f = c_noise[:, None] * self.freqs[None] * 2 * math.pi
        cond = torch.cat([f.cos(), f.sin(), self.act_emb(actions).flatten(1)], dim=1)
        cond = self.cond_mlp(cond)
        x = self.conv_in(torch.cat([noisy, context], dim=1))
        skips = []
        for blocks, down in zip(self.down, self.downsample):
            for block in blocks:
                x = block(x, cond)
                skips.append(x)
            x = down(x)
        x = self.mid(x, cond)
        for blocks, up in zip(self.up, self.upsample):
            for block in blocks:
                x = block(torch.cat([x, skips.pop()], dim=1), cond)
            x = up(x)
        return self.conv_out(F.silu(self.norm_out(x)))


SIGMA_DATA = 0.5


def edm_denoise(model, noisy, sigma, context, actions):
    c_skip = SIGMA_DATA**2 / (sigma**2 + SIGMA_DATA**2)
    c_out = sigma * SIGMA_DATA / (sigma**2 + SIGMA_DATA**2).sqrt()
    c_in = 1 / (sigma**2 + SIGMA_DATA**2).sqrt()
    s = lambda t: t[:, None, None, None]
    raw = model(s(c_in) * noisy, sigma.log() / 4, context, actions)
    return raw, s(c_skip), s(c_out)


def conv_step(model, batch):
    context, action, target = batch
    return F.mse_loss(model(context, action[:, -1]), target)


def diamond_step(model, batch):
    context, actions, target = batch
    sigma = (torch.randn(target.shape[0], device=target.device) * 1.2 - 0.4).exp()
    noisy = target + torch.randn_like(target) * sigma[:, None, None, None]
    raw, c_skip, c_out = edm_denoise(model, noisy, sigma, context, actions)
    return F.mse_loss(raw, (target - c_skip * noisy) / c_out)


def random_batch(batch_size, device):
    context = torch.rand(batch_size, 3 * CONTEXT, SIZE, SIZE, device=device) * 2 - 1
    actions = torch.randint(0, ACTIONS, (batch_size, CONTEXT), device=device)
    target = torch.rand(batch_size, 3, SIZE, SIZE, device=device) * 2 - 1
    return context, actions, target


def sync(device):
    if device.type == "mps":
        torch.mps.synchronize()


def time_training(make_model, step_fn, device, batch_size, timed_steps):
    torch.manual_seed(0)
    model = make_model().to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-4)
    batches = [random_batch(batch_size, device) for _ in range(8)]

    def one_step(i):
        loss = step_fn(model, batches[i % len(batches)])
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
        return loss

    for i in range(WARMUP_STEPS):
        one_step(i)
    sync(device)
    start = time.perf_counter()
    for i in range(timed_steps):
        loss = one_step(i)
    loss.item()
    sync(device)
    elapsed = time.perf_counter() - start
    mem = torch.mps.driver_allocated_memory() / 2**30 if device.type == "mps" else None
    return {"steps_per_sec": timed_steps / elapsed, "ms_per_step": 1000 * elapsed / timed_steps, "gpu_mem_gib": mem}


@torch.no_grad()
def time_diamond_sampling(device, batch_size, frames=64, denoise_steps=3):
    """Autoregressive rollout: each new frame takes `denoise_steps` Euler steps (DIAMOND's Atari setting)."""
    torch.manual_seed(0)
    model = DiamondUNet().to(device).eval()
    context, actions, _ = random_batch(batch_size, device)
    sigmas = torch.tensor([5.0, 1.0, 0.2, 0.0][: denoise_steps] + [0.0], device=device)

    def gen_frame(context):
        x = torch.randn(batch_size, 3, SIZE, SIZE, device=device) * sigmas[0]
        for s_now, s_next in zip(sigmas[:-1], sigmas[1:]):
            sigma = s_now.expand(batch_size)
            raw, c_skip, c_out = edm_denoise(model, x, sigma, context, actions)
            denoised = c_skip * x + c_out * raw
            x = x + (x - denoised) / s_now * (s_next - s_now)
        return torch.cat([context[:, 3:], x.clamp(-1, 1)], dim=1)

    for _ in range(4):
        context = gen_frame(context)
    sync(device)
    start = time.perf_counter()
    for _ in range(frames):
        context = gen_frame(context)
    sync(device)
    elapsed = time.perf_counter() - start
    return {"batch": batch_size, "frames_per_sec": batch_size * frames / elapsed}


def main():
    mps = torch.device("mps")
    cpu = torch.device("cpu")
    models = {
        "conv_predictor": (ConvPredictor, conv_step),
        "diamond_unet": (DiamondUNet, diamond_step),
    }
    results = {
        "torch": torch.__version__,
        "macos": platform.mac_ver()[0],
        "params_millions": {name: sum(p.numel() for p in make().parameters()) / 1e6 for name, (make, _) in models.items()},
        "training": [],
        "sampling": [],
    }
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        for name, (make, step) in models.items():
            for batch_size in (32, 64):
                r = time_training(make, step, mps, batch_size, TIMED_STEPS)
                results["training"].append({"model": name, "device": "mps", "batch": batch_size, **r})
                print(results["training"][-1], flush=True)
            r = time_training(make, step, cpu, 32, 20)
            results["training"].append({"model": name, "device": "cpu", "batch": 32, **r})
            print(results["training"][-1], flush=True)
        for batch_size in (1, 16):
            results["sampling"].append(time_diamond_sampling(mps, batch_size))
            print(results["sampling"][-1], flush=True)
    results["warnings"] = sorted({str(w.message) for w in caught})
    with open("results.json", "w") as f:
        json.dump(results, f, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
