"""F1 pool rows consumed in chunks (row0 offsets, as mlp_chunk does) + the strided marker -> int8_linear_fast. GPU1."""
import sys, os, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
import int8fast as f
from comfy_kitchen.backends.eager.convrot_w4a4 import _build_hadamard
M, K, N = 15491, 5376, 28672; dev = "xpu"; torch.manual_seed(1); eps = 1e-6
x = (torch.randn(M, K, device=dev) * 2).to(torch.bfloat16); nw = (1 + 0.1 * torch.randn(K, device=dev)).to(torch.bfloat16)
scale = 0.3 * torch.randn(3, K, device=dev); shift = 0.3 * torch.randn(3, K, device=dev); midx = torch.cat([torch.zeros(92), torch.full((414,), 2.), torch.ones(M - 506)]).long().to(dev)
wq = torch.randint(-127, 128, (N, K), dtype=torch.int8, device=dev); ws = torch.rand(N, device=dev) * 0.01 + 0.001
sc1 = (1.0 + scale.to(torch.bfloat16)).contiguous(); sh = shift.to(torch.bfloat16).contiguous(); mi = midx.to(torch.int32).contiguous()
H = _build_hadamard(256, device=dev, dtype=torch.bfloat16)
h = torch.nn.functional.rms_norm(x, (K,), nw, eps) * (1.0 + scale.to(torch.bfloat16))[midx]; h = h + shift.to(torch.bfloat16)[midx]
prep = lambda c: torch.matmul(c.reshape(-1, K // 256, 256), H).reshape(-1, K)
ref = f.fused_linear(h, wq, ws, None, prep)
f.f1_quant(x, nw, sc1, sh, mi, eps, torch.device(dev)); mk = f.pre_marker(M, K, torch.device(dev)); f._PRE["on"] = True; f._PRE["mat"] = lambda a, b: h[a:b]
CH = 4096; outs = []
for r0 in range(0, M, CH): outs.append(f.int8_linear_fast(mk[r0:r0 + CH], wq, ws.view(-1), None, torch.bfloat16, True, 256, H))
out = torch.cat(outs); d = out.float() - ref.float(); print(f"marker + chunked row0: rel err {(d.norm() / ref.float().norm()).item():.3e}  max|diff| {d.abs().max().item():.3g}  shape {tuple(out.shape)}")
f._PRE["on"] = False
