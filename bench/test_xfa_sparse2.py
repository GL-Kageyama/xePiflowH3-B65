import sys, time, torch, torch.nn.functional as F
sys.path.insert(0, "/home/shi3z/xepiflow/custom_nodes")
from xfa_sparse2 import xfa_sparse2
from xfa_sparse import xfa_sparse_attention
rel = lambda a, b: ((a.float() - b.float()).norm() / b.float().norm()).item()
V0 = 506
for blk in (2, 25):
    d = torch.load(f"/data/xepiflow/qkv/s1_b{blk}.pt", map_location="cpu")
    q, k, v = [d[x].to("xpu")[0].transpose(0, 1).contiguous().transpose(0, 1).unsqueeze(0) for x in "qkv"]
    H, S = q.shape[1], q.shape[2]; vid = (S - V0) // 64 * 64
    dn = F.scaled_dot_product_attention(q, k, v)
    ident = torch.arange(V0, V0 + vid, device="xpu").expand(H, vid).contiguous()
    ref1 = xfa_sparse_attention(q, k, v, V0, 0.2, perm_in=ident).clone()
    o = xfa_sparse2(q, k, v, V0, 0.2).clone()
    print(f"blk {blk}: err vs dense: v2 {rel(o, dn):.4f} | v1(no reblock) {rel(ref1, dn):.4f} | v2 vs v1 {rel(o, ref1):.4f} finite {bool(torch.isfinite(o).all())}")
tt = {}; xfa_sparse2(q, k, v, V0, 0.2, timing=tt); tt = {}; xfa_sparse2(q, k, v, V0, 0.2, timing=tt); print({a: round(b, 1) for a, b in tt.items() if a != '_t'}, "dense sdpa ms:", end=" ")
def tm(fn, n=3):
    fn(); torch.xpu.synchronize(); t = time.time()
    for _ in range(n): fn()
    torch.xpu.synchronize(); return (time.time() - t) / n * 1e3
print(round(tm(lambda: F.scaled_dot_product_attention(q, k, v)), 1), " total v2:", round(tm(lambda: xfa_sparse2(q, k, v, V0, 0.2)), 1))
