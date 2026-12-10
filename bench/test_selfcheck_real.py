import sys, os, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
import int8fast as f
from safetensors import safe_open
from comfy_kitchen.backends.eager.convrot_w4a4 import _build_hadamard
dev = "xpu"; name = sys.argv[1] if len(sys.argv) > 1 else "blocks.2.attn.qkv_proj"
x = torch.load(f"/data/xepiflow/acts/{name}.pt").to(dev).to(torch.bfloat16)
with safe_open("/data/xepiflow/ComfyUI/models/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors", "pt") as g:
    w = g.get_tensor(name + ".weight").to(dev); ws = g.get_tensor(name + ".weight_scale").to(dev).float().reshape(-1)
K = x.shape[1]; H = _build_hadamard(256, device=dev, dtype=torch.bfloat16)
prep = lambda c: torch.matmul(c.reshape(-1, K // 256, 256), H).reshape(-1, K)
print("x finite", bool(torch.isfinite(x).all()), "absmax", x.abs().max().item(), "| rows", x.shape)
r = f.fused_linear(x, w, ws, None, prep)
print("fused_linear returned", None if r is None else (tuple(r.shape), "finite" if bool(torch.isfinite(r).all()) else "NONFINITE"), "NOFUSE", len(f._NOFUSE), "PACKED", len(f._PACKED))
