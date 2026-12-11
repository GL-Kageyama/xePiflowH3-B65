"""Split-KV (FSK) + exact merge (MRG): usage fsk_attn.py G NB KS. Partial (m,l,O fp32) per (tile, split) in VRAM."""
import sys, os, time, math, ctypes, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
import xfa_attn as X
from xfa_guard import mk
G, NB, KS = map(int, sys.argv[1:4]); dev = "xpu"
d = torch.load("/data/xepiflow/qkv/s0_b10.pt", map_location="cpu"); q, k, v = [d[x][0].transpose(0, 1).contiguous().to(dev) for x in ("q", "k", "v")]
S, H, D = q.shape; A = int(os.environ.get("XFA_LP_ALIGN", 16)); Lp = (S + A - 1) // A * A
L = X._L(); VP = ctypes.c_void_p; I = ctypes.c_int; L.xfa_fsk.argtypes = [VP] * 9 + [I] * 5
n = H * Lp * D
Q8 = mk((n // 4,), torch.int32, dev); K8 = mk((n // 4,), torch.int32, dev); V = mk((n // 2,), torch.int32, dev)
sq = mk((H * Lp,), torch.float32, dev); sk = mk((H * Lp,), torch.float32, dev); bk = mk((Lp,), torch.float32, dev); O = mk((Lp, H * D), torch.bfloat16, dev)
qp = torch.xpu.current_stream(dev).sycl_queue
L.xfa_pack(qp, q.data_ptr(), k.data_ptr(), v.data_ptr(), q.stride(0), H, S, Lp, Q8.data_ptr(), K8.data_ptr(), V.data_ptr(), sq.data_ptr(), sk.data_ptr(), bk.data_ptr(), (1.0 / math.sqrt(D)) * 1.4426950408889634)
Part = torch.empty(H * (Lp // 8) * KS * 1040, dtype=torch.float32, device=dev)
def run(): L.xfa_fsk(qp, Q8.data_ptr(), K8.data_ptr(), V.data_ptr(), sq.data_ptr(), sk.data_ptr(), bk.data_ptr(), O.data_ptr(), Part.data_ptr(), H, Lp, G, NB, KS)
run(); torch.xpu.synchronize(); o = O[:S].clone()
rows = torch.arange(0, S, 97, device=dev)[:128]
ref = torch.nn.functional.scaled_dot_product_attention(q[rows].transpose(0, 1).unsqueeze(0), k.transpose(0, 1).unsqueeze(0), v.transpose(0, 1).unsqueeze(0)).squeeze(0).transpose(0, 1)
err = ((o.view(S, H, D)[rows].float() - ref.float()).norm() / ref.float().norm()).item()
nt = 5; t = time.time()
for _ in range(nt): run()
torch.xpu.synchronize(); ms = (time.time() - t) / nt * 1000
print(f"FSK G{G} NB{NB} KS{KS}: {ms:.1f} ms relL2 {err:.5f} | partial buffer {Part.numel()*4/1e9:.2f} GB write+read {2*Part.numel()*4/1e9:.1f} GB; keys/split {Lp//KS}")
