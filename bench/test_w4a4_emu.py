"""W4A4 emulation sanity on GPU1: real checkpoint weights (int8 convrot), synthetic activations; relative layer error int8 path vs W4A4 emulation vs exact bf16 reference."""
import sys, os, json, struct, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
import int8fast as f
from comfy_kitchen.backends.eager.convrot_w4a4 import _build_hadamard
p = "/data/xepiflow/ComfyUI/models/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors"
fh = open(p, "rb"); n = struct.unpack("<Q", fh.read(8))[0]; hd = json.loads(fh.read(n)); base = 8 + n
def get(k):
    v = hd[k]; fh.seek(base + v["data_offsets"][0]); b = bytearray(fh.read(v["data_offsets"][1] - v["data_offsets"][0]))
    return torch.frombuffer(b, dtype={"I8": torch.int8, "F32": torch.float32}[v["dtype"]]).reshape(v["shape"])
dev = "xpu"; torch.manual_seed(0)
for name in ("blocks.2.mlp.fc1", "blocks.25.attn.qkv_proj", "blocks.25.mlp.fc2", "blocks.40.attn.out_proj"):
    w = get(name + ".weight").to(dev); ws = get(name + ".weight_scale").to(dev); N, K = w.shape
    x = (torch.randn(2048, K, device=dev) * (1 + 3 * (torch.rand(1, K, device=dev) > 0.995).float())).to(torch.bfloat16)   # heavy-tailed channels
    H = _build_hadamard(256, device=dev, dtype=torch.bfloat16)
    ref = torch.matmul(x.float(), (w.float() * ws.reshape(-1, 1)).reshape(N, K // 256, 256).matmul(H.float().t()).reshape(N, K).t())     # exact: undo the weight rotation
    xr = torch.matmul(x.reshape(-1, K // 256, 256), H).reshape(-1, K)
    o8 = f._int8_linear_fast_impl(x, w, ws, None, torch.bfloat16, True, 256, H)
    o4 = f.w4a4_emulated(x, w, ws, None, torch.bfloat16, True, 256, H)
    r = lambda o: ((o.float() - ref).norm() / ref.norm()).item()
    print(f"{name:28s} N={N} K={K}: int8 rel err {r(o8):.4f} | W4A4 emu rel err {r(o4):.4f}")
