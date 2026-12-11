"""fc1 (XG) / fc2 (_int_mm) GEMM efficiency vs MLP row-chunk size (does a chunk whose intermediate fits L2 keep GEMM TOPS?). Intermediate sizes per chunk: swiglu bf16 = M*14336*2 B, int8 = M*14336 B (L2 ~18 MB, 見積もり)."""
import sys, os, time, torch
sys.path.insert(0, "custom_nodes"); os.environ.setdefault("XG_LIB", "/home/shi3z/xepiflow/xfa/libxg.so")
import int8fast as f
dev = "xpu"; L = f._xg(); qp = torch.xpu.current_stream(dev).sycl_queue
def tm(fn, n=8):
    fn(); torch.xpu.synchronize(); t = time.time()
    for _ in range(n): fn()
    torch.xpu.synchronize(); return (time.time() - t) / n * 1000
S = 15491; N1, K1 = 28672, 5376; N2, K2 = 5376, 14336
W1 = torch.randint(-127, 127, (N1, K1), device=dev, dtype=torch.int8); f._slabs(W1, True); w1s = torch.rand(N1, device=dev) * 0.01; b1 = torch.zeros(N1, device=dev)
W2 = torch.randint(-127, 127, (N2, K2), device=dev, dtype=torch.int8); w2s = torch.rand(N2, device=dev) * 0.01
print("chunk | fc1 XG ms (TOPS) | fc2 _int_mm+epi ms (TOPS) | per-block-step total ms (fc1+fc2) | swiglu bf16 MB / int8 MB")
for M in (512, 1024, 2048, 4096, 8192):
    Mp = (M + 31) // 32 * 32; x = torch.randn(M, K1, device=dev, dtype=torch.bfloat16)
    Ap = f._buf("A", Mp * K1, dev); sa = f._buf("sa", Mp * 4, dev).view(torch.float32); L.xg_quant(qp, x.data_ptr(), Ap.data_ptr(), sa.data_ptr(), M, Mp, K1)
    out = torch.empty((Mp, N1), dtype=torch.bfloat16, device=dev)
    t1 = tm(lambda: f._gemm(L, qp, Ap, W1, sa, w1s, b1, out, Mp, N1, K1))
    q2 = torch.randint(-127, 127, (M, K2), device=dev, dtype=torch.int8); s2 = torch.rand(M, device=dev) + 0.5
    t2 = tm(lambda: f._epilogue[(M,)](torch._int_mm(q2, W2.t()), s2, w2s, w2s, torch.empty((M, N2), dtype=torch.bfloat16, device=dev), N2, HAS_B=False, W_PER_CH=True, BLOCK=2048))
    nc = S / M; print(f"{M:5d} | {t1:.2f} ({2*M*N1*K1/t1/1e9:.0f}) | {t2:.2f} ({2*M*N2*K2/t2/1e9:.0f}) | {(t1+t2)*nc:.1f} | {M*K2*2/1e6:.0f} / {M*K2/1e6:.0f}", flush=True)
