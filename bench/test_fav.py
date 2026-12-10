import sys, os, glob, time, torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
from xfa_attn import xfa_attention, xfa_attentionv, xfa_attentionv2, xfa_attentionv3
dev="xpu"
def tm(fn, n=5):
    fn(); torch.xpu.synchronize(); t=time.time()
    for _ in range(n): fn()
    torch.xpu.synchronize(); return (time.time()-t)/n*1000
for f in sorted(glob.glob("/data/xepiflow/qkv/s*_b*.pt"))[:4]:
    d=torch.load(f,map_location="cpu"); q,k,v=[d[x].to(dev) for x in ("q","k","v")]
    S=q.shape[2]; ref=F.scaled_dot_product_attention(q,k,v)[0].transpose(0,1).reshape(S,-1).float()
    a=(q[0].transpose(0,1),k[0].transpose(0,1),v[0].transpose(0,1))
    r=[]
    for name,fn in (("bf16PV",xfa_attention),("v8ch",xfa_attentionv3)):
        o=fn(*a,2,4).float(); e=((o-ref).norm()/ref.norm()).item()
        r.append(f"{name} err {e:.4f} {tm(lambda: fn(*a,2,4)):.1f}ms(pack+attn)")
    print(os.path.basename(f)," | ".join(r),flush=True)
