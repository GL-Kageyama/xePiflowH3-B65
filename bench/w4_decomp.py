"""Error decomposition of W4A4 per layer (real checkpoint weights; activations from file ACTS=dir (hook-captured) else SYNTHETIC heavy-tailed gaussian). usage: w4_decomp.py [acts_dir]"""
import sys, os, json, struct, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
from comfy_kitchen.backends.eager.convrot_w4a4 import _build_hadamard
p = "/data/xepiflow/ComfyUI/models/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors"
fh = open(p, "rb"); n = struct.unpack("<Q", fh.read(8))[0]; hd = json.loads(fh.read(n)); base = 8 + n
def get(k):
    v = hd[k]; fh.seek(base + v["data_offsets"][0]); b = bytearray(fh.read(v["data_offsets"][1] - v["data_offsets"][0]))
    return torch.frombuffer(b, dtype={"I8": torch.int8, "F32": torch.float32}[v["dtype"]]).reshape(v["shape"])
dev = "xpu"; torch.manual_seed(0); acts = sys.argv[1] if len(sys.argv) > 1 else None
def rq(t, bits, dim=-1, group=None):
    m = 2 ** (bits - 1) - 1
    if group: sh = t.shape; t = t.reshape(*sh[:-1], sh[-1] // group, group)
    s = (t.abs().amax(-1, keepdim=True) / m).clamp_(min=1e-10); q = torch.round(t / s).clamp_(-m, m) * s
    return q.reshape(sh) if group else q
H = _build_hadamard(256, device=dev, dtype=torch.bfloat16)
rows = []
NAMES = sorted(f[:-3] for f in os.listdir(acts)) if acts and os.path.isdir(acts) else ["blocks.2.mlp.fc1", "blocks.25.mlp.fc1", "blocks.25.attn.qkv_proj", "blocks.25.mlp.fc2", "blocks.40.attn.out_proj"]
for name in NAMES:
    w = get(name + ".weight").to(dev); ws = get(name + ".weight_scale").to(dev); N, K = w.shape
    wf = w.float() * ws.reshape(-1, 1)                                             # rotated-basis float weight
    if acts and os.path.exists(f"{acts}/{name}.pt"): x = torch.load(f"{acts}/{name}.pt").to(dev); src = "REAL"
    else: x = (torch.randn(1024, K, device=dev) * (1 + 3 * (torch.rand(1, K, device=dev) > 0.995).float())).to(torch.bfloat16); src = "synthetic"
    xr = torch.matmul(x.reshape(-1, K // 256, 256), H).reshape(-1, K).float()                      # rotated activation
    ref = xr @ wf.t()
    err = lambda xa, wa, extra=0: (((xa @ wa.t() + extra) - ref).norm() / ref.norm()).item()
    r = {"A W8A8": err(rq(xr, 8), wf), "B W4A8": err(rq(xr, 8), rq(wf, 4)), "C W8A4": err(rq(xr, 4), wf), "D W4A4": err(rq(xr, 4), rq(wf, 4)),
         "F W4A4 w-group128": err(rq(xr, 4), rq(wf, 4, group=128))}
    ch = xr.abs().amax(0); top = ch.topk(max(1, K // 100)).indices; mk = torch.zeros(K, dtype=torch.bool, device=dev); mk[top] = True
    xa4 = rq(xr * (~mk), 4) + rq(xr * mk, 8); wm = rq(wf * (~mk), 4) + rq(wf * mk, 8); r["G W4A4 +1% ch int8"] = err(xa4, wm)
    r["H W4A4 act-group64"] = err(rq(xr, 4, group=64), rq(wf, 4, group=128))
    U, S, V = torch.svd_lowrank(wf, q=48, niter=3); U, S, V = U[:, :32], S[:32], V[:, :32]; L = (U * S) @ V.t()    # rank-32 branch (kept in float here)
    xa = rq(xr, 4); r["E W4A4+SVD32(w)"] = err(xa, rq(wf - L, 4), xr @ L.t()); r["E2 +SVD32, acts fp"] = err(xr, rq(wf - L, 4), 0) if False else err(xa, rq(wf - L, 4), xa @ L.t())
    rows.append((name, src, r))
    print(f"{name:26s} [{src}] " + " | ".join(f"{k} {v:.4f}" for k, v in r.items()), flush=True)
