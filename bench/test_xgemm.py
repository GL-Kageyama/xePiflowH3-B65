"""Fused INT8 GEMM prototype test. usage: test_xgemm.py LIB M N K [time]. Reference = torch._int_mm + fp32 epilogue (same formula as int8fast._epilogue)."""
import sys, ctypes, time, torch
lib = ctypes.CDLL(sys.argv[1]); M, N, K = map(int, sys.argv[2:5]); do_time = len(sys.argv) > 5
lib.xg_gemm.argtypes = [ctypes.c_void_p] * 7 + [ctypes.c_int] * 3
dev = "xpu"; torch.manual_seed(0)
x = torch.randint(-127, 128, (M, K), dtype=torch.int8, device=dev); w = torch.randint(-127, 128, (N, K), dtype=torch.int8, device=dev)
sa = (torch.rand(M, device=dev) * 0.01 + 0.001); sw = (torch.rand(N, device=dev) * 0.01 + 0.001); bias = torch.randn(N, device=dev)
def packA(x): return x.reshape(M // 8, 8, K // 32, 32).permute(0, 2, 1, 3).contiguous()
def packW(w): return w.reshape(N // 16, 16, K // 32, 8, 4).permute(0, 2, 3, 1, 4).contiguous()
Ap, Wp = packA(x), packW(w); out = torch.empty(M, N, dtype=torch.bfloat16, device=dev)
qp = torch.xpu.current_stream().sycl_queue
def run():
    r = lib.xg_gemm(qp, Ap.data_ptr(), Wp.data_ptr(), sa.data_ptr(), sw.data_ptr(), bias.data_ptr(), out.data_ptr(), M, N, K)
    assert r == 0, "shape constraint"
run(); torch.xpu.synchronize()
acc = torch._int_mm(x, w.t()); ref = (acc.float() * sa[:, None] * sw[None, :] + bias[None, :]).to(torch.bfloat16)
d = (out.float() - ref.float()).abs(); print(f"max|diff| {d.max().item():.4g}  rel {(d.norm()/ref.float().norm()).item():.3g}  mismatch(bf16 exact) {(out != ref).float().mean().item():.4g}")
if do_time:
    def tm(f, n=5):
        f(); torch.xpu.synchronize(); t = time.time()
        for _ in range(n): f()
        torch.xpu.synchronize(); return (time.time() - t) / n
    t1 = tm(run); t0 = tm(lambda: torch._int_mm(x, w.t()))
    sc = lambda: (torch._int_mm(x, w.t()).float() * sa[:, None] * sw[None, :] + bias[None, :]).to(torch.bfloat16)
    ops = 2.0 * M * N * K
    print(f"fused {t1*1e3:.2f} ms = {ops/t1/1e12:.0f} TOPS | torch._int_mm alone {t0*1e3:.2f} ms = {ops/t0/1e12:.0f} TOPS")
