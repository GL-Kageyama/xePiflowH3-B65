"""Offline budget allocation on the oracle Pareto points of sp_gran.json (QG,KT given): choose per (file=step x block, head) the delta point minimising total keep subject to a fixed total out_proj-contribution error energy sum(e^2) (heads add in quadrature) -- Lagrangian bisection.
Compared with UNIFORM delta at the same total error energy. Oracle selector (upper bound); the 6 sampled heads/file stand for the 56 heads (no extrapolation to unseen layers/heads: 10 files only). Same-seed data: the allocation is fitted and evaluated on the same capture (NOT seed-separated)."""
import json, sys, statistics as st
res = json.load(open("/data/xepiflow/sp_gran.json")); DEL = [0.002, 0.01, 0.03, 0.1, 0.3]
def run(QG, KT, scope):
    items = {}   # unit -> list of (keep, e2) per delta
    for fk, hs in res.items():
        for h, r in hs.items():
            items[(fk, h)] = [(r[f"{QG}_{KT}_{dl}"][0], r[f"{QG}_{KT}_{dl}"][2] ** 2) for dl in DEL]
    units = list(items); groups = {u: (u[0] if scope == "per_file" else "all") for u in units}
    out = {}
    for g in sorted(set(groups.values())):
        us = [u for u in units if groups[u] == g]
        for dl_i, dl in enumerate(DEL):
            tgt = sum(items[u][dl_i][1] for u in us); uk = st.mean(items[u][dl_i][0] for u in us)    # uniform delta
            lo, hi = 0.0, 1e9
            for _ in range(200):
                lam = (lo * hi) ** 0.5 if lo > 0 else hi / 2 if hi < 1e9 else 1e6
                tot = 0; kk = 0
                for u in us:
                    j = min(range(len(DEL)), key=lambda j: items[u][j][0] + lam * items[u][j][1]); tot += items[u][j][1]; kk += items[u][j][0]
                if tot > tgt: lo = lam if lo > 0 else lam
                else: hi = lam
                if lo == 0 and tot > tgt: lo = lam
                if hi / max(lo, 1e-12) < 1.0001 and lo > 0: break
            opt = kk / len(us); out.setdefault(dl, []).append((uk, opt, tgt))
    return out
for QG, KT in ((128, 16), (32, 16), (8, 16)):
    for scope in ("per_file", "global"):
        o = run(QG, KT, scope); print(f"QG{QG}/KT{KT} {scope}: ", "; ".join(f"uniform d={dl}: keep {st.mean(x[0] for x in v):.3f} -> optimised {st.mean(x[1] for x in v):.3f}" for dl, v in o.items()))
