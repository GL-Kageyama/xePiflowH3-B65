"""Bitwise run-to-run determinism per op on GPU1 (same inputs, N=4 calls, compare to call 1). usage: XG_LIB=.. XFA_LIB=.. det_ops.py"""
import sys, os, ctypes, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
dev = "xpu"; torch.manual_seed(0)
def chk(name, f, n=4):
    outs = []
    for _ in range(n): o = f(); torch.xpu.synchronize(); outs.append(o.clone() if torch.is_tensor(o) else o)
    ne = [(outs[0].view(torch.uint8) != o.view(torch.uint8)).float().mean().item() if o.dtype != torch.bool else 0 for o in outs[1:]]
    print(f"{name:42s} {'DETERMINISTIC' if all(e == 0 for e in ne) else 'NONDETERMINISTIC'}  differing bytes per call: {[f'{e:.2e}' for e in ne]}", flush=True)
M = 15488
x8 = torch.randint(-127, 128, (M, 5376), dtype=torch.int8, device=dev); w8 = torch.randint(-127, 128, (7168, 5376), dtype=torch.int8, device=dev)
chk("torch._int_mm 15488x5376x7168", lambda: torch._int_mm(x8, w8.t()))
xb = torch.randn(M, 5376, device=dev).to(torch.bfloat16); wb = torch.randn(7168, 5376, device=dev).to(torch.bfloat16)
chk("bf16 matmul (oneDNN)", lambda: xb @ wb.t())
q = torch.randn(1, 56, 15491, 128, device=dev).to(torch.bfloat16); k = torch.randn_like(q); v = torch.randn_like(q)
chk("F.scaled_dot_product_attention bf16 dense", lambda: torch.nn.functional.scaled_dot_product_attention(q, k, v))
import int8fast as f
from comfy_kitchen.backends.eager.convrot_w4a4 import _build_hadamard
H = _build_hadamard(256, device=dev, dtype=torch.bfloat16); ws = torch.rand(7168, device=dev) * 0.01 + 0.001
chk("int8fast reference path (Triton quant + _int_mm + epilogue)", lambda: f._int8_linear_fast_impl(xb, w8, ws, None, torch.bfloat16, True, 256, H))
if os.environ.get("XG_LIB"):
    wf = torch.randint(-127, 128, (21504, 5376), dtype=torch.int8, device=dev); wsf = torch.rand(21504, device=dev) * 0.01 + 0.001
    chk("int8fast fused (xg_quant + xg_gemm)", lambda: f.fused_linear(xb, wf, wsf, None, lambda c: torch.matmul(c.reshape(-1, 21, 256), H).reshape(-1, 5376)))
import rms_rope_fused as R
qkv = torch.randn(1, 15491, 3 * 56 * 128, device=dev).to(torch.bfloat16); fr = torch.randn(15491, 64, 2, 2, device=dev) * 0.5; nw = torch.ones(128, device=dev).to(torch.bfloat16)
def rr():
    t = qkv.clone(); R.rms_rope_split_half_(t[..., :7168].view(1, 15491, 56, 128), t[..., 7168:14336].view(1, 15491, 56, 128), fr, nw, nw, 1e-6, 128); return t
chk("rms_rope Triton (in place)", rr)
ln = torch.nn.RMSNorm(5376, device=dev, dtype=torch.bfloat16); chk("RMSNorm", lambda: ln(xb))
chk("softmax/Reduce (sum bf16 over rows)", lambda: xb.float().sum(0))
if os.environ.get("XFA_LIB"):
    from xfa_attn import xfa_attention
    qq = q[0].permute(1, 0, 2).contiguous(); kk = k[0].permute(1, 0, 2).contiguous(); vv = v[0].permute(1, 0, 2).contiguous()
    chk("xfa_attention (FAI2 QK-int8 + bf16 PV)", lambda: xfa_attention(qq, kk, vv, 2, 4))
