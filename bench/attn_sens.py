"""Per (step, block) error of xfa (QK-int8 + bf16 PV) and xfa8 (QK-int8 + int8 PV) vs torch SDPA on REAL captured q/k/v. GPU1."""
import sys, os, glob, torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
from xfa_attn import xfa_attention, xfa_attention8
dev = "xpu"
for f in sorted(glob.glob("/data/xepiflow/qkv/s*_b*.pt")):
    d = torch.load(f, map_location="cpu"); q, k, v = [d[x].to(dev) if isinstance(d, dict) else None for x in ("q", "k", "v")] if isinstance(d, dict) else d
    S = q.shape[2]; ref = F.scaled_dot_product_attention(q, k, v)[0].transpose(0, 1).reshape(S, -1).float()
    res = []
    for name, fn in (("bf16PV", xfa_attention), ("int8PV", xfa_attention8)):
        o = fn(q[0].transpose(0, 1), k[0].transpose(0, 1), v[0].transpose(0, 1), 2, 4).float()
        res.append(f"{name} relL2 {((o - ref).norm() / ref.norm()).item():.4f}")
    print(os.path.basename(f), tuple(q.shape), " | ".join(res), flush=True)
