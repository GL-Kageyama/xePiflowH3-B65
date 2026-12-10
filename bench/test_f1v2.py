"""f1_prep (butterfly Hadamard) vs f1_prep2 (DPAS H16xH16) on the same inputs: packed int8 mismatch, scale diff, timing. GPU1."""
import sys, os, ctypes, time, torch
dev = torch.device("xpu"); L = ctypes.CDLL(os.environ["XF1_LIB"])
L.f1_prep.argtypes = [ctypes.c_void_p] * 8 + [ctypes.c_int] * 3 + [ctypes.c_float]; L.f1_prep2.argtypes = [ctypes.c_void_p] * 9 + [ctypes.c_int] * 3 + [ctypes.c_float]
A16 = torch.load("/data/xepiflow/h16.pt").to(dev); HB = torch.empty(256, dtype=torch.int32, device=dev)
HB[:128] = torch.stack([A16[0::2], A16[1::2]], dim=-1).contiguous().view(torch.int32).reshape(-1); HB[128:] = A16.contiguous().view(torch.int32).reshape(-1)
M, K = 15491, 5376; Mp = (M + 31) // 32 * 32; torch.manual_seed(1); eps = 1e-5
x = (torch.randn(M, K, device=dev) * 2).to(torch.bfloat16); nw = (1 + 0.1 * torch.randn(K, device=dev)).to(torch.bfloat16)
sc1 = (1.0 + 0.3 * torch.randn(3, K, device=dev)).to(torch.bfloat16).contiguous(); sh = (0.3 * torch.randn(3, K, device=dev)).to(torch.bfloat16).contiguous()
mi = torch.cat([torch.zeros(92), torch.full((414,), 2.), torch.ones(M - 506)]).to(torch.int32).to(dev)
qp = torch.xpu.current_stream(dev).sycl_queue; A1 = torch.empty(Mp * K, dtype=torch.int8, device=dev); s1 = torch.empty(Mp, dtype=torch.float32, device=dev); A2 = torch.empty_like(A1); s2 = torch.empty_like(s1)
f1 = lambda: L.f1_prep(qp, x.data_ptr(), nw.data_ptr(), sc1.data_ptr(), sh.data_ptr(), mi.data_ptr(), A1.data_ptr(), s1.data_ptr(), M, Mp, K, eps)
f2 = lambda: L.f1_prep2(qp, x.data_ptr(), nw.data_ptr(), sc1.data_ptr(), sh.data_ptr(), mi.data_ptr(), A2.data_ptr(), s2.data_ptr(), HB.data_ptr(), M, Mp, K, eps)
assert f1() == 0 and f2() == 0; torch.xpu.synchronize()
print(f"packed int8 mismatch {(A1 != A2).float().mean().item():.3e}, scale max rel diff {((s1[:M] - s2[:M]).abs() / s1[:M]).max().item():.2e}")
for n, fn in (("F1 butterfly", f1), ("F1 DPAS", f2)):
    fn(); torch.xpu.synchronize(); t = time.perf_counter()
    for _ in range(10): fn()
    torch.xpu.synchronize(); dt = (time.perf_counter() - t) / 10 * 1e3; print(f"  {n}: {dt:.2f} ms ({(M * K * 3) / dt / 1e6:.0f} GB/s read+write once)")
