"""Emulate P quantisation schemes in PV (QK exact, V per-channel int8 exact) on real q/k/v; final-max normalisation (optimistic). Isolates P error."""
import torch, glob, os
dev="xpu"
def vq(v):
    s=v.float().abs().amax(dim=2,keepdim=True).clamp_min(1e-8)/127; return (v.float()/s).round().clamp(-127,127)*s
for f in sorted(glob.glob("/data/xepiflow/qkv/s*_b*.pt"))[::3]:
    d=torch.load(f,map_location="cpu"); q,k,v=[d[x].to(dev).float() for x in ("q","k","v")]
    hs=[3,20,41]; q,k,v=q[:,hs],k[:,hs],v[:,hs]; vqv=vq(v)
    qi=torch.arange(0,q.shape[2],7)[:1500]; qq=q[:,:,qi]
    s=(qq@k.transpose(-1,-2))/128**0.5; p=torch.softmax(s,-1)          # sum 1
    pm=p/p.amax(-1,keepdim=True)                                         # max-normalised, as kernel (max=1)
    ref=(p@v)
    def err(pq): o=(pq/ pq.sum(-1,keepdim=True))@v; return ((o-ref).norm()/ref.norm()).item()
    def err_v(pq): o=(pq/ pq.sum(-1,keepdim=True))@vqv; return ((o-ref).norm()/ref.norm()).item()
    r={}
    r["V int8 only"]=err_v(pm)
    u=(pm*255)
    r["P u8 nearest+Vq"]=err_v(u.round()/255)
    r["P u8 floor+Vq"]=err_v(u.floor()/255)
    dith=(u+torch.rand_like(u)).floor()/255
    r["P u8 dither+Vq"]=err_v(dith)
    hi=(pm*255).floor(); lo=((pm*255-hi)*255).round(); r["P hi/lo u8+Vq"]=err_v((hi+lo/255)/255)
    r["P u8 nearest, norm by quantised sum"]=err_v(u.round()/255)
    print(os.path.basename(f), " | ".join(f"{k} {v:.4f}" for k,v in r.items()),flush=True)
