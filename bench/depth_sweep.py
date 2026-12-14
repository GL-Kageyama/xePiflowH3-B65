"""depth_sweep.py OUT.jsonl SEED part pass_list block_list : skip (pass,block,part) one at a time, record relL2 of both final latents vs ref_a (no skip). Aborts on a kernel-log GPU error."""
import sys, json, os, subprocess, torch
sys.path.insert(0, os.path.dirname(__file__)); import depth_run
out, seed, part = sys.argv[1], int(sys.argv[2]), sys.argv[3]
passes = [int(x) for x in sys.argv[4].split(",")]; blocks = [int(x) for x in sys.argv[5].split(",")] if "," in sys.argv[5] or sys.argv[5].isdigit() else list(range(*map(int, sys.argv[5].split("-"))))
ref = torch.load("/data/xepiflow/depth/ref_a.pt"); done = set()
if os.path.exists(out): done = {(r["pass"], r["block"], r["part"]) for r in map(json.loads, open(out))}
for p in passes:
    for b in blocks:
        if (p, b, part) in done: continue
        subprocess.run(["./bench/kchk.sh", "mark"]); tag = f"sw_{part}_{p}_{b}"
        w, _ = depth_run.run(tag, seed, {"skip": [[p, b, part]]})
        if subprocess.run(["./bench/kchk.sh", "check"]).returncode != 0: print("ABORT gpu error", tag, flush=True); sys.exit(3)
        y = torch.load(f"/data/xepiflow/depth/{tag}.pt"); os.remove(f"/data/xepiflow/depth/{tag}.pt")
        rel = [((a - r).norm() / r.norm()).item() for a, r in zip(y, ref)]
        open(out, "a").write(json.dumps({"pass": p, "block": b, "part": part, "rel_video": rel[0], "rel_audio": rel[1], "wall": round(w, 1)}) + "\n"); print(tag, ["%.3e" % x for x in rel], flush=True)
print("SWEEP-DONE", flush=True)
