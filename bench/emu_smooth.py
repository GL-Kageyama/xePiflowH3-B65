"""CPU-only emulation (no GPU): error of attention output vs fp32 reference for INT8 variants, on captured Q/K/V (/data/xepiflow/qkv).
Isolates error sources: K-side (QK int8 per-row, optional K-mean subtraction), V-side (static per-channel int8, optional V-mean subtraction),
P-side (uint8, scale 255 on the row max, uniform dither), and combinations. Rows = random video queries, all keys, selected heads."""
import sys, math, collections, torch
torch.set_num_threads(10); torch.manual_seed(0)
FILES = sys.argv[1:] or ["s0_b2", "s0_b25", "s0_b48", "s1_b10"]; HEADS = list(range(3, 56, 7)); R = 768; V0 = 506
def rowq(x): s = (x.abs().amax(-1, keepdim=True) / 127).clamp_(min=1e-12); return torch.round(x / s).clamp_(-127, 127), s
def rel(o, r): return ((o - r).norm() / r.norm()).item()
res = collections.defaultdict(list); stat = collections.defaultdict(list)
for f in FILES:
    d = torch.load(f"/data/xepiflow/qkv/{f}.pt", map_location="cpu"); L = d["q"].shape[2]; rows = torch.randperm(L - V0)[:R] + V0
    for h in HEADS:
        q = d["q"][0, h, rows].float(); k = d["k"][0, h].float(); v = d["v"][0, h].float(); c = 1 / math.sqrt(128)
        S = (q @ k.T) * c; m = S.amax(-1, keepdim=True); P = torch.exp(S - m); l = P.sum(-1, keepdim=True); Pn = P / l; Oref = Pn @ v
        # channel statistics of V
        am = v.abs().amax(0); stat["V amax(channel) max/median"].append((am.max() / am.median()).item())
        vm = v.mean(0); stat["V |mean|/std (median over channels)"].append((vm.abs() / v.std(0)).median().item())
        stat["V amax(raw)/amax(mean-removed) (median over ch)"].append((am / (v - vm).abs().amax(0)).median().item())
        km = k.mean(0); kr = k - km
        stat["K amax(raw)/amax(mean-removed) (median over ch)"].append((k.abs().amax(0) / kr.abs().amax(0)).median().item())
        def S8(kk):  # QK int8 per-row (Q rows, K rows)
            q8, sq = rowq(q); k8, sk = rowq(kk); return (q8 @ k8.T) * sq * sk.T * c
        def soft(S_): mm = S_.amax(-1, keepdim=True); Pp = torch.exp(S_ - mm); return Pp, Pp.sum(-1, keepdim=True)
        def v8(vv): s = (vv.abs().amax(0, keepdim=True) / 127).clamp_(min=1e-12); return torch.round(vv / s).clamp_(-127, 127) * s  # dequantised
        # K side (float P, float V): the softmax is invariant to subtracting the key mean from K (adds a per-row constant to S)
        for name, kk in (("K: QK int8 (current)", k), ("K: QK int8 + K-mean removed", kr)):
            Pp, ll = soft(S8(kk)); res[name].append(rel((Pp / ll) @ v, Oref))
        # V side (exact P)
        res["V: int8 static per-channel (current)"].append(rel(Pn @ v8(v), Oref))
        res["V: int8 of (V - Vmean) + exact Vmean"].append(rel(Pn @ v8(v - vm) + vm, Oref))
        # P side (float V): uint8 P scaled 255 w.r.t. row max, uniform dither, normalised by float l (kernel behaviour)
        dd = torch.rand_like(P); p8 = torch.floor(P * 255 + dd).clamp_(0, 255)
        res["P: uint8 (current)"].append(rel((p8 @ v) / (255 * l), Oref))
        stat["P: sum(p8)/(255*l) mean (1 = unbiased)"].append((p8.sum(-1, keepdim=True) / (255 * l)).mean().item())
        stat["P: sum(p8)/(255*l) std over rows"].append((p8.sum(-1, keepdim=True) / (255 * l)).std().item())
        # combinations: P8 + V8 (E3-like), then with mean removal (O = Vmean + sum p8 V'/(255 l)), then with K smoothing too
        vq = v8(v); vqs = v8(v - vm)
        res["PV: uint8 P + int8 V (current)"].append(rel((p8 @ vq) / (255 * l), Oref))
        res["PV: uint8 P + int8 (V-Vmean), O=Vmean+.. (smooth V)"].append(rel(vm + (p8 @ vqs) / (255 * l), Oref))
        Pk, lk = soft(S8(kr)); p8k = torch.floor(Pk * 255 + torch.rand_like(Pk)).clamp_(0, 255)
        res["ALL current: QK int8 + uint8 P + int8 V"].append(rel((torch.floor(soft(S8(k))[0] * 255 + torch.rand_like(P)).clamp_(0, 255) @ vq) / (255 * soft(S8(k))[1]), Oref))
        res["ALL smooth: K-mean removed + uint8 P + smooth V"].append(rel(vm + (p8k @ vqs) / (255 * lk), Oref))
    print("done", f, flush=True)
print(f"\nheads {HEADS}, files {FILES}, {R} random video query rows, all {L} keys; relative L2 error of O vs fp32 reference (mean / median over file x head)")
base = {"K": "K: QK int8 (current)", "V": "V: int8 static per-channel (current)", "PV": "PV: uint8 P + int8 V (current)", "ALL": "ALL current: QK int8 + uint8 P + int8 V"}
import statistics as st
for n, v in res.items(): print(f"{n:56s} mean {st.mean(v):.4f}  median {st.median(v):.4f}")
print()
for a, b in (("K: QK int8 (current)", "K: QK int8 + K-mean removed"), ("V: int8 static per-channel (current)", "V: int8 of (V - Vmean) + exact Vmean"),
             ("PV: uint8 P + int8 V (current)", "PV: uint8 P + int8 (V-Vmean), O=Vmean+.. (smooth V)"), ("ALL current: QK int8 + uint8 P + int8 V", "ALL smooth: K-mean removed + uint8 P + smooth V")):
    print(f"error reduction x{st.mean(res[a]) / st.mean(res[b]):.2f}   {a}  ->  {b}")
print()
for n, v in stat.items(): print(f"{n:56s} mean {st.mean(v):.4f}  min {min(v):.4f}  max {max(v):.4f}")
