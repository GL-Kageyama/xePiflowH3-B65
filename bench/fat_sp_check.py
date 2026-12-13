"""correctness of FAT-native sparse: keep100 bit-equal to dense FAT; keep50/25 vs masked-softmax reference computed from the same block lists (relL2 should be ~ the dense FAT 0.0075 level)."""
import sys, os, ctypes, math, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes")); sys.argv += ["12", "8"]
exec(open(os.path.join(os.path.dirname(__file__), "fat_sp_bench.py")).read().split("pack(); mask(100)")[0])
pack(); mask(100); attn(); torch.xpu.synchronize(); a = w["O"][:S].clone()
dn = torch.load("/tmp/fat_out_libfat.pt"); print("keep100 vs dense FAT: bit-equal", bool((a.cpu() == dn).all()), "frac", (a.cpu() == dn).float().mean().item())
for pct in (50, 25):
    mask(pct); attn(); torch.xpu.synchronize(); o = w["O"][:S].clone(); L = w["LST"].view(H, NQG, maxl).cpu(); C = w["CNT"].view(H, NQG).cpu()
    errs = []
    for h in (0, 17, 55):
        for qrow in (5, 3000, 9000, 15000):
            g = qrow // 128; kbs = L[h, g, :C[h, g]].long(); idx = (kbs[:, None] * 16 + torch.arange(16)[None]).flatten(); idx = idx[idx < S].to(dev)
            qq = q[qrow, h].float(); kk = k[idx, h].float(); vv = v[idx, h].float()
            sc = (kk @ qq) / math.sqrt(Dd); pr = torch.softmax(sc, 0); ref = pr @ vv
            got = o[qrow].view(H, Dd)[h].float(); errs.append(((got - ref).norm() / ref.norm()).item())
    print(f"keep {pct}%: relL2 vs masked reference over 12 rows: mean {sum(errs)/len(errs):.4f} max {max(errs):.4f}")
