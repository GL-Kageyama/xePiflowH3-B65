"""Staged W4A4 bring-up through gpu_guard. Stops at the FIRST non-ok step (fault -> quarantine; failure -> stop). Nothing is submitted while card1 is quarantined.
0 fresh-process health  1 A: xg_quant4 alone vs CPU reference (3 sizes x 3 repeats, new process each)  2 B: s4 GEMM alone on CPU-packed input (ternary exact + full range, x3)
3 C: connect (exactness in w4a4_gemm.py) then real shapes, s8 first then s4, 3 repeats  -> per-part times (quant+pack | GEMM incl. fused scale epilogue). Run ONLY after the human reports the GPU recovered.
usage: python3 bench/w4a4_stepwise.py [--upto A|B|C]"""
import sys, os, json, time, subprocess; sys.path.insert(0, os.path.dirname(__file__)); import gpu_guard as G
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PY = "/data/xepiflow/.venv/bin/python"; upto = sys.argv[sys.argv.index("--upto") + 1] if "--upto" in sys.argv else "C"
S4 = f"{R}/xfa/libxg_test_s4.so"; S8 = f"{R}/xfa/libxg_test.so"; log = []
def step(label, argv, lib=None, timeout=600):
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ["HOME"]}; env.update({"XG_LIB": lib} if lib else {})
    rc, o, e, st = G.run(1, argv, env=env, timeout=timeout, label=label, cwd=R); txt = "\n".join(l for l in (o + e).splitlines() if "Warn" not in l)
    print(f"[{st}] {label}\n{txt[-1500:]}", flush=True); log.append(dict(label=label, status=st, rc=rc, out=txt[-3000:]))
    json.dump(log, open(f"{R}/bench/autosearch_out/w4a4_stepwise.json", "w"), indent=1)
    if st != "ok": print(f"STOP at '{label}' (status {st}); later steps NOT submitted"); sys.exit(1)
    return txt
# step 0: fresh-process health (its own subprocesses; refuses within 10 min of a kernel error; never SIGKILL)
r = subprocess.run([sys.executable, f"{R}/bench/gpu_health.py", "1"], capture_output=True, text=True); print(r.stdout[-800:])
if r.returncode: print("health check not clean -> nothing submitted"); sys.exit(1)
if G.quarantined(1): print("card1 still quarantined: run `python3 bench/gpu_guard.py clear 1` after the human confirms recovery"); sys.exit(1)
for (m, mp, k) in ((8, 8, 256), (13, 16, 512), (1000, 1024, 5376)):
    for rep in range(3): step(f"A quant4 M={m} Mpad={mp} K={k} rep{rep}", [PY, "bench/t_quant4.py", str(m), str(mp), str(k)], S4)
if upto == "A": sys.exit(0)
for kk in (128, 1024):
    for case in ("tern", "full"):
        for rep in range(3): step(f"B s4gemm Klog={kk} {case} rep{rep}", [PY, "bench/t_s4gemm.py", str(kk), case], S4)
if upto == "B": sys.exit(0)
step("C real shapes s8 (baseline, same harness)", [PY, "bench/w4a4_gemm.py", "s8"], S8, 900)
for rep in range(3): step(f"C real shapes s4 rep{rep}", [PY, "bench/w4a4_gemm.py", "s4"], S4, 900)
