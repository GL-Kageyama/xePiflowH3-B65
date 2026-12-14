"""HQ2S (swiglu fused into HQ2 prologue) vs silu(gate).mul_(up) + hq2_prep. exact-int8 comparison + timing. GPU via guard."""
import sys, os, ctypes, time, torch
dev = torch.device("xpu"); L = ctypes.CDLL(os.environ["XF1_LIB"])
for n in ("hq2_prep", "hq2s_prep"): getattr(L, n).argtypes = [ctypes.c_void_p] * 5 + [ctypes.c_int] * 2
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes")); import int8fast as f
HB = f._get_hb(dev); qp = torch.xpu.current_stream(dev).sycl_queue
for M, K in ((4096, 14336), (3000, 14336), (8, 14336)):
    torch.manual_seed(0); g = (torch.randn(M, 2 * K, device=dev) * 2).to(torch.bfloat16)
    ref = torch.nn.functional.silu(g[:, :K]).mul_(g[:, K:]).contiguous()
    q1 = torch.empty(M, K, dtype=torch.int8, device=dev); s1 = torch.empty(M, dtype=torch.float32, device=dev); q2 = torch.empty_like(q1); s2 = torch.empty_like(s1)
    assert L.hq2_prep(qp, ref.data_ptr(), q1.data_ptr(), s1.data_ptr(), HB.data_ptr(), M, K) == 0
    assert L.hq2s_prep(qp, g.data_ptr(), q2.data_ptr(), s2.data_ptr(), HB.data_ptr(), M, K) == 0; torch.xpu.synchronize()
    print(f"M={M}: int8 mismatch {(q1 != q2).float().mean().item():.2e} (max |dq| {(q1.int()-q2.int()).abs().max().item()}), scale max rel diff {((s1-s2).abs()/s1).max().item():.2e}")
    def t(fn):
        fn(); torch.xpu.synchronize(); a = time.perf_counter()
        for _ in range(10): fn()
        torch.xpu.synchronize(); return (time.perf_counter() - a) / 10 * 1e3
    t_sep = t(lambda: (torch.nn.functional.silu(g[:, :K]).mul_(g[:, K:]), L.hq2_prep(qp, ref.data_ptr(), q1.data_ptr(), s1.data_ptr(), HB.data_ptr(), M, K)))
    t_fus = t(lambda: L.hq2s_prep(qp, g.data_ptr(), q2.data_ptr(), s2.data_ptr(), HB.data_ptr(), M, K))
    print(f"   separate (silu+mul_+hq2) {t_sep:.2f} ms   fused {t_fus:.2f} ms")
# end-to-end linear: int8_swiglu_linear vs apply_input_act + _int8_linear_fast_impl
M, K, N = 4096, 14336, 7168
torch.manual_seed(1); g = (torch.randn(M, 2 * K, device=dev) * 2).to(torch.bfloat16); w = torch.randint(-127, 128, (N, K), dtype=torch.int8, device=dev); ws = (torch.rand(N, device=dev) * 0.01 + 0.005)
ref = f._int8_linear_fast_impl(torch.nn.functional.silu(g[:, :K]).mul_(g[:, K:]), w, ws, None, torch.bfloat16, True, 256)
out = f.int8_swiglu_linear(g, w, ws, None); assert out is not None
print("linear relL2 fused vs separate:", ((out.float() - ref.float()).norm() / ref.float().norm()).item())
def t(fn):
    fn(); torch.xpu.synchronize(); a = time.perf_counter()
    for _ in range(10): fn()
    torch.xpu.synchronize(); return (time.perf_counter() - a) / 10 * 1e3
print("separate %.2f ms  fused %.2f ms" % (t(lambda: f._int8_linear_fast_impl(torch.nn.functional.silu(g[:, :K]).mul_(g[:, K:]), w, ws, None, torch.bfloat16, True, 256)), t(lambda: f.int8_swiglu_linear(g, w, ws, None))))
