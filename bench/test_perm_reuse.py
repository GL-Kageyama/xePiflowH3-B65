import sys, torch, torch.nn.functional as F
sys.path.insert(0, "/home/shi3z/xepiflow/custom_nodes")
from xfa_sparse import xfa_sparse_attention
def load(f):
    d = torch.load(f, map_location="cpu"); r = []
    for x in "qkv":
        t = d[x].to("xpu")[0].transpose(0, 1).contiguous().transpose(0, 1).unsqueeze(0); r.append(t)
    return r
V0 = 506; rho = 0.2
def rel(a, b): return ((a.float() - b.float()).norm() / b.float().norm()).item()
for b in (2, 25, 48):
    q0, k0, v0 = load(f"/data/xepiflow/qkv/s0_b{b}.pt"); q1, k1, v1 = load(f"/data/xepiflow/qkv/s1_b{b}.pt")
    d1 = F.scaled_dot_product_attention(q1, k1, v1)
    _, perm0 = xfa_sparse_attention(q0, k0, v0, V0, rho, ret_perm=True)
    o_fresh = xfa_sparse_attention(q1, k1, v1, V0, rho).clone()
    o_reuse = xfa_sparse_attention(q1, k1, v1, V0, rho, perm_in=perm0).clone()
    H, S = q1.shape[1], q1.shape[2]; vid = (S - V0) // 64 * 64
    ident = (torch.arange(V0, V0 + vid, device="xpu")).expand(H, vid).contiguous()
    o_id = xfa_sparse_attention(q1, k1, v1, V0, rho, perm_in=ident)
    same = (perm0 // 64 == perm0 // 64).float().mean().item()
    print(f"block {b} step1 data: err vs dense | fresh Reblock {rel(o_fresh, d1):.4f} | perm reused from step0 {rel(o_reuse, d1):.4f} | no Reblock {rel(o_id, d1):.4f}", flush=True)
