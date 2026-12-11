"""Emulate FAI2 flow in torch on real q/k/v: Oacc kept compressed (bf16/fp16) between chunks of M key-blocks (16 keys each), fp32 inside a chunk.
Online softmax with per-16-key-block max like FAI2 (exp2 domain). Reports relL2 vs fp32 exact on sampled rows. Also step-to-step output similarity."""
import torch, sys, math
dev = "xpu"; rows_n = 64
def load(s, b):
    d = torch.load(f"/data/xepiflow/qkv/s{s}_b{b}.pt", map_location="cpu"); return [d[x][0].to(dev).float() for x in "qkv"]
def attn_ref(q, k, v, rows):
    s = (q[:, rows] @ k.transpose(1, 2)) / math.sqrt(128); return torch.softmax(s, -1) @ v
def attn_comp(q, k, v, rows, M, dt, kb=16):
    H, S, D = k.shape; qs = q[:, rows] / math.sqrt(128) * 1.4426950408889634
    m = torch.full((H, len(rows), 1), -1e30, device=dev); l = torch.zeros_like(m); O = torch.zeros(H, len(rows), D, device=dev).to(dt)
    nb = (S + kb - 1) // kb; i = 0
    while i < nb:                      # chunk of M blocks: fp32 transient accumulation, then compress
        j = min(nb, i + M); ks = k[:, i*kb:j*kb]; vs = v[:, i*kb:j*kb]
        s = qs @ ks.transpose(1, 2); mn = torch.maximum(m, s.amax(-1, keepdim=True)); a = torch.exp2(m - mn); p = torch.exp2(s - mn)
        # chunk uses a single max for M blocks (lazy rescale) ; P rounded to bf16 as in kernel
        Ot = O.float() * a + p.to(torch.bfloat16).float() @ vs; l = l * a + p.sum(-1, keepdim=True); m = mn
        O = Ot.to(dt); i = j
    return O.float() / l
if __name__ == "__main__":
    for (s, b) in [(0, 10), (0, 40), (1, 25)]:
        q, k, v = load(s, b); rows = torch.arange(0, q.shape[1], q.shape[1] // rows_n, device=dev)[:rows_n]
        ref = attn_ref(q, k, v, rows); n = ref.norm()
        out = [f"s{s}b{b}"]
        for dt, nm in ((torch.float32, "fp32"), (torch.bfloat16, "bf16"), (torch.float16, "fp16")):
            for M in (1, 4, 16, 64):
                e = ((attn_comp(q, k, v, rows, M, dt) - ref).norm() / n).item(); out.append(f"{nm}/M{M}:{e:.5f}")
        print(" ".join(out), flush=True)
