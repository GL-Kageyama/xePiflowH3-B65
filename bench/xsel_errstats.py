"""per (step,block,head) relL2 distribution from a diag jsonl: overall mean/p50/p95/p99/max, per step, per block-group, worst heads. usage: xsel_errstats.py file.jsonl"""
import sys, json, numpy as np
R = [json.loads(l) for l in open(sys.argv[1])]; E = np.array([r["err"] for r in R]); st = np.array([r["step"] for r in R]); bl = np.array([r["blk"] for r in R])
pc = lambda x: "mean %.4f p50 %.4f p95 %.4f p99 %.4f max %.4f" % (x.mean(), np.median(x), np.percentile(x, 95), np.percentile(x, 99), x.max())
print(f"calls {len(R)} keep {R[0]['keep']} m {R[0]['m']}  (step,block,head) samples {E.size}"); print("all   ", pc(E))
for s in sorted(set(st)): print(f"step {s}", pc(E[st == s]))
for lo in range(2, 50, 8): m = (bl >= lo) & (bl < lo + 8); print(f"blk {lo:2d}-{min(lo+7,49):2d}", pc(E[m]))
hm = E.mean(0); print("per-head mean over layers/steps: min %.4f max %.4f ; worst 8 heads %s" % (hm.min(), hm.max(), [(int(i), round(float(hm[i]), 3)) for i in np.argsort(-hm)[:8]]))
print("calls with mean err > 0.1: %d ; (step,blk) worst 5: %s" % ((E.mean(1) > 0.1).sum(), [(int(st[i]), int(bl[i]), round(float(E[i].mean()), 3)) for i in np.argsort(-E.mean(1))[:5]]))
