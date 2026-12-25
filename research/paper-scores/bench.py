"""Throwaway timing + sample-size check for FID, FVD, LPIPS (and lighter scores) on 64x64 clips.

Run from a scratch uv env outside the repo, e.g.:
    uv venv --python 3.12 && uv pip install torch torchvision "torchmetrics[image]" torch-fidelity \
        lpips pytorch-fid scipy numpy
    curl -L https://github.com/npurson/fid-metrics/releases/download/v1.0/i3d_torchscript.pt -o i3d_torchscript.pt
    python bench.py timing   # throughput of each scorer on MPS and CPU, random frames
    python bench.py samples  # how the numbers move with 4..100 Samples, on toy game frames

Writes results-<part>.json next to this file.
"""

import json
import os
import platform
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import scipy.linalg
import torch
import torch.nn.functional as F

warnings.filterwarnings("ignore")
HERE = Path(__file__).parent
I3D_PATH = os.environ.get("I3D_PATH", "i3d_torchscript.pt")
FRAMES = 256
CLIP = 16
SIZE = 64


def sync(device):
    if device == "mps":
        torch.mps.synchronize()


def legacy_load(fn):
    # The lpips weight files are in the pre-2020 pickle format that PyTorch >= 2.6 refuses by default.
    os.environ["TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD"] = "1"
    try:
        return fn()
    finally:
        del os.environ["TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD"]


def inception(device):
    from pytorch_fid.inception import InceptionV3

    return InceptionV3([InceptionV3.BLOCK_INDEX_BY_DIM[2048]], resize_input=True).eval().to(device)


def i3d(device):
    import torch.jit._serialization as ts  # torch.jit.load is no longer exported in PyTorch 2.16

    return ts.load(I3D_PATH, map_location="cpu").eval().to(device)


def lpips_alex(device):
    import lpips

    return legacy_load(lambda: lpips.LPIPS(net="alex", verbose=False)).eval().to(device)


@torch.no_grad()
def inception_feats(model, frames, device, bs=200):
    """frames: uint8 numpy (N, 64, 64, 3) -> float64 numpy (N, 2048)."""
    out = []
    for i in range(0, len(frames), bs):
        x = torch.from_numpy(frames[i : i + bs]).to(device).permute(0, 3, 1, 2).float() / 255
        out.append(model(x)[0].squeeze(-1).squeeze(-1).cpu())
    return torch.cat(out).double().numpy()


@torch.no_grad()
def i3d_feats(model, clips, device, bs=16):
    """clips: uint8 numpy (N, 16, 64, 64, 3) -> float64 numpy (N, 400). The model resizes to 224 itself."""
    out = []
    for i in range(0, len(clips), bs):
        x = torch.from_numpy(clips[i : i + bs]).to(device).permute(0, 4, 1, 2, 3).contiguous().float() / 127.5 - 1
        out.append(model(x, rescale=False, resize=True, return_features=True).cpu())
    return torch.cat(out).double().numpy()


def frechet(a, b):
    mu1, mu2 = a.mean(0), b.mean(0)
    s1, s2 = np.cov(a, rowvar=False), np.cov(b, rowvar=False)
    covmean = scipy.linalg.sqrtm(s1 @ s2)  # SciPy 1.18 removed `disp=`, which pytorch-fid and clean-fid still pass
    return float(np.real(((mu1 - mu2) ** 2).sum() + np.trace(s1 + s2 - 2 * covmean)))


def kid(a, b, subsets=50, subset_size=1000, seed=0):
    """Kernel distance (KID/KVD): unbiased MMD^2 with the cubic polynomial kernel, averaged over subsets."""
    rng = np.random.default_rng(seed)
    d = a.shape[1]
    m = min(subset_size, len(a), len(b))
    vals = []
    for _ in range(subsets):
        x = a[rng.choice(len(a), m, replace=False)]
        y = b[rng.choice(len(b), m, replace=False)]
        kxx, kyy, kxy = ((x @ x.T) / d + 1) ** 3, ((y @ y.T) / d + 1) ** 3, ((x @ y.T) / d + 1) ** 3
        vals.append(
            (kxx.sum() - np.trace(kxx)) / (m * (m - 1))
            + (kyy.sum() - np.trace(kyy)) / (m * (m - 1))
            - 2 * kxy.mean()
        )
    return float(np.mean(vals))


def rate(fn, n_items, device, repeats=3):
    fn()  # warm-up
    sync(device)
    best = float("inf")
    for _ in range(repeats):
        t = time.perf_counter()
        fn()
        sync(device)
        best = min(best, time.perf_counter() - t)
    return n_items / best


def part_timing():
    rng = np.random.default_rng(0)
    frames = rng.integers(0, 256, (800, SIZE, SIZE, 3), dtype=np.uint8)
    clips = rng.integers(0, 256, (64, CLIP, SIZE, SIZE, 3), dtype=np.uint8)
    pairs = torch.rand(2, 512, 3, SIZE, SIZE) * 2 - 1
    r = {}

    for dev in ["mps", "cpu"]:
        m = inception(dev)
        n = 800 if dev == "mps" else 200
        r[f"inception_frames_per_s_{dev}"] = rate(lambda: inception_feats(m, frames[:n], dev), n, dev)

        m = i3d(dev)
        n = 64 if dev == "mps" else 16
        r[f"i3d_clips_per_s_{dev}"] = rate(lambda: i3d_feats(m, clips[:n], dev), n, dev)

        m = lpips_alex(dev)
        a, b = pairs[0].to(dev), pairs[1].to(dev)

        def run_lpips():
            with torch.no_grad():
                for i in range(0, 512, 256):
                    m(a[i : i + 256], b[i : i + 256])

        r[f"lpips_alex_pairs_per_s_{dev}"] = rate(run_lpips, 512, dev)

        from torchmetrics.functional.image import peak_signal_noise_ratio, structural_similarity_index_measure

        def run_cheap():
            x, y = (a + 1) / 2, (b + 1) / 2
            structural_similarity_index_measure(x, y, data_range=1.0, reduction="none")
            peak_signal_noise_ratio(x, y, data_range=1.0, reduction="none", dim=(1, 2, 3))
            ((x - y) ** 2).mean(dim=(1, 2, 3))

        r[f"ssim_psnr_mse_pairs_per_s_{dev}"] = rate(run_cheap, 512, dev)

    a = rng.standard_normal((25_600, 2048))
    b = rng.standard_normal((25_600, 2048))
    t = time.perf_counter()
    frechet(a, b)
    r["frechet_2048d_seconds_cpu"] = time.perf_counter() - t
    t = time.perf_counter()
    kid(a, b)
    r["kid_2048d_50x1000_seconds_cpu"] = time.perf_counter() - t

    from torchmetrics.image.fid import FrechetInceptionDistance

    try:
        fid = FrechetInceptionDistance(feature=2048).to("mps")
        fid.update(torch.from_numpy(frames[:16]).permute(0, 3, 1, 2).to("mps"), real=True)
        r["torchmetrics_fid_on_mps"] = "ok"
    except Exception as e:  # noqa: BLE001
        r["torchmetrics_fid_on_mps"] = f"{type(e).__name__}: {str(e).splitlines()[0][:160]}"
    return r


def toy_episodes(n, seed):
    """Stand-in for the real game: plain background, player square, bouncing ball, respawning coin."""
    rng = np.random.default_rng(seed)
    out = np.empty((n, FRAMES, SIZE, SIZE, 3), dtype=np.uint8)
    bg = np.array([24, 28, 40], np.uint8)
    for e in range(n):
        p = rng.integers(4, 54, 2).astype(float)
        b = rng.integers(4, 56, 2).astype(float)
        v = rng.choice([-2.0, -1.5, 1.5, 2.0], 2)
        c = rng.integers(4, 56, 2)
        for t in range(FRAMES):
            p = np.clip(p + rng.choice([-2, 0, 2], 2), 0, 58)
            b += v
            for k in range(2):
                if b[k] < 0 or b[k] > 60:
                    v[k] = -v[k]
                    b[k] = np.clip(b[k], 0, 60)
            if np.abs(p - c).max() < 5 or rng.random() < 0.02:
                c = rng.integers(4, 56, 2)
            f = np.broadcast_to(bg, (SIZE, SIZE, 3)).copy()
            f[c[0] : c[0] + 4, c[1] : c[1] + 4] = (250, 210, 40)
            f[int(b[0]) : int(b[0]) + 4, int(b[1]) : int(b[1]) + 4] = (240, 80, 80)
            f[int(p[0]) : int(p[0]) + 6, int(p[1]) : int(p[1]) + 6] = (90, 200, 250)
            out[e, t] = f
    return out


def blurred(eps, sigma=1.0):
    """A stand-in for a blurry model: the same episodes with a Gaussian blur."""
    x = torch.from_numpy(eps.reshape(-1, SIZE, SIZE, 3)).permute(0, 3, 1, 2).float()
    k = torch.exp(-(torch.arange(-3, 4).float() ** 2) / (2 * sigma**2))
    k = (k / k.sum()).view(1, 1, 1, -1).repeat(3, 1, 1, 1)
    x = F.conv2d(F.pad(x, (3, 3, 0, 0), mode="replicate"), k, groups=3)
    x = F.conv2d(F.pad(x, (0, 0, 3, 3), mode="replicate"), k.transpose(2, 3), groups=3)
    return x.round().clamp(0, 255).byte().permute(0, 2, 3, 1).numpy().reshape(eps.shape)


def shuffled(eps, seed=0):
    """A stand-in for wrong motion: the same frames, in random order inside every 16-frame clip."""
    rng = np.random.default_rng(seed)
    out = eps.copy()
    for e in range(len(out)):
        for s in range(0, FRAMES, CLIP):
            out[e, s : s + CLIP] = eps[e, s + rng.permutation(CLIP)]
    return out


def part_samples():
    dev = "mps"
    inc, vid = inception(dev), i3d(dev)
    pool = 200
    t0 = time.perf_counter()
    real = toy_episodes(pool, seed=1)
    fake = blurred(real[100:])
    shuf = shuffled(real[100:])
    gen_s = time.perf_counter() - t0
    rng = np.random.default_rng(0)

    def feats(eps):
        t = time.perf_counter()
        fi = inception_feats(inc, eps.reshape(-1, SIZE, SIZE, 3), dev).reshape(len(eps), FRAMES, -1)
        fv = i3d_feats(vid, eps.reshape(len(eps) * FRAMES // CLIP, CLIP, SIZE, SIZE, 3), dev)
        return fi, fv.reshape(len(eps), FRAMES // CLIP, -1), time.perf_counter() - t

    real_i, real_v, t_real = feats(real)
    fake_i, fake_v, t_fake = feats(fake)
    shuf_i, shuf_v, _ = feats(shuf)
    r = {"toy_generation_seconds": gen_s, "feature_seconds_200_real_episodes": t_real,
         "feature_seconds_100_fake_episodes": t_fake, "by_samples": {}}

    x = torch.from_numpy(real[100:]).float().div(255).flatten(0, 1).permute(0, 3, 1, 2)
    y = torch.from_numpy(fake).float().div(255).flatten(0, 1).permute(0, 3, 1, 2)
    lp = lpips_alex(dev)
    from torchmetrics.functional.image import peak_signal_noise_ratio, structural_similarity_index_measure

    with torch.no_grad():
        per_frame = {"lpips": [], "ssim": [], "psnr": [], "mse": []}
        for i in range(0, len(x), 512):
            a, b = x[i : i + 512].to(dev), y[i : i + 512].to(dev)
            per_frame["lpips"].append(lp(a * 2 - 1, b * 2 - 1).flatten().cpu())
            per_frame["ssim"].append(structural_similarity_index_measure(a, b, data_range=1.0, reduction="none").cpu())
            per_frame["psnr"].append(
                peak_signal_noise_ratio(a, b, data_range=1.0, reduction="none", dim=(1, 2, 3)).cpu()
            )
            per_frame["mse"].append(((a - b) ** 2).mean(dim=(1, 2, 3)).cpu())
    per_sample = {k: torch.cat(v).view(100, FRAMES).mean(1).numpy() for k, v in per_frame.items()}

    for n in [4, 16, 64, 100]:
        row = {}
        for name, (ai, av, bi, bv) in {
            "real_vs_real": (real_i[:n], real_v[:n], real_i[100 : 100 + n], real_v[100 : 100 + n]),
            "real_vs_blurred": (real_i[:n], real_v[:n], fake_i[:n], fake_v[:n]),
            "real_vs_shuffled_order": (real_i[:n], real_v[:n], shuf_i[:n], shuf_v[:n]),
        }.items():
            fa, fb = ai.reshape(-1, ai.shape[-1]), bi.reshape(-1, bi.shape[-1])
            va, vb = av.reshape(-1, av.shape[-1]), bv.reshape(-1, bv.shape[-1])
            row[name] = {
                "fid": frechet(fa, fb),
                "kid": kid(fa, fb),
                "fvd": frechet(va, vb),
                "kvd": kid(va, vb, subset_size=min(1000, len(va))),
            }
        boots = rng.integers(0, 100, (200, n))
        row["paired_real_vs_blurred_mean_and_spread"] = {
            k: {"mean": float(v[:n].mean()), "spread_sd": float(v[boots].mean(1).std())} for k, v in per_sample.items()
        }
        r["by_samples"][n] = row
        print(n, json.dumps(row, indent=1), flush=True)
    return r


if __name__ == "__main__":
    part = sys.argv[1]
    meta = {
        "machine": platform.machine(),
        "macos": platform.mac_ver()[0],
        "python": platform.python_version(),
        "torch": torch.__version__,
    }
    res = {"meta": meta, **(part_timing() if part == "timing" else part_samples())}
    (HERE / f"results-{part}.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))
