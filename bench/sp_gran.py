"""Offline oracle study (no kernel, no server; torch XPU fp32 on card1 0000:08:00.0 = 120 W class): how does the oracle keep fraction at equal error depend on the query-group size QG and the KV tile size KT?
For each captured real (step, block) file and 6 heads: exact P; oracle block mass at (QG x KT); smallest block set per query group with mass >= 1-delta (top-p, oracle = needs the exact P, so it is an UPPER BOUND on what any selector can do at that granularity, not a runnable method);
errors: attention relL2 (head), out_proj error of that head's contribution relative to the norm of the FULL dense out_proj output Y (all 56 heads dense; checkpoint int8 out_proj weight, dequantised, raw basis), and relative to the head's own contribution.
Residual-stream error is NOT evaluated here (needs captured hidden states / gate; not captured).
Calibration/evaluation separation: captures come from ONE generation (seed 6); rows are split by query-group parity (even groups = calibration, odd = evaluation) only to report both; this is NOT a seed split."""
import sys, os, glob, math, json, struct, torch
dev = "xpu"; CK = "/data/xepiflow/ComfyUI/models/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors"
fh = open(CK, "rb"); n_ = struct.unpack("<Q", fh.read(8))[0]; hd = json.loads(fh.read(n_)); base = 8 + n_
def get(k):
    v = hd[k]; fh.seek(base + v["data_offsets"][0]); b = bytearray(fh.read(v["data_offsets"][1] - v["data_offsets"][0]))
    return torch.frombuffer(b, dtype={"I8": torch.int8, "F32": torch.float32}[v["dtype"]]).reshape(v["shape"])
sys.path.insert(0, "/data/xepiflow/ComfyUI"); sys.path.insert(0, "/data/xepiflow/ComfyUI/custom_nodes")
try:
    from comfy_kitchen.hadamard import _build_hadamard
except Exception:
    import importlib; _build_hadamard = None
def had256():
    h = torch.ones(1, 1)
    while h.shape[0] < 256: h = torch.cat([torch.cat([h, h], 1), torch.cat([h, -h], 1)], 0)
    return h / 16.0
QGS = [128, 64, 32, 16, 8]; KTS = [16, 32, 64]; DELTAS = [0.002, 0.01, 0.03, 0.1, 0.3]; HEADS = [0, 11, 22, 33, 44, 55]
files = sorted(glob.glob("/data/xepiflow/qkv/s?_b*.pt")); res = {}
for f in files:
    d = torch.load(f, map_location="cpu"); key = os.path.basename(f)[:-3]; blk = int(key.split("_b")[1]); res[key] = {}
    w = get(f"blocks.{blk}.attn.out_proj.weight"); ws = get(f"blocks.{blk}.attn.out_proj.weight_scale"); Hp = had256()
    wp = w.float() * ws.reshape(-1, 1).float(); N, K = wp.shape; Wraw = (wp.reshape(N, K // 256, 256) @ Hp.t()).reshape(N, K).to(dev)   # [5376, 7168], columns = head-major (h*128+d)
    q = d["q"][0].to(dev).float(); k = d["k"][0].to(dev).float(); v = d["v"][0].to(dev).float(); H, S, _ = q.shape; sc = 1 / math.sqrt(128)
    Y = torch.zeros(S, N, device=dev); Od = {}
    for h in range(H):
        P = torch.softmax((q[h] @ k[h].T) * sc, -1); O = P @ v[h]; Y += O @ Wraw[:, h * 128:(h + 1) * 128].T
        if h in HEADS: Od[h] = O
        del P
    nY = Y.norm(); del Y
    for h in HEADS:
        Lg = (q[h] @ k[h].T) * sc; P = torch.softmax(Lg, -1); O = Od[h]; nO = O.norm(); Wh = Wraw[:, h * 128:(h + 1) * 128]; nOy = (O @ Wh.T).norm(); r = {}
        for QG in QGS:
            nqg = (S + QG - 1) // QG
            for KT in KTS:
                nkb = (S + KT - 1) // KT
                mass = torch.nn.functional.pad(P, (0, nkb * KT - S, 0, nqg * QG - S)).view(nqg, QG, nkb, KT).sum((1, 3))
                sp_, ix = mass.sort(1, descending=True); cs = sp_.cumsum(1) / sp_.sum(1, keepdim=True); rk = torch.arange(nkb, device=dev)[None].expand(nqg, -1)
                for dl in DELTAS:
                    n = (cs < 1 - dl).sum(1) + 1; sel = torch.zeros_like(mass, dtype=torch.bool); sel.scatter_(1, ix, rk < n[:, None])
                    m = sel.repeat_interleave(QG, 0)[:S].repeat_interleave(KT, 1)[:, :S]; Ps = torch.softmax(Lg.masked_fill(~m, float("-inf")), -1); Os = Ps @ v[h]
                    dO = Os - O; ev = (torch.arange(S, device=dev) // QG) % 2 == 0; od = ~ev
                    r[f"{QG}_{KT}_{dl}"] = (sel.float().mean().item(), (dO.norm() / nO).item(), ((dO @ Wh.T).norm() / nY).item(), ((dO @ Wh.T).norm() / nOy).item(),
                                            (dO[ev].norm() / O[ev].norm()).item(), (dO[od].norm() / O[od].norm()).item(), sel[0::2].float().mean().item(), sel[1::2].float().mean().item())
                    del m, Ps, Os, dO
        res[key][h] = r; del Lg, P
    print(key, "done", flush=True); json.dump(res, open("/data/xepiflow/sp_gran.json", "w"))
    del q, k, v, Od, Wraw; torch.xpu.empty_cache()
