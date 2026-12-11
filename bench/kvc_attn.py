"""K/V-centric attention (KVC): usage kvc_attn.py G NQ GS   (GS=0 SLM state, 1 global scratch state). Compares to FAI2 (libxfa10 2,4) measured by as_worker."""
import sys, os, time, math, ctypes, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
import xfa_attn as X
from xfa_guard import mk
G, NQ, GS = map(int, sys.argv[1:4]); dev = "xpu"
d = torch.load("/data/xepiflow/qkv/s0_b10.pt", map_location="cpu"); q, k, v = [d[x][0].transpose(0, 1).contiguous().to(dev) for x in ("q", "k", "v")]
S, H, D = q.shape; A = int(os.environ.get("XFA_LP_ALIGN", 16)); Lp = (S + A - 1) // A * A
L = X._L(); VP = ctypes.c_void_p; I = ctypes.c_int
L.xfa_kvc.argtypes = [VP] * 9 + [I] * 5
n = H * Lp * D
Q8 = mk((n // 4,), torch.int32, dev); K8 = mk((n // 4,), torch.int32, dev); V = mk((n // 2,), torch.int32, dev)
sq = mk((H * Lp,), torch.float32, dev); sk = mk((H * Lp,), torch.float32, dev); bk = mk((Lp,), torch.float32, dev); O = mk((Lp, H * D), torch.bfloat16, dev)
qp = torch.xpu.current_stream(dev).sycl_queue
L.xfa_pack(qp, q.data_ptr(), k.data_ptr(), v.data_ptr(), q.stride(0), H, S, Lp, Q8.data_ptr(), K8.data_ptr(), V.data_ptr(), sq.data_ptr(), sk.data_ptr(), bk.data_ptr(), (1.0 / math.sqrt(D)) * 1.4426950408889634)
T = G * NQ; scr = torch.empty(((H * (Lp // (8 * T)) * T * 4640 // 4) if GS else 4,), dtype=torch.float32, device=dev)
def run(): L.xfa_kvc(qp, Q8.data_ptr(), K8.data_ptr(), V.data_ptr(), sq.data_ptr(), sk.data_ptr(), bk.data_ptr(), O.data_ptr(), scr.data_ptr(), H, Lp, G, NQ, GS)
run(); torch.xpu.synchronize(); o = O[:S].clone()
rows = torch.arange(0, S, 97, device=dev)[:128]
ref = torch.nn.functional.scaled_dot_product_attention(q[rows].transpose(0, 1).unsqueeze(0), k.transpose(0, 1).unsqueeze(0), v.transpose(0, 1).unsqueeze(0)).squeeze(0).transpose(0, 1)
err = ((o.view(S, H, D)[rows].float() - ref.float()).norm() / ref.float().norm()).item()
nt = 2; t = time.time()
for _ in range(nt): run()
torch.xpu.synchronize(); ms = (time.time() - t) / nt * 1000
nkb = Lp // 16; tiles = H * (Lp // 8)
st = tiles * nkb * (2 * 4096 + 2 * 512 + 64) / 1e9   # state r+w GB (O, l, m)
kv = H * (Lp // (8 * T)) * nkb * 6144 / 1e9; qb = tiles * nkb * 1024 / 1e9
print(f"KVC G{G} NQ{NQ} state={'global' if GS else 'SLM'}: {ms:.1f} ms relL2 {err:.5f} | model: K/V L1->GRF {kv:.0f} GB, Q reload {qb:.0f} GB, state r+w {st:.0f} GB, rows/thread {8*T}")
