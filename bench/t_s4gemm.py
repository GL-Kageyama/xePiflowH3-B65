"""Step B: s4xs4 XG GEMM alone on the smallest legal tile (M=8*GM=32, N=16*GN=64) with CPU-packed inputs (xg_quant4 NOT used).
Scales are 1, bias 0 (EPI=0), so out = bf16(int32 accumulator). Case 1: values in {-1,0,1} -> |acc|<=Klog, exact in bf16 (<=256). Case 2: full s4 range, compared with bf16 tolerance.
Output buffer has sentinel padding before/after. usage: t_s4gemm.py Klog [case]   (Klog % 128 == 0 for the K-loop pairing: KS=Klog/64 must be even)"""
import sys, os, torch, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes")); import int8fast as f
dev = "xpu"; L = f._xg(); qp = torch.xpu.current_stream(dev).sycl_queue
Klog = int(sys.argv[1]); case = sys.argv[2] if len(sys.argv) > 2 else "tern"; GM, GN = 4, 4; M, N = 8 * GM, 16 * GN; KS = Klog // 64; assert KS % 2 == 0
rng = np.random.default_rng(3)
if case == "tern": a = rng.integers(-1, 2, (M, Klog)); w = rng.integers(-1, 2, (N, Klog))
else: a = rng.integers(-8, 8, (M, Klog)); w = rng.integers(-8, 8, (N, Klog))
def nib(v):  # v [R][Klog] -> uint32 [R][Klog/8], low nibble = lowest k
    q = (v & 0xF).astype(np.uint64).reshape(v.shape[0], -1, 8); out = np.zeros(q.shape[:2], np.uint64)
    for i in range(8): out |= q[:, :, i] << (4 * i)
    return out.astype(np.uint32)
A = nib(a).reshape(M // 8, 8, KS, 8).transpose(0, 2, 1, 3)                       # [mg][kb][r][dw]
W = nib(w).reshape(N // 16, 16, KS, 8).transpose(0, 2, 3, 1)                     # [ng][kb][dw][n]   (one dword per (n, dw): 4 bytes = 8 nibbles)
Ap = torch.from_numpy(np.ascontiguousarray(A).view(np.int32).copy()).to(dev); Wp = torch.from_numpy(np.ascontiguousarray(W).view(np.int32).copy()).to(dev)
assert Ap.numel() * 4 == M * Klog // 2 and Wp.numel() * 4 == N * Klog // 2
PAD = 4096; raw = torch.full((PAD + M * N * 2 + PAD,), 0x5A, dtype=torch.uint8, device=dev); out = raw[PAD:PAD + M * N * 2].view(torch.bfloat16).view(M, N)
sa = torch.ones(M, device=dev); sw = torch.ones(N, device=dev); bias = torch.zeros(N, device=dev)
rc = L.xg_gemm(qp, Ap.data_ptr(), Wp.data_ptr(), sa.data_ptr(), sw.data_ptr(), bias.data_ptr(), out.data_ptr(), M, N, Klog // 2); torch.xpu.synchronize(); assert rc == 0, rc
ref = (a @ w.T).astype(np.float32); got = out.float().cpu().numpy()
print(f"s4 GEMM tile M={M} N={N} Klog={Klog} case={case}: max|got-ref| {np.abs(got-ref).max():.3g}, ref range [{ref.min():.0f},{ref.max():.0f}], relL2 {np.linalg.norm(got-ref)/max(np.linalg.norm(ref),1e-9):.2e}")
print("out sentinels intact:", bool((raw[:PAD] == 0x5A).all()), bool((raw[PAD + M * N * 2:] == 0x5A).all()))
ok = (np.abs(got - ref).max() == 0) if case == "tern" else (np.linalg.norm(got - ref) / np.linalg.norm(ref) < 6e-3)
print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
