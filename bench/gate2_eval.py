import sys, collections, numpy as np, torch, av, lpips
IDX = np.linspace(0, 123, 8).round().astype(int)
def frames(p): c = av.open(p); return np.stack([f.to_ndarray(format="rgb24") for f in c.decode(video=0)])
net = lpips.LPIPS(net="alex", verbose=False)
def lp(a, b):
    t = lambda x: torch.from_numpy(x[IDX]).permute(0, 3, 1, 2).float() / 127.5 - 1
    with torch.no_grad(): return net(t(a), t(b)).mean().item()
def ps(a, b): return 10 * np.log10(255 ** 2 / ((a.astype(np.float32) - b.astype(np.float32)) ** 2).mean())
m = collections.defaultdict(dict)
for l in open(sys.argv[1] + "/manifest.txt"): s, n, f = l.split(); m[s].setdefault(n, f)
ctl = [lp(frames(v["dense_a"]), frames(v["dense_b"])) for v in m.values() if "dense_a" in v and "dense_b" in v]; print("control dense_a vs dense_b LPIPS:", [round(x, 4) for x in ctl])
seeds = sorted(s for s, v in m.items() if "dense_a" in v and "XGOFF_dense" in v); print("seeds with floor:", seeds)
D = {s: frames(m[s]["dense_a"]) for s in seeds}; floor = {s: lp(frames(m[s]["XGOFF_dense"]), D[s]) for s in seeds}; fp = {s: ps(frames(m[s]["XGOFF_dense"]), D[s]) for s in seeds}
print("floor LPIPS per seed", {s: round(floor[s], 3) for s in seeds}, "mean %.4f | PSNR mean %.1f dB" % (np.mean(list(floor.values())), np.mean(list(fp.values()))))
for n in sorted({n for v in m.values() for n in v if n[0] in "E"}):
    d, dp = [], []
    for s in seeds:
        if n in m[s]: f = frames(m[s][n]); d.append(lp(f, D[s]) - floor[s]); dp.append(ps(f, D[s]) - fp[s])
    A = float(np.mean(d)); se = float(np.std(d, ddof=1) / np.sqrt(len(d))) if len(d) > 1 else float("nan")
    print(f"{n:26s} n={len(d)} per-seed (LPIPS-floor) {[round(x,3) for x in d]} mean {A:+.4f} (SE {se:.3f}) | dPSNR vs floor mean {np.mean(dp):+.1f} dB -> {'PASS' if A <= 0.02 else 'FAIL'}")
