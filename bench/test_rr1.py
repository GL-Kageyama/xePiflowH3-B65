import sys, os, torch, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
import comfy_kitchen.backends.eager.rope as R; import rms_rope_fused as F
dev = torch.device("xpu"); torch.manual_seed(0)
for S, H, D, strided in ((2048, 16, 128, False), (1000, 16, 128, True), (4096, 32, 64, False)):
    if strided: big = (torch.randn(1, S, H * D + 512, device=dev) * 3).to(torch.bfloat16); x = big[..., :H * D].view(1, S, H, D)
    else: x = (torch.randn(1, S, H, D, device=dev) * 3).to(torch.bfloat16)
    th = torch.rand(S, D // 2, device=dev) * 6.28; c, s = th.cos(), th.sin()
    fr = torch.stack([torch.stack([c, -s], -1), torch.stack([s, c], -1)], -2)[None, :, None]   # [1,S,1,D/2,2,2]
    w = (torch.rand(D, device=dev) + 0.5).to(torch.bfloat16)
    ref = R._rms_rope1(x, fr, w, 1e-6, split_half=False); out = F.rms_rope1(x, fr, w, 1e-6)
    print(S, H, D, strided, "mismatch frac", (out != ref).float().mean().item(), "relL2", ((out.float() - ref.float()).norm() / ref.float().norm()).item())
    for nm, fn in (("eager", lambda: R._rms_rope1(x, fr, w, 1e-6, split_half=False)), ("fused", lambda: F.rms_rope1(x, fr, w, 1e-6))):
        fn(); torch.xpu.synchronize(); a = time.perf_counter()
        for _ in range(20): fn()
        torch.xpu.synchronize(); print("  ", nm, "%.3f ms" % ((time.perf_counter() - a) / 20 * 1e3))
