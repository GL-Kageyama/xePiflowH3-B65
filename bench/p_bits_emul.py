import torch, glob, os
dev="xpu"
def vq(v):
    s=v.float().abs().amax(dim=2,keepdim=True).clamp_min(1e-8)/127; return (v.float()/s).round().clamp(-127,127)*s
for f in sorted(glob.glob("/data/xepiflow/qkv/s*_b*.pt")):
    d=torch.load(f,map_location="cpu"); q,k,v=[d[x].to(dev).float() for x in ("q","k","v")]
    hs=[3,20,41]; q,k,v=q[:,hs],k[:,hs],v[:,hs]; vqv=vq(v)
    qi=torch.arange(0,q.shape[2],7)[:1500]
    s=(q[:,:,qi]@k.transpose(-1,-2))/128**0.5; p=torch.softmax(s,-1); pm=p/p.amax(-1,keepdim=True)
    ref=p@v; l=pm.sum(-1)
    def err(pq): o=(pq/pq.sum(-1,keepdim=True))@vqv; return ((o-ref).norm()/ref.norm()).item()
    r=[f"Vonly {err(pm):.4f}", f"lmax {l.max().item():.0f} lmean {l.mean().item():.0f}"]
    for b in (8,10,11,12):
        n=2**b-1; u=pm*n
        r.append(f"{b}b near {err(u.round()/n):.4f} dith {err((u+torch.rand_like(u)).floor()/n):.4f}")
    print(os.path.basename(f)," | ".join(r),flush=True)
