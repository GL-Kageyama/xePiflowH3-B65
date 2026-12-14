"""xg_gemm_sw (fc1 GEMM + SwiGLU epilogue) vs XG gemm + silu.mul_. GPU1 via guard."""
import sys, os, ctypes, time, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes")); import int8fast as f
dev = torch.device("xpu"); L = ctypes.CDLL(os.environ["XG_LIB"]); qp = torch.xpu.current_stream(dev).sycl_queue
L.xg_gemm_sw.argtypes = [ctypes.c_void_p] * 6 + [ctypes.c_int] * 3; L.xg_gemm.argtypes = [ctypes.c_void_p] * 7 + [ctypes.c_int] * 3
def t(fn, n=10):
    fn(); torch.xpu.synchronize(); a = time.perf_counter()
    for _ in range(n): fn()
    torch.xpu.synchronize(); return (time.perf_counter() - a) / n * 1e3
for M, K, Nff in ((4096, 7168, 14336), (256, 7168, 14336)):
    N = 2 * Nff; KS = K // 32; torch.manual_seed(0)
    a = torch.randint(-127, 128, (M, K), dtype=torch.int8, device=dev); sa = (torch.rand(M, device=dev) + 0.5) * 1e-2
    w = torch.randint(-127, 128, (N, K), dtype=torch.int8, device=dev); sw = (torch.rand(N, device=dev) + 0.5) * 1e-2
    ref = (torch._int_mm(a, w.t()).float() * sa[:, None] * sw[None, :]).to(torch.bfloat16)
    refs = torch.nn.functional.silu(ref[:, :Nff]).mul_(ref[:, Nff:])
    IL = os.environ.get("IL") == "1"
    if IL:   # rows -> per 32-col tile: 32 gate rows then 32 up rows
        perm = torch.cat([torch.cat([torch.arange(nt * 32, nt * 32 + 32), Nff + torch.arange(nt * 32, nt * 32 + 32)]) for nt in range(Nff // 32)]).to(dev)
        w_run = w[perm].contiguous(); sw_run = sw[perm].contiguous()
    else: w_run = w; sw_run = sw
    Ap = a.view(M // 8, 8, KS, 8, 4).permute(0, 2, 1, 3, 4).contiguous(); f._slabs(w_run, True)
    bias = torch.zeros(N, dtype=torch.float32, device=dev); o2 = torch.empty(M, N, dtype=torch.bfloat16, device=dev); out = torch.empty(M + 2, Nff, dtype=torch.bfloat16, device=dev)
    assert L.xg_gemm(qp, Ap.data_ptr(), w_run.data_ptr(), sa.data_ptr(), sw_run.data_ptr(), bias.data_ptr(), o2.data_ptr(), M, N, K) == 0
    assert L.xg_gemm_sw(qp, Ap.data_ptr(), w_run.data_ptr(), sa.data_ptr(), sw_run.data_ptr(), out.data_ptr(), M, Nff, K) == 0; torch.xpu.synchronize()
    sep = torch.nn.functional.silu(o2[:, :Nff]).mul_(o2[:, Nff:])
    print(f"M={M}: fused vs (XG + silu.mul_): mismatching bf16 elems {(out[:M] != sep).float().mean().item():.2e}, relL2 {((out[:M].float()-sep.float()).norm()/sep.float().norm()).item():.2e}; vs int_mm ref relL2 {((out[:M].float()-refs.float()).norm()/refs.float().norm()).item():.2e}")
    g = lambda: L.xg_gemm(qp, Ap.data_ptr(), w_run.data_ptr(), sa.data_ptr(), sw_run.data_ptr(), bias.data_ptr(), o2.data_ptr(), M, N, K)
    t_sep = t(lambda: (g(), torch.nn.functional.silu(o2[:, :Nff]).mul_(o2[:, Nff:]))); t_g = t(g)
    t_fus = t(lambda: L.xg_gemm_sw(qp, Ap.data_ptr(), w_run.data_ptr(), sa.data_ptr(), sw_run.data_ptr(), out.data_ptr(), M, Nff, K))
    print(f"   gemm only {t_g:.3f} ms | gemm+silu.mul_ {t_sep:.3f} ms | fused gemm_sw {t_fus:.3f} ms | TOPS fused {2*M*N*K/t_fus/1e9:.0f}, gemm {2*M*N*K/t_g/1e9:.0f}")
