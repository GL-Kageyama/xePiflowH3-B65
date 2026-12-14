"""card1 kernel-only: custom_nodes/xsel_attn.py end-to-end on one capture: calibrate (moments from the capture) -> train (CPU) -> attention(keep) vs attention(keep=1.0); timing. NOTE calibration and evaluation use the SAME capture here (module test only)."""
import os, sys, time, subprocess, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
os.environ["XSEL_DIR"] = "/tmp/xsel_test"; import xsel_attn as X
d = torch.load("/data/xepiflow/qkv/s0_b10.pt", map_location="cpu"); dev = "xpu"
q, k, v = [d[n].to(dev).transpose(2, 3).contiguous().transpose(2, 3) if False else d[n].to(dev) for n in ("q", "k", "v")]   # [1,H,S,128]
# production layout: sdpa tensors are views of [S,H*128]; emulate
S = q.shape[2]; H = q.shape[1]
mk_ = lambda t: t[0].transpose(0, 1).contiguous().view(S, H * 128).view(S, H, 128).transpose(0, 1).unsqueeze(0)
q, k, v = mk_(q), mk_(k), mk_(v)
X.calibrate(q, k, 0, 10); subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "xsel_train.py"), "/tmp/xsel_test"], check=True)
def T(f, n=5):
    f(); torch.xpu.synchronize(); t = time.time()
    for _ in range(n): f()
    torch.xpu.synchronize(); return (time.time() - t) / n * 1000
od = X.attention(q, k, v, 0, 10, keep=1.0, m=16).float().clone()
for keep, m in ((0.5, 16), (0.4, 16), (0.5, 32)):
    o = X.attention(q, k, v, 0, 10, keep=keep, m=m).float(); rl = [((o[0, h] - od[0, h]).norm() / od[0, h].norm()).item() for h in range(H)]
    print(f"keep {keep} m={m}: relL2 vs keep=1.0 mean {sum(rl)/H:.4f} max {max(rl):.4f}   call {T(lambda: X.attention(q, k, v, 0, 10, keep=keep, m=m)):.1f} ms (keep=1.0: {T(lambda: X.attention(q, k, v, 0, 10, keep=1.0, m=m)):.1f} ms)")
print("sweep (10-call mean, interleaved x2):")
for rep in range(2):
    print("  " + " | ".join(f"keep {kp}: {T(lambda: X.attention(q, k, v, 0, 10, keep=kp, m=16), 10):.1f} ms" for kp in (0.3, 0.4, 0.5, 0.6, 1.0)))
