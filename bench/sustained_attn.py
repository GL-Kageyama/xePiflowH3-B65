"""sustained-load attention timing: N back-to-back calls, report per-call ms for first 5 and for last 20 (power/clock behaviour at the card's cap)."""
import sys, os, time, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
import xfa_attn as X
G, NB, N = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); F = "/data/xepiflow/qkv/s0_b10.pt"
d = torch.load(F, map_location="cpu"); q, k, v = [d[x][0].transpose(0, 1).contiguous().to("xpu") for x in ("q", "k", "v")]
for _ in range(3): X.xfa_attention(q, k, v, G, NB)
torch.xpu.synchronize(); ts = []
for _ in range(N):
    t = time.time(); X.xfa_attention(q, k, v, G, NB); torch.xpu.synchronize(); ts.append((time.time() - t) * 1000)
print(f"first5 {sum(ts[:5])/5:.1f} ms  last20 {sum(ts[-20:])/20:.1f} ms  total {sum(ts)/1000:.1f} s")
