"""CPU-only emulation of block-sparse attention quality on captured Q/K/V: tile-mean top-k selection + representative (Reweight) tiles, with/without Reblock
(token permutation by recursive cosine bisection of key vectors). Float arithmetic (no int8), so it isolates the sparsity error. relative L2 vs dense."""
import sys, math, collections, statistics as st, torch
torch.set_num_threads(10); torch.manual_seed(0)
FILES = sys.argv[1:] or ["s0_b2", "s0_b25", "s1_b10"]; HEADS = [3, 17, 31, 45]; V0 = 506; T = 64; RHOS = (0.2, 0.3, 0.4); NQT = 20
def reblock_perm(k):  # k [n,D] -> permutation (leaf order of recursive 2-way split along the principal direction of normalised keys)
    kn = torch.nn.functional.normalize(k, dim=-1); groups = [torch.arange(k.shape[0])]
    while max(g.numel() for g in groups) > T:
        new = []
        for g in groups:
            if g.numel() <= T: new.append(g); continue
            x = kn[g]; x = x - x.mean(0); u = torch.randn(x.shape[1]); 
            for _ in range(4): u = x.T @ (x @ u); u = u / u.norm()
            o = g[(x @ u).argsort()]; new += [o[:o.numel() // 2], o[o.numel() // 2:]]
        groups = new
    return torch.cat(groups)
def sparse_attn(q, k, v, rho, rows_tiles, sc):
    """q,k,v [L,D] (token order already chosen); video = [V0:V0+nvid). Returns outputs for the query rows of tiles rows_tiles and the dense reference."""
    L = q.shape[0]; nvid = ((L - V0) // T) * T; tail = L - V0 - nvid; nt = nvid // T
    Qt = q[V0:V0 + nvid].view(nt, T, -1); Kt = k[V0:V0 + nvid].view(nt, T, -1); Vt = v[V0:V0 + nvid].view(nt, T, -1)
    sink = torch.cat([torch.arange(0, V0), torch.arange(V0 + nvid, L)])
    kk = max(1, round(rho * nt)); R = (Qt.mean(1) @ Kt.mean(1).T) * sc; R = R + torch.diag(torch.full((nt,), float("inf")))
    sel = R.topk(kk, dim=-1).indices
    qa = Qt.reshape(-1, Qt.shape[-1]).mean(0); lg = (Kt @ qa) * sc; w = torch.softmax(lg, -1)
    kt = (w.unsqueeze(-1) * Kt).sum(1); vt = (w.unsqueeze(-1) * Vt).sum(1); beta = torch.logsumexp(lg, -1) - (kt @ qa) * sc
    errs_num = 0.; errs_den = 0.; Kall, Vall = k, v
    for i in rows_tiles:
        qi = Qt[i]; keep = torch.zeros(nt, dtype=torch.bool); keep[sel[i]] = True
        kex = torch.cat([k[sink], Kt[keep].reshape(-1, Kt.shape[-1])]); vex = torch.cat([v[sink], Vt[keep].reshape(-1, Vt.shape[-1])])
        K_ = torch.cat([kex, kt[~keep]]); V_ = torch.cat([vex, vt[~keep]]); bias = torch.cat([torch.zeros(kex.shape[0]), beta[~keep]])
        S = (qi @ K_.T) * sc + bias; O = torch.softmax(S, -1) @ V_
        Sd = (qi @ Kall.T) * sc; Od = torch.softmax(Sd, -1) @ Vall
        errs_num += ((O - Od) ** 2).sum().item(); errs_den += (Od ** 2).sum().item()
    return math.sqrt(errs_num / errs_den)
res = collections.defaultdict(list)
for f in FILES:
    d = torch.load(f"/data/xepiflow/qkv/{f}.pt", map_location="cpu"); L = d["q"].shape[2]; sc = 1 / math.sqrt(128)
    for h in HEADS:
        q0, k0, v0 = d["q"][0, h].float(), d["k"][0, h].float(), d["v"][0, h].float()
        nvid = ((L - V0) // T) * T; nt = nvid // T; tiles = torch.randperm(nt)[:NQT].tolist()
        perm = reblock_perm(k0[V0:V0 + nvid]); P = torch.cat([torch.arange(V0), V0 + perm, torch.arange(V0 + nvid, L)])
        for rho in RHOS:
            res[(rho, "no Reblock")].append(sparse_attn(q0, k0, v0, rho, tiles, sc))
            res[(rho, "Reblock")].append(sparse_attn(q0[P], k0[P], v0[P], rho, tiles, sc))
    print("done", f, flush=True)
print(f"\nrelative L2 error of sparse vs dense attention (mean/median over file x head x {NQT} query tiles); tile={T}, heads {HEADS}")
for rho in RHOS:
    a, b = res[(rho, "no Reblock")], res[(rho, "Reblock")]
    print(f"rho={rho}: no Reblock mean {st.mean(a):.4f} median {st.median(a):.4f} | Reblock mean {st.mean(b):.4f} median {st.median(b):.4f} | Reblock gain x{st.mean(a)/st.mean(b):.2f}")
