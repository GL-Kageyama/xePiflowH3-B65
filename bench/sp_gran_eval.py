import json, math, statistics as st, sys
res = json.load(open("/data/xepiflow/sp_gran.json")); QGS = [128, 64, 32, 16, 8]; KTS = [16, 32, 64]; DEL = [0.002, 0.01, 0.03, 0.1, 0.3]
def keep_at(points, target):   # points [(err, keep)] ascending in err; log-log interpolation; None if target outside
    points = sorted(points); 
    if target < points[0][0]: return None
    if target > points[-1][0]: return points[-1][1]
    for (e0, k0), (e1, k1) in zip(points, points[1:]):
        if e0 <= target <= e1:
            t = (math.log(target) - math.log(e0)) / (math.log(e1) - math.log(e0)) if e1 > e0 else 0; return k0 + t * (k1 - k0)
for metric, idx, targets in (("attention relL2", 1, (0.01, 0.02, 0.04)), ("out_proj contribution / ||Y_total||", 2, (0.002, 0.005, 0.01))):
    print(f"\n== oracle keep fraction at equal {metric} (mean over {sum(len(v) for v in res.values())} head-samples; '-' = target below the smallest delta point)")
    print("QG  KT   " + "   ".join(f"err<={t}" for t in targets))
    for QG in QGS:
        for KT in KTS:
            row = []
            for t in targets:
                vals = []
                for fk, hs in res.items():
                    for h, r in hs.items():
                        pts = [(max(r[f"{QG}_{KT}_{dl}"][idx], 1e-9), r[f"{QG}_{KT}_{dl}"][0]) for dl in DEL]; kp = keep_at(pts, t)
                        if kp is not None: vals.append(kp)
                row.append(f"{st.mean(vals):.3f}(n={len(vals)})" if vals else "-")
            print(f"{QG:3d} {KT:3d}  " + "   ".join(row))
# per step/block spread for QG=128,KT=16 vs QG=16,KT=16 at attention 0.02
print("\nper file (mean keep at attn relL2 0.02): QG128/KT16 | QG32/KT16 | QG8/KT16 | QG128/KT64")
for fk, hs in sorted(res.items()):
    out = []
    for QG, KT in ((128, 16), (32, 16), (8, 16), (128, 64)):
        vals = [keep_at([(max(r[f"{QG}_{KT}_{dl}"][1], 1e-9), r[f"{QG}_{KT}_{dl}"][0]) for dl in DEL], 0.02) for r in hs.values()]; vals = [v for v in vals if v is not None]
        out.append(f"{st.mean(vals):.3f}" if vals else "-")
    print(fk, " | ".join(out))
# calibration/evaluation parity consistency: error on even vs odd query groups at the same selection
d = [(r[f"128_16_0.03"][4], r[f"128_16_0.03"][5]) for hs in res.values() for r in hs.values()]
print("\nparity check QG128/KT16 delta .03: mean relL2 even-groups %.4f odd-groups %.4f" % (st.mean(a for a, b in d), st.mean(b for a, b in d)))
