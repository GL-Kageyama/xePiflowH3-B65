"""Offline (card1 0000:08:00.0 via torch XPU, fp32 math) study of which 16-key KV blocks a 128-query group can skip, on the 10 captured real q/k/v files (blocks 2,10,25,40,48 x steps 0,1), 8 heads each.
Selection estimators: oracle (exact block attention mass), pooled (mean-q . mean-k logit), sampled (m strided queries of the group, exact logits vs all keys -> block mass estimate; cost m/128 of QK).
Rules: fixed keep fraction f (top-f per group) and adaptive top-p (smallest block set with estimated mass >= 1-delta). Metric: relL2(O_sparse, O_dense) over all queries of the head; keep = fraction of (group, block) pairs kept.
No quality-gate claim: relL2 is only a proxy (see docs)."""
import sys, os, glob, math, json, torch
dev = "xpu"; QG = 128; KB = 16; M = int(os.environ.get("SAMP", 8))
files = sorted(glob.glob("/data/xepiflow/qkv/s?_b*.pt")); HEADS = [0, 7, 14, 21, 28, 35, 42, 49]
res = {}
def blockmass(P, S):   # P [S,S] probs -> [nqg, nkb]
    nqg = (S + QG - 1) // QG; nkb = (S + KB - 1) // KB
    Pp = torch.nn.functional.pad(P, (0, nkb * KB - S, 0, nqg * QG - S)); return Pp.view(nqg, QG, nkb, KB).sum((1, 3))
def sparse_out(Lg, v, sel, S):   # Lg logits [S,S]; sel bool [nqg,nkb]
    m = sel.repeat_interleave(QG, 0)[:S].repeat_interleave(KB, 1)[:, :S]
    P = torch.softmax(Lg.masked_fill(~m, float("-inf")), -1); return P @ v
for f in files:
    d = torch.load(f, map_location="cpu"); key = os.path.basename(f)[:-3]; res[key] = {}
    for h in HEADS:
        q = d["q"][0, h].to(dev).float(); k = d["k"][0, h].to(dev).float(); v = d["v"][0, h].to(dev).float(); S = q.shape[0]; sc = 1 / math.sqrt(128)
        Lg = (q @ k.T) * sc; P = torch.softmax(Lg, -1); O = P @ v; nO = O.norm(); mass = blockmass(P, S); del P
        nqg, nkb = mass.shape; r = {}
        qp = torch.nn.functional.pad(q, (0, 0, 0, nqg * QG - S)).view(nqg, QG, 128); kp = torch.nn.functional.pad(k, (0, 0, 0, nkb * KB - S)).view(nkb, KB, 128)
        est_pool = (qp.mean(1) @ kp.mean(1).T) * sc
        idx = torch.arange(QG // M // 2, QG, QG // M, device=dev)[:M]; qs = qp[:, idx].reshape(nqg * M, 128)   # M strided queries per group
        Ls = (qs @ k.T) * sc; Ps = torch.softmax(Ls, -1); Ps = torch.nn.functional.pad(Ps, (0, nkb * KB - S)).view(nqg, M, nkb, KB).sum((1, 3)) / M; est_samp = Ps
        def topf(score, fr):
            kk = max(1, int(round(fr * nkb))); ix = score.topk(kk, dim=1).indices; sel = torch.zeros_like(score, dtype=torch.bool); sel.scatter_(1, ix, True); return sel
        def topp(score, delta):
            p = score / score.sum(1, keepdim=True); sp, ix = p.sort(1, descending=True); cs = sp.cumsum(1); n = (cs < 1 - delta).sum(1) + 1
            sel = torch.zeros_like(score, dtype=torch.bool); rk = torch.arange(nkb, device=dev)[None].expand(nqg, -1); sel.scatter_(1, ix, rk < n[:, None]); return sel
        def ev(sel): o = sparse_out(Lg, v, sel, S); return ((o - O).norm() / nO).item(), sel.float().mean().item()
        for fr in (0.75, 0.5, 0.25):
            r[f"oracle_f{fr}"] = ev(topf(mass, fr)); r[f"pooled_f{fr}"] = ev(topf(est_pool, fr)); r[f"sampled_f{fr}"] = ev(topf(est_samp, fr))
        for dl in (0.005, 0.02, 0.05, 0.1):
            r[f"oracleP_d{dl}"] = ev(topp(mass, dl)); r[f"sampledP_d{dl}"] = ev(topp(est_samp, dl))
        res[key][h] = r; del Lg, O
    print(key, "done", flush=True)
json.dump(res, open("/data/xepiflow/sp_est.json", "w"))
import statistics as st
names = list(next(iter(next(iter(res.values())).values())))
print("%-18s %s" % ("rule", "mean relL2 / mean keep / median relL2 / p90 relL2  (80 head-samples)"))
for n in names:
    e = [x[n][0] for hs in res.values() for x in hs.values()]; kp = [x[n][1] for hs in res.values() for x in hs.values()]; es = sorted(e)
    print("%-18s %.4f  keep %.3f  med %.4f  p90 %.4f" % (n, st.mean(e), st.mean(kp), st.median(e), es[int(0.9 * len(es))]))
