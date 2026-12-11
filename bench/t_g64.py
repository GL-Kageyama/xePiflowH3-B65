"""K-group-64 W4A4 kernels, staged: quant | gemm | conn | perf.  quant M Mpad K CLIP ; gemm Klog case(tern|full) ; conn ; perf.  Library via XG_LIB (production binding int8fast._xg()).
quant: xg_quant4g alone vs CPU reference (tie-aware). gemm: xg_gemm_g64 alone with CPU-packed A (+ group scales) and W. conn: quant4g -> gemm_g64, reference from the q values/scales the GPU produced. perf: real shapes, split timing."""
import sys, os, time, torch, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes")); import int8fast as f
dev = "xpu"; L = f._xg(); qp = torch.xpu.current_stream(dev).sycl_queue; mode = sys.argv[1]
GMV, GNV = None, None
def nib(v):
    q = (v & 0xF).astype(np.uint64).reshape(v.shape[0], -1, 8); out = np.zeros(q.shape[:2], np.uint64)
    for i in range(8): out |= q[:, :, i] << (4 * i)
    return out.astype(np.uint32)
def unq(w, rows):                                  # [mg][kb][r][dw] uint32 -> q [rows][K]
    b = w.view(np.uint8); lo = (b & 0xF).astype(np.int16); hi = (b >> 4).astype(np.int16); lo = np.where(lo >= 8, lo - 16, lo); hi = np.where(hi >= 8, hi - 16, hi)
    n = np.stack([lo, hi], -1).reshape(w.shape[0], w.shape[1], 8, 8, 8); return n.transpose(0, 2, 1, 3, 4).reshape(w.shape[0] * 8, -1)[:rows]
def tm(fn, n=6):
    fn(); torch.xpu.synchronize(); t = time.time()
    for _ in range(n): fn()
    torch.xpu.synchronize(); return (time.time() - t) / n * 1000
def packW(w, KS):                                  # w [N][Klog] int4 values -> slab layout [ng][kb][dw][n] int32
    N = w.shape[0]; return torch.from_numpy(np.ascontiguousarray(nib(w).reshape(N // 16, 16, KS, 8).transpose(0, 2, 3, 1)).view(np.int32).copy())
def gemm_call(Ap, Wp, sag, sw, M, N, Klog):
    out = torch.empty((M, N), dtype=torch.bfloat16, device=dev); b = torch.zeros(N, device=dev)
    assert L.xg_gemm_g64(qp, Ap.data_ptr(), Wp.data_ptr(), sag.data_ptr(), sw.data_ptr(), b.data_ptr(), out.data_ptr(), M, N, Klog // 2) == 0; return out
if mode == "quant":
    M, Mpad, K, clip = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]); KS = K // 64
    g = torch.Generator().manual_seed(1); xc = (torch.randn(M, K, generator=g) * 3).to(torch.bfloat16); xb = torch.full((M + 8, K), float("nan"), dtype=torch.bfloat16); xb[:M] = xc; x = xb.to(dev)
    PAD = 4096; nbytes = Mpad * K // 2; raw = torch.full((PAD + nbytes + PAD,), 0x5A, dtype=torch.uint8, device=dev); sa = torch.full((Mpad * KS + 128,), -777.0, device=dev); Ap = raw[PAD:PAD + nbytes]
    assert L.xg_quant4g(qp, x.data_ptr(), Ap.data_ptr(), sa[64:].data_ptr(), M, Mpad, K, clip) == 0; torch.xpu.synchronize()
    xf = xc.float().numpy().reshape(M, KS, 64); amax = np.abs(xf).max(2); s = np.maximum(amax * np.float32(clip) / np.float32(7), np.float32(1e-30)).astype(np.float32)
    got = Ap.cpu().numpy().view(np.uint32).reshape(Mpad // 8, KS, 8, 8); qg = unq(got, M).reshape(M, KS, 64); sg = sa[64:64 + Mpad * KS].cpu().numpy().reshape(Mpad // 8, KS, 8)
    sgr = sg.transpose(0, 2, 1).reshape(Mpad, KS)[:M]; t = xf / s[:, :, None]; qr = np.clip(np.floor(t + 0.5), -8, 7).astype(np.int16)
    tie = np.abs(np.abs(t - np.floor(t)) - 0.5) < 1e-4; diff = qg != qr; expl = diff & tie & (np.abs(qg - qr) <= 1); unexpl = int((diff & ~expl).sum())
    print(f"quant4g M={M} Mpad={Mpad} K={K} clip={clip}: differing elements {int(diff.sum())}/{M*K}, explained by ties {int(expl.sum())}, UNEXPLAINED {unexpl}; scale max rel err {np.abs(sgr/s-1).max():.2e}")
    print("sentinels intact:", bool((raw[:PAD] == 0x5A).all()), bool((raw[PAD + nbytes:] == 0x5A).all()), bool((sa[:64] == -777).all()), bool((sa[64 + Mpad * KS:] == -777).all()), "| pad rows zero words & scale 1:", bool((unq(got, Mpad)[M:] == 0).all()), bool((sg.transpose(0, 2, 1).reshape(Mpad, KS)[M:] == 1).all()))
    sys.exit(1 if unexpl or np.abs(sgr / s - 1).max() > 1e-5 else 0)
if mode == "gemm":
    Klog, case = int(sys.argv[2]), sys.argv[3]; KS = Klog // 64; assert KS % 2 == 0; M, N = 32, 64; rng = np.random.default_rng(5)
    if case == "tern": a = rng.integers(-1, 2, (M, Klog)); w = rng.integers(-1, 2, (N, Klog)); sg = rng.choice([0.5, 1.0, 2.0], (M, KS)).astype(np.float32)
    else: a = rng.integers(-8, 8, (M, Klog)); w = rng.integers(-8, 8, (N, Klog)); sg = (rng.random((M, KS)) * 0.2 + 0.01).astype(np.float32)
    Ap = torch.from_numpy(np.ascontiguousarray(nib(a).reshape(M // 8, 8, KS, 8).transpose(0, 2, 1, 3)).view(np.int32).copy()).to(dev); Wp = packW(w, KS).to(dev)
    sag = torch.from_numpy(np.ascontiguousarray(sg.reshape(M // 8, 8, KS).transpose(0, 2, 1))).to(dev); sw = torch.ones(N, device=dev)
    out = gemm_call(Ap, Wp, sag, sw, M, N, Klog); torch.xpu.synchronize(); got = out.float().cpu().numpy()
    ref = np.einsum("mgk,ngk,mg->mn", a.reshape(M, KS, 64).astype(np.float64), w.reshape(N, KS, 64).astype(np.float64), sg.astype(np.float64)).astype(np.float32)
    e = np.linalg.norm(got - ref) / max(np.linalg.norm(ref), 1e-9); print(f"g64 GEMM tile Klog={Klog} {case}: max|diff| {np.abs(got-ref).max():.3g}, relL2 {e:.2e}, ref range [{ref.min():.1f},{ref.max():.1f}]")
    ok = (np.abs(got - ref).max() == 0) if case == "tern" else e < 6e-3; print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
if mode == "conn":
    M, N, K, clip = 64, 128, 1024, 0.9; KS = K // 64; g = torch.Generator().manual_seed(2); x = (torch.randn(M, K, generator=g) * 2).to(torch.bfloat16).to(dev); rng = np.random.default_rng(7); w = rng.integers(-8, 8, (N, K))
    Ap = torch.empty(M * K // 2, dtype=torch.uint8, device=dev); sag = torch.empty(M * KS, device=dev); assert L.xg_quant4g(qp, x.data_ptr(), Ap.data_ptr(), sag.data_ptr(), M, M, K, clip) == 0
    sw = (torch.rand(N, device=dev) * 0.02 + 0.005); out = gemm_call(Ap, packW(w, KS).to(dev), sag, sw, M, N, K); torch.xpu.synchronize()
    qg = unq(Ap.cpu().numpy().view(np.uint32).reshape(M // 8, KS, 8, 8), M).astype(np.float64).reshape(M, KS, 64); sgn = sag.cpu().numpy().reshape(M // 8, KS, 8).transpose(0, 2, 1).reshape(M, KS).astype(np.float64)
    ref = np.einsum("mgk,ngk,mg->mn", qg, w.reshape(N, KS, 64).astype(np.float64), sgn) * sw.cpu().numpy()[None, :]; got = out.float().cpu().numpy(); e = np.linalg.norm(got - ref) / np.linalg.norm(ref)
    xf = x.float().cpu().numpy(); deq = (qg * sgn[:, :, None]).reshape(M, K); e2 = np.linalg.norm(deq - xf) / np.linalg.norm(xf)
    print(f"conn: GEMM(quant4g output) vs reference from the same q/scales: relL2 {e:.2e}; activation dequant error vs bf16 input {e2:.3f}"); print("PASS" if e < 6e-3 else "FAIL"); sys.exit(0 if e < 6e-3 else 1)
if mode == "perf":
    tot = 0; res = []
    for (m, n, k, nm, calls) in ((15491, 21504, 5376, "qkv", 1), (4096, 28672, 5376, "fc1 chunk", 15491 / 4096), (15491, 5376, 7168, "out_proj", 1), (4096, 5376, 14336, "fc2 chunk", 15491 / 4096)):
        Mp = (m + 31) // 32 * 32; KS = k // 64; xx = torch.randn(m, k, device=dev, dtype=torch.bfloat16); A = torch.empty(Mp * k // 2, dtype=torch.uint8, device=dev); sag = torch.empty(Mp * KS, device=dev)
        Wp = torch.randint(-127, 127, (n, k // 2), device=dev, dtype=torch.int8); f._slabs(Wp, True); sw = torch.rand(n, device=dev) * 0.01; b = torch.zeros(n, device=dev); oo = torch.empty((Mp, n), dtype=torch.bfloat16, device=dev)
        tq = tm(lambda: L.xg_quant4g(qp, xx.data_ptr(), A.data_ptr(), sag.data_ptr(), m, Mp, k, 0.9)); tg = tm(lambda: L.xg_gemm_g64(qp, A.data_ptr(), Wp.data_ptr(), sag.data_ptr(), sw.data_ptr(), b.data_ptr(), oo.data_ptr(), Mp, n, k // 2))
        tot += (tg + tq) * calls; print(f"g64 {nm:10s} M={m} N={n} Klog={k}: GEMM(+group rescale) {tg:.2f} ms = {2.0*m*n*k/tg/1e9:.0f} TOPS(logical) | quant4g {tq:.2f} ms | x{calls:.2f}", flush=True)
    print(f"g64: GEMM+quant per block-step {tot:.1f} ms (x96 = {tot*96/1e3:.2f} s)")
