"""Pre-registered decision: PASS iff mean_salts LPIPS(D, dense_{a,b}) <= mean_salts LPIPS(dense_a, dense_b) + 0.02. LPIPS alex, 8 fixed frames."""
import sys, collections, numpy as np, torch, av, lpips
IDX = np.linspace(0, 123, 8).round().astype(int)
def frames(p):
    c = av.open(p); fr = [f.to_ndarray(format="rgb24") for f in c.decode(video=0)]
    return torch.from_numpy(np.stack([fr[min(i, len(fr) - 1)] for i in IDX])).permute(0, 3, 1, 2).float() / 127.5 - 1
net = lpips.LPIPS(net="alex", verbose=False)
m = collections.defaultdict(dict)
for l in open(sys.argv[1] + "/manifest.txt"):
    s, n, f = l.split(); m[s][n] = frames(f)
d = lambda a, b: net(a, b).mean().item()
d = lambda a, b: net(a, b).mean().item()
names = sorted({n for v in m.values() for n in v if not n.startswith("dense")})
noise = [d(v["dense_a"], v["dense_b"]) for s, v in sorted(m.items())]; N = float(np.mean(noise))
print(f"noise (dense_a vs dense_b) per SALT: {[round(x,4) for x in noise]}  mean {N:.4f}  threshold {N+0.02:.4f}")
for n in names:
    ap = []
    for s, v in sorted(m.items()):
        if n in v:
            with torch.no_grad(): ap.append((d(v[n], v["dense_a"]) + d(v[n], v["dense_b"])) / 2)
    A = float(np.mean(ap)); print(f"{n:24s} per SALT {[round(x,4) for x in ap]}  mean {A:.4f}  -> {'PASS' if A <= N + 0.02 else 'FAIL'}  (n_salts={len(ap)})")
