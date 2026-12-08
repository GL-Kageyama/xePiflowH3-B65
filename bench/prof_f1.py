import sys, os, time, torch; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "custom_nodes"))
import f1_fused as F
from comfy_kitchen.backends.eager.convrot_w4a4 import _build_hadamard
dev = "xpu"; M, K = 4096, 5376; torch.manual_seed(0)
x = (torch.randn(M, K, device=dev) * 2).bfloat16(); w = (torch.rand(K, device=dev) + 0.5).bfloat16()
sc = (torch.randn(3, K, device=dev) * 0.3).bfloat16(); sh = (torch.randn(3, K, device=dev) * 0.3).bfloat16()
seg = torch.zeros(M, dtype=torch.int32, device=dev); H = _build_hadamard(256, device=dev, dtype=torch.bfloat16)
rot = torch.empty_like(x); rmax = torch.empty(M, device=dev); q = torch.empty((M, K), dtype=torch.int8, device=dev); s = torch.empty(M, device=dev)
def t(fn, n=10):
    for _ in range(3): fn()
    torch.xpu.synchronize(); t0 = time.time()
    for _ in range(n): fn()
    torch.xpu.synchronize(); return (time.time() - t0) / n * 1e3
for kw in (dict(), dict(DOT=False), dict(MOD=False), dict(PASS1=False), dict(DOT=False, MOD=False), dict(DOT=False, MOD=False, PASS1=False)):
    BM = 32; print(f"rot BM=32 {kw}: {t(lambda: F._f1_rot[((M + BM - 1) // BM,)](x, w, sc, sh, seg, H, rot, rmax, M, K, 1e-6, BM=BM, BK=256, **kw)):.2f} ms")
for BM in (16,):
    print(f"rot kernel BM={BM}: {t(lambda: F._f1_rot[((M + BM - 1) // BM,)](x, w, sc, sh, seg, H, rot, rmax, M, K, 1e-6, BM=BM, BK=256)):.2f} ms")
for BK in (256, 1024, 2048):
    print(f"quant kernel BK={BK}: {t(lambda: F._f1_quant[(M,)](rot, rmax, q, s, M, K, BK=BK)):.2f} ms")
print(f"torch matmul rotate only: {t(lambda: torch.matmul(x.reshape(-1, K // 256, 256), H)):.2f} ms ; rms_norm only: {t(lambda: torch.nn.functional.rms_norm(x, (K,), w, 1e-6)):.2f} ms")
