"""A4 activation-quantisation search on REAL captured activations (held-out rows), weights kept W8 (the int8 checkpoint dequantised) to isolate the activation error.
Search space: rotation {none, Hadamard-64/256/1024, block-PCA-256 (orthogonal, per 256-block eigenbasis of calibration covariance: same compute as the Hadamard matmul)} x K-group size of the per-token scale {full, 1024, 256, 64}
x static clip ratio {1.0, 0.9, 0.8} x SmoothQuant-style channel scale alpha {0, 0.3, 0.5}. Also: error attribution (which input channels carry the output error), outlier-channel analysis.
usage: w4_actsearch.py layer... ; writes bench/autosearch_out/w4_actsearch_<layer>.json"""
import sys, os, json, struct, torch, itertools, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
from comfy_kitchen.backends.eager.convrot_w4a4 import _build_hadamard
p = "/data/xepiflow/ComfyUI/models/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors"
fh = open(p, "rb"); n = struct.unpack("<Q", fh.read(8))[0]; hd = json.loads(fh.read(n)); base = 8 + n
def get(k):
    v = hd[k]; fh.seek(base + v["data_offsets"][0]); b = bytearray(fh.read(v["data_offsets"][1] - v["data_offsets"][0]))
    return torch.frombuffer(b, dtype={"I8": torch.int8, "F32": torch.float32}[v["dtype"]]).reshape(v["shape"])
dev = os.environ.get("W4_DEV", "xpu"); torch.manual_seed(0); OUT = os.path.join(os.path.dirname(__file__), "autosearch_out")
def qgroup(x, bits, group, clip):
    m = 2 ** (bits - 1) - 1; sh = x.shape; g = x.reshape(sh[0], -1, group) if group else x.reshape(sh[0], 1, -1)
    s = (g.abs().amax(-1, keepdim=True) * clip / m).clamp_(min=1e-10); return (torch.round(g / s).clamp_(-m, m) * s).reshape(sh)
rel = lambda a, b: ((a - b).norm() / b.norm()).item()
for name in sys.argv[1:]:
    w = get(name + ".weight").to(dev); ws = get(name + ".weight_scale").to(dev); N, K = w.shape
    wf = w.float() * ws.reshape(-1, 1); x = torch.load(f"/data/xepiflow/acts/{name}.pt").to(dev)
    H = _build_hadamard(256, device=dev, dtype=torch.bfloat16); wraw = (wf.reshape(N, K // 256, 256) @ H.float().t()).reshape(N, K)   # raw-basis weight
    xraw = x.float(); ntr = int(len(xraw) * 0.75); Xc, Xe = xraw[:ntr], xraw[ntr:]; ref = Xe @ wraw.t()
    sub = torch.randperm(N, device=dev)[:min(N, 4096)]; Wsub = wraw[sub]; refs = Xe @ Wsub.t()     # output-channel subsample for speed (error is relative)
    def rotations():
        yield "none", None
        def syl(n):
            h = torch.ones(1, 1)
            while h.shape[0] < n: h = torch.cat([torch.cat([h, h], 1), torch.cat([h, -h], 1)], 0)
            return (h / math.sqrt(n)).to(dev)
        for bs in (64, 256, 512, 1024, 2048, 4096, 8192):
            if K % bs == 0: yield f"had{bs}", syl(bs)
        # block-PCA-256 : per 256-block orthogonal eigenbasis of calibration covariance (ascending eigenvalue order reversed)
        Rs = []
        for b in range(K // 256):
            xb = Xc[:, b * 256:(b + 1) * 256]; C = xb.t() @ xb / len(xb); ev, U = torch.linalg.eigh(C.cpu().double()); Rs.append(U.flip(1).float().to(dev))
        yield "pca256", Rs
    res = []
    for rn, R in rotations():
        def rot(a):
            if R is None: return a
            if isinstance(R, list): return torch.cat([a[:, b * 256:(b + 1) * 256] @ R[b] for b in range(K // 256)], 1)
            bs = R.shape[0]; return (a.reshape(len(a), K // bs, bs) @ R).reshape(len(a), K)
        xc, xe, ww = rot(Xc), rot(Xe), rot(Wsub)
        for alpha in (0.0, 0.3, 0.5):
            if alpha == 0: sc = torch.ones(K, device=dev)
            else:
                ax = xc.abs().amax(0).clamp(min=1e-5); aw = ww.abs().amax(0).clamp(min=1e-5); sc = (ax.pow(alpha) / aw.pow(1 - alpha)).clamp(min=1e-4)   # act /= sc, weight *= sc
            xs, wsx = xe / sc, ww * sc
            for group in (0, 1024, 256, 64):
                if group and K % group: continue
                for clip in (1.0, 0.9, 0.8):
                    e = rel(qgroup(xs, 4, group, clip) @ wsx.t(), refs); res.append(dict(rot=rn, alpha=alpha, group=group, clip=clip, err=e))
    res.sort(key=lambda r: r["err"]); json.dump(res, open(f"{OUT}/w4_actsearch{os.environ.get("W4_TAG","")}_{name}.json", "w"), indent=0)
    base_err = [r for r in res if r["rot"] == "had256" and r["alpha"] == 0 and r["group"] == 0 and r["clip"] == 1.0][0]["err"]
    print(f"{name} N={N} K={K}: baseline A4 had256/full/clip1/alpha0 = {base_err:.4f}; best 5:", " | ".join(f"{r['rot']} a{r['alpha']} g{r['group']} c{r['clip']} -> {r['err']:.4f}" for r in res[:5]), flush=True)
    for g in (0, 256, 64):
        b = min((r for r in res if r["group"] == g), key=lambda r: r["err"]); print(f"   best at group={g or 'full'}: {b['rot']} a{b['alpha']} c{b['clip']} {b['err']:.4f}", flush=True)
    # error attribution for the production basis (had256, full-row scale): how much output error comes from the top-1% input channels?
    xr = (Xe.reshape(len(Xe), K // 256, 256) @ H.float()).reshape(len(Xe), K); wr = wf
    eq = qgroup(xr, 4, 0, 1.0) - xr; per_ch = (eq.pow(2).sum(0) * wr.pow(2).sum(0)); tot = per_ch.sum()
    top = xr.abs().amax(0).topk(max(1, K // 100)).indices; print(f"   error energy share of top-1% |x| channels: {(per_ch[top].sum()/tot*100).item():.1f}% (uniform would be 1%); channel-wise max/median error-energy ratio {(per_ch.max()/per_ch.median()).item():.1f}", flush=True)
