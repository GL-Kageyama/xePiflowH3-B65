import os
import sys, time, torch, torch.nn.functional as F
sys.path.insert(0, "/home/shi3z/xepiflow/custom_nodes")
from xfa_attn import xfa_attention, xfa_attention8
S, H, D = 15491, 56, 128
torch.manual_seed(0)
qkv = torch.randn(S, 3 * H * D, device="xpu", dtype=torch.bfloat16)
q, k, v = [qkv[:, i * H * D:(i + 1) * H * D].view(S, H, D) for i in range(3)]
ref = F.scaled_dot_product_attention(q.transpose(0, 1)[None], k.transpose(0, 1)[None], v.transpose(0, 1)[None])[0].transpose(0, 1).reshape(S, H * D)
for G, NB in ((2, 4), (2, 2), (1, 4), (2, 3)):
    o = xfa_attention(q, k, v, G, NB); torch.xpu.synchronize()
    rel = ((o.float() - ref.float()).norm() / ref.float().norm()).item()
    def tm(f, n=5):
        f(); torch.xpu.synchronize(); t = time.time()
        for _ in range(n): f()
        torch.xpu.synchronize(); return (time.time() - t) / n * 1e3
    total = tm(lambda: xfa_attention(q, k, v, G, NB))
    print(f"G={G} NB={NB} relL2 vs sdpa {rel:.4f}  finite {bool(torch.isfinite(o).all())}  total (pack+attn) {total:.1f} ms = {4*S*S*D*H/total/1e9:.1f} TFLOPS-eq")
sdpa = tm(lambda: F.scaled_dot_product_attention(q.transpose(0,1)[None], k.transpose(0,1)[None], v.transpose(0,1)[None]))
print(f"torch sdpa {sdpa:.1f} ms")
import ctypes, math
from xfa_attn import _L, _ws
w = list(_ws.values())[0]; L = _L(); qp = torch.xpu.current_stream().sycl_queue; _A = int(os.environ.get("XFA_LP_ALIGN", 16)); Lp = (S + _A - 1) // _A * _A
tp = tm(lambda: L.xfa_pack(qp, q.data_ptr(), k.data_ptr(), v.data_ptr(), q.stride(0), H, S, Lp, w["Q8"].data_ptr(), w["K8"].data_ptr(), w["V"].data_ptr(), w["sq"].data_ptr(), w["sk"].data_ptr(), w["bk"].data_ptr(), 0.1275))
ta = tm(lambda: L.xfa_attn(qp, w["Q8"].data_ptr(), w["K8"].data_ptr(), w["V"].data_ptr(), w["sq"].data_ptr(), w["sk"].data_ptr(), w["bk"].data_ptr(), w["O"].data_ptr(), H, Lp, 2, 3))
print(f"pack {tp:.1f} ms, attention kernel {ta:.1f} ms ({4*S*S*D*H/ta/1e9:.1f} TFLOPS-eq)")

print("--- fully INT8 ---")
for G, NB in ((2, 4), (2, 2), (1, 4)):
    o = xfa_attention8(q, k, v, G, NB); torch.xpu.synchronize()
    rel = ((o.float() - ref.float()).norm() / ref.float().norm()).item()
    total = tm(lambda: xfa_attention8(q, k, v, G, NB))
    print(f"INT8 G={G} NB={NB} relL2 vs sdpa {rel:.4f} finite {bool(torch.isfinite(o).all())} total {total:.1f} ms = {4*S*S*D*H/total/1e9:.1f} TFLOPS-eq")
