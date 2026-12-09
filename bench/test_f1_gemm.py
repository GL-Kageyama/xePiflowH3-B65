"""F1 -> fused GEMM chain vs the current path, on a synthetic layer (run on GPU1: ONEAPI_DEVICE_SELECTOR=level_zero:1).
usage: XG_LIB=.../libxg.so XF1_LIB=.../libf1.so test_f1_gemm.py [M] [K] [N]"""
import sys, os, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
import int8fast as f
from comfy_kitchen.backends.eager.convrot_w4a4 import _build_hadamard
M = int(sys.argv[1]) if len(sys.argv) > 1 else 15491; K = int(sys.argv[2]) if len(sys.argv) > 2 else 5376; N = int(sys.argv[3]) if len(sys.argv) > 3 else 21504
dev = "xpu"; torch.manual_seed(1); eps = 1e-6
x = (torch.randn(M, K, device=dev) * 2).to(torch.bfloat16); nw = (1 + 0.1 * torch.randn(K, device=dev)).to(torch.bfloat16)
scale = 0.3 * torch.randn(3, K, device=dev); shift = 0.3 * torch.randn(3, K, device=dev)
midx = torch.cat([torch.zeros(92), torch.full((414,), 2.), torch.ones(M - 506)]).long().to(dev)
wq = torch.randint(-127, 128, (N, K), dtype=torch.int8, device=dev); ws = torch.rand(N, device=dev) * 0.01 + 0.001
sc1 = (1.0 + scale.to(torch.bfloat16)).contiguous(); sh = shift.to(torch.bfloat16).contiguous(); midx32 = midx.to(torch.int32).contiguous()
H = _build_hadamard(256, device=dev, dtype=torch.bfloat16)
h = torch.nn.functional.rms_norm(x, (K,), nw, eps) * (1.0 + scale.to(torch.bfloat16))[midx]; h = h + shift.to(torch.bfloat16)[midx]
prep = lambda c: torch.matmul(c.reshape(-1, K // 256, 256), H).reshape(-1, K)
ref = f.fused_linear(h, wq, ws, None, prep)                       # current path (also packs wq in place)
Mq, Kq = f.f1_quant(x, nw, sc1, sh, midx32, eps, torch.device(dev)); out = f.fused_linear(None, wq, ws, None, preq=(Mq, Kq))
d = (out.float() - ref.float()); print(f"F1 chain vs current: rel err {(d.norm()/ref.float().norm()).item():.3e}  max|diff| {d.abs().max().item():.3g}  (ref abs max {ref.float().abs().max().item():.3g})")
