"""Cross-structure search on GPU1 (card1, 120 W): runs each attention STRUCTURE (FAI2 reference, FAI8 compressed Oacc, Split-KV FSK, K/V-centric KVC with SLM/global state, GEMM-style GK1/GK2) over its parameter grid;
per point: kernel-error check (GPU error -> record culprit and abort), timing, relL2 gate (<0.02). Output: bench/autosearch_out/structures_card1_120W.{json,md}. Interruptible (results written after every point)."""
import subprocess, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gpu_guard as GG
R = "/home/shi3z/xepiflow"; LIB = "/home/shi3z/xepiflow/xfa"; OUT = f"{R}/bench/autosearch_out"; os.makedirs(OUT, exist_ok=True)
PY = "/data/xepiflow/.venv/bin/python"; ENV0 = {"HOME": os.environ["HOME"], "PATH": "/usr/bin:/bin", "ZE_AFFINITY_MASK": "1"}
grid = []
for G, NB in ((2, 4), (2, 3)): grid.append(("FAI2", f"G{G} NB{NB}", "as_worker.py", f"{G} {NB}", "libxfa10.so", 16))
for G, NB in ((2, 4), (2, 3)): grid.append(("FAI8(M=2,fp16 Oacc)", f"G{G} NB{NB}", "as_worker.py", f"{G} {NB}", "libxfa_f8m2.so", 64))
for KS in (1, 2, 4, 12): grid.append(("Split-KV", f"G2 NB4 KS{KS}", "fsk_attn.py", f"2 4 {KS}", "libxfa_search.so", 192))
for G, NQ, GS in ((1, 1, 0), (1, 2, 0), (1, 3, 0), (2, 1, 0), (1, 2, 1), (1, 3, 1)): grid.append(("K/V-centric", f"G{G} NQ{NQ} {'global' if GS else 'SLM'}", "kvc_attn.py", f"{G} {NQ} {GS}", "libxfa_search.so", 24))
grid.append(("GEMM-style A", "RT2 KS12 G2 NB2=4 HC8", "gemm_attn.py", "2 4 12 2 4 8", "libxfa_search.so", 192))
rows = []
for fam, cfg, script, args, lib, al in grid:
    env = dict(ENV0, XFA_LP_ALIGN=str(al), XFA_LIB=f"{LIB}/{lib}")
    rc_, so, se, st = GG.run(1, [PY, f"{R}/bench/{script}"] + args.split(), env=env, timeout=400, label=f"structure:{fam}:{cfg}")
    out = (so + se).strip().splitlines()[-1] if (so + se).strip() else ""
    if st == "REFUSED": print("card1 quarantined -> search stops (no job submitted)", flush=True); break
    chk = type("C", (), {"returncode": 0 if st in ("ok", "failed") else 3, "stdout": st + " " + se[-300:]})()
    m = re.search(r"([0-9.]+) ms", out) if script != "gemm_attn.py" else re.search(r"total ([0-9.]+) ms", out); e = re.search(r"relL2 ([0-9.]+)", out)
    row = dict(family=fam, cfg=cfg, ms=float(m.group(1)) if m else None, relL2=float(e.group(1)) if e else None, lib=lib, align=al, raw=out[:200])
    row["gate_ok"] = bool(row["relL2"] is not None and row["relL2"] < 0.02)
    if chk.returncode != 0: row["GPU_ERROR"] = chk.stdout[-300:]; rows.append(row); open(f"{OUT}/structures_CULPRIT.txt", "w").write(json.dumps(row)); print("GPU ERROR, abort", row, flush=True); break
    rows.append(row); print(f"{fam:22s} {cfg:26s} {row['ms']} ms relL2 {row['relL2']}", flush=True)
    json.dump(rows, open(f"{OUT}/structures_card1_120W.json", "w"), indent=1)
ok = sorted([r for r in rows if r["ms"] and r["gate_ok"]], key=lambda r: r["ms"])
open(f"{OUT}/structures_card1_120W.md", "w").write("card1 (0000:08:00.0) 120 W, real q/k/v s0_b10, kernel-level relL2 gate <0.02 (video gate separate)\n\n| rank | family | cfg | ms | relL2 |\n|---|---|---|---|---|\n" + "\n".join(f"| {i+1} | {r['family']} | {r['cfg']} | {r['ms']:.1f} | {r['relL2']:.5f} |" for i, r in enumerate(ok)) + "\n")
