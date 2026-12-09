"""Device-timeline gap analysis of a PROF_TRACE chrome trace: busy union vs span, idle gaps, who precedes/follows big gaps, per-category busy time."""
import json, sys, collections
t = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "/data/xepiflow/prof_trace.json"))["traceEvents"]
cats = collections.Counter(e.get("cat") for e in t if e.get("ph") == "X"); print("categories:", cats.most_common(8))
dev = [e for e in t if e.get("ph") == "X" and e.get("cat") in ("kernel", "gpu_memcpy", "gpu_memset", "xpu_runtime_kernel", "Kernel", "Memcpy", "Memset") and "dur" in e]
print("device events:", len(dev))
if not dev: dev = [e for e in t if e.get("ph") == "X" and isinstance(e.get("args"), dict) and ("queue" in e["args"] or "device" in e["args"])]; print("fallback events:", len(dev))
dev.sort(key=lambda e: e["ts"])
# find the sampling window = longest stretch with continuous activity (split at gaps > 1 s)
segs = []; cur = [dev[0]]
for e in dev[1:]:
    if e["ts"] - (cur[-1]["ts"] + cur[-1]["dur"]) > 1e6: segs.append(cur); cur = [e]
    else: cur.append(e)
segs.append(cur); seg = max(segs, key=lambda s: sum(x["dur"] for x in s)); print("segments:", len(segs), "chosen span %.2f s, events %d" % ((seg[-1]["ts"] + seg[-1]["dur"] - seg[0]["ts"]) / 1e6, len(seg)))
# busy union
busy = 0; end = seg[0]["ts"]; gaps = []; prev = None
for e in seg:
    s, d = e["ts"], e["dur"]
    if s > end: gaps.append((s - end, prev, e)); busy += d; end = s + d
    elif s + d > end: busy += s + d - end; end = s + d
    prev = e
span = seg[-1]["ts"] + seg[-1]["dur"] - seg[0]["ts"]; sumdur = sum(e["dur"] for e in seg)
print(f"span {span/1e6:.2f} s | busy(union) {busy/1e6:.2f} s | idle {100*(span-busy)/span:.1f}% | sum of durations {sumdur/1e6:.2f} s (overlap factor {sumdur/busy:.3f})")
g = sorted(gaps, key=lambda x: -x[0]); tot = sum(x[0] for x in gaps)
for lo, hi in ((0, 5), (5, 20), (20, 100), (100, 1000), (1000, 1e9)):
    sel = [x for x in gaps if lo <= x[0] < hi]; print(f"gaps {lo:>5}-{hi:<9} us: n={len(sel):7d} total {sum(x[0] for x in sel)/1e3:9.1f} ms")
print("total idle %.1f ms over %d gaps" % (tot / 1e3, len(gaps)))
nm = lambda e: (e["name"][:60] if e else "-")
c = collections.Counter()
for d, p, n in gaps: c[(nm(p), nm(n))] += d
print("idle time by (prev kernel -> next kernel), top 12:")
for (a, b), v in c.most_common(12): print(f"  {v/1e3:8.1f} ms  {a}  ->  {b}")
cd = collections.Counter(); cn = collections.Counter()
for e in seg: cd[e["name"][:60]] += e["dur"]; cn[e["name"][:60]] += 1
print("top device time:"); [print(f"  {v/1e3:9.1f} ms  n={cn[k]:6d}  {k}") for k, v in cd.most_common(14)]
