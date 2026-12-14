import sys, os, torch, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
import comfy_kitchen.backends.eager.rope as R; import rms_rope_fused as F
dev = torch.device("xpu"); torch.manual_seed(0)
for S, H, D, rot in ((8105, 32, 64, 48), (3245, 32, 64, 48), (2000, 16, 128, 96)):
    big = (torch.randn(1, S, 3 * H * D, device=dev) * 3).to(torch.bfloat16); q = big[..., :H * D].view(1, S, H, D); k = big[..., H * D:2 * H * D].view(1, S, H, D)
    th = torch.rand(S, rot // 2, device=dev) * 6.28; c, s = th.cos(), th.sin()
    fr = torch.stack([torch.stack([c, -s], -1), torch.stack([s, c], -1)], -2)[None, :, None]
    qw = (torch.rand(D, device=dev) + .5).to(torch.bfloat16); kw = (torch.rand(D, device=dev) + .5).to(torch.bfloat16)
    qr, kr = R.rms_rope_split_half(q.clone(), k.clone(), fr, qw, kw, 1e-6, rot_dim=rot)
    q2, k2 = q.clone(), k.clone(); F.rms_rope_split_half_(q2, k2, fr, qw, kw, 1e-6, rot_dim=rot)
    f = lambda a, b: ((a.float() - b.float()).norm() / b.float().norm()).item()
    print(S, H, D, rot, "relL2 q", f(q2, qr), "k", f(k2, kr), "mismatch", (q2 != qr).float().mean().item())
    for nm, fn in (("eager", lambda: R.rms_rope_split_half_(q.clone(), k.clone(), fr, qw, kw, 1e-6, rot_dim=rot)), ("fused", lambda: F.rms_rope_split_half_(q.clone(), k.clone(), fr, qw, kw, 1e-6, rot_dim=rot))):
        fn(); torch.xpu.synchronize(); a = time.perf_counter()
        for _ in range(20): fn()
        torch.xpu.synchronize(); print("  ", nm, "%.3f ms" % ((time.perf_counter() - a) / 20 * 1e3))
