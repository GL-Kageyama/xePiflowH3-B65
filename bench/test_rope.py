import sys, time, torch; sys.path.insert(0, "/home/shi3z/xepiflow/custom_nodes"); sys.path.insert(0, "/data/xepiflow/ComfyUI")
import comfy_kitchen.backends.eager.rope as E
from rms_rope_fused import rms_rope_split_half_
S, H, D, rot = 15491, 56, 128, 96   # rot guess; also test shapes real model uses
for rot in (128, 96, 64):
    qkv = torch.randn(S, 3 * H * D, device="xpu", dtype=torch.bfloat16)
    q = qkv[:, :H*D].view(1, S, H, D); k = qkv[:, H*D:2*H*D].view(1, S, H, D)
    ang = torch.randn(1, S, rot // 2, device="xpu"); c, s_ = ang.cos(), ang.sin()
    fr = torch.stack([torch.stack([c, -s_], -1), torch.stack([s_, c], -1)], -2).unsqueeze(2).float()  # [1,S,1,rot/2,2,2]
    qw = torch.randn(D, device="xpu").bfloat16(); kw = torch.randn(D, device="xpu").bfloat16()
    q0, k0 = q.clone(), k.clone()
    E.rms_rope_split_half_(q0, k0, fr, qw, kw, epsilon=1e-6, rot_dim=rot)
    rms_rope_split_half_(q, k, fr, qw, kw, epsilon=1e-6, rot_dim=rot)
    err = ((q.float() - q0.float()).abs().max().item(), (k.float() - k0.float()).abs().max().item())
    def tm(f):
        f(); torch.xpu.synchronize(); t = time.time()
        for _ in range(10): f()
        torch.xpu.synchronize(); return (time.time() - t) / 10 * 1e3
    print(f"rot={rot} maxabs err q/k {err}  eager {tm(lambda: E.rms_rope_split_half_(q0,k0,fr,qw,kw,epsilon=1e-6,rot_dim=rot)):.2f} ms  fused {tm(lambda: rms_rope_split_half_(q,k,fr,qw,kw,epsilon=1e-6,rot_dim=rot)):.2f} ms")
