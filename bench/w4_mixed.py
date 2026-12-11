"""Mixed-precision INT4/INT8 study on REAL captured activations + REAL checkpoint weights (GPU1 emulation, quality = relative output L2 on HELD-OUT rows).
For each layer: (1) RTN W4 vs GPTQ W4 (per-output-channel scale, DPAS-compatible; Hessian from calibration rows), activation A8 -> isolates weight error;
(2) K-channel split: fraction f of input channels (lowest sensitivity) at INT4 x INT4 (W4A4), rest INT8 x INT8, separate per-token scales per group; error vs f;
(3) activation 4-bit error vs rotation block size. usage: w4_mixed.py name [name...]"""
import sys, os, json, struct, torch, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
from comfy_kitchen.backends.eager.convrot_w4a4 import _build_hadamard
p = "/data/xepiflow/ComfyUI/models/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors"
fh = open(p, "rb"); n = struct.unpack("<Q", fh.read(8))[0]; hd = json.loads(fh.read(n)); base = 8 + n
def get(k):
    v = hd[k]; fh.seek(base + v["data_offsets"][0]); b = bytearray(fh.read(v["data_offsets"][1] - v["data_offsets"][0]))
    return torch.frombuffer(b, dtype={"I8": torch.int8, "F32": torch.float32}[v["dtype"]]).reshape(v["shape"])
dev = "xpu"; torch.manual_seed(0)
def rq(t, bits, dim=-1):                     # symmetric per-row (last dim) quantise->dequantise
    m = 2 ** (bits - 1) - 1; s = (t.abs().amax(dim, keepdim=True) / m).clamp_(min=1e-10); return torch.round(t / s).clamp_(-m, m) * s
def gptq(W, Hs, bits=4, block=128, damp=0.01):
    """GPTQ with per-output-row scale fixed from the original row absmax (DPAS-compatible). W [N,K] float, Hs [K,K] = X^T X / n"""
    N, K = W.shape; m = 2 ** (bits - 1) - 1; s = (W.abs().amax(1, keepdim=True) / m).clamp_(min=1e-10)
    Hc = Hs.clone(); d = torch.diag(Hc).mean(); Hc += torch.eye(K, device=Hc.device) * damp * d
    dead = torch.diag(Hs) == 0; Hc[dead, dead] = 1
    L = torch.linalg.cholesky(Hc.cpu().double()); Hinv = torch.cholesky_inverse(L); Hinv = torch.linalg.cholesky(Hinv, upper=True).float().to(W.device)
    Wq = W.clone(); Q = torch.zeros_like(W)
    for i0 in range(0, K, block):
        i1 = min(i0 + block, K); Wb = Wq[:, i0:i1].clone(); Eb = torch.zeros_like(Wb); Hb = Hinv[i0:i1, i0:i1]
        for j in range(i1 - i0):
            w = Wb[:, j]; q = torch.round(w / s[:, 0]).clamp_(-m, m) * s[:, 0]; Q[:, i0 + j] = q
            e = (w - q) / Hb[j, j]; Wb[:, j:] -= e[:, None] * Hb[j, j:][None, :]; Eb[:, j] = e
        Wq[:, i1:] -= Eb @ Hinv[i0:i1, i1:]
    return Q
def rel(a, b): return ((a - b).norm() / b.norm()).item()
for name in sys.argv[1:]:
    w = get(name + ".weight").to(dev); ws = get(name + ".weight_scale").to(dev); N, K = w.shape
    wf = w.float() * ws.reshape(-1, 1); x = torch.load(f"/data/xepiflow/acts/{name}.pt").to(dev)
    H = _build_hadamard(256, device=dev, dtype=torch.bfloat16); xr = torch.matmul(x.reshape(-1, K // 256, 256), H).reshape(-1, K).float()
    ntr = int(xr.shape[0] * 0.75); Xc, Xe = xr[:ntr], xr[ntr:]; ref_e = Xe @ wf.t()
    out = [f"{name} N={N} K={K}"]
    e = lambda xa, wa: rel(xa @ wa.t(), ref_e)
    out.append(f"W8A8 {e(rq(Xe, 8), wf):.4f}")
    wr = rq(wf, 4); out.append(f"RTN W4A8 {e(rq(Xe, 8), wr):.4f}")
    Hs = (Xc.t() @ Xc) / Xc.shape[0]; wg = gptq(wf, Hs); out.append(f"GPTQ W4A8 {e(rq(Xe, 8), wg):.4f} (calib-rows err {rel(rq(Xc, 8) @ wg.t(), Xc @ wf.t()):.4f})")
    out.append(f"A4 only {e(rq(Xe, 4), wf):.4f} | GPTQ W4A4 {e(rq(Xe, 4), wg):.4f} | RTN W4A4 {e(rq(Xe, 4), wr):.4f}")
    # (2) K-split by sensitivity s_k = E[x_k^2]*||w_k||^2 ; INT4 on lowest-sensitivity fraction f
    sens = (Xc.pow(2).mean(0) * wf.pow(2).sum(0)); order = sens.argsort()
    for f in (0.1, 0.25, 0.5):
        k4 = order[:int(K * f)]; k8 = order[int(K * f):]
        y = rq(Xe[:, k4], 4) @ rq(wf[:, k4], 4).t() + rq(Xe[:, k8], 8) @ rq(wf[:, k8], 8).t()
        yg = rq(Xe[:, k4], 4) @ wg[:, k4].t() + rq(Xe[:, k8], 8) @ rq(wf[:, k8], 8).t()
        out.append(f"split f={f}: RTN {rel(y, ref_e):.4f} GPTQ-W4 {rel(yg, ref_e):.4f}")
    # (3) rotation block size for A4 (weights rotated consistently: raw weight = wf @ blockdiag(H)^T)
    wraw = (wf.reshape(N, K // 256, 256) @ H.float().t()).reshape(N, K)
    for bs in [b for b in (1, 64, 256, 1024, 4096) if K % b == 0]:
        if bs == 1: xx, ww = x.float(), wraw
        else:
            Hb = _build_hadamard(bs, device=dev, dtype=torch.bfloat16).float(); xx = (x.float().reshape(-1, K // bs, bs) @ Hb).reshape(-1, K); ww = (wraw.reshape(N, K // bs, bs) @ Hb).reshape(N, K)
        xe = xx[ntr:]; out.append(f"A4-only rot{bs}: {rel(rq(xe, 4) @ ww.t(), ref_e):.4f}")
    print(" | ".join(out), flush=True)
