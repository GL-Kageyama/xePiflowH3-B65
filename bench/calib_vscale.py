import torch, glob, re, sys
fs = sorted(glob.glob("/data/xepiflow/qkv/*.pt"))
rows = []
for f in fs:
    d = torch.load(f, map_location="cpu")
    v = d["v"] if isinstance(d, dict) else d[2]
    v = v.float().reshape(-1, v.shape[-3] if v.dim() == 4 else v.shape[0], v.shape[-1]) if False else v
    rows.append((f.split("/")[-1], tuple(v.shape), v.abs().amax(dim=tuple(range(v.dim() - 3)) + (-2,)) if v.dim() >= 3 else None))
print(len(rows), rows[0][0], rows[0][1])
A = torch.stack([r[2].flatten().float() for r in rows])        # [files, H*D]  per-call amax of each (h,d)
print("per-call amax: global mean", A.mean().item(), " max", A.max().item())
mx = A.max(0).values
for q in (0.5, 0.9, 0.99):
    # fraction of channels where static = quantile over files would saturate for each call
    st = torch.quantile(A, q, dim=0)
    sat = (A > st * 1.0).float().mean().item()
    print(f"static=q{q:.2f} over files: fraction of (call,channel) whose amax exceeds static = {sat:.3f}; mean excess ratio {(A/st).clamp(min=1).mean().item():.3f}")
for m in (1.0, 1.25, 1.5):
    print(f"static = {m}x max over all files: dynamic range loss (static/per-call amax, mean) {((mx*m)/A).mean().item():.2f}  max {((mx*m)/A).max().item():.1f}")
