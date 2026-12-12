"""FAT (transposed) vs reference: pack + kernel timing on real q/k/v. usage: fat_worker.py NB   env FAT_LIB. prints: total ms (pack+attn), pack ms, attn ms, relL2 vs torch SDPA on a row subset, relL2 vs saved FAI2 output."""
import sys, os, time, ctypes, math, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
from xfa_guard import mk
NB = int(sys.argv[1]); dev = "xpu"; F = "/data/xepiflow/qkv/s0_b10.pt"
lib = ctypes.CDLL(os.environ["FAT_LIB"]); P = ctypes.c_void_p
lib.xfat_pack.argtypes = [P] * 4 + [ctypes.c_long, ctypes.c_int, ctypes.c_int, ctypes.c_int] + [P] * 6 + [ctypes.c_float]
lib.xfat_attn.argtypes = [P] * 8 + [ctypes.c_int] * 3
d = torch.load(F, map_location="cpu"); q, k, v = [d[x][0].transpose(0, 1).contiguous().to(dev) for x in ("q", "k", "v")]
S, H, Dd = q.shape; Lp = (S + 31) // 32 * 32; n = H * Lp * Dd
w = dict(QB=mk((n // 4,), torch.int32, dev), KA=mk((n // 4,), torch.int32, dev), VT=mk((n // 2,), torch.int32, dev), sq=mk((H * Lp,), torch.float32, dev), sk=mk((H * Lp,), torch.float32, dev), bk=mk((Lp,), torch.float32, dev), O=mk((Lp, H * Dd), torch.bfloat16, dev))
qp = torch.xpu.current_stream(q.device).sycl_queue; p = lambda k_: w[k_].data_ptr()
mul = (1.0 / math.sqrt(Dd)) * 1.4426950408889634
def pack(): lib.xfat_pack(qp, q.data_ptr(), k.data_ptr(), v.data_ptr(), q.stride(0), H, S, Lp, p("QB"), p("KA"), p("VT"), p("sq"), p("sk"), p("bk"), mul)
def attn(): lib.xfat_attn(qp, p("QB"), p("KA"), p("VT"), p("sq"), p("sk"), p("bk"), p("O"), H, Lp, NB)
pack(); attn(); torch.xpu.synchronize(); o = w["O"][:S].clone()
def T(f, n=5):
    torch.xpu.synchronize(); t = time.time()
    for _ in range(n): f()
    torch.xpu.synchronize(); return (time.time() - t) / n * 1000
tp = T(pack); ta = T(attn); tt = T(lambda: (pack(), attn()))
rows = torch.arange(0, S, 97, device=dev)[:128]
ref = torch.nn.functional.scaled_dot_product_attention(q[rows].transpose(0, 1).unsqueeze(0), k.transpose(0, 1).unsqueeze(0), v.transpose(0, 1).unsqueeze(0)).squeeze(0).transpose(0, 1)
got = o.view(S, H, Dd)[rows]; rel = ((got.float() - ref.float()).norm() / ref.float().norm()).item()
torch.save(o.cpu(), "/tmp/fat_out.pt")
print(f"total {tt:.2f} ms pack {tp:.2f} attn {ta:.2f} relL2 {rel:.5f} finite {bool(torch.isfinite(o.float()).all())}")
