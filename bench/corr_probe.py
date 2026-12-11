"""Real-data correlation probe (CPU): step-to-step similarity of q/k/v and attention output (s0 vs s1, same block), adjacent-token similarity, per-head spread.
Video tokens = [506,15491) = 31 latent frames x 30 x 54 (signature 37? see meta: [92,37,30,54,207]) -> token index = 506 + f*1620 + y*54 + x."""
import torch, math, sys
torch.set_num_threads(16)
def L(s, b):
    d = torch.load(f"/data/xepiflow/qkv/s{s}_b{b}.pt", map_location="cpu"); return [d[x][0].float() for x in "qkv"]
def attn(q, k, v, rows):
    s = (q[:, rows] @ k.transpose(1, 2)) / math.sqrt(128); return torch.softmax(s, -1) @ v, s
rel = lambda a, b: ((a - b).norm() / b.norm()).item()
rows = torch.arange(506 + 7, 15491, 233)[:64]
for b in (2, 10, 25, 40, 48):
    q0, k0, v0 = L(0, b); q1, k1, v1 = L(1, b)
    o0, s0 = attn(q0, k0, v0, rows); o1, s1 = attn(q1, k1, v1, rows)
    ph = [rel(o1[h], o0[h]) for h in range(o0.shape[0])]
    p0 = torch.softmax(s0 / 1, -1); p1 = torch.softmax(s1, -1)
    tv = (0.5 * (p0 - p1).abs().sum(-1)).mean().item()      # mean total-variation distance of attention rows between steps
    # adjacent-token similarity (video tokens): cos between token i and i+1 (x neighbour), i+54 (y), i+1620 (frame) for q,k,v
    def cs(t, off): a = t[:, 506:15491 - off]; c = t[:, 506 + off:15491]; return torch.nn.functional.cosine_similarity(a, c, dim=-1).mean().item()
    print(f"b{b}: O(step1)vsO(step0) relL2 mean {sum(ph)/len(ph):.3f} min {min(ph):.3f} max {max(ph):.3f} | attn-row TV(step0,step1) {tv:.3f} | q/k/v rel step diff {rel(q1,q0):.3f}/{rel(k1,k0):.3f}/{rel(v1,v0):.3f} "
          f"| adj cos x:{cs(q0,1):.2f}/{cs(k0,1):.2f}/{cs(v0,1):.2f} y:{cs(q0,54):.2f}/{cs(k0,54):.2f}/{cs(v0,54):.2f} t:{cs(q0,1620):.2f}/{cs(k0,1620):.2f}/{cs(v0,1620):.2f}", flush=True)
