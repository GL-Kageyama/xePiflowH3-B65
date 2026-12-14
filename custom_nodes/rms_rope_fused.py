"""Fused per-head RMSNorm + partial split-half RoPE for q and k, in place (replaces comfy_kitchen eager rms_rope_split_half_,
which runs ~10 kernels incl. a cat and writes ~220 MB intermediates per call). Pure elementwise Triton, no tl.dot."""
import os, torch, triton, triton.language as tl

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

@triton.jit
def _k2(X, FR, W, S, H, eps, sx, sh, D: tl.constexpr, ROT: tl.constexpr, HP: tl.constexpr, BR: tl.constexpr, HG: tl.constexpr):
    """same math as _k, but one program = one token x HG heads: freq/weight loads shared across the heads, HG rows per program (the 1-row-per-program version ran at ~60 GB/s)"""
    s = tl.program_id(0); hs = tl.program_id(1) * HG + tl.arange(0, HG)
    base = X + s * sx + hs[:, None] * sh
    d = tl.arange(0, D)
    x = tl.load(base + d[None, :]).to(tl.float32)
    r = tl.rsqrt(tl.sum(x * x, 1) / D + eps)[:, None]
    half: tl.constexpr = ROT // 2
    h = tl.arange(0, HP); hm = (h < half)[None, :]
    a = tl.load(base + h[None, :], mask=hm, other=0.).to(tl.float32)
    b = tl.load(base + half + h[None, :], mask=hm, other=0.).to(tl.float32)
    wa = tl.load(W + h, mask=h < half, other=0.).to(tl.float32)[None, :]; wb = tl.load(W + half + h, mask=h < half, other=0.).to(tl.float32)[None, :]
    a = (a * r * wa).to(tl.bfloat16).to(tl.float32); b = (b * r * wb).to(tl.bfloat16).to(tl.float32)
    f = FR + s * (half * 4) + h * 4
    f00 = tl.load(f, mask=h < half, other=0.)[None, :]; f01 = tl.load(f + 1, mask=h < half, other=0.)[None, :]
    f10 = tl.load(f + 2, mask=h < half, other=0.)[None, :]; f11 = tl.load(f + 3, mask=h < half, other=0.)[None, :]
    tl.store(base + h[None, :], (a * f00 + b * f01).to(tl.bfloat16), mask=hm)
    tl.store(base + half + h[None, :], (b * f11 + a * f10).to(tl.bfloat16), mask=hm)
    if ROT < D:
        rest = ROT + tl.arange(0, BR); m = (rest < D)[None, :]
        v = tl.load(base + rest[None, :], mask=m, other=0.).to(tl.float32)
        wv = tl.load(W + rest, mask=rest < D, other=0.).to(tl.float32)[None, :]
        tl.store(base + rest[None, :], (v * r * wv).to(tl.bfloat16), mask=m)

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
        HG = int(os.environ.get("RMS_ROPE_HG", 8))
        if HG and H % HG == 0 and (HG & (HG - 1)) == 0: _k2[(S, H // HG)](x, f, w, S, H, epsilon, x.stride(1), x.stride(2), D=D, ROT=rot, HP=triton.next_power_of_2(rot // 2), BR=BR, HG=HG)
        else: _k[(S * H,)](x, f, w, S, H, epsilon, x.stride(1), x.stride(2), D=D, ROT=rot, HP=triton.next_power_of_2(rot // 2), BR=BR)
    return q, k

# ---- interleaved-pair variant: replaces comfy_kitchen eager rms_rope1 (RMSNorm -> apply_rope1) used by the Lumina-type decoder (GQA: q and k handled one by one), out of place
@triton.jit
def _k1(X, O, FR, W, S, H, eps, sx, sh, ox, oh, D: tl.constexpr):
    s = tl.program_id(0); hs = tl.program_id(1) * 8 + tl.arange(0, 8)
    base = X + s * sx + hs[:, None] * sh; ob = O + s * ox + hs[:, None] * oh
    d = tl.arange(0, D)
    x = tl.load(base + d[None, :]).to(tl.float32)
    r = tl.rsqrt(tl.sum(x * x, 1) / D + eps)[:, None]
    i = tl.arange(0, D // 2)
    x0 = tl.load(base + 2 * i[None, :]).to(tl.float32); x1 = tl.load(base + 2 * i[None, :] + 1).to(tl.float32)
    w0 = tl.load(W + 2 * i).to(tl.float32)[None, :]; w1 = tl.load(W + 2 * i + 1).to(tl.float32)[None, :]
    n0 = (x0 * r * w0).to(tl.bfloat16).to(tl.float32); n1 = (x1 * r * w1).to(tl.bfloat16).to(tl.float32)   # eager rounds the norm output to bf16
    f = FR + s * (D // 2 * 4) + i * 4        # [i][a][c]: out[2i+a] = f[i,a,0]*n0 + f[i,a,1]*n1
    f00 = tl.load(f)[None, :]; f01 = tl.load(f + 1)[None, :]; f10 = tl.load(f + 2)[None, :]; f11 = tl.load(f + 3)[None, :]
    tl.store(ob + 2 * i[None, :], (f00 * n0 + f01 * n1).to(tl.bfloat16))
    tl.store(ob + 2 * i[None, :] + 1, (f10 * n0 + f11 * n1).to(tl.bfloat16))

def rms_rope1(x, freqs, w, epsilon=1e-6):
    """x [1,S,H,D] bf16 (head dim contiguous, any row/head strides), freqs [..,S|1,D/2,2,2]-like (see _prep with rot=D). Returns a new contiguous tensor. Caller guarantees H % 8 == 0."""
    B, S, H, D = x.shape; assert B == 1 and H % 8 == 0 and x.stride(3) == 1
    f = _prep(freqs, S, D); out = torch.empty((B, S, H, D), dtype=x.dtype, device=x.device)
    _k1[(S, H // 8)](x, out, f, w, S, H, epsilon, x.stride(1), x.stride(2), out.stride(1), out.stride(2), D=D)
    return out
