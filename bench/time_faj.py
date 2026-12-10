import sys, os, time, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
import xfa_attn as X
dev="xpu"; S=15491; H=56
F=sys.argv[1] if len(sys.argv)>1 else "/data/xepiflow/qkv/s0_b10.pt"
d=torch.load(F,map_location="cpu"); q,k,v=[d[x][0].transpose(0,1).contiguous().to(dev) for x in ("q","k","v")]; S=q.shape[0]
X.xfa_attention8(q,k,v); torch.xpu.synchronize()
L=X._L(); qp=torch.xpu.current_stream(dev).sycl_queue
Lp=(S+31)//32*32; w=X._ws[("j",0,H,Lp)]; P=lambda n:w[n].data_ptr()
def tm(fn,n=6):
    fn(); torch.xpu.synchronize(); t=time.time()
    for _ in range(n): fn()
    torch.xpu.synchronize(); return (time.time()-t)/n*1000
for G,NB in ((2,4),(2,2),(1,4),(1,2)):
    print("faj",G,NB,tm(lambda: L.xfa_attn8(qp,P("Q8"),P("K8"),P("V8"),P("sq"),P("sk"),P("sv"),P("bk"),P("O"),H,Lp,G,NB)))
