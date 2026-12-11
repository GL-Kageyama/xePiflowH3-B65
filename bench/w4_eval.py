"""Unified CPU evaluation of W8A4 / W4A8 / W4A4 with REAL checkpoint weights and REAL captured activations. No GPU.
DEFINITIONS (all errors are ||Y_q - Y_ref||_F / ||Y_ref||_F on the TEST rows, over a fixed random subsample of output channels):
  Y_ref   = fp32 matmul of the un-quantised captured activation (raw basis, bf16->fp32) with the DEQUANTISED INT8 CHECKPOINT weights (the original fp weights are not available:
            the W8A8 floor below therefore is the error of the production INT8 path relative to this reference, and is NOT zero).
  W8      = the checkpoint int8 weights dequantised (weight_scale per output row), mapped into the scheme's basis WITHOUT re-quantising (isolates the activation error).
  W4      = per-output-row symmetric 4-bit (scale = row absmax/7 of the transformed weights, DPAS-compatible): RTN, or GPTQ (Hessian from the CALIBRATION rows in the scheme's basis, damp 0.01, block 128, Cholesky float64).
  A8      = per-token (full-row) symmetric INT8 of the scheme-transformed activation (production: Hadamard-256).  A4 = scheme's 4-bit quantiser: rotation R, channel scale sc (x/sc, w*sc), per-token scale over K-groups (0 = full row, 64), clip ratio.
SPLITS (rows of the 2048 captured per layer; random permutation, seed 1234): 1024 CALIBRATION (GPTQ Hessian, channel-scale statistics) / 512 SELECTION (choose the scheme) / 512 TEST (reported; never used to choose anything).
  The 2048 rows are random rows of ONE forward pass (first step, one prompt/seed): test rows are independent rows, NOT an independent video/step/prompt.
SCHEMES per layer: P = production basis (Hadamard-256, full-row scale, clip 1, alpha 0); F = best FULL-ROW-scale scheme chosen on SELECTION rows; G = best K-group-64 scheme chosen on SELECTION rows. Grid: rotation {had64,had256,had1024,had2048 where K%bs==0} x alpha {0,.3,.5} x clip {1,.9,.8} x group {0,64}.
Saves per layer: split indices, output-channel subsample, grid results, chosen schemes, W4 codes+scales (int8 codes -8..7) under /data/xepiflow/w4eval/.
usage: w4_eval.py layer... [--dev cpu]"""
import sys, os, json, struct, math, hashlib, time, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
from comfy_kitchen.backends.eager.convrot_w4a4 import _build_hadamard
torch.set_num_threads(os.cpu_count()); dev = "cpu"; OUTD = "/data/xepiflow/w4eval"; os.makedirs(OUTD, exist_ok=True)
CK = "/data/xepiflow/ComfyUI/models/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors"
fh = open(CK, "rb"); n_ = struct.unpack("<Q", fh.read(8))[0]; hd = json.loads(fh.read(n_)); base = 8 + n_
def get(k):
    v = hd[k]; fh.seek(base + v["data_offsets"][0]); b = bytearray(fh.read(v["data_offsets"][1] - v["data_offsets"][0]))
    return torch.frombuffer(b, dtype={"I8": torch.int8, "F32": torch.float32}[v["dtype"]]).reshape(v["shape"])
def md5(p, n=1 << 24):
    h = hashlib.md5(); f = open(p, "rb"); h.update(f.read(n)); return h.hexdigest()
def qgroup(x, bits, group, clip):
    m = 2 ** (bits - 1) - 1; sh = x.shape; g = x.reshape(sh[0], -1, group) if group else x.reshape(sh[0], 1, -1)
    s = (g.abs().amax(-1, keepdim=True) * clip / m).clamp_(min=1e-10); return (torch.round(g / s).clamp_(-m, m) * s).reshape(sh)
def rq_rows(w, bits=4):
    m = 2 ** (bits - 1) - 1; s = (w.abs().amax(1, keepdim=True) / m).clamp_(min=1e-10); c = torch.round(w / s).clamp_(-m, m); return c, s
def gptq(W, Hs, damp=0.01, block=128):
    N, K = W.shape; c0, s = rq_rows(W); s1 = s[:, 0]; Hc = Hs.clone(); d = torch.diag(Hc).mean(); Hc += torch.eye(K) * damp * d
    dead = torch.diag(Hs) == 0; Hc[dead, dead] = 1
    L = torch.linalg.cholesky(Hc.double()); Hinv = torch.linalg.cholesky(torch.cholesky_inverse(L), upper=True).float(); Wq = W.clone(); C = torch.zeros_like(W)
    for i0 in range(0, K, block):
        i1 = min(i0 + block, K); Wb = Wq[:, i0:i1].clone(); Eb = torch.zeros_like(Wb); Hb = Hinv[i0:i1, i0:i1]
        for j in range(i1 - i0):
            w = Wb[:, j]; c = torch.round(w / s1).clamp_(-7, 7); C[:, i0 + j] = c; e = (w - c * s1) / Hb[j, j]; Wb[:, j:] -= e[:, None] * Hb[j, j:][None, :]; Eb[:, j] = e
        Wq[:, i1:] -= Eb @ Hinv[i0:i1, i1:]
    return C, s
def syl(n):
    h = torch.ones(1, 1)
    while h.shape[0] < n: h = torch.cat([torch.cat([h, h], 1), torch.cat([h, -h], 1)], 0)
    return h / math.sqrt(n)
def rot(a, R, K):
    bs = R.shape[0]; return (a.reshape(len(a), K // bs, bs) @ R).reshape(len(a), K)
rel = lambda a, b: ((a - b).norm() / b.norm()).item()
def rowrel(a, b): r = ((a - b).norm(dim=1) / b.norm(dim=1)); return r.median().item(), r.quantile(0.95).item()
SETTINGS = dict(seed=1234, split=[1024, 512, 512], nsub=4096, gptq=dict(damp=0.01, block=128), grid=dict(rot=[64, 256, 1024, 2048], alpha=[0, 0.3, 0.5], clip=[1.0, 0.9, 0.8], group=[0, 64]))
for name in [a for a in sys.argv[1:] if not a.startswith("--")]:
    t0 = time.time(); apath = f"/data/xepiflow/acts/{name}.pt"; w = get(name + ".weight"); ws = get(name + ".weight_scale"); N, K = w.shape
    x = torch.load(apath).float(); assert x.shape == (2048, K)
    g = torch.Generator().manual_seed(SETTINGS["seed"]); perm = torch.randperm(2048, generator=g); ic, isel, ite = perm[:1024], perm[1024:1536], perm[1536:]
    sub = torch.randperm(N, generator=g)[:min(N, SETTINGS["nsub"])].sort().values
    Hp = _build_hadamard(256, device="cpu", dtype=torch.bfloat16).float(); wf_prod = w[sub].float() * ws.reshape(-1, 1)[sub]    # checkpoint weights in the PRODUCTION (Hadamard-256) basis
    wraw = (wf_prod.reshape(len(sub), K // 256, 256) @ Hp.t()).reshape(len(sub), K)                                           # back to the raw basis (Hadamard orthogonal)
    Xc, Xs, Xt = x[ic], x[isel], x[ite]; refS = Xs @ wraw.t(); refT = Xt @ wraw.t()
    rots = {bs: (Hp if bs == 256 else syl(bs)) for bs in SETTINGS["grid"]["rot"] if K % bs == 0}
    def prep(bs, alpha):
        R = rots[bs]; xc = rot(Xc, R, K); ww = rot(wraw, R, K)
        if alpha == 0: sc = torch.ones(K)
        else: ax = xc.abs().amax(0).clamp(min=1e-5); aw = ww.abs().amax(0).clamp(min=1e-5); sc = (ax.pow(alpha) / aw.pow(1 - alpha)).clamp(min=1e-4)
        return R, sc, ww * sc
    grid = []
    for bs in rots:
        for alpha in SETTINGS["grid"]["alpha"]:
            R, sc, wsc = prep(bs, alpha); xs = rot(Xs, R, K) / sc
            for group in SETTINGS["grid"]["group"]:
                for clip in SETTINGS["grid"]["clip"]: grid.append(dict(rot=bs, alpha=alpha, group=group, clip=clip, sel_err=rel(qgroup(xs, 4, group, clip) @ wsc.t(), refS)))
    P = dict(rot=256, alpha=0, group=0, clip=1.0); P["sel_err"] = [r for r in grid if all(r[k] == P[k] for k in P)][0]["sel_err"]
    F = min((r for r in grid if r["group"] == 0), key=lambda r: r["sel_err"]); G = min((r for r in grid if r["group"] == 64), key=lambda r: r["sel_err"])
    res = dict(layer=name, N=N, K=K, nsub=len(sub), act_md5_16MB=md5(apath), ckpt=CK, settings=SETTINGS, rows=dict(calib=ic.tolist(), select=isel.tolist(), test=ite.tolist()), out_channels=sub.tolist(), grid=grid, schemes={}, cases={})
    Hs_cache = {}
    for sn, S in (("P", P), ("F", F), ("G", G)):
        key = (S["rot"], S["alpha"])
        R, sc, wsc = prep(*key); xc = rot(Xc, R, K) / sc; xt = rot(Xt, R, K) / sc
        if key not in Hs_cache:
            Cq, sq = gptq(wsc, (xc.t() @ xc) / len(xc)); Hs_cache[key] = (Cq, sq)
        Cq, sq = Hs_cache[key]; Wg = Cq * sq; Wr = rq_rows(wsc)[0] * rq_rows(wsc)[1]
        a4 = qgroup(xt, 4, S["group"], S["clip"]); a8 = qgroup(xt, 8, 0, 1.0)
        c = dict(W8A4=rel(a4 @ wsc.t(), refT), W4A8_RTN=rel(a8 @ Wr.t(), refT), W4A8_GPTQ=rel(a8 @ Wg.t(), refT), W4A4_RTN=rel(a4 @ Wr.t(), refT), W4A4_GPTQ=rel(a4 @ Wg.t(), refT), W8A8=rel(a8 @ wsc.t(), refT))
        c["W4A4_GPTQ_row_median_p95"] = rowrel(a4 @ Wg.t(), refT); c["quadrature_pred_W4A4_GPTQ"] = math.sqrt(c["W8A4"] ** 2 + c["W4A8_GPTQ"] ** 2)
        res["schemes"][sn] = S; res["cases"][sn] = c
        torch.save(dict(codes=Cq.to(torch.int8), scale=sq.half().float(), channel_scale=sc, rot=S["rot"], alpha=S["alpha"], out_channels=sub), f"{OUTD}/w4codes_{name}_{sn}.pt")
        print(f"{name} [{sn}] rot{S['rot']} a{S['alpha']} g{S['group']} c{S['clip']} (sel {S['sel_err']:.4f}) | TEST W8A8 {c['W8A8']:.4f} W8A4 {c['W8A4']:.4f} W4A8 rtn {c['W4A8_RTN']:.4f} gptq {c['W4A8_GPTQ']:.4f} | W4A4 rtn {c['W4A4_RTN']:.4f} gptq {c['W4A4_GPTQ']:.4f} (rows med/p95 {c['W4A4_GPTQ_row_median_p95'][0]:.3f}/{c['W4A4_GPTQ_row_median_p95'][1]:.3f}; sqrt-sum-of-squares prediction {c['quadrature_pred_W4A4_GPTQ']:.4f}) [{time.time()-t0:.0f}s]", flush=True)
    json.dump(res, open(f"{OUTD}/w4eval_{name}.json", "w")); json.dump(dict(host=os.uname().nodename, torch=torch.__version__, threads=torch.get_num_threads(), device="cpu fp32"), open(f"{OUTD}/env.json", "w"))
