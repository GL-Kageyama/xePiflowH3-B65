import sys, os, time, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
import xfa_attn as X
dev="xpu"; F=sys.argv[1] if len(sys.argv)>1 else "/data/xepiflow/qkv/s0_b10.pt"
d=torch.load(F,map_location="cpu"); q,k,v=[d[x][0].transpose(0,1).contiguous().to(dev) for x in ("q","k","v")]; S,H,_=q.shape
import torch.nn.functional as Fn
ref=Fn.scaled_dot_product_attention(*[t.transpose(0,1)[None] for t in (q,k,v)])[0].transpose(0,1).reshape(S,-1).float()
o=X.xfa_attention(q,k,v,2,int(os.environ.get("NB",4))).float(); print("err",((o-ref).norm()/ref.norm()).item())
L=X._L(); qp=torch.xpu.current_stream(dev).sycl_queue; Lp=(S+int(os.environ.get("XFA_LP_ALIGN",16))-1)//int(os.environ.get("XFA_LP_ALIGN",16))*int(os.environ.get("XFA_LP_ALIGN",16))
w=X._ws[(0,H,Lp)]; P=lambda n:w[n].data_ptr()
def tm(fn,n=8):
    fn(); torch.xpu.synchronize(); t=time.time()
    for _ in range(n): fn()
    torch.xpu.synchronize(); return (time.time()-t)/n*1000
for G,NB in ((2,4),):
    print("fai",G,NB,tm(lambda: L.xfa_attn(qp,P("Q8"),P("K8"),P("V"),P("sq"),P("sk"),P("bk"),P("O"),H,Lp,G,NB)))
