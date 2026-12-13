"""card0/200W FAT production trace -> time budget. Loads prof_trace.json, picks the sampling window, classifies device kernels, dumps JSON for the budget."""
import json, sys, collections, re, pickle
t = json.load(open("/data/xepiflow/prof_trace.json"))["traceEvents"]
cpu = {}
for e in t:
    if e.get("cat") == "cpu_op": cpu[e["args"].get("External id")] = e
dev = [e for e in t if e.get("ph") == "X" and e.get("cat") in ("kernel", "gpu_memcpy", "gpu_memset") and "dur" in e]
dev.sort(key=lambda e: e["ts"])
segs = []; cur = [dev[0]]
for e in dev[1:]:
    if e["ts"] - (cur[-1]["ts"] + cur[-1]["dur"]) > 1e6: segs.append(cur); cur = [e]
    else: cur.append(e)
segs.append(cur)
print("segments", [(len(s), round(sum(x["dur"] for x in s) / 1e6, 2)) for s in segs])
rows = []
for s in segs:
    pass
seg = max(segs, key=lambda s: sum(x["dur"] for x in s))
out = []
for e in seg:
    c = cpu.get(e["args"].get("External id"))
    out.append((e["ts"], e["dur"], e["name"], e.get("cat"), c["name"] if c else None, (c["args"].get("Input Dims") if c else None), e["args"].get("stream"), e.get("tid")))
pickle.dump(out, open("/tmp/c0_seg.pkl", "wb")); print("saved", len(out))
