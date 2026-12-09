"""Oracle tile-level top-p per head on captured Q/K/V: for 64 random video query rows per head, the smallest fraction of 64-key video tiles (+ sinks always kept) whose true softmax mass reaches P (0.99 / 0.995 / 0.999).
This is the sparsity an ideal selector could reach per head at tile granularity (lower bound for rho); the tile-mean selector used by FAS is an approximation of it."""
import glob, os, json, math, statistics as st, torch
torch.set_num_threads(8); torch.manual_seed(0); V0 = 506; T = 64; NQ = 64; res = {}
for f in sorted(glob.glob("/data/xepiflow/qkv/s*_b*.pt")):
    key = os.path.basename(f)[:-3]; d = torch.load(f, map_location="cpu"); L = d["q"].shape[2]; H = d["q"].shape[1]; nvid = ((L - V0) // T) * T; nt = nvid // T
    rows = torch.randperm(L - V0)[:NQ] + V0; q = d["q"][0][:, rows].float(); k = d["k"][0].float()
    S = torch.einsum("hqd,hkd->hqk", q, k) / math.sqrt(128); P = torch.softmax(S, -1)                                  # [H,NQ,L]
    sink = P[:, :, :V0].sum(-1) + P[:, :, V0 + nvid:].sum(-1); tm = P[:, :, V0:V0 + nvid].reshape(H, NQ, nt, T).sum(-1)    # [H,NQ,nt]
    ts, _ = tm.sort(-1, descending=True); cum = ts.cumsum(-1) + sink.unsqueeze(-1); out = {}
    for pth in (0.99, 0.995, 0.999):
        n = (cum < pth).sum(-1) + 1; out[str(pth)] = (n.float() / nt).mean(1).tolist()      # per head: mean over query rows of needed tile fraction
    res[key] = out; e = out["0.99"]
    print(key, f"sink mass mean {sink.mean().item():.3f} | tiles needed for 99% mass: mean {st.mean(e):.3f} min {min(e):.3f} max {max(e):.3f} | for 99.9%: mean {st.mean(out['0.999']):.3f}", flush=True)
    json.dump(res, open("/data/xepiflow/topp.json", "w"))
