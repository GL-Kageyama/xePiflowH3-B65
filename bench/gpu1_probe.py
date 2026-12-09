import time, torch, sys, os
dev = "xpu"; print("device", torch.xpu.get_device_name(0))
# pinned-host bandwidth (one direction at a time, 222 MB like one half K+V exchange)
n = 222 * 2**20; h = torch.empty(n, dtype=torch.uint8).pin_memory(); d = torch.empty(n, dtype=torch.uint8, device=dev)
for name, f in (("D2H", lambda: h.copy_(d, non_blocking=True)), ("H2D", lambda: d.copy_(h, non_blocking=True))):
    f(); torch.xpu.synchronize(); t = time.time()
    for _ in range(10): f()
    torch.xpu.synchronize(); dt = (time.time() - t) / 10; print(f"pinned {name}: {n/dt/1e9:.1f} GB/s ({dt*1e3:.1f} ms per 222 MB)")
# int8 GEMM throughput on this card (torch._int_mm, qkv/out shapes)
for M, N, K in ((15488, 21504, 5376), (15488, 5376, 14336)):
    x = torch.randint(-127, 128, (M, K), dtype=torch.int8, device=dev); w = torch.randint(-127, 128, (N, K), dtype=torch.int8, device=dev)
    torch._int_mm(x, w.t()); torch.xpu.synchronize(); t = time.time()
    for _ in range(10): torch._int_mm(x, w.t())
    torch.xpu.synchronize(); dt = (time.time() - t) / 10; print(f"_int_mm {M}x{N}x{K}: {dt*1e3:.1f} ms = {2*M*N*K/dt/1e12:.0f} TOPS")
