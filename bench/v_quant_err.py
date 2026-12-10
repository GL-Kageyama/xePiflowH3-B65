"""V-only quantisation error (P stays bf16, QK exact) on real captured q/k/v. Isolates V error from P error."""
import os, glob, torch, torch.nn.functional as F
dev="xpu"
def q8(v, dim):  # symmetric int8 along reduction dim 'dim' (scale shared over that dim)
    s = v.float().abs().amax(dim=dim, keepdim=True).clamp_min(1e-8)/127
    return (v.float()/s).round().clamp(-127,127)*s
def q8_outl(v, dim, frac=0.01):
    # per-channel scale from the (1-frac) quantile -> clipped outliers kept in bf16
    vf=v.float(); a=vf.abs()
    th=torch.quantile(a.flatten(0,-2)[::8].float() if False else a.reshape(-1,a.shape[-1])[::16].float(), 1-frac, dim=0)
    s=(th/127).clamp_min(1e-8)
    qv=(vf/s).round().clamp(-127,127)*s
    out=a>th
    return torch.where(out, vf, qv)
for f in sorted(glob.glob("/data/xepiflow/qkv/s*_b*.pt")):
    d=torch.load(f,map_location="cpu"); q,k,v=[d[x].to(dev) for x in ("q","k","v")]
    ref=F.scaled_dot_product_attention(q,k,v).float()
    r=[]
    for name,fn in (("v_tok",lambda v:q8(v,-1)),("v_chan",lambda v:q8(v,2)),("v_chan_o1%",lambda v:q8_outl(v,2,0.01))):
        o=F.scaled_dot_product_attention(q,k,fn(v).to(v.dtype)).float()
        r.append(f"{name} {((o-ref).norm()/ref.norm()).item():.4f}")
    print(os.path.basename(f),v.shape," | ".join(r),flush=True)
