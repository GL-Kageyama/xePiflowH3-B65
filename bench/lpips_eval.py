"""LPIPS(alex) between two videos on 8 FIXED frames (indices linspace(0,123,8)); CPU only. usage: lpips_eval.py A.mp4 B.mp4 [B2.mp4 ...] -> prints mean per pair"""
import sys, numpy as np, torch, av, lpips
IDX = np.linspace(0, 123, 8).round().astype(int)
def frames(p):
    c = av.open(p); fr = [f.to_ndarray(format="rgb24") for f in c.decode(video=0)]
    return torch.from_numpy(np.stack([fr[min(i, len(fr) - 1)] for i in IDX])).permute(0, 3, 1, 2).float() / 127.5 - 1
net = lpips.LPIPS(net="alex", verbose=False)
a = frames(sys.argv[1])
for b_ in sys.argv[2:]:
    with torch.no_grad(): d = net(a, frames(b_)).flatten()
    print(f"{b_.split('/')[-1][:40]:40s} LPIPS mean {d.mean():.4f}  max {d.max():.4f}")
