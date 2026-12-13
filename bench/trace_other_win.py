"""Non-GEMM/non-attention device time attributed to python call sites (time containment on issuing thread)."""
import json, collections
t = json.load(open("/data/xepiflow/prof_trace.json"))["traceEvents"]
cpu = {}; pf = collections.defaultdict(list)
for e in t:
    c = e.get("cat")
    if c == "cpu_op": cpu[e["args"].get("External id")] = e
    elif c == "python_function": pf[e["tid"]].append(e)
for k in pf: pf[k].sort(key=lambda p: (p["ts"], -p["dur"]))
SKIP = ("XG", "FAI2", "FAS")
W0,W1=map(float,open("/tmp/c0_window.txt").read().split())
dev = [e for e in t if W0<=e["ts"]<=W1 and e.get("cat") in ("kernel", "gpu_memcpy", "gpu_memset") and not e["name"].startswith(SKIP) and "gemm_kernel" not in e["name"] and "micro_sdpa" not in e["name"]]
need = collections.defaultdict(list)
for e in dev:
    op = cpu.get(e["args"].get("External id"))
    if op: need[op["tid"]].append((op["ts"], id(e), e, op))
USE = ("custom_nodes", "comfy/ldm", "comfy/ops", "ComfyUI/comfy", "int8fast", "xfa_", "mlp_chunk", "rms_rope", "sparse", "sol_h3", "dwd", "model.py", "ops.py", "_activations")
res = collections.defaultdict(lambda: [0.0, 0])
for tid, lst in need.items():
    evs = pf.get(tid, []); st = []; k = 0
    for ts, _, e, op in sorted(lst, key=lambda x: x[0]):
        while k < len(evs) and evs[k]["ts"] <= ts: st.append(evs[k]); k += 1
        while st and st[-1]["ts"] + st[-1]["dur"] < ts: st.pop()
        fr = []
        for x in reversed(st):
            f = x.get("_u")
            if f is None: f = x["_u"] = any(u in x["name"] for u in USE)
            if f:
                fr.append(x["name"])
                if len(fr) == 2: break
        site = " < ".join(f.split("): ")[-1] + "@" + f.split("(")[0].split("/")[-1] for f in fr[:2]) or "(no frame)"
        r = res[(op["name"].replace("aten::", ""), site)]; r[0] += e["dur"]; r[1] += 1
tot = sum(v[0] for v in res.values()); print("attributed non-GEMM/attn device time %.2f s" % (tot / 1e6))
for (o, s), (d, n) in sorted(res.items(), key=lambda x: -x[1][0])[:34]: print(f"{d/1e3:8.1f} ms n={n:5d}  {o:14s} {s[:150]}")
