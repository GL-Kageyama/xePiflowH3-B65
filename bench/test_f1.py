"""F1 test: fused RMSNorm->modulate->Hadamard256->int8 quant/pack (xfa/libf1.so) vs the torch path the model uses today.
usage: test_f1.py [M] [K] [time]   (device selected by ONEAPI_DEVICE_SELECTOR; run on GPU1 while the server owns GPU0)"""
import sys, ctypes, time, os, torch
M = int(sys.argv[1]) if len(sys.argv) > 1 else 15491; K = int(sys.argv[2]) if len(sys.argv) > 2 else 5376; do_time = len(sys.argv) > 3
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
from comfy_kitchen.backends.eager.convrot_w4a4 import _build_hadamard
lib = ctypes.CDLL(os.path.join(os.path.dirname(__file__), "..", "xfa", "libf1.so"))
lib.f1_prep.argtypes = [ctypes.c_void_p] * 8 + [ctypes.c_int] * 3 + [ctypes.c_float]
dev = "xpu"; torch.manual_seed(0); eps = 1e-6; NR = 9
x = (torch.randn(M, K, device=dev) * 2 + torch.randn(1, K, device=dev)).to(torch.bfloat16); x[:, 7] *= 30   # one outlier channel
w = (1 + 0.1 * torch.randn(K, device=dev)).to(torch.bfloat16)
scale = (0.3 * torch.randn(NR, K, device=dev)); shift = (0.3 * torch.randn(NR, K, device=dev))      # fp32 adaln outputs (adaln_dtype fp32)
midx = torch.cat([torch.zeros(92), torch.full((414,), 2.), torch.full((M - 506,), 1.)]).long().to(dev)[:M] if M >= 506 else torch.zeros(M, dtype=torch.long, device=dev)
midx = (midx * 3 + (torch.arange(M, device=dev) % 1)).long()  # modality rows (0,3,6 -> use 3*tag), per-row index
def ref():
    h = torch.nn.functional.rms_norm(x, (K,), w, eps)
    h = h * (1.0 + scale.to(torch.bfloat16))[midx]            # == mul_(1.0 + _mod_row(scale,row,bf16))
    h = h + shift.to(torch.bfloat16)[midx]
    H = _build_hadamard(256, device=dev, dtype=torch.bfloat16)
    h = torch.matmul(h.reshape(-1, K // 256, 256), H).reshape(-1, K)
    s = (h.float().abs().amax(-1, keepdim=True) / 127).clamp_(min=1e-30)
    q = torch.floor(h.float() / s + 0.5).clamp_(-128, 127).to(torch.int8)
    return q, s.squeeze(-1)
Mp = (M + 31) // 32 * 32; sc1 = (1.0 + scale.to(torch.bfloat16)).to(torch.bfloat16).contiguous(); sh = shift.to(torch.bfloat16).contiguous(); midx32 = midx.to(torch.int32).contiguous()
Ap = torch.empty(Mp // 8 * (K // 32) * 64, dtype=torch.int32, device=dev); sa = torch.empty(Mp, dtype=torch.float32, device=dev)
qp = torch.xpu.current_stream().sycl_queue
def run(): assert lib.f1_prep(qp, x.data_ptr(), w.data_ptr(), sc1.data_ptr(), sh.data_ptr(), midx32.data_ptr(), Ap.data_ptr(), sa.data_ptr(), M, Mp, K, eps) == 0
run(); torch.xpu.synchronize()
q_ref, s_ref = ref()
# unpack Ap [Mp/8][K/32][r=8][dw=8 int32 = 32 int8]
q_k = Ap.view(torch.int8).view(Mp // 8, K // 32, 8, 32).permute(0, 2, 1, 3).reshape(Mp, K)[:M]
eq = (q_k == q_ref).float().mean().item(); dq = (q_k.int() - q_ref.int()).abs()
print(f"scale rel err max {((sa[:M]-s_ref).abs()/s_ref).max().item():.2e} | int8 equal {eq*100:.4f}% | max|dq| {dq.max().item()} | frac |dq|>=2: {(dq>=2).float().mean().item():.2e} | pad rows scale==1: {bool((sa[M:]==1).all()) if Mp>M else True}")
if do_time:
    def tm(f, n=10):
        f(); torch.xpu.synchronize(); t = time.time()
        for _ in range(n): f()
        torch.xpu.synchronize(); return (time.time() - t) / n
    xg = ctypes.CDLL(os.path.join(os.path.dirname(__file__), "..", "xfa", "libxg.so")); xg.xg_quant.argtypes = [ctypes.c_void_p] * 4 + [ctypes.c_int] * 3
    Hm = _build_hadamard(256, device=dev, dtype=torch.bfloat16); scb = (1.0 + scale.to(torch.bfloat16)); shb = shift.to(torch.bfloat16)
    segs = [(0, 92, 0), (92, 506, 6), (506, M, 3)] if M > 506 else [(0, M, 0)]
    def cur():   # what the model does now: norm, per-segment mul_/add_, Hadamard matmul (chunks of 4096 rows), xg_quant
        h = torch.nn.functional.rms_norm(x, (K,), w, eps)
        for a, b, r in segs: h[a:b].mul_(scb[r]).add_(shb[r])
        for r0 in range(0, M, 4096):
            xc = torch.matmul(h[r0:r0 + 4096].reshape(-1, K // 256, 256), Hm).reshape(-1, K).contiguous(); m = xc.shape[0]
            xg.xg_quant(qp, xc.data_ptr(), Ap.data_ptr() + r0 // 8 * (K // 32) * 64 * 4, sa.data_ptr() + r0 * 4, m, (m + 31) // 32 * 32, K)
    tf = tm(run); tr = tm(cur); gb = M * K * 2 * 1.5 / 1e9
    print(f"fused {tf*1e3:.2f} ms ({gb/tf:.0f} GB/s of the 1.5R minimum) | CURRENT model path (norm, mul_/add_, Hadamard matmul, xg_quant) {tr*1e3:.2f} ms | speedup x{tr/tf:.2f}")
