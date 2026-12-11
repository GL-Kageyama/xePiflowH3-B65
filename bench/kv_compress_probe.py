"""Real-data probe (CPU): (a) low-rank K: scores from rank-r projection of K; (b) K/V clustering (k-means on K, cluster-mean V, log-count bias). Error vs exact attention on 64 query rows, 8 heads."""
import torch, math, sys
torch.set_num_threads(24); torch.manual_seed(0)
rel = lambda a, b: ((a - b).norm() / b.norm()).item()
def load(s, b): d = torch.load(f"/data/xepiflow/qkv/s{s}_b{b}.pt", map_location="cpu"); return [d[x][0].float() for x in "qkv"]
def exact(q, k, v): return torch.softmax(q @ k.T / math.sqrt(128), -1) @ v
def kmeans(x, C, it=6):
    c = x[torch.randperm(len(x))[:C]].clone()
    for _ in range(it):
        a = torch.cdist(x, c).argmin(1); n = torch.zeros(C).index_add_(0, a, torch.ones(len(x))).clamp(min=1)
        c = torch.zeros_like(c).index_add_(0, a, x) / n[:, None]
    return c, torch.cdist(x, c).argmin(1)
for (s, b) in [(0, 10), (0, 40), (1, 25)]:
    q, k, v = load(s, b); H, S, _ = q.shape; heads = range(0, H, 7); rows = torch.arange(506, S, 233)[:64]
    out = [f"s{s}b{b}"]
    # (a) low-rank K
    for r in (16, 32, 64):
        e = []
        for h in heads:
            U, Sg, Vh = torch.linalg.svd(k[h], full_matrices=False); P = Vh[:r].T       # D x r
            kr = (k[h] @ P) @ P.T; e.append(rel(exact(q[h, rows], kr, v[h]), exact(q[h, rows], k[h], v[h])))
        out.append(f"lowrankK r{r}: {sum(e)/len(e):.3f}")
    # (b) clustering
    for C in (1024, 4096):
        e = []
        for h in heads:
            c, a = kmeans(k[h], C); n = torch.zeros(C).index_add_(0, a, torch.ones(S)).clamp(min=1)
            vc = torch.zeros(C, 128).index_add_(0, a, v[h]) / n[:, None]
            sc = q[h, rows] @ c.T / math.sqrt(128) + n.log()[None]; e.append(rel(torch.softmax(sc, -1) @ vc, exact(q[h, rows], k[h], v[h])))
        out.append(f"cluster C{C} ({S/C:.0f}x fewer keys): {sum(e)/len(e):.3f}")
    print(" | ".join(out), flush=True)
