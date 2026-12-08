import torch, time
dev = "xpu"; M = 15491
def t(fn, n=8):
    for _ in range(2): fn()
    torch.xpu.synchronize(); t0 = time.time()
    for _ in range(n): fn()
    torch.xpu.synchronize(); return (time.time() - t0) / n
print(f"{'layer':10s} {'N':>6s} {'K':>6s} | {'view W^T (model)':>20s} | {'contiguous W^T':>20s} | {'M=15488':>14s}")
for name, N, K in (("qkv_proj", 21504, 5376), ("out_proj", 5376, 7168), ("fc1", 28672, 5376), ("fc2", 5376, 14336)):
    q = torch.randint(-127, 127, (M, K), dtype=torch.int8, device=dev); w = torch.randint(-127, 127, (N, K), dtype=torch.int8, device=dev)
    ops = 2 * M * N * K
    a = t(lambda: torch._int_mm(q, w.t())); wt = w.t().contiguous(); b = t(lambda: torch._int_mm(q, wt))
    q2 = q[:15488].contiguous(); c = t(lambda: torch._int_mm(q2, wt))
    print(f"{name:10s} {N:6d} {K:6d} | {a*1e3:7.1f} ms {ops/a/1e12:6.1f} TOPS | {b*1e3:7.1f} ms {ops/b/1e12:6.1f} TOPS | {ops/c/1e12:6.1f} TOPS")
    del q, w, wt, q2
