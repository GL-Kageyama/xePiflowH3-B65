"""Fused per-head RMSNorm + partial split-half RoPE for q and k, in place (replaces comfy_kitchen eager rms_rope_split_half_,
which runs ~10 kernels incl. a cat and writes ~220 MB intermediates per call). Pure elementwise Triton, no tl.dot."""
import torch, triton, triton.language as tl

@triton.jit
def _k(X, FR, W, S, H, eps, sx, sh, D: tl.constexpr, ROT: tl.constexpr, HP: tl.constexpr, BR: tl.constexpr):
    row = tl.program_id(0)                      # one (token, head) row
    s = row // H
    base = X + s * sx + (row % H) * sh
    d = tl.arange(0, D)
    x = tl.load(base + d).to(tl.float32)
    r = tl.rsqrt(tl.sum(x * x, 0) / D + eps)
    half: tl.constexpr = ROT // 2
    h = tl.arange(0, HP); hm = h < half
    a = tl.load(base + h, mask=hm, other=0.).to(tl.float32)
    b = tl.load(base + half + h, mask=hm, other=0.).to(tl.float32)
    wa = tl.load(W + h, mask=hm, other=0.).to(tl.float32); wb = tl.load(W + half + h, mask=hm, other=0.).to(tl.float32)
    a = (a * r * wa).to(tl.bfloat16).to(tl.float32); b = (b * r * wb).to(tl.bfloat16).to(tl.float32)  # eager rounds norm out to bf16
    f = FR + s * (half * 4) + h * 4
    f00 = tl.load(f, mask=hm, other=0.); f01 = tl.load(f + 1, mask=hm, other=0.)
    f10 = tl.load(f + 2, mask=hm, other=0.); f11 = tl.load(f + 3, mask=hm, other=0.)
    tl.store(base + h, (a * f00 + b * f01).to(tl.bfloat16), mask=hm)
    tl.store(base + half + h, (b * f11 + a * f10).to(tl.bfloat16), mask=hm)
    if ROT < D:
        rest = ROT + tl.arange(0, BR); m = rest < D
        v = tl.load(base + rest, mask=m, other=0.).to(tl.float32)
        wv = tl.load(W + rest, mask=m, other=0.).to(tl.float32)
        tl.store(base + rest, (v * r * wv).to(tl.bfloat16), mask=m)

def _prep(fr, S, rot):
    f = fr
    if f.ndim == 2: f = f.unsqueeze(0)
    f = f.reshape(-1, rot // 2, 2, 2)
    assert f.shape[0] in (1, S), f.shape
    if f.shape[0] == 1: f = f.expand(S, -1, -1, -1)
    return f.to(torch.float32).contiguous().reshape(S, rot // 2 * 4)

def rms_rope_split_half_(q, k, freqs, qw, kw, epsilon=1e-6, rot_dim=0):
    for x, w in ((q, qw), (k, kw)):
        _, S, H, D = x.shape
        rot = rot_dim or D
        f = _prep(freqs, S, rot)
        BR = triton.next_power_of_2(max(D - rot, 1))
        assert x.stride(3) == 1
        _k[(S * H,)](x, f, w, S, H, epsilon, x.stride(1), x.stride(2), D=D, ROT=rot, HP=triton.next_power_of_2(rot // 2), BR=BR)
    return q, k
