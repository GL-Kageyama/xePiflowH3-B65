import sys, os, time, torch
sys.path.insert(0, "custom_nodes")
os.environ.setdefault("XG_LIB", "/home/shi3z/xepiflow/xfa/libxg.so")
import int8fast as f
dev = "xpu"; L = f._xg(); qp = torch.xpu.current_stream(dev).sycl_queue
def tm(fn, n=6):
    fn(); torch.xpu.synchronize(); t = time.time()
    for _ in range(n): fn()
    torch.xpu.synchronize(); return (time.time() - t) / n * 1000
for (M, N, K, name) in ((4096, 5376, 14336, "fc2 chunk"), (15491, 5376, 7168, "out_proj"), (4096, 28672, 5376, "fc1 chunk(XG today)"), (15491, 21504, 5376, "qkv(XG today)")):
    x = torch.randn(M, K, device=dev, dtype=torch.bfloat16); W = torch.randint(-127, 127, (N, K), device=dev, dtype=torch.int8)
    Mp = (M + 31) // 32 * 32; ws = torch.rand(N, device=dev) * 0.01; b = torch.zeros(N, device=dev)
    q = torch.randint(-127, 127, (M, K), device=dev, dtype=torch.int8); s = torch.rand(M, device=dev) + 0.5
    Ap = f._buf("A", Mp * K, dev); sa = f._buf("sa", Mp * 4, dev).view(torch.float32)
    assert L.xg_quant(qp, x.data_ptr(), Ap.data_ptr(), sa.data_ptr(), M, Mp, K) == 0
    out = torch.empty((Mp, N), dtype=torch.bfloat16, device=dev)
    flops = 2. * M * N * K
    t_im = tm(lambda: f._epilogue[(M,)](torch._int_mm(q, W.t()), s, ws, ws, torch.empty((M, N), dtype=torch.bfloat16, device=dev), N, HAS_B=False, W_PER_CH=True, BLOCK=2048))
    Wp = W.clone(); f._slabs(Wp, True)
    t_xg = tm(lambda: f._gemm(L, qp, Ap, Wp, sa, ws, b, out, Mp, N, K))
    print(f"{name:22s} M={M} N={N} K={K}: _int_mm+epilogue {t_im:.2f} ms ({flops/t_im/1e9:.0f} TOPS) | XG {t_xg:.2f} ms ({flops/t_xg/1e9:.0f} TOPS)", flush=True)
