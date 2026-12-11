"""Staged bring-up of the K-group-64 kernels through gpu_guard (first non-ok step stops). usage: g64_stepwise.py LIB_SUFFIX (e.g. 24 -> xfa/libxg_g64_24.so)"""
import sys, os; sys.path.insert(0, os.path.dirname(__file__)); import gpu_guard as G, json
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PY = "/data/xepiflow/.venv/bin/python"; lib = f"{R}/xfa/libxg_g64_{sys.argv[1]}.so"; log = []
def step(label, args, timeout=600):
    rc, o, e, st = G.run(1, [PY, "bench/t_g64.py"] + args, env={"PATH": "/usr/bin:/bin", "HOME": os.environ["HOME"], "XG_LIB": lib}, timeout=timeout, label=f"g64 {sys.argv[1]} {label}", cwd=R)
    txt = "\n".join(l for l in (o + e).splitlines() if "Warn" not in l); print(f"[{st}] {label}\n{txt[-1200:]}", flush=True); log.append(dict(label=label, status=st, out=txt[-2000:]))
    if st != "ok": print(f"STOP at '{label}' ({st}); later steps NOT submitted"); sys.exit(1)
if G.quarantined(1): print("card1 quarantined"); sys.exit(1)
for a in (["8", "8", "256", "0.9"], ["13", "16", "512", "0.9"], ["1000", "1024", "5376", "0.9"]):
    for r in range(2): step("quant " + " ".join(a) + f" rep{r}", ["quant"] + a)
for kk in (128, 1024):
    for case in ("tern", "full"):
        for r in range(2): step(f"gemm {kk} {case} rep{r}", ["gemm", str(kk), case])
for r in range(2): step(f"conn rep{r}", ["conn"])
for r in range(3): step(f"perf rep{r}", ["perf"], 900)
