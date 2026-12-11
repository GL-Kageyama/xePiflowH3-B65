"""Step A: xg_quant4 alone vs CPU reference (no GEMM). Output buffer has sentinel padding before/after; input has a NaN-poisoned tail row region beyond M to catch OOB reads."""
import sys, os, torch, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes")); import int8fast as f
dev = "xpu"; L = f._xg(); qp = torch.xpu.current_stream(dev).sycl_queue
M, Mpad, K = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
g = torch.Generator().manual_seed(1); xc = (torch.randn(M, K, generator=g) * 3).to(torch.bfloat16)
xbuf = torch.full((M + 8, K), float("nan"), dtype=torch.bfloat16); xbuf[:M] = xc; x = xbuf.to(dev)   # 8 poisoned rows after M
nbytes = Mpad * K // 2; PAD = 4096
raw = torch.full((PAD + nbytes + PAD,), 0x5A, dtype=torch.uint8, device=dev); sa = torch.full((Mpad + 64,), -777.0, device=dev)
Ap = raw[PAD:PAD + nbytes]
rc = L.xg_quant4(qp, x.data_ptr(), Ap.data_ptr(), sa[32:].data_ptr(), M, Mpad, K); torch.xpu.synchronize(); assert rc == 0, rc
# CPU reference
xf = xc.float().numpy(); amax = np.abs(xf).max(1); s = np.maximum(amax / 7.0, 1e-30).astype(np.float32); q = np.clip(np.floor(xf / s[:, None] + 0.5), -8, 7).astype(np.int64) & 0xF
KS = K // 64; ref = np.zeros((Mpad // 8, KS, 8, 8), np.uint32)       # [mg][kb][r][dw], dword = 8 nibbles along K, low nibble = lowest k
for row in range(M):
    mg, r = divmod(row, 8); qq = q[row].reshape(KS, 8, 8)              # [kb][dw][nib]
    for kb in range(KS):
        for dw in range(8):
            v = 0
            for i in range(8): v |= int(qq[kb, dw, i]) << (4 * i)
            ref[mg, kb, r, dw] = v
got = Ap.cpu().numpy().view(np.uint32).reshape(Mpad // 8, KS, 8, 8)
def unq(w, rows):   # packed dwords -> signed q [rows][K]
    b = w.view(np.uint8); lo = (b & 0xF).astype(np.int16); hi = (b >> 4).astype(np.int16); lo = np.where(lo >= 8, lo - 16, lo); hi = np.where(hi >= 8, hi - 16, hi)
    n = np.stack([lo, hi], -1).reshape(w.shape[0], w.shape[1], 8, 8, 8); return n.transpose(0, 2, 1, 3, 4).reshape(w.shape[0] * 8, -1)[:rows]
qg = unq(got, M); qr = unq(ref, M); bad = int((got != ref).sum()); nel = int((qg != qr).sum())
t = xf / s[:, None]; tie = np.abs(np.abs(t - np.floor(t)) - 0.5) < 1e-5   # exact (to 1e-5) half-way cases: CPU float32 rule rounds up, GPU reciprocal may land 1 ulp below
expl = (qg != qr) & tie & (np.abs(qg - qr) == 1); unexpl = int(((qg != qr) & ~expl).sum())
print(f"M={M} Mpad={Mpad} K={K}: dwords {ref.size}, differing dwords {bad}, differing elements {nel} of {M*K}; explained by exact ties (|dq|=1, v/s within 1e-5 of n+0.5): {int(expl.sum())}; UNEXPLAINED {unexpl}")
if nel: i = np.argwhere(qg != qr)[:4]; print("  e.g. (row,k): got/ref/v/s:", [((int(r), int(c)), int(qg[r, c]), int(qr[r, c]), float(t[r, c])) for r, c in i])
print("sentinel before/after intact:", bool((raw[:PAD] == 0x5A).all()), bool((raw[PAD + nbytes:] == 0x5A).all()), "| scale sentinels intact:", bool((sa[:32] == -777).all()), bool((sa[32 + Mpad:] == -777).all()))
sg = sa[32:32 + Mpad].cpu().numpy(); print("scale mismatch rows:", int((np.abs(sg[:M] - s) > 1e-6 * s).sum()), "| pad-row scale all 1:", bool((sg[M:] == 1).all()), "| pad-row words all zero:", bool((unq(got, Mpad)[M:] == 0).all()))
sys.exit(1 if unexpl else 0)
