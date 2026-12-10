import json, sys, collections
def load(p):
    t = json.load(open(p))["traceEvents"]; dev = [e for e in t if e.get("ph") == "X" and e.get("cat") in ("kernel", "gpu_memcpy")]
    big = [e for e in dev if e["name"].startswith("Memcpy M2D") and e["args"].get("bytes", 0) > 30e6]
    cut = max(e["ts"] + e["dur"] for e in big) if big else min(e["ts"] for e in dev)
    d = [e for e in dev if e["ts"] >= cut]      # denoise window only (after the weight upload)
    return d, (max(e["ts"] + e["dur"] for e in d) - cut) / 1e6
res = {}
for n, p in (("off", sys.argv[1]), ("on", sys.argv[2])):
    d, span = load(p); agg = collections.defaultdict(lambda: [0, 0.0, 0]); 
    for e in d:
        k = e["name"][:48]; a = agg[k]; a[0] += 1; a[1] += e["dur"] / 1e3; a[2] += e.get("args", {}).get("bytes", 0) or 0
    res[n] = (agg, span, len(d), sum(e["dur"] for e in d) / 1e6)
for n in ("off", "on"): print(f"{n}: window {res[n][1]:.2f} s, device events {res[n][2]}, busy-sum {res[n][3]:.2f} s")
ks = set(res["off"][0]) | set(res["on"][0]); rows = []
for k in ks:
    a = res["off"][0].get(k, [0, 0.0, 0]); b = res["on"][0].get(k, [0, 0.0, 0]); rows.append((b[1] - a[1], k, a, b))
print("\nlargest changes on-off (ms): kernel | n off->on | ms off->on | MB off->on")
for dlt, k, a, b in sorted(rows)[:10] + sorted(rows)[-10:]: print(f"{dlt:+9.1f}  {k:48s} n {a[0]:6d}->{b[0]:6d}  ms {a[1]:8.1f}->{b[1]:8.1f}  MB {a[2]/2**20:8.0f}->{b[2]/2**20:8.0f}")
