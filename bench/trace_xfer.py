"""Attribute host<->device copies (D2M/M2D) and the idle gap before them to Python call sites via External id -> cpu_op -> python parent chain."""
import json, collections, sys
t = json.load(open("/data/xepiflow/prof_trace.json"))["traceEvents"]
pf = {}; cpu = {}
for e in t:
    c = e.get("cat")
    if c == "python_function": pf[e["args"]["Python id"]] = e
    elif c == "cpu_op": cpu[e["args"].get("External id")] = e
dev = sorted((e for e in t if e.get("cat") in ("kernel", "gpu_memcpy", "gpu_memset")), key=lambda e: e["ts"])
# call stacks by time containment on the issuing thread (cpu_op has no python parent id)
need = collections.defaultdict(list)   # tid -> [(ts, eid)]
for e in dev:
    if e["cat"] == "gpu_memcpy" and any(k in e["name"] for k in ("D2M", "M2D", "H2D", "D2H")):
        op = cpu.get(e["args"].get("External id"))
        if op: need[op["tid"]].append((op["ts"], e["args"]["External id"]))
pft = collections.defaultdict(list)
for p in pf.values(): pft[p["tid"]].append(p)
STK = {}
for tid, lst in need.items():
    evs = sorted(pft.get(tid, []), key=lambda p: (p["ts"], -p["dur"])); st = []; k = 0
    for ts, eid in sorted(lst):
        while k < len(evs) and evs[k]["ts"] <= ts: st.append(evs[k]); k += 1
        while st and st[-1]["ts"] + st[-1]["dur"] < ts: st.pop()
        STK[eid] = [x["name"] for x in reversed(st)][:60]
def stack(eid, depth=60): return STK.get(eid, [])
KEEP = ("comfy", "custom_nodes", "int8fast", "piFlow", "ComfyUI", "sparse", "xfa", "rms_rope", "mlp_chunk", "sol_h3", "dwd", "model.py", "ops.py", "sampler", "execution")
agg = collections.defaultdict(lambda: [0.0, 0, 0.0]); prev_end = dev[0]["ts"]
for e in dev:
    gap = max(0.0, e["ts"] - prev_end)
    if e["cat"] == "gpu_memcpy" and ("D2M" in e["name"] or "M2D" in e["name"] or "H2D" in e["name"] or "D2H" in e["name"]):
        st = [s for s in stack(e["args"].get("External id")) if any(k in s for k in KEEP)]
        key = (e["name"][:7], " < ".join(s.split(": ")[-1] + "@" + s.split("(")[0].split("/")[-1] for s in st[:3]) or "(no python frame)")
        a = agg[key]; a[0] += e["dur"]; a[1] += 1; a[2] += gap
    prev_end = max(prev_end, e["ts"] + e["dur"])
print("host<->device copies by call site: copy ms, n, preceding idle ms")
for (k, s), (d, n, g) in sorted(agg.items(), key=lambda x: -(x[1][0] + x[1][2]))[:16]: print(f"{d/1e3:8.1f} {n:6d} {g/1e3:8.1f}  {k}  {s[:170]}")
print("TOTAL copy ms %.1f, preceding idle ms %.1f" % (sum(v[0] for v in agg.values()) / 1e3, sum(v[2] for v in agg.values()) / 1e3))
