"""Approach C probe: GEMM-based attention stage costs on real shapes (S=15491,H=56,D=128). card via ZE_AFFINITY_MASK.
Measures separately: QK int8 _int_mm (int32 S tile), softmax-ish pass, PV bf16 matmul, each per-head chunked by R rows."""
import torch, time, sys
R = int(sys.argv[1]) if len(sys.argv) > 1 else 512; HN = int(sys.argv[2]) if len(sys.argv) > 2 else 8
d = torch.load("/data/xepiflow/qkv/s0_b10.pt", map_location="cpu"); dev = "xpu"
q, k, v = [d[x][0].to(dev) for x in "qkv"]      # [H,S,D]
S0 = q.shape[1]; H = q.shape[0]; S = (S0 + 63) // 64 * 64; q = torch.nn.functional.pad(q, (0,0,0,S-S0)); k = torch.nn.functional.pad(k, (0,0,0,S-S0)); v = torch.nn.functional.pad(v, (0,0,0,S-S0))
q8 = (q.float() / q.float().abs().amax(-1, keepdim=True) * 127).round().to(torch.int8)
k8 = (k.float() / k.float().abs().amax(-1, keepdim=True) * 127).round().to(torch.int8)
kt = [k8[h].t().contiguous() for h in range(HN)]
def T(f, n=3):
    f(); torch.xpu.synchronize(); t = time.time()
    for _ in range(n): f()
    torch.xpu.synchronize(); return (time.time() - t) / n * 1000
nch = (S + R - 1) // R
def qk():
    for h in range(HN):
        for c in range(nch):
            r0 = c * R; r1 = min(S, r0 + R)
            torch._int_mm(q8[h, r0:r1], kt[h])
ms = T(qk); fl = 2 * HN * S * S * 128
print(f"QK int8 R={R} {HN} heads: {ms:.1f} ms -> {fl/ms/1e9:.0f} TOPS  (x{H/HN:.1f} => {ms*H/HN:.0f} ms all heads)")
Sx = torch.randint(-5000, 5000, (R, S), dtype=torch.int32, device=dev)
def sm():
    for _ in range(HN * nch):
        x = Sx.float() * 1e-4; m = x.amax(-1, keepdim=True); p = torch.exp2(x - m); l = p.sum(-1, keepdim=True); p.to(torch.bfloat16)
ms2 = T(sm, 1); print(f"softmax (torch eager, 5 kernels) {ms2*H/HN:.0f} ms all heads (eager upper bound)")
P = torch.rand(R, S, device=dev).to(torch.bfloat16); vh = v[0]
def pv():
    for _ in range(HN * nch): P @ vh
ms3 = T(pv); print(f"PV bf16 matmul {ms3*H/HN:.0f} ms all heads -> {2*HN*S*S*128/ms3/1e9:.0f} TFLOPS")
P8 = (P * 127).to(torch.int8); v8 = (vh.float()/vh.float().abs().max()*127).to(torch.int8); v8t = v8.t().contiguous()
def pv8():
    for _ in range(HN * nch): torch._int_mm(P8, v8)  # [R,S]x[S,128]
try:
    ms4 = T(pv8); print(f"PV int8 _int_mm {ms4*H/HN:.0f} ms all heads -> {2*HN*S*S*128/ms4/1e9:.0f} TOPS")
except Exception as e: print("pv8 fail", str(e)[:100])
