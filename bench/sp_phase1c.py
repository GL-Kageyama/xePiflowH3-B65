"""CPU ONLY. Selector-cost variants (bilinear d=32, INT8, m=16/32, train=even groups, eval=odd groups of the same generation seed 6; NOT a seed split).
 norm: 'exact' per-query softmax normalisation | 'max' (p=exp(s-max), weight 1, no l) | 'sub4' (l estimated from every 4th key block, then full exp pass with folded normalisation)
 prec: fp32 | fp16 exp (p computed in half)
 thr : 'topf' exact top-f | 'hist' 64-bin log-mass histogram threshold (keeps >= f*nkb blocks, bin granularity)
Metric: relL2 of sparse attn output vs dense on the odd groups; keep fraction actually used is reported."""
import os, glob, math, json, torch, statistics as st
torch.set_num_threads(12); QG = 128; KT = 16; HEADS = [3, 17, 31, 45]; D = 32; F = 0.5
files = sorted(glob.glob("/data/xepiflow/qkv/s?_b*.pt"))
def msqrt(C, p):
    e, V = torch.linalg.eigh(C); e = e.clamp(min=1e-6 * e.max()); return (V * e.pow(p)) @ V.T
def bil(q, k, d, grp_tr):
    S = q.shape[0]; qt = q[torch.isin(torch.arange(S) // QG, grp_tr)]; I = torch.eye(128)
    Sq = qt.T @ qt / len(qt); Sk = k.T @ k / S; Sq = Sq + 1e-3 * Sq.diagonal().mean() * I; Sk = Sk + 1e-3 * Sk.diagonal().mean() * I
    U, s, Vh = torch.linalg.svd(msqrt(Sq, 0.5) @ msqrt(Sk, 0.5)); return msqrt(Sq, -0.5) @ U[:, :d] * s[:d].sqrt(), msqrt(Sk, -0.5) @ Vh.T[:, :d] * s[:d].sqrt()
def q8(x):
    s = (x.abs().amax(1, keepdim=True) / 127).clamp(min=1e-12); return torch.round(x / s).clamp(-127, 127), s
out = {}
for f in files:
    d0 = torch.load(f, map_location="cpu")
    for h in HEADS:
        q = d0["q"][0, h].float(); k = d0["k"][0, h].float(); v = d0["v"][0, h].float(); S = q.shape[0]; sc = 1 / math.sqrt(128); nqg = (S + QG - 1) // QG; nkb = (S + KT - 1) // KT
        Lg = (q @ k.T) * sc; O = torch.softmax(Lg, -1) @ v
        ev = (torch.arange(S) // QG) % 2 == 1; A, B = bil(q, k, D, torch.arange(0, nqg, 2)); kq, ks = q8(k @ B)
        def evaluate(sel):
            m = sel.repeat_interleave(QG, 0)[:S].repeat_interleave(KT, 1)[:, :S]; Os = torch.softmax(Lg.masked_fill(~m, float("-inf")), -1) @ v; return ((Os - O)[ev].norm() / O[ev].norm()).item(), sel.float().mean().item()
        def topf(e):
            kk = int(round(F * nkb)); ix = e.topk(kk, 1).indices; sel = torch.zeros_like(e, dtype=torch.bool); sel.scatter_(1, ix, True); return sel
        def hist(e):   # per-row 64-bin histogram over log2(mass) in [max-16, max]; keep all bins from the top until count >= F*nkb
            le = torch.log2(e.clamp(min=1e-30)); hi = le.amax(1, keepdim=True); b = ((hi - le) * 4).floor().clamp(0, 63).long()   # bin 0 = top, 0.25 log2 units wide
            cnt = torch.zeros(e.shape[0], 64).scatter_add_(1, b, torch.ones_like(e)); cum = cnt.cumsum(1); tb = (cum < F * nkb).sum(1, keepdim=True)   # first bin where cum >= target
            return b <= tb
        for m in (32, 16):
            idm = torch.arange(QG // m // 2, QG, QG // m)[:m]; qs = (torch.nn.functional.pad(q, (0, 0, 0, nqg * QG - S)).view(nqg, QG, 128)[:, idm].reshape(nqg * m, 128)) @ A
            qq, qsc = q8(qs); L = (qq @ kq.T) * qsc * ks.T * sc   # [nqg*m, S] log-domain scores (natural-log units)
            def mass(norm, prec):
                mx = L.amax(1, keepdim=True)
                if norm == "exact": l = torch.exp(L - mx).sum(1, keepdim=True)
                elif norm == "sub4": nbp = (S + KT - 1) // KT; idx = (torch.arange(0, nbp, 4)[:, None] * KT + torch.arange(KT)[None]).flatten(); idx = idx[idx < S]; l = torch.exp(L[:, idx] - mx).sum(1, keepdim=True) * 4
                else: l = torch.ones_like(mx)
                z = (L - mx - torch.log(l)); P = torch.exp(z.half() if prec == "fp16" else z).float()
                return torch.nn.functional.pad(P, (0, nkb * KT - S)).view(nqg, m, nkb, KT).sum((1, 3))
            for norm in ("exact", "max", "sub4"):
                for prec in ("fp32", "fp16"):
                    if prec == "fp16" and norm != "exact": continue
                    e = mass(norm, prec)
                    for thr, fn in (("topf", topf), ("hist", hist)):
                        r, kf = evaluate(fn(e)); out.setdefault((m, norm, prec, thr), []).append((r, kf))
    print(os.path.basename(f), flush=True)
print("m norm prec thr : relL2  keepfrac  (F=%.2f, %d samples)" % (F, len(next(iter(out.values())))))
txt = []
for k_, v_ in out.items(): txt.append("m=%d %-6s %-5s %-5s: %.4f  %.3f" % (*k_, st.mean(x[0] for x in v_), st.mean(x[1] for x in v_)))
print("\n".join(txt)); open("docs/upstream_b60/sp_phase1c_1213.txt", "w").write("\n".join(txt) + "\n")
