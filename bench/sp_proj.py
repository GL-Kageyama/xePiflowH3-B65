"""Offline (card1, fp32) selector study: low-dimensional Q/K features (d in 128,64,32,16,8; PCA of the layer's K per head computed online / fixed random projection / top-variance channels) x sampled queries per 128-query group (m = 8, 32), 16-key blocks.
Estimated block mass from projected logits of the m sampled queries vs all keys; rule = smallest block set with estimated mass >= 1-delta (delta 0.02) -> real relL2 of the sparse attention vs dense and keep fraction. Selector cost (fraction of the dense QK work) = (m/128) * (d/128).
Oracle reference at the same granularity: keep 0.55 / relL2 0.019 (sp_est.py). No quality-gate claim."""
import sys, os, glob, math, json, torch, statistics as st
dev = "xpu"; QG = 128; KT = 16; HEADS = [0, 7, 14, 21, 28, 35, 42, 49]; DIMS = [128, 64, 32, 16, 8]; MS = [8, 32]; DELTA = 0.02
files = sorted(glob.glob("/data/xepiflow/qkv/s?_b*.pt")); out = {}
g = torch.Generator().manual_seed(7); RP = {d: (torch.randn(128, d, generator=g) / math.sqrt(d)).to(dev) for d in DIMS}
def topp(score, delta):
    nqg, nkb = score.shape; p = score / score.sum(1, keepdim=True); sp, ix = p.sort(1, descending=True); n = (sp.cumsum(1) < 1 - delta).sum(1) + 1
    sel = torch.zeros_like(score, dtype=torch.bool); rk = torch.arange(nkb, device=dev)[None].expand(nqg, -1); sel.scatter_(1, ix, rk < n[:, None]); return sel
for f in files:
    d = torch.load(f, map_location="cpu"); key = os.path.basename(f)[:-3]; out[key] = {}
    for h in HEADS:
        q = d["q"][0, h].to(dev).float(); k = d["k"][0, h].to(dev).float(); v = d["v"][0, h].to(dev).float(); S = q.shape[0]; sc = 1 / math.sqrt(128)
        Lg = (q @ k.T) * sc; P = torch.softmax(Lg, -1); O = P @ v; nO = O.norm(); del P
        nqg = (S + QG - 1) // QG; nkb = (S + KT - 1) // KT; idxq = torch.arange(QG // 32 // 2 if False else 2, QG, 4, device=dev)  # 32 strided offsets
        def ev(sel):
            m = sel.repeat_interleave(QG, 0)[:S].repeat_interleave(KT, 1)[:, :S]; Os = torch.softmax(Lg.masked_fill(~m, float("-inf")), -1) @ v; return ((Os - O).norm() / nO).item(), sel.float().mean().item()
        cov = (k - k.mean(0)).T @ (k - k.mean(0)); ev_, evec = torch.linalg.eigh(cov); pca = evec.flip(1)   # columns by descending eigenvalue
        chan = (q.abs().mean(0) * k.abs().mean(0)).argsort(descending=True)
        r = {}
        for m in MS:
            idm = torch.arange(QG // m // 2, QG, QG // m, device=dev)[:m]
            qpad = torch.nn.functional.pad(q, (0, 0, 0, nqg * QG - S)).view(nqg, QG, 128)[:, idm].reshape(nqg * m, 128)
            for dd in DIMS:
                for meth in ("pca", "rand", "chan"):
                    if dd == 128 and meth != "pca": continue
                    if meth == "pca": B = pca[:, :dd]; qs = qpad @ B; kk = k @ B; scale = sc
                    elif meth == "rand": B = RP[dd]; qs = qpad @ B; kk = k @ B; scale = sc
                    else: ci = chan[:dd]; qs = qpad[:, ci]; kk = k[:, ci]; scale = sc * 128 / dd
                    Ls = (qs @ kk.T) * scale; Ps = torch.softmax(Ls, -1); Ps = torch.nn.functional.pad(Ps, (0, nkb * KT - S)).view(nqg, m, nkb, KT).sum((1, 3))
                    r[f"{meth}_d{dd}_m{m}"] = ev(topp(Ps, DELTA))
        out[key][h] = r; del Lg, O
    print(key, "done", flush=True)
json.dump(out, open("/data/xepiflow/sp_proj.json", "w"))
names = list(next(iter(next(iter(out.values())).values())))
print("%-14s keep   relL2(mean) relL2(p90)  selector cost = m/128*d/128 of dense QK" % "estimator")
for n in names:
    e = sorted(x[n][0] for hs in out.values() for x in hs.values()); kp = [x[n][1] for hs in out.values() for x in hs.values()]; mm = int(n.split("_m")[1]); dd = int(n.split("_d")[1].split("_")[0])
    print("%-14s %.3f  %.4f  %.4f   %.4f" % (n, st.mean(kp), st.mean(e), e[int(0.9 * len(e))], mm / 128 * dd / 128))
