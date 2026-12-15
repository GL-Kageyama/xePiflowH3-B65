"""depth_multi.py OUT.jsonl SEED NAME=spec ... ; spec = comma list of pass:block:part (part all|attn|mlp), blocks may be ranges a-b: e.g. A1=1:7-12:attn . Records relL2 of both final latents vs the unskipped reference of the same seed (depth/ref_s<seed>.pt, created on first use)."""
import sys, json, os, subprocess, torch
sys.path.insert(0, os.path.dirname(__file__)); import depth_run
out, seed = sys.argv[1], int(sys.argv[2])
def parse(spec):
    sk = []
    for it in spec.split(","):
        p, b, part = it.split(":"); lo, hi = (map(int, b.split("-")) if "-" in b else (int(b), int(b)))
        sk += [[int(p), x, part] for x in range(lo, hi + 1)]
    return sk
def one(tag, cfg):
    subprocess.run(["./bench/kchk.sh", "mark"]); w, _ = depth_run.run(tag, seed, cfg)
    if subprocess.run(["./bench/kchk.sh", "check"]).returncode != 0: print("ABORT gpu error", tag, flush=True); sys.exit(3)
    y = torch.load(f"/data/xepiflow/depth/{tag}.pt"); return y, w
refp = f"/data/xepiflow/depth/ref_s{seed}.pt"
if not os.path.exists(refp):
    y, _ = one(f"ref_s{seed}", None)
for a in sys.argv[3:]:
    name, spec = a.split("=", 1); y, w = one(f"mu_{name}_s{seed}", {"skip": parse(spec)}); ref = torch.load(refp)
    rel = [((u - r).norm() / r.norm()).item() for u, r in zip(y, ref)]
    open(out, "a").write(json.dumps({"name": name, "seed": seed, "spec": spec, "rel_video": rel[0], "rel_audio": rel[1], "wall": round(w, 1)}) + "\n"); print(name, spec, ["%.3e" % x for x in rel], flush=True)
print("MULTI-DONE", flush=True)
