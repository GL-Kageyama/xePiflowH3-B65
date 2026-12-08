"""Offline: how much do per-token q/k/v (attention inputs) change between denoising step 0 and step 1? (proxy for step-to-step token reuse)"""
import torch
V0 = 506
print("block | tensor | median rel change per video token | frac tokens with rel change < 5% / 10% / 20%")
for b in (2, 10, 25, 40, 48):
    a = torch.load(f"/data/xepiflow/qkv/s0_b{b}.pt", map_location="cpu"); c = torch.load(f"/data/xepiflow/qkv/s1_b{b}.pt", map_location="cpu")
    for n in "qkv":
        x, y = a[n][0, :, V0:].float(), c[n][0, :, V0:].float()        # [H,N,D]
        d = ((x - y).norm(dim=-1) / x.norm(dim=-1).clamp(min=1e-6))     # [H,N]
        d = d.mean(0)                                                    # per token (mean over heads)
        print(f"{b:5d} | {n} | {d.median():.3f} | {(d<.05).float().mean():.3f} / {(d<.1).float().mean():.3f} / {(d<.2).float().mean():.3f}")
