"""depth_run.py TAG SEED [cfg-json]: write /data/xepiflow/depth.cfg, run the pi-H3 2-step sampler (cond cache, same settings as the gate) up to SaveLatent (no VAE/DWD decode), print the latent path.
usage as module: run(tag, seed, cfg) -> latent file path"""
import json, sys, os, time, urllib.request
ROOT = os.path.dirname(os.path.abspath(__file__)) + "/.."
URL = "http://127.0.0.1:8189"
def build(name, seed):
    src = open(ROOT + "/run_pih3.py").read().split("def post")[0]
    env = {"COND_CACHE": "1", "SALT": "1", "FSS": "0.5000000000000002"}
    old = dict(os.environ); os.environ.update(env); argv = sys.argv; sys.argv = ["run_pih3.py", name, "864", "480", "124", str(seed)]
    ns = {}; exec(src, ns); sys.argv = argv; os.environ.clear(); os.environ.update(old)
    g = ns["g"]
    for k in ("12", "13", "14", "15"): g.pop(k, None)
    g["16"] = {"class_type": "LatentDump", "inputs": {"samples": ["11", 0], "prefix": name}}
    return g
def post(p, d):
    r = urllib.request.Request(URL + p, data=json.dumps(d).encode(), headers={"Content-Type": "application/json"}); return json.load(urllib.request.urlopen(r))
def run(tag, seed, cfg=None):
    path = "/data/xepiflow/depth.cfg"
    if cfg is None:
        if os.path.exists(path): os.remove(path)
    else:
        c = dict(cfg); c["tag"] = tag; open(path, "w").write(json.dumps(c)); time.sleep(1.1)
    t0 = time.time(); pid = post("/prompt", {"prompt": build(tag, seed)})["prompt_id"]
    while True:
        h = json.load(urllib.request.urlopen(URL + "/history/" + pid))
        if pid in h: break
        time.sleep(1)
    h = h[pid]
    if h["status"]["status_str"] != "success": raise RuntimeError(json.dumps(h["status"]["messages"][-3:])[:1500])
    out = h["outputs"]["16"] if "16" in h["outputs"] else h["outputs"]
    return time.time() - t0, h
if __name__ == "__main__":
    tag, seed = sys.argv[1], int(sys.argv[2]); cfg = json.loads(sys.argv[3]) if len(sys.argv) > 3 else None
    w, h = run(tag, seed, cfg); print(json.dumps({"tag": tag, "wall": round(w, 1)})); print(json.dumps(h["outputs"])[:300])
