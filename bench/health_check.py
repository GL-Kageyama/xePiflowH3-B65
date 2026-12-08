import sys, torch, torch.nn.functional as F
sys.path.insert(0, "/home/shi3z/xepiflow/custom_nodes")
from xfa_attn import xfa_attention
a = torch.randn(2048, 2048, device="xpu", dtype=torch.bfloat16); b = torch.randn(2048, 2048, device="xpu", dtype=torch.bfloat16)
ref = (a.float().cpu() @ b.float().cpu()); out = (a @ b).float().cpu()
print("matmul relL2", ((out - ref).norm() / ref.norm()).item())
S, H, D = 2048, 8, 128; torch.manual_seed(0)
qkv = torch.randn(S, 3 * H * D, device="xpu", dtype=torch.bfloat16)
q, k, v = [qkv[:, i * H * D:(i + 1) * H * D].view(S, H, D) for i in range(3)]
r = F.scaled_dot_product_attention(q.transpose(0, 1)[None], k.transpose(0, 1)[None], v.transpose(0, 1)[None])[0].transpose(0, 1)
o = xfa_attention(q, k, v, 2, 4); torch.xpu.synchronize()
print("xfa small relL2", ((o.reshape(S, H, D).float() - r.float()).norm() / r.float().norm()).item(), "(baseline ~0.01-0.02)")
