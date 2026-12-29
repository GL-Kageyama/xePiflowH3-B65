"""CPU ONLY. Two-stage adaptive tile selection (bilinear d=32, INT8 sampled q/k; train = even groups, eval = odd groups of the same generation; NOT a seed split).
Stage 1: 8 sampled queries -> block mass s8; the top `ck` fraction of tiles are 'confident keep', the bottom `cd` fraction 'confident drop', the rest ('uncertain', u = 1-ck-cd) get +24 queries (m=32 total estimate) and fill the remaining keep budget (f - ck) of tiles.
Cost proxy (exp work relative to fixed m=32) = (8 + 24 u)/32.  Reported: relL2 of the sparse output, keep fraction, fraction of ORACLE top-f tiles (exact mass) wrongly dropped at stage 1 ('confident drop' set), and the fixed m=8/16/32 references at the same f."""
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
        Lg = (q @ k.T) * sc; Pf = torch.softmax(Lg, -1); O = Pf @ v
        mass = torch.nn.functional.pad(Pf, (0, nkb * KT - S, 0, nqg * QG - S)).view(nqg, QG, nkb, KT).sum((1, 3)); del Pf
        ev = (torch.arange(S) // QG) % 2 == 1; A, B = bil(q, k, D, torch.arange(0, nqg, 2)); kq, ks = q8(k @ B)
        def evaluate(sel):
            m = sel.repeat_interleave(QG, 0)[:S].repeat_interleave(KT, 1)[:, :S]; Os = torch.softmax(Lg.masked_fill(~m, float("-inf")), -1) @ v; return ((Os - O)[ev].norm() / O[ev].norm()).item()
        def topf(e, fr): kk = int(round(fr * nkb)); ix = e.topk(kk, 1).indices; sel = torch.zeros_like(e, dtype=torch.bool); sel.scatter_(1, ix, True); return sel
        idm = torch.arange(QG // 32 // 2, QG, QG // 32)[:32]; qs = (torch.nn.functional.pad(q, (0, 0, 0, nqg * QG - S)).view(nqg, QG, 128)[:, idm]) @ A   # [nqg, 32, 32]
        qq, qsc = q8(qs.reshape(-1, 32)); L = ((qq @ kq.T) * qsc * ks.T * sc).view(nqg, 32, S); Ps = torch.softmax(L, -1)
        bm = lambda P: torch.nn.functional.pad(P, (0, nkb * KT - S)).view(P.shape[0], P.shape[1], nkb, KT).sum((1, 3))
        sub = torch.arange(2, 32, 4)[:8]                     # 8 spread queries of the 32 sampled
        sub8 = [i for i in range(32) if i % 4 == 2]; rest = [i for i in range(32) if i % 4 != 2]
        m8 = bm(Ps[:, sub8]) / 8; m24 = bm(Ps[:, rest]) / 24; m32 = bm(Ps) / 32
        ora = topf(mass, F); r = {}
        r["oracle"] = (evaluate(ora), ora.float().mean().item(), 0.0, 1.0)
        for nm, e, cost in (("fixed m=8", m8, 8 / 32), ("fixed m=16", bm(Ps[:, ::2]) / 16, 0.5), ("fixed m=32", m32, 1.0)):
            sel = topf(e, F); r[nm] = (evaluate(sel), sel.float().mean().item(), (ora & ~sel).float().sum().item() / ora.float().sum().item(), cost)
        for ck, cd in ((0.25, 0.25), (0.30, 0.30), (0.35, 0.35), (0.20, 0.40)):
            kk = int(round(ck * nkb)); kd = int(round(cd * nkb)); order = m8.argsort(1, descending=True)
            conf_keep = torch.zeros_like(m8, dtype=torch.bool); conf_keep.scatter_(1, order[:, :kk], True)
            conf_drop = torch.zeros_like(m8, dtype=torch.bool); conf_drop.scatter_(1, order[:, nkb - kd:], True)
            unc = ~(conf_keep | conf_drop); comb = (8 * m8 + 24 * m24) / 32; need = int(round(F * nkb)) - kk
            e2 = torch.where(unc, comb, torch.full_like(comb, -1.0)); ix = e2.topk(need, 1).indices; selu = torch.zeros_like(unc); selu.scatter_(1, ix, True)
            sel = conf_keep | selu; u = unc.float().mean().item()
            r[f"2stage ck={ck} cd={cd}"] = (evaluate(sel), sel.float().mean().item(), (ora & conf_drop).float().sum().item() / ora.float().sum().item(), (8 + 24 * u) / 32)
        for kname, val in r.items(): out.setdefault(kname, []).append(val)
    print(os.path.basename(f), flush=True)
txt = ["%-24s relL2   keep  oracle-tiles-lost  cost(exp work vs m=32)   [%d head-samples, F=%.2f]" % ("config", len(next(iter(out.values()))), F)]
for kname, v in out.items(): txt.append("%-24s %.4f  %.3f  %.4f            %.3f" % (kname, *[st.mean(x[i] for x in v) for i in range(4)]))
print("\n".join(txt)); open("docs/upstream_b60/sp_phase1d_1213.txt", "w").write("\n".join(txt) + "\n")
