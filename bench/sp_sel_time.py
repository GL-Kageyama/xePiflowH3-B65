"""UNFUSED torch prototype timing of the selector pipeline (card1 0000:08:00.0, 120 W class), S=15491 H=56 real q/k: PCA basis (cov + eigh) -> projection -> m sampled queries x all keys logits (d dims, bf16) -> softmax -> block mass (16 keys) per 128-query group -> top-p list (sort/cumsum) -> counts.
This is an upper bound for a fused kernel (everything materialised per head); it shows where the cost sits. env: M, D."""
import torch, time, os, math
dev = "xpu"; M = int(os.environ.get("M", 32)); Dm = int(os.environ.get("D", 64)); QG = 128; KT = 16
d = torch.load("/data/xepiflow/qkv/s0_b10.pt", map_location="cpu"); q = d["q"][0].to(dev); k = d["k"][0].to(dev); H, S, _ = q.shape
nqg = (S + QG - 1) // QG; nkb = (S + KT - 1) // KT; idm = torch.arange(QG // M // 2, QG, QG // M, device=dev)[:M]
def sync(): torch.xpu.synchronize()
def T(f, n=3):
    f(); sync(); t = time.time()
    for _ in range(n): f()
    sync(); return (time.time() - t) / n * 1000
kf = k.float()
cov = lambda: torch.bmm((kf - kf.mean(1, keepdim=True)).transpose(1, 2), kf - kf.mean(1, keepdim=True))
C = cov(); print("cov (bmm fp32, 56 heads)     %.2f ms" % T(cov))
def eig(): return torch.linalg.eigh(C.cpu())
print("eigh (CPU fallback, 56 x 128x128) %.2f ms" % T(eig, 2)); ev, V = eig(); B = V.flip(2)[:, :, :Dm].to(dev).bfloat16()
kp = lambda: torch.bmm(k, B); KP = kp(); print("project K to d=%d (bf16 bmm)   %.2f ms" % (Dm, T(kp)))
qs = torch.nn.functional.pad(q, (0, 0, 0, nqg * QG - S)).view(H, nqg, QG, 128)[:, :, idm].reshape(H, nqg * M, 128); QP = torch.bmm(qs, B)
def one(h):
    L = (QP[h] @ KP[h].T).float() * (1 / math.sqrt(128)); P = torch.softmax(L, -1); P = torch.nn.functional.pad(P, (0, nkb * KT - S)).view(nqg, M, nkb, KT).sum((1, 3))
    p = P / P.sum(1, keepdim=True); sp, ix = p.sort(1, descending=True); n = (sp.cumsum(1) < 0.98).sum(1) + 1; return n
def alls():
    for h in range(H): one(h)
print("logits+softmax+blockmass+topp, 56 heads unfused  %.1f ms  (m=%d, d=%d)" % (T(alls, 1), M, Dm))
