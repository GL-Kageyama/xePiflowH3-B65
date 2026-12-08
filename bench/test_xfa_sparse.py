import sys, time, torch, torch.nn.functional as F
sys.path.insert(0, "/home/shi3z/xepiflow/custom_nodes")
from xfa_sparse import xfa_sparse_attention
from spark_attn import spark_sdpa
import glob
f = sys.argv[1] if len(sys.argv) > 1 else "/data/xepiflow/qkv/s0_b10.pt"
d = torch.load(f, map_location="cpu"); print(type(d), list(d.keys()) if isinstance(d, dict) else len(d))
q, k, v = [d[x].to("xpu") for x in ("q", "k", "v")] if isinstance(d, dict) else [t.to("xpu") for t in d[:3]]
print(q.shape, q.dtype, q.stride())
# make [S,H,D]-backed views like the model
S = q.shape[2]
def sh(x): return x[0].transpose(0, 1).contiguous().transpose(0, 1).unsqueeze(0)   # strides: [1,H,S,D] view of [S,H,D]
q, k, v = sh(q), sh(k), sh(v)
V0 = 506; rho = float(sys.argv[2]) if len(sys.argv) > 2 else 0.2
dense = F.scaled_dot_product_attention(q, k, v)
sp = spark_sdpa(q, k, v, V0, rho, dense_sdpa=F.scaled_dot_product_attention)
t0 = time.time(); o = xfa_sparse_attention(q, k, v, V0, rho); torch.xpu.synchronize()
def rel(a, b): return ((a.float() - b.float()).norm() / b.float().norm()).item()
print(f"relL2: xfa_sparse vs dense {rel(o, dense):.4f} | spark(bf16) vs dense {rel(sp, dense):.4f} | xfa_sparse vs spark(bf16) {rel(o, sp):.4f} | finite {bool(torch.isfinite(o).all())}")
def tm(fn, n=3):
    fn(); torch.xpu.synchronize(); t = time.time()
    for _ in range(n): fn()
    torch.xpu.synchronize(); return (time.time() - t) / n * 1e3
print(f"time: xfa_sparse (build+pack+kernel) {tm(lambda: xfa_sparse_attention(q, k, v, V0, rho)):.1f} ms | dense sdpa {tm(lambda: F.scaled_dot_product_attention(q, k, v)):.1f} ms | spark torch {tm(lambda: spark_sdpa(q, k, v, V0, rho, dense_sdpa=F.scaled_dot_product_attention)):.1f} ms")
tt = {}; xfa_sparse_attention(q, k, v, V0, rho, timing=tt); tt = {}; xfa_sparse_attention(q, k, v, V0, rho, timing=tt); print({a: round(b, 1) for a, b in tt.items() if a != '_t'})
# split pack vs kernel
