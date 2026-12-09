import sys, os, time, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
import rms_rope_fused as R
S, H, D = 15491, 56, 128; dev = "xpu"; torch.manual_seed(0)
for rot in (128, 96):
  qkv0 = torch.randn(1, S, 3 * H * D, device=dev).to(torch.bfloat16)
  fr = torch.randn(S, rot // 2, 2, 2, device=dev) * 0.5; w = (1 + 0.1 * torch.randn(D, device=dev)).to(torch.bfloat16)
  for hg in (0, 4, 8):
    os.environ["RMS_ROPE_HG"] = str(hg)
    qkv = qkv0.clone(); q = qkv[..., :H * D].view(1, S, H, D); k = qkv[..., H * D:2 * H * D].view(1, S, H, D)
    def run(): R.rms_rope_split_half_(q, k, fr, w, w, 1e-6, rot)
    run(); torch.xpu.synchronize()
    if hg == 0: refq, refk = q.clone(), k.clone()
    else: print(f"rot {rot} HG {hg}: q max|diff| vs old kernel {(q.float()-refq.float()).abs().max().item():.3g}, mismatches {(q!=refq).float().mean().item():.2e}", end="  ")
    t = time.time()
    for _ in range(10): qkv = qkv0.clone(); q = qkv[..., :H * D].view(1, S, H, D); k = qkv[..., H * D:2 * H * D].view(1, S, H, D); run()
    torch.xpu.synchronize(); tt = (time.time() - t) / 10
    t = time.time()
    for _ in range(10): qkv = qkv0.clone()
    torch.xpu.synchronize(); tc = (time.time() - t) / 10
    print(f"q+k time {(tt-tc)*1e3:.2f} ms (HG={hg}{' = old kernel' if hg==0 else ''})")
