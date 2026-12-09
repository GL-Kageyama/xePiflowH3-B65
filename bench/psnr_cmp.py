"""PSNR / relative L2 over ALL decoded frames between manifests' configs and dense_a (same seed). usage: psnr_cmp.py manifest1 [manifest2 ...]  (dense_a taken from the first manifest)"""
import sys, collections, numpy as np, av
def frames(p): c = av.open(p); return np.stack([f.to_ndarray(format="rgb24") for f in c.decode(video=0)]).astype(np.float32)
m = collections.defaultdict(dict)
for mf in sys.argv[1:]:
    for l in open(mf):
        s, n, f = l.split(); m[s].setdefault(n, f)
names = sorted({n for v in m.values() for n in v if n != "dense_a" and n != "dense_b"})
for n in names:
    ps, rl = [], []
    for s, v in sorted(m.items()):
        if n in v and "dense_a" in v:
            a = frames(v["dense_a"]); b = frames(v[n]); mse = ((a - b) ** 2).mean(); ps.append(10 * np.log10(255 ** 2 / mse)); rl.append(np.sqrt(((a - b) ** 2).sum() / (a ** 2).sum()))
    print(f"{n:26s} PSNR per seed {[round(float(x),1) for x in ps]} mean {np.mean(ps):.1f} dB | rel-L2 {[round(float(x),3) for x in rl]} mean {np.mean(rl):.3f}")
