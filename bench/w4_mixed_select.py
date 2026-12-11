"""CPU: K-direction INT4/INT8 mixed precision — INT4-channel SELECTION method comparison on real activations. No GPU.
Basis: production Hadamard-256 (rotated channels); the INT4 set is a set of rotated K channels (a pack-time permutation), counts: INT4 multiple of 64, INT8 multiple of 32.
Per token: two scales (INT4 region amax/7, INT8 region amax/127); per output row: two weight scales (over the INT4 columns /7, INT8 columns /127). Y = sum of two region GEMMs (dequantised here).
Reference/error definition identical to w4_eval.py: rel Frobenius error vs fp32 raw activation x dequantised INT8-checkpoint weights, 4096-output-channel subsample (same seed/subsample/row split as w4_eval.json).
DATA SPLIT: methods' statistics (residuals, norms, correlation matrix) use CALIBRATION rows only; SELECTION rows pick between methods/f; TEST rows are reported only.
Weights here: RTN (per-region per-row). Methods (each gives a nested ranking = which channels go INT4 first):
  random | actres (mean activation INT4 residual^2 under the set's scale) | wnorm (column norm of W) | outcontrib (mean r_k^2*|w_k|^2 + mean x_k^2*|dw_k|^2) | corr (greedy removal using full K x K error-covariance G=(R'R)o(W'W)+(X'X)o(dW'dW))
Scale-aware: residuals are recomputed under the candidate INT4 set's scale (2 refinement passes from the full-row scale).
usage: w4_mixed_select.py layer... """
import sys, os, json, struct, time, torch
sys.path.insert(0, os.path.dirname(__file__))
torch.set_num_threads(os.cpu_count())
CK = "/data/xepiflow/ComfyUI/models/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors"
fh = open(CK, "rb"); n_ = struct.unpack("<Q", fh.read(8))[0]; hd = json.loads(fh.read(n_)); base = 8 + n_
def get(k):
    v = hd[k]; fh.seek(base + v["data_offsets"][0]); b = bytearray(fh.read(v["data_offsets"][1] - v["data_offsets"][0]))
    return torch.frombuffer(b, dtype={"I8": torch.int8, "F32": torch.float32}[v["dtype"]]).reshape(v["shape"])
from comfy_kitchen.backends.eager.convrot_w4a4 import _build_hadamard
OUT = "/data/xepiflow/w4mixed"; os.makedirs(OUT, exist_ok=True)
rel = lambda a, b: ((a - b).norm() / b.norm()).item()
def q_rows(x, m, cols):                      # per-row symmetric quantiser over column subset; returns dequantised subset
    if len(cols) == 0: return x[:, cols]
    v = x[:, cols]; s = (v.abs().amax(1, keepdim=True) / m).clamp_(min=1e-10); return torch.round(v / s).clamp_(-m, m) * s
def mixed(x, i4, i8, m4=7, m8=127):          # dequantised activation / weight under the mixed scheme
    out = torch.zeros_like(x); out[:, i4] = q_rows(x, m4, i4); out[:, i8] = q_rows(x, m8, i8); return out
def ranking(method, X, W, dW, order_seed):
    n, K = X.shape; g = torch.Generator().manual_seed(order_seed)
    if method == "random": return torch.randperm(K, generator=g)                                    # INT4 first
    wn = (W ** 2).sum(0)
    if method == "wnorm": return wn.argsort()
    dw2 = (dW ** 2).sum(0); x2 = (X ** 2).mean(0)
    cur = torch.arange(K)                                                                            # start: all-INT4 scale
    for it in range(3):
        s = (X[:, cur].abs().amax(1, keepdim=True) / 7).clamp(min=1e-10); R = X - torch.round(X / s).clamp(-7, 7) * s   # residual of EVERY channel under the set's scale
        if method == "actres": sc = (R ** 2).mean(0)
        elif method == "outcontrib": sc = (R ** 2).mean(0) * wn + x2 * dw2
        elif method == "corr":
            G = (R.t() @ R / n) * (W.t() @ W) + (X.t() @ X / n) * (dW.t() @ dW); S = torch.ones(K, dtype=torch.bool); gk = G.sum(1); order = []
            for _ in range(K - 1):                                                                  # remove (-> INT8) channel with the largest error share; keeps nested order
                v = torch.where(S, 2 * gk - G.diagonal(), torch.full_like(gk, -1e30)); k = int(v.argmax()); S[k] = False; order.append(k); gk -= G[:, k]
            order.append(int(S.nonzero()[0])); sc = torch.empty(K); sc[torch.tensor(order[::-1])] = torch.arange(K, dtype=torch.float32)   # INT4 first = last removed
            del G
        rk = sc.argsort(); cur = rk[: max(64, K // 2)]                                              # refine scale with the f=0.5 set
    return rk
FR = [0.0, 0.25, 0.5, 0.75, 0.875, 1.0]
def split(rk, f, K):
    n4 = int(round(f * K / 64)) * 64; n4 = min(n4, K); i4 = rk[:n4].sort().values; i8 = rk[n4:].sort().values; return i4, i8
for name in [a for a in sys.argv[1:] if not a.startswith("--")]:
    t0 = time.time(); ev = json.load(open(f"/data/xepiflow/w4eval/w4eval_{name}.json")); rows = ev["rows"]; sub = torch.tensor(ev["out_channels"]); K = ev["K"]
    x = torch.load(f"/data/xepiflow/acts/{name}.pt").float(); w = get(name + ".weight"); ws = get(name + ".weight_scale")
    Hp = _build_hadamard(256, device="cpu", dtype=torch.bfloat16).float(); Wp = w[sub].float() * ws.reshape(-1, 1)[sub]                  # checkpoint weights in production basis
    wraw = (Wp.reshape(len(sub), K // 256, 256) @ Hp.t()).reshape(len(sub), K)
    rt = lambda a: (a.reshape(len(a), K // 256, 256) @ Hp).reshape(len(a), K)
    Xc, Xs, Xt = [rt(x[torch.tensor(rows[k])]) for k in ("calib", "select", "test")]; ref = {k: x[torch.tensor(rows[k])] @ wraw.t() for k in ("select", "test")}
    # weight quant residual (for stats) from the full-row INT4 weight quantiser
    allc = torch.arange(K); dW = Wp - q_rows(Wp, 7, allc); res = dict(layer=name, N=ev["N"], K=K, fractions=FR, methods={}, settings="RTN weights; see script docstring")
    for method in ("random", "actres", "wnorm", "outcontrib", "corr"):
        t1 = time.time(); rk = ranking(method, Xc, Wp, dW, 7); cur = {"select": [], "test": []}
        for f in FR:
            i4, i8 = split(rk, f, K); xh_s = mixed(Xs, i4, i8); xh_t = mixed(Xt, i4, i8); wh = mixed(Wp, i4, i8)
            cur["select"].append(rel(xh_s @ wh.t(), ref["select"])); cur["test"].append(rel(xh_t @ wh.t(), ref["test"]))
        res["methods"][method] = dict(select=cur["select"], test=cur["test"], rank_first64=rk[:64].tolist()); torch.save(rk, f"{OUT}/rank_{name}_{method}.pt")
        print(f"{name} {method:10s} TEST err at f={FR}: " + " ".join(f"{e:.4f}" for e in cur["test"]) + f"  [{time.time()-t1:.0f}s]", flush=True)
    json.dump(res, open(f"{OUT}/sel_{name}.json", "w")); print(f"{name} done {time.time()-t0:.0f}s", flush=True)
