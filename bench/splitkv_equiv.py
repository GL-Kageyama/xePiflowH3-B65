"""CPU-only math check for Split-KV: partial attention over S KV-splits with (m, l, O) statistics, merged with the online-softmax rule, equals full softmax attention.
Also checks the quantisation-scale consistency: per-split P quantised against the split-local max, rescaled at merge by exp(m_i - m_new) (what the hi/lo INT8-PV kernel would do), error stays at the single-pass level."""
import torch
torch.manual_seed(0)
Lq, Lk, D = 64, 4096, 128
q = torch.randn(Lq, D, dtype=torch.float64); k = torch.randn(Lk, D, dtype=torch.float64); v = torch.randn(Lk, D, dtype=torch.float64)
sc = D ** -0.5; s = (q @ k.T) * sc
ref = torch.softmax(s, -1) @ v
def split(nsplit, qbits=None):
    parts = []
    for ks in torch.arange(Lk).chunk(nsplit):
        si = s[:, ks]; m = si.max(-1, keepdim=True).values; p = torch.exp(si - m)
        if qbits:   # p in [0,1] quantised to qbits against the split-local max (dithered rounding); l and O use the quantised p consistently
            sc_ = 2 ** qbits - 1; p = torch.floor(p * sc_ + torch.rand_like(p)) / sc_
        parts.append((m, p.sum(-1, keepdim=True), p @ v[ks]))
    m = torch.stack([x[0] for x in parts]).max(0).values
    l = sum(x[1] * torch.exp(x[0] - m) for x in parts); o = sum(x[2] * torch.exp(x[0] - m) for x in parts)
    return o / l
for n in (1, 2, 3, 4, 8):
    e = ((split(n) - ref).norm() / ref.norm()).item(); print(f"splits={n}: fp64 merge relL2 vs full softmax {e:.2e}")
for qb in (8, 12):
    for n in (1, 4):
        print(f"P {qb}-bit, splits={n}: relL2 {((split(n, qb) - ref).norm() / ref.norm()).item():.2e}")
