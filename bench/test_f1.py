import sys, os, time, torch; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "custom_nodes"))
from f1_fused import f1_norm_mod_rot_quant
from comfy_kitchen.backends.eager.convrot_w4a4 import _build_hadamard
import triton
dev = "xpu"; M, K = int(sys.argv[1]) if len(sys.argv) > 1 else 4096, 5376; torch.manual_seed(0)
x = (torch.randn(M, K, device=dev) * 2).bfloat16(); w = (torch.rand(K, device=dev) + 0.5).bfloat16()
sc = (torch.randn(3, K, device=dev) * 0.3).bfloat16(); sh = (torch.randn(3, K, device=dev) * 0.3).bfloat16()
seg = torch.zeros(M, dtype=torch.int32, device=dev); seg[M // 8:M // 2] = 1; seg[M // 2:] = 2
H = _build_hadamard(256, device=dev, dtype=torch.bfloat16)
def ref():
    h = torch.nn.functional.rms_norm(x, (K,), w, 1e-6)
    h = h * (1.0 + sc[seg.long()]); h = h + sh[seg.long()]
    r = torch.matmul(h.reshape(-1, K // 256, 256), H).reshape(M, K)
    s = r.abs().amax(-1).float().clamp(min=1e-8) / 127
    return torch.round(r.float() / s[:, None]).clamp(-127, 127).to(torch.int8), s
qr, sr = ref(); q, s = f1_norm_mod_rot_quant(x, w, sc, sh, seg, H)
d = (q.int() - qr.int()).abs()
print(f"M={M}: scale rel err max {((s - sr).abs() / sr).max():.2e}; int8 mismatch: {(d > 0).float().mean() * 100:.3f}% of elements, max |diff| {d.max().item()}")
for name, fn in (("fused F1", lambda: f1_norm_mod_rot_quant(x, w, sc, sh, seg, H)), ("reference (norm,mod,mm,quant as separate ops)", ref)):
    for _ in range(3): fn()
    torch.xpu.synchronize(); t = time.time()
    for _ in range(10): fn()
    torch.xpu.synchronize(); print(f"{name}: {(time.time() - t) / 10 * 1e3:.2f} ms")
