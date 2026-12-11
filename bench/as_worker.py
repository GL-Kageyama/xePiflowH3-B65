"""one (G,NB) point: time xfa_attention on real captured q/k/v and report relL2 vs a dense bf16 torch reference on a row subset. prints: ms relL2"""
import sys, os, time, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
import xfa_attn as X
G, NB = int(sys.argv[1]), int(sys.argv[2]); dev = "xpu"; F = "/data/xepiflow/qkv/s0_b10.pt"
d = torch.load(F, map_location="cpu"); q, k, v = [d[x][0].transpose(0, 1).contiguous().to(dev) for x in ("q", "k", "v")]
def run(): return X.xfa_attention(q, k, v, G, NB)
o = run().clone(); torch.xpu.synchronize(); t = time.time()   # clone: the library returns a reused workspace view; judge correctness on the first call's output
for _ in range(5): run()
torch.xpu.synchronize(); ms = (time.time() - t) / 5 * 1000
rows = torch.arange(0, q.shape[0], 97, device=dev)[:128]
qq = q[rows].transpose(0, 1).unsqueeze(0); kk = k.transpose(0, 1).unsqueeze(0); vv = v.transpose(0, 1).unsqueeze(0)
ref = torch.nn.functional.scaled_dot_product_attention(qq, kk, vv).squeeze(0).transpose(0, 1)
got = o.view(q.shape[0], q.shape[1], q.shape[2])[rows]
print(f"{ms:.2f} ms relL2 {((got.float() - ref.float()).norm() / ref.float().norm()).item():.5f}")
