"""Structure A: QK INT8 GEMM + fused epilogue (K1) -> fp16 block-local scores in VRAM -> exp + bf16 PV (K2). Heads processed in chunks (scores buffer 27 GB for all heads).
usage: gemm_attn.py RT NB1 KS G NB2 HC  (HC heads per chunk).  env XFA_LIB=lib with gk1/gk2, XFA_LP_ALIGN."""
import sys, os, time, math, ctypes, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
import xfa_attn as X
RT, NB1, KS, G, NB2, HC = map(int, sys.argv[1:7]); dev = "xpu"
d = torch.load("/data/xepiflow/qkv/s0_b10.pt", map_location="cpu"); q, k, v = [d[x][0].transpose(0, 1).contiguous().to(dev) for x in ("q", "k", "v")]
S, H, D = q.shape; A = int(os.environ.get("XFA_LP_ALIGN", 16)); Lp = (S + A - 1) // A * A; nkb = Lp // 16
L = X._L(); VP = ctypes.c_void_p; I = ctypes.c_int
L.xfa_gk1.argtypes = [VP] * 8 + [I] * 5
L.xfa_gk2.argtypes = [VP] * 5 + [I] * 5
from xfa_guard import mk
n = H * Lp * D
Q8 = mk((n // 4,), torch.int32, dev); K8 = mk((n // 4,), torch.int32, dev); V = mk((n // 2,), torch.int32, dev)
sq = mk((H * Lp,), torch.float32, dev); sk = mk((H * Lp,), torch.float32, dev); bk = mk((Lp,), torch.float32, dev); O = mk((Lp, H * D), torch.bfloat16, dev)
qp = torch.xpu.current_stream(dev).sycl_queue
L.xfa_pack(qp, q.data_ptr(), k.data_ptr(), v.data_ptr(), q.stride(0), H, S, Lp, Q8.data_ptr(), K8.data_ptr(), V.data_ptr(), sq.data_ptr(), sk.data_ptr(), bk.data_ptr(), (1.0 / math.sqrt(D)) * 1.4426950408889634)
Sb = torch.empty(HC * (Lp // 8) * nkb * 128, dtype=torch.float16, device=dev); Mb = torch.empty(HC * (Lp // 8) * nkb * 8, dtype=torch.float32, device=dev)
def run(timing=False):
    t1 = t2 = 0.0
    for h0 in range(0, H, HC):
        a = time.time() if timing else 0
        L.xfa_gk1(qp, Q8.data_ptr() + h0 * Lp * 32 * 4, K8.data_ptr() + h0 * Lp * 32 * 4, sq.data_ptr() + h0 * Lp * 4, sk.data_ptr() + h0 * Lp * 4, bk.data_ptr(), Sb.data_ptr(), Mb.data_ptr(), HC, Lp, RT, KS, NB1)
        if timing: torch.xpu.synchronize(); b = time.time(); t1 += b - a
        L.xfa_gk2(qp, Sb.data_ptr(), Mb.data_ptr(), V.data_ptr() + h0 * Lp * 64 * 4, O.data_ptr() + h0 * D * 2, HC, Lp, G, NB2, H * D)
        if timing: torch.xpu.synchronize(); t2 += time.time() - b
    return t1 * 1000, t2 * 1000
run(); torch.xpu.synchronize(); o = O[:S].clone()
rows = torch.arange(0, S, 97, device=dev)[:128]
ref = torch.nn.functional.scaled_dot_product_attention(q[rows].transpose(0, 1).unsqueeze(0), k.transpose(0, 1).unsqueeze(0), v.transpose(0, 1).unsqueeze(0)).squeeze(0).transpose(0, 1)
got = o.view(S, H, D)[rows]; err = ((got.float() - ref.float()).norm() / ref.float().norm()).item()
r = [run(True) for _ in range(3)]; t1 = sum(x[0] for x in r) / 3; t2 = sum(x[1] for x in r) / 3
fl = 2.0 * H * Lp * Lp * D
print(f"RT{RT} NB1={NB1} KS{KS} | G{G} NB2={NB2} HC{HC}: K1 {t1:.1f} ms ({fl/t1/1e9:.0f} TOPS) K2 {t2:.1f} ms ({fl/t2/1e9:.0f} TFLOPS) total {t1+t2:.1f} ms relL2 {err:.5f}  scores buf {Sb.numel()*2/1e9:.2f} GB")
