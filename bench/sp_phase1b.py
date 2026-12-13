"""CPU ONLY (card0 still hung; no GPU touched). Selector with bilinear d=32 projections (closed form, train = even query groups) under (a) INT8 per-row quantisation of the projected sampled queries / keys (emulating the int8 DPAS path), (b) fewer sampled queries m = 32 / 16 / 8 (the exp work of the selector is proportional to m), (c) keep sweep f = 0.3 / 0.4 / 0.5 / 0.6.
Evaluation on the odd (held-out) query groups of the same generation (seed 6; NOT a seed split). Metric: relL2 of the sparse output vs dense. Oracle (exact block mass) per f for reference."""
import sys, os, glob, math, json, torch, statistics as st
torch.set_num_threads(12); QG = 128; KT = 16; HEADS = [3, 17, 31, 45]; D = 32; FS = (0.3, 0.4, 0.5, 0.6)
files = sorted(glob.glob("/data/xepiflow/qkv/s?_b*.pt")); rows = []
def msqrt(C, p):
    e, V = torch.linalg.eigh(C); e = e.clamp(min=1e-6 * e.max()); return (V * e.pow(p)) @ V.T
def bil(q, k, d, grp_tr):
    S = q.shape[0]; qt = q[torch.isin(torch.arange(S) // QG, grp_tr)]; I = torch.eye(128)
    Sq = qt.T @ qt / len(qt); Sk = k.T @ k / S; Sq = Sq + 1e-3 * Sq.diagonal().mean() * I; Sk = Sk + 1e-3 * Sk.diagonal().mean() * I
    U, s, Vh = torch.linalg.svd(msqrt(Sq, 0.5) @ msqrt(Sk, 0.5)); return msqrt(Sq, -0.5) @ U[:, :d] * s[:d].sqrt(), msqrt(Sk, -0.5) @ Vh.T[:, :d] * s[:d].sqrt()
def q8(x):
    s = (x.abs().amax(1, keepdim=True) / 127).clamp(min=1e-12); return torch.round(x / s).clamp(-127, 127), s
for f in files:
    key = os.path.basename(f)[:-3]; d0 = torch.load(f, map_location="cpu"); res = {}
    for h in HEADS:
        q = d0["q"][0, h].float(); k = d0["k"][0, h].float(); v = d0["v"][0, h].float(); S = q.shape[0]; sc = 1 / math.sqrt(128); nqg = (S + QG - 1) // QG; nkb = (S + KT - 1) // KT
        Lg = (q @ k.T) * sc; P = torch.softmax(Lg, -1); O = P @ v; mass = torch.nn.functional.pad(P, (0, nkb * KT - S, 0, nqg * QG - S)).view(nqg, QG, nkb, KT).sum((1, 3)); del P
        ev = (torch.arange(S) // QG) % 2 == 1; A, B = bil(q, k, D, torch.arange(0, nqg, 2)); kp = k @ B; kq, ks = q8(kp)
        def evaluate(sel):
            m = sel.repeat_interleave(QG, 0)[:S].repeat_interleave(KT, 1)[:, :S]; Os = torch.softmax(Lg.masked_fill(~m, float("-inf")), -1) @ v; return ((Os - O)[ev].norm() / O[ev].norm()).item()
        def topf(e, fr): kk = int(round(fr * nkb)); ix = e.topk(kk, 1).indices; sel = torch.zeros_like(e, dtype=torch.bool); sel.scatter_(1, ix, True); return sel
        def est(m, int8):
            idm = torch.arange(QG // m // 2, QG, QG // m)[:m]; qs = (torch.nn.functional.pad(q, (0, 0, 0, nqg * QG - S)).view(nqg, QG, 128)[:, idm].reshape(nqg * m, 128)) @ A
            if int8: qq, qsc = q8(qs); L = (qq @ kq.T) * qsc * ks.T * sc
            else: L = (qs @ kp.T) * sc
            Ps = torch.softmax(L, -1); return torch.nn.functional.pad(Ps, (0, nkb * KT - S)).view(nqg, m, nkb, KT).sum((1, 3)) / m
        r = {}
        for fr in FS:
            r[f"oracle_f{fr}"] = evaluate(topf(mass, fr))
            for m, i8 in ((32, False), (32, True), (16, True), (8, True)): r[f"bil32_m{m}_{'int8' if i8 else 'fp'}_f{fr}"] = evaluate(topf(est(m, i8), fr))
        res[h] = r; del Lg, O
    rows.append((key, res)); print(key, "done", flush=True); json.dump(rows, open("/data/xepiflow/sp_phase1b.json", "w"))
names = list(rows[0][1][HEADS[0]]); print("%-28s relL2 (odd groups, %d head-samples)" % ("config", sum(len(r) for _, r in rows)))
for n in names: print("%-28s %.4f" % (n, st.mean(x[n] for _, hs in rows for x in hs.values())))
