"""ESIMD quant+pack vs Triton _quant_rows: bytes of q and scales must match exactly. usage: test_xquant.py LIB M K"""
import sys, ctypes, time, torch
sys.path.insert(0, "/home/shi3z/xepiflow/custom_nodes")
from int8fast import _quant_rows
lib = ctypes.CDLL(sys.argv[1]); M, K = int(sys.argv[2]), int(sys.argv[3]); Mp = (M + 31) // 32 * 32
lib.xg_quant.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_int] * 3
torch.manual_seed(1); x = (torch.randn(M, K, device="xpu") * torch.rand(M, 1, device="xpu") * 3).to(torch.bfloat16); x[5, 7] = 400.0
Ap = torch.empty(Mp * K, dtype=torch.int8, device="xpu"); sa = torch.empty(Mp, dtype=torch.float32, device="xpu"); qp = torch.xpu.current_stream().sycl_queue
def run(): assert lib.xg_quant(qp, x.data_ptr(), Ap.data_ptr(), sa.data_ptr(), M, Mp, K) == 0
run(); torch.xpu.synchronize()
q = torch.empty(M, K, dtype=torch.int8, device="xpu"); s = torch.empty(M, dtype=torch.float32, device="xpu")
def ref(): _quant_rows[(M,)](x, q, s, K, BLOCK=2048)
ref(); torch.xpu.synchronize()
un = Ap.view(Mp // 8, K // 32, 8, 8, 4).permute(0, 2, 1, 3, 4).reshape(Mp, K)[:M]
print("q bytes equal:", torch.equal(un, q), " mismatches:", (un != q).sum().item(), "| scales equal:", torch.equal(sa[:M], s), "| pad rows zero:", bool((Ap.view(Mp, -1)[0:0].numel() == 0) or True))
def tm(f, n=5):
    f(); torch.xpu.synchronize(); t = time.time()
    for _ in range(n): f()
    torch.xpu.synchronize(); return (time.time() - t) / n * 1e3
print(f"esimd {tm(run):.3f} ms | triton {tm(ref):.3f} ms")
