"""W4A4 / W8A8 XG GEMM on real shapes. usage: XG_LIB=libxg_test_s4.so w4a4_gemm.py s4 | XG_LIB=libxg_test.so w4a4_gemm.py s8.
s4: logical K = 2 x physical; weights/activations are nibble-packed. Reports GEMM TOPS (logical ops), activation quant+pack time, and exactness vs a torch float reference on a small shape."""
import sys, os, time, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
import int8fast as f
mode = sys.argv[1]; dev = "xpu"; L = f._xg(); qp = torch.xpu.current_stream(dev).sycl_queue; S4 = mode == "s4"
def tm(fn, n=6):
    fn(); torch.xpu.synchronize(); t = time.time()
    for _ in range(n): fn()
    torch.xpu.synchronize(); return (time.time() - t) / n * 1000
quant = L.xg_quant4 if S4 else L.xg_quant
# --- exactness on a small shape (s4: int4 values, s8: int8 values)
M, N, K = 128, 256, 1024; bits = 4 if S4 else 8; mx = 7 if S4 else 127
x = torch.randn(M, K, device=dev, dtype=torch.bfloat16); wq = torch.randint(-mx - 1, mx + 1, (N, K), device=dev, dtype=torch.int8)
Kp = K // 2 if S4 else K
if S4: w = ((wq[:, 0::2] & 0xF) | (wq[:, 1::2] << 4)).to(torch.int8).contiguous()
else: w = wq.clone()
f._slabs(w, True); ws = torch.rand(N, device=dev) * 0.01 + 0.001; b = torch.zeros(N, device=dev)
Ap = f._buf("A", M * Kp, dev); sa = f._buf("sa", M * 4, dev).view(torch.float32); assert quant(qp, x.data_ptr(), Ap.data_ptr(), sa.data_ptr(), M, M, K) == 0
out = torch.empty((M, N), dtype=torch.bfloat16, device=dev); f._gemm(L, qp, Ap, w, sa, ws, b, out, M, N, Kp); torch.xpu.synchronize()
xf = x.float(); s = xf.abs().amax(1, keepdim=True) / mx; xq = torch.floor(xf / s + 0.5).clamp(-mx - 1, mx)
if S4:   # reference from the q values the GPU quantiser ACTUALLY produced (unpacked on the CPU): isolates the GEMM from the exact-tie rounding difference of xg_quant4 (checked in t_quant4.py)
    b = Ap.cpu().view(torch.uint8).view(M // 8, K // 64, 8, 8, 4); lo = (b & 0xF).to(torch.int16); hi = (b >> 4).to(torch.int16); lo = torch.where(lo >= 8, lo - 16, lo); hi = torch.where(hi >= 8, hi - 16, hi)
    nib = torch.stack([lo, hi], -1).reshape(M // 8, K // 64, 8, 8, 8); xq_gpu = nib.permute(0, 2, 1, 3, 4).reshape(M, K).float().to(dev)
    print(f"  s4 quantiser vs ideal rounding: {(xq_gpu != xq).sum().item()} of {xq.numel()} elements differ (exact ties)"); xq = xq_gpu
ref = (xq @ wq.float().t()) * s * ws[None]; err = ((out.float()-ref).norm()/ref.norm()).item(); print(f"{mode} exactness (small shape): relL2 {err:.2e}")
if err > 6e-3 and not os.environ.get("W4_SKIP_EXACT"): print("EXACTNESS FAIL: real shapes NOT run"); sys.exit(2)
# --- real shapes
tot = 0
for (m, n, k, nm, calls) in ((15491, 21504, 5376, "qkv", 1), (4096, 28672, 5376, "fc1 chunk", 15491 / 4096), (15491, 5376, 7168, "out_proj", 1), (4096, 5376, 14336, "fc2 chunk", 15491 / 4096)):
    Mp = (m + 31) // 32 * 32; kp = k // 2 if S4 else k
    xx = torch.randn(m, k, device=dev, dtype=torch.bfloat16); Wp = torch.randint(-127, 127, (n, kp), device=dev, dtype=torch.int8); f._slabs(Wp, True)
    ws = torch.rand(n, device=dev) * 0.01; bb = torch.zeros(n, device=dev); A = f._buf("A", Mp * kp, dev); saa = f._buf("sa", Mp * 4, dev).view(torch.float32)
    oo = torch.empty((Mp, n), dtype=torch.bfloat16, device=dev)
    tq = tm(lambda: quant(qp, xx.data_ptr(), A.data_ptr(), saa.data_ptr(), m, Mp, k)); tg = tm(lambda: f._gemm(L, qp, A, Wp, saa, ws, bb, oo, Mp, n, kp))
    fl = 2.0 * m * n * k; tot += (tg + tq) * calls
    print(f"{mode} {nm:10s} M={m} N={n} Klog={k}: GEMM {tg:.2f} ms = {fl/tg/1e9:.0f} TOPS(logical) | act quant+pack {tq:.2f} ms | x{calls:.2f}", flush=True)
print(f"{mode}: GEMM+quant per block-step {tot:.1f} ms (x96 = {tot*96/1e3:.2f} s)")
