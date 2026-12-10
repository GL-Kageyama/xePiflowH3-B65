"""HQ kernel (Hadamard256 + row int8 quant, row-major) vs torch matmul + reference quant. GPU1."""
import sys, os, ctypes, time, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
from comfy_kitchen.backends.eager.convrot_w4a4 import _build_hadamard
dev = torch.device("xpu"); L = ctypes.CDLL(os.environ["XF1_LIB"]); L.hq_prep.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_int] * 2; L.hq2_prep.argtypes = [ctypes.c_void_p] * 5 + [ctypes.c_int] * 2
A16 = torch.load("/data/xepiflow/h16.pt").to(dev)   # 16x16 factor, H256 = kron(A16, A16)
HB = torch.empty(256, dtype=torch.int32, device=dev)   # [0,128): B operand VNNI ([p][n] = (A[2p][n], A[2p+1][n])); [128,256): A operand row-major
vn = torch.stack([A16[0::2], A16[1::2]], dim=-1).contiguous()   # [8,16,2] bf16
HB[:128] = vn.view(torch.int32).reshape(-1); HB[128:] = A16.contiguous().view(torch.int32).reshape(-1)
for M, K in ((4096, 14336), (15491, 7168)):
    torch.manual_seed(0); x = (torch.randn(M, K, device=dev) * 2).to(torch.bfloat16); H = _build_hadamard(256, device=dev, dtype=torch.bfloat16)
    ref = torch.matmul(x.reshape(-1, K // 256, 256), H).reshape(-1, K)
    sr = ref.float().abs().amax(-1) / 127.; qr = torch.round(ref.float() / sr[:, None]).clamp(-128, 127).to(torch.int8)
    q = torch.empty(M, K, dtype=torch.int8, device=dev); s = torch.empty(M, dtype=torch.float32, device=dev); qp = torch.xpu.current_stream(dev).sycl_queue
    assert L.hq_prep(qp, x.data_ptr(), q.data_ptr(), s.data_ptr(), M, K) == 0; torch.xpu.synchronize()
    dq = (q.float() * s[:, None] - ref.float()).norm() / ref.float().norm(); dscale = ((s - sr).abs() / sr).max().item()
    print(f"M={M} K={K}: dequant relL2 {dq.item():.2e} (int8 step noise ~1/127/sqrt3 = 4.5e-3 expected), scale max rel diff {dscale:.1e}, int8 mismatches {(q != qr).float().mean().item():.2e}")
    q2 = torch.empty_like(q); s2 = torch.empty_like(s)
    assert L.hq2_prep(qp, x.data_ptr(), q2.data_ptr(), s2.data_ptr(), HB.data_ptr(), M, K) == 0; torch.xpu.synchronize()
    dq2 = (q2.float() * s2[:, None] - ref.float()).norm() / ref.float().norm()
    print(f"   HQ2 (DPAS H16 x H16): dequant relL2 {dq2.item():.2e}, scale max rel diff {((s2 - sr).abs() / sr).max().item():.1e}, int8 mismatches vs torch-ref {(q2 != qr).float().mean().item():.2e}")
    for name, fn in (("HQ2", lambda: L.hq2_prep(qp, x.data_ptr(), q2.data_ptr(), s2.data_ptr(), HB.data_ptr(), M, K)), ("torch matmul+quant ops", lambda: (torch.matmul(x.reshape(-1, K // 256, 256), H).reshape(-1, K))), ("HQ", lambda: L.hq_prep(qp, x.data_ptr(), q.data_ptr(), s.data_ptr(), M, K))):
        fn(); torch.xpu.synchronize(); t = time.perf_counter()
        for _ in range(10): fn()
        torch.xpu.synchronize(); dt = (time.perf_counter() - t) / 10 * 1e3; mb = (M * K * 2 + M * K) / 1e6
        print(f"   {name}: {dt:.2f} ms  ({mb / dt:.0f} GB/s counting read+write once)")
