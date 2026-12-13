"""Phase 1 (CPU ONLY, fp32; no GPU is touched): attention-specific low-rank selector projections vs PCA(K), same keep fraction (top-f, f=0.5) and same selector work (m=32 sampled queries per 128-query group, 16-key blocks, d in 8,16,32,64).
Methods: pca (PCA of centered K, same P for q and k) | bilin (different P_q, P_k: best rank-d approximation of q^T k in the metric of the uncentred second moments Sq, Sk: X=Sq^1/2 Sk^1/2=U S V^T, A=Sq^-1/2 U_d S_d^1/2, B=Sk^-1/2 V_d S_d^1/2; Sq from the TRAIN query groups only) |
bilinw (same with key second moment weighted by the true column attention mass = teacher-trained) | learn (d=16 only: A,B initialised from bilin, Adam on KL(true block-mass || estimated block-mass) over TRAIN groups).
Splits: query groups even = train / odd = evaluation (same generation, NOT a seed split; the captures are from seed 6 only). 'xfer' = projections trained on the OTHER step of the same block and head, evaluated here (distribution shift step 0 <-> 1).
Metric: relL2 of the sparse attention output vs dense over the ODD (evaluation) query groups, and mass recall = true attention mass inside the selected blocks / total (odd groups)."""
import sys, os, glob, math, json, torch, time, statistics as st
torch.set_num_threads(12); torch.manual_seed(0)
QG = 128; KT = 16; M = 32; F = 0.5; DIMS = [8, 16, 32, 64]; HEADS = [3, 17, 31, 45]
files = sorted(glob.glob("/data/xepiflow/qkv/s?_b*.pt")); cache = {}
def load(f):
    if f not in cache: cache.clear(); cache[f] = torch.load(f, map_location="cpu")
    return cache[f]
def msqrt(C, p):
    e, V = torch.linalg.eigh(C); e = e.clamp(min=1e-6 * e.max()); return (V * e.pow(p)) @ V.T
def projs(q, k, w, d, method, grp_tr):
    S = q.shape[0]; qt = q[torch.isin(torch.arange(S) // QG, grp_tr)]
    if method == "pca":
        kc = k - k.mean(0); e, V = torch.linalg.eigh(kc.T @ kc); B = V.flip(1)[:, :d]; return B, B
    Sq = qt.T @ qt / len(qt); Sk = (k * w[:, None]).T @ k / w.sum() if w is not None else k.T @ k / S
    I = torch.eye(128); Sq = Sq + 1e-3 * Sq.diagonal().mean() * I; Sk = Sk + 1e-3 * Sk.diagonal().mean() * I
    Sq2, Sk2, Sqi, Ski = msqrt(Sq, 0.5), msqrt(Sk, 0.5), msqrt(Sq, -0.5), msqrt(Sk, -0.5)
    U, s, Vh = torch.linalg.svd(Sq2 @ Sk2); A = Sqi @ U[:, :d] * s[:d].sqrt(); B = Ski @ Vh.T[:, :d] * s[:d].sqrt(); return A, B
def est_mass(q, k, A, B, nqg, nkb, S):
    sc = 1 / math.sqrt(128); idm = torch.arange(QG // M // 2, QG, QG // M)[:M]
    qp = torch.nn.functional.pad(q, (0, 0, 0, nqg * QG - S)).view(nqg, QG, 128)[:, idm].reshape(nqg * M, 128)
    Ls = (qp @ A) @ (k @ B).T * sc; Ps = torch.softmax(Ls, -1); return torch.nn.functional.pad(Ps, (0, nkb * KT - S)).view(nqg, M, nkb, KT).sum((1, 3)) / M
def sel_topf(est, f=F):
    kk = int(round(f * est.shape[1])); ix = est.topk(kk, 1).indices; sel = torch.zeros_like(est, dtype=torch.bool); sel.scatter_(1, ix, True); return sel
def learn(q, k, A0, B0, mass, nqg, nkb, S, grp_tr, steps=40):
    A = A0.clone().requires_grad_(True); B = B0.clone().requires_grad_(True); opt = torch.optim.Adam([A, B], lr=5e-3); sc = 1 / math.sqrt(128); idm = torch.arange(QG // M // 2, QG, QG // M)[:M]
    qp = torch.nn.functional.pad(q, (0, 0, 0, nqg * QG - S)).view(nqg, QG, 128)[:, idm]; tgt = mass / mass.sum(1, keepdim=True)
    for it in range(steps):
        gi = grp_tr[torch.randperm(len(grp_tr))[:96]]; qq = qp[gi].reshape(-1, 128)
        Ps = torch.softmax((qq @ A) @ (k @ B).T * sc, -1); Pb = torch.nn.functional.pad(Ps, (0, nkb * KT - S)).view(len(gi), M, nkb, KT).sum((1, 3))
        loss = -(tgt[gi] * torch.log(Pb / Pb.sum(1, keepdim=True) + 1e-9)).sum(1).mean(); opt.zero_grad(); loss.backward(); opt.step()
    return A.detach(), B.detach()
rows = []
for f in files:
    key = os.path.basename(f)[:-3]; step, blk = key[1], key[3:]; other = f.replace(f"/s{step}_", f"/s{1 - int(step)}_")
    d0 = load(f); res = {}
    for h in HEADS:
        q = d0["q"][0, h].float(); k = d0["k"][0, h].float(); v = d0["v"][0, h].float(); S = q.shape[0]; sc = 1 / math.sqrt(128); nqg = (S + QG - 1) // QG; nkb = (S + KT - 1) // KT
        Lg = (q @ k.T) * sc; P = torch.softmax(Lg, -1); O = P @ v
        mass = torch.nn.functional.pad(P, (0, nkb * KT - S, 0, nqg * QG - S)).view(nqg, QG, nkb, KT).sum((1, 3)); colw = P.mean(0); del P
        grp_tr = torch.arange(0, nqg, 2); ev = (torch.arange(S) // QG) % 2 == 1
        def evaluate(sel):
            m = sel.repeat_interleave(QG, 0)[:S].repeat_interleave(KT, 1)[:, :S]; Os = torch.softmax(Lg.masked_fill(~m, float("-inf")), -1) @ v
            rec = (mass[1::2] * sel[1::2]).sum() / mass[1::2].sum(); return ((Os - O)[ev].norm() / O[ev].norm()).item(), rec.item()
        r = {"oracle": evaluate(sel_topf(mass)), "d128": evaluate(sel_topf(est_mass(q, k, torch.eye(128), torch.eye(128), nqg, nkb, S)))}
        # transfer data: other step, same block/head
        d1 = load(other); q1 = d1["q"][0, h].float(); k1 = d1["k"][0, h].float(); S1 = q1.shape[0]; cache.clear(); cache[f] = d0
        P1 = None
        for d in DIMS:
            for meth in ("pca", "bilin", "bilinw"):
                w = colw if meth == "bilinw" else None
                A, B = projs(q, k, w, d, "pca" if meth == "pca" else "b", grp_tr); r[f"{meth}_d{d}_own"] = evaluate(sel_topf(est_mass(q, k, A, B, nqg, nkb, S)))
                if meth != "bilinw":
                    A1, B1 = projs(q1, k1, None, d, "pca" if meth == "pca" else "b", torch.arange(0, (S1 + QG - 1) // QG, 2)); r[f"{meth}_d{d}_xfer"] = evaluate(sel_topf(est_mass(q, k, A1, B1, nqg, nkb, S)))
        A0, B0 = projs(q, k, None, 16, "b", grp_tr); Al, Bl = learn(q, k, A0, B0, mass, nqg, nkb, S, grp_tr); r["learn_d16_own"] = evaluate(sel_topf(est_mass(q, k, Al, Bl, nqg, nkb, S)))
        res[h] = r; del Lg, O
    rows.append((key, res)); print(key, "done", flush=True); json.dump(rows, open("/data/xepiflow/sp_phase1.json", "w"))
names = list(rows[0][1][HEADS[0]])
print("%-18s relL2(eval groups) recall   (keep 0.5, m=32; %d head-samples)" % ("method", sum(len(r) for _, r in rows)))
for n in names:
    e = [x[n][0] for _, hs in rows for x in hs.values()]; rc = [x[n][1] for _, hs in rows for x in hs.values()]
    print("%-18s %.4f   %.3f" % (n, st.mean(e), st.mean(rc)))
