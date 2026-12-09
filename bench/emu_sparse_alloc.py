"""Per-(file=block x step, head) sparse-attention error vs keep ratio rho on captured Q/K/V (CPU, float): is the error homogeneous across heads/blocks/steps?
Writes /data/xepiflow/sparse_alloc.json. error = relative L2 of tile-sparse (top-rho tile-mean selection + representative tiles + exact sinks) vs dense, NQT random 64-token query tiles."""
import sys, json, math, glob, os, statistics as st, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
torch.set_num_threads(12); torch.manual_seed(0)
import importlib.util
spec = importlib.util.spec_from_file_location("es", os.path.join(os.path.dirname(__file__), "emu_sparse.py"))
src = open(os.path.join(os.path.dirname(__file__), "emu_sparse.py")).read().split("res = collections.defaultdict")[0]   # reuse defs only
ns = {}; exec(src.replace("FILES = sys.argv[1:] or", "FILES = []; _x ="), ns); sparse_attn = ns["sparse_attn"]; V0 = 506; T = 64; NQT = 12
RHOS = (0.2, 0.3, 0.4, 0.6); files = sorted(glob.glob("/data/xepiflow/qkv/s*_b*.pt")); out = {}
for f in files:
    key = os.path.basename(f)[:-3]; d = torch.load(f, map_location="cpu"); L = d["q"].shape[2]; sc = 1 / math.sqrt(128); nvid = ((L - V0) // T) * T; nt = nvid // T
    tiles = torch.randperm(nt)[:NQT].tolist(); out[key] = {}
    for h in range(d["q"].shape[1]):
        q0, k0, v0 = d["q"][0, h].float(), d["k"][0, h].float(), d["v"][0, h].float()
        out[key][h] = {str(r): sparse_attn(q0, k0, v0, r, tiles, sc) for r in RHOS}
    e = {r: [out[key][h][str(r)] for h in out[key]] for r in RHOS}
    print(key, " ".join(f"rho{r}: mean {st.mean(v):.3f} min {min(v):.3f} max {max(v):.3f}" for r, v in e.items()), flush=True)
    json.dump(out, open("/data/xepiflow/sparse_alloc.json", "w"))
