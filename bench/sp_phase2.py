"""Phase 2 (CPU ONLY): two-stage tile selection. Stage 1: coarse mass estimate with a d1-dim projection (m=32 sampled queries per 128-query group); the top (f - b/2) blocks are accepted at once, the bottom (1 - f - b/2) rejected, the b-wide boundary band is re-evaluated with a d2-dim projection (same sampled queries, exact exp only on the band's blocks) and its top b/2 blocks are added -> total keep f.
Underestimation correction: the fine estimate of the band is rescaled so its total equals the coarse total of the band (only the ORDER inside the band matters for the selection, reported for completeness).
Projections = bilinear low-rank (different P_q, P_k, closed form from the second moments of the TRAIN (even) query groups and all keys; see sp_phase1.py), computed online from the current q/k. Work accounting (units = dense QK element-ops of the m sampled rows at d=128): coarse m*d1/128 per key, fine: band fraction b of the keys x d2/128. exp work: coarse = all keys, fine = band keys only (x b).
Same splits/metrics as sp_phase1.py (odd query groups evaluated)."""
import sys, os, glob, math, json, torch, statistics as st
torch.set_num_threads(12)
QG = 128; KT = 16; M = 32; F = 0.5; HEADS = [3, 17, 31, 45]
files = sorted(glob.glob("/data/xepiflow/qkv/s?_b*.pt")); cache = {}
def msqrt(C, p):
    e, V = torch.linalg.eigh(C); e = e.clamp(min=1e-6 * e.max()); return (V * e.pow(p)) @ V.T
def bil(q, k, d, grp_tr):
    S = q.shape[0]; qt = q[torch.isin(torch.arange(S) // QG, grp_tr)]; I = torch.eye(128)
    Sq = qt.T @ qt / len(qt); Sk = k.T @ k / S; Sq = Sq + 1e-3 * Sq.diagonal().mean() * I; Sk = Sk + 1e-3 * Sk.diagonal().mean() * I
    U, s, Vh = torch.linalg.svd(msqrt(Sq, 0.5) @ msqrt(Sk, 0.5)); return msqrt(Sq, -0.5) @ U[:, :d] * s[:d].sqrt(), msqrt(Sk, -0.5) @ Vh.T[:, :d] * s[:d].sqrt()
rows = []
for f in files:
    key = os.path.basename(f)[:-3]; d0 = torch.load(f, map_location="cpu"); res = {}
    for h in HEADS:
        q = d0["q"][0, h].float(); k = d0["k"][0, h].float(); v = d0["v"][0, h].float(); S = q.shape[0]; sc = 1 / math.sqrt(128); nqg = (S + QG - 1) // QG; nkb = (S + KT - 1) // KT
        Lg = (q @ k.T) * sc; P = torch.softmax(Lg, -1); O = P @ v; mass = torch.nn.functional.pad(P, (0, nkb * KT - S, 0, nqg * QG - S)).view(nqg, QG, nkb, KT).sum((1, 3)); del P
        gtr = torch.arange(0, nqg, 2); ev = (torch.arange(S) // QG) % 2 == 1; idm = torch.arange(QG // M // 2, QG, QG // M)[:M]; qp = torch.nn.functional.pad(q, (0, 0, 0, nqg * QG - S)).view(nqg, QG, 128)[:, idm].reshape(nqg * M, 128)
        def evaluate(sel):
            m = sel.repeat_interleave(QG, 0)[:S].repeat_interleave(KT, 1)[:, :S]; Os = torch.softmax(Lg.masked_fill(~m, float("-inf")), -1) @ v
            return ((Os - O)[ev].norm() / O[ev].norm()).item(), ((mass[1::2] * sel[1::2]).sum() / mass[1::2].sum()).item()
        def est(AB):
            A, B = AB; Ls = (qp @ A) @ (k @ B).T * sc; Ps = torch.softmax(Ls, -1); return torch.nn.functional.pad(Ps, (0, nkb * KT - S)).view(nqg, M, nkb, KT).sum((1, 3)) / M
        def topf(e, f): kk = int(round(f * nkb)); ix = e.topk(kk, 1).indices; sel = torch.zeros_like(e, dtype=torch.bool); sel.scatter_(1, ix, True); return sel
        r = {"oracle": evaluate(topf(mass, F)), "single_d16": evaluate(topf(est(bil(q, k, 16, gtr)), F)), "single_d64": evaluate(topf(est(bil(q, k, 64, gtr)), F))}
        for d1 in (8, 16):
            e1 = est(bil(q, k, d1, gtr)); rk = e1.argsort(1, descending=True)
            for d2 in (64,):
                e2 = est(bil(q, k, d2, gtr))
                for b in (0.1, 0.2, 0.4):
                    nin = int(round((F - b / 2) * nkb)); nband = int(round(b * nkb)); sel = torch.zeros_like(e1, dtype=torch.bool)
                    sel.scatter_(1, rk[:, :nin], True); band = rk[:, nin:nin + nband]; fine = torch.gather(e2, 1, band); take = fine.topk(int(round(b / 2 * nkb)), 1).indices; sel.scatter_(1, torch.gather(band, 1, take), True)
                    r[f"2stage_d{d1}+{d2}_b{b}"] = evaluate(sel)
        res[h] = r; del Lg, O
    rows.append((key, res)); print(key, "done", flush=True); json.dump(rows, open("/data/xepiflow/sp_phase2.json", "w"))
names = list(rows[0][1][HEADS[0]])
print("%-22s relL2  recall (keep 0.5; coarse work d1/128*m rows, fine work = band b x d2/128)" % "method")
for n in names:
    e = [x[n][0] for _, hs in rows for x in hs.values()]; rc = [x[n][1] for _, hs in rows for x in hs.values()]; print("%-22s %.4f  %.3f" % (n, st.mean(e), st.mean(rc)))
