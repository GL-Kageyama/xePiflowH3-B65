"""F1: RMSNorm + modulate (per-segment scale/shift) + ConvRot Hadamard (256-groups) + int8 row quantisation in two kernel launches
(pass 1 computes the rotated activations and the row max, pass 2 quantises), replacing norm, mul_, add_, mm, _quant_rows (~10 full passes over [M,K]).
Rounding points follow the reference exactly: bf16 after the norm, after (1+scale) multiply, after the shift add, after the rotation."""
import torch, triton, triton.language as tl

@triton.jit
def _f1_rot(x_ptr, w_ptr, sc_ptr, sh_ptr, seg_ptr, h_ptr, rot_ptr, rmax_ptr, M, K, eps,
            BM: tl.constexpr, BK: tl.constexpr, DOT: tl.constexpr = True, MOD: tl.constexpr = True, PASS1: tl.constexpr = True):
    pid = tl.program_id(0); rows = pid * BM + tl.arange(0, BM); rm = rows < M
    cols = tl.arange(0, BK)
    acc = tl.zeros([BM], dtype=tl.float32)
    if PASS1:
      for k0 in range(0, K, BK):
        x = tl.load(x_ptr + rows[:, None] * K + (k0 + cols)[None, :], mask=rm[:, None], other=0.).to(tl.float32)
        acc += tl.sum(x * x, axis=1)
    rstd = tl.rsqrt(acc / K + eps)
    seg = tl.load(seg_ptr + rows, mask=rm, other=0)
    hk = tl.arange(0, BK)
    rmax = tl.zeros([BM], dtype=tl.float32)
    for k0 in range(0, K, BK):
        x = tl.load(x_ptr + rows[:, None] * K + (k0 + cols)[None, :], mask=rm[:, None], other=0.).to(tl.float32)
        w = tl.load(w_ptr + k0 + cols).to(tl.float32)
        n = (x * rstd[:, None] * w[None, :]).to(tl.bfloat16)
        if MOD:
            sc = tl.load(sc_ptr + seg[:, None] * K + (k0 + cols)[None, :], mask=rm[:, None], other=0.)
            sh = tl.load(sh_ptr + seg[:, None] * K + (k0 + cols)[None, :], mask=rm[:, None], other=0.)
            m1 = (n.to(tl.float32) * (1.0 + sc.to(tl.float32))).to(tl.bfloat16)
            m2 = (m1.to(tl.float32) + sh.to(tl.float32)).to(tl.bfloat16)
        else:
            m2 = n
        if DOT:
            hm = tl.load(h_ptr + hk[:, None] * BK + hk[None, :])                    # [BK,BK] normalised Hadamard, bf16
            r = tl.dot(m2, hm).to(tl.bfloat16)
        else:
            r = m2
        rmax = tl.maximum(rmax, tl.max(tl.abs(r.to(tl.float32)), axis=1))
        tl.store(rot_ptr + rows[:, None] * K + (k0 + cols)[None, :], r, mask=rm[:, None])
    tl.store(rmax_ptr + rows, rmax, mask=rm)

@triton.jit
def _f1_quant(rot_ptr, rmax_ptr, q_ptr, s_ptr, M, K, BK: tl.constexpr):
    row = tl.program_id(0)
    mx = tl.load(rmax_ptr + row)
    s = tl.maximum(mx, 1e-8) / 127.0
    for k0 in range(0, K, BK):
        c = k0 + tl.arange(0, BK)
        r = tl.load(rot_ptr + row * K + c).to(tl.float32)
        q = tl.extra.intel.libdevice.rint(r / s) if False else tl.floor(r / s + 0.5)
        tl.store(q_ptr + row * K + c, tl.minimum(tl.maximum(q, -127.), 127.).to(tl.int8))
    tl.store(s_ptr + row, s)

def f1_norm_mod_rot_quant(x, norm_w, scale_rows, shift_rows, seg_ids, hmat, eps=1e-6, BM=16):
    """x [M,K] bf16; norm_w [K]; scale_rows/shift_rows [S,K] bf16; seg_ids [M] int32; hmat [256,256] bf16 -> (q int8 [M,K], row_scale fp32 [M])"""
    M, K = x.shape; assert K % 256 == 0
    rot = torch.empty_like(x); rmax = torch.empty(M, dtype=torch.float32, device=x.device)
    q = torch.empty((M, K), dtype=torch.int8, device=x.device); s = torch.empty(M, dtype=torch.float32, device=x.device)
    _f1_rot[((M + BM - 1) // BM,)](x, norm_w, scale_rows, shift_rows, seg_ids, hmat, rot, rmax, M, K, eps, BM=BM, BK=256)
    _f1_quant[(M,)](rot, rmax, q, s, M, K, BK=1024 if K % 1024 == 0 else 256)
    return q, s
