"""CPU ONLY. Adaptive keep: top-p on the selector's block mass (keep the largest tiles until estimated mass coverage >= p) vs fixed-f at the SAME average keep. bilinear d=32 INT8, m=16 and 32, train even groups / eval odd groups of the same generation (NOT a seed split). Per-sample: relL2 and mean keep; reported averages plus the keep spread."""
import os, glob, math, torch, statistics as st
torch.set_num_threads(12); QG = 128; KT = 16; HEADS = [3, 17, 31, 45]; D = 32
files = sorted(glob.glob("/data/xepiflow/qkv/s?_b*.pt"))
def msqrt(C, p):
    e, V = torch.linalg.eigh(C); e = e.clamp(min=1e-6 * e.max()); return (V * e.pow(p)) @ V.T
def bil(q, k, d, grp_tr):
    S = q.shape[0]; qt = q[torch.isin(torch.arange(S) // QG, grp_tr)]; I = torch.eye(128)
    Sq = qt.T @ qt / len(qt); Sk = k.T @ k / S; Sq = Sq + 1e-3 * Sq.diagonal().mean() * I; Sk = Sk + 1e-3 * Sk.diagonal().mean() * I
    U, s, Vh = torch.linalg.svd(msqrt(Sq, 0.5) @ msqrt(Sk, 0.5)); return msqrt(Sq, -0.5) @ U[:, :d] * s[:d].sqrt(), msqrt(Sk, -0.5) @ Vh.T[:, :d] * s[:d].sqrt()
def q8(x):
    s = (x.abs().amax(1, keepdim=True) / 127).clamp(min=1e-12); return torch.round(x / s).clamp(-127, 127), s
PS = (0.85, 0.9, 0.95, 0.97, 0.985); FS = (0.3, 0.4, 0.5, 0.6); out = {}
for f in files:
    d0 = torch.load(f, map_location="cpu")
    for h in HEADS:
        q = d0["q"][0, h].float(); k = d0["k"][0, h].float(); v = d0["v"][0, h].float(); S = q.shape[0]; sc = 1 / math.sqrt(128); nqg = (S + QG - 1) // QG; nkb = (S + KT - 1) // KT
        Lg = (q @ k.T) * sc; O = torch.softmax(Lg, -1) @ v; ev = (torch.arange(S) // QG) % 2 == 1; A, B = bil(q, k, D, torch.arange(0, nqg, 2)); kq, ks = q8(k @ B)
        def evaluate(sel):
            m = sel.repeat_interleave(QG, 0)[:S].repeat_interleave(KT, 1)[:, :S]; Os = torch.softmax(Lg.masked_fill(~m, float("-inf")), -1) @ v; return ((Os - O)[ev].norm() / O[ev].norm()).item(), sel[(torch.arange(nqg) % 2 == 1)].float().mean().item()
        for m in (16, 32):
            idm = torch.arange(QG // m // 2, QG, QG // m)[:m]; qs = (torch.nn.functional.pad(q, (0, 0, 0, nqg * QG - S)).view(nqg, QG, 128)[:, idm].reshape(nqg * m, 128)) @ A
            qq, qsc = q8(qs); Ps = torch.softmax((qq @ kq.T) * qsc * ks.T * sc, -1); e = torch.nn.functional.pad(Ps, (0, nkb * KT - S)).view(nqg, m, nkb, KT).sum((1, 3)) / m
            srt, ix = e.sort(1, descending=True); cum = srt.cumsum(1)
            for p in PS:
                n_ = (cum < p).sum(1, keepdim=True) + 1; sel = torch.zeros_like(e, dtype=torch.bool); sel.scatter_(1, ix, torch.arange(nkb)[None] < n_)
                r, kp = evaluate(sel); out.setdefault((m, "top-p", p), []).append((r, kp))
            for fr in FS:
                kk = int(round(fr * nkb)); sel = torch.zeros_like(e, dtype=torch.bool); sel.scatter_(1, ix[:, :kk], True); r, kp = evaluate(sel); out.setdefault((m, "fixed-f", fr), []).append((r, kp))
    print(os.path.basename(f), flush=True)
txt = ["m  rule     param   relL2   mean-keep   (%d head-samples)" % len(next(iter(out.values())))]
for kx, v in out.items(): txt.append("%-3d %-8s %-6.3f  %.4f  %.3f" % (kx[0], kx[1], kx[2], st.mean(x[0] for x in v), st.mean(x[1] for x in v)))
print("\n".join(txt)); open("docs/upstream_b60/sp_phase1e_1213.txt", "w").write("\n".join(txt) + "\n")
