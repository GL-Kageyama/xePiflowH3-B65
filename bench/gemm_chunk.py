import torch, time
dev = "xpu"; M = 15491
def t(fn, n=6):
    for _ in range(2): fn()
    torch.xpu.synchronize(); t0 = time.time()
    for _ in range(n): fn()
    torch.xpu.synchronize(); return (time.time() - t0) / n
print(f"{'layer':9s} | {'unchunked':>12s} | " + " | ".join(f"chunk {mb}MB" for mb in (512, 768, 1536, 2048)))
for name, N, K in (("qkv_proj", 21504, 5376), ("out_proj", 5376, 7168), ("fc1", 28672, 5376), ("fc2", 5376, 14336)):
    q = torch.randint(-127, 127, (M, K), dtype=torch.int8, device=dev); w = torch.randint(-127, 127, (N, K), dtype=torch.int8, device=dev); wt = w.t()
    un = t(lambda: torch._int_mm(q, wt)); row = f"{name:9s} | {un*1e3:9.1f} ms |"
    for mb in (512, 768, 1536, 2048):
        rows = max(256, ((mb * 2**20) // (N * 4)) // 256 * 256)
        def f():
            for r0 in range(0, M, rows): torch._int_mm(q[r0:r0 + rows], wt)
        c = t(f); row += f" {c*1e3:6.1f} ms (x{c/un:.2f}, {-(-M//rows)} chunks) |"
    print(row); del q, w, wt
