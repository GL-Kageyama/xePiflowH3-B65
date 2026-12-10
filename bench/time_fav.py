import sys, os, time, torch, math, ctypes
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
import xfa_attn as X
dev="xpu"; S=15491; H=56
q=torch.randn(S,H,128,device=dev,dtype=torch.bfloat16); k=torch.randn_like(q); v=torch.randn_like(q)
X.xfa_attention(q,k,v); torch.xpu.synchronize()
L=X._L(); qp=torch.xpu.current_stream(dev).sycl_queue
def tm(fn,n=8):
    fn(); torch.xpu.synchronize(); t=time.time()
    for _ in range(n): fn()
    torch.xpu.synchronize(); return (time.time()-t)/n*1000
Lp=(S+15)//16*16
w=X._ws[(0 if q.device.index is None else q.device.index,H,Lp)]; P=lambda n:w[n].data_ptr()
print("bf16PV attn only", tm(lambda: L.xfa_attn(qp,P("Q8"),P("K8"),P("V"),P("sq"),P("sk"),P("bk"),P("O"),H,Lp,2,4)))
print("bf16 pack", tm(lambda: L.xfa_pack(qp,q.data_ptr(),k.data_ptr(),v.data_ptr(),q.stride(0),H,S,Lp,P("Q8"),P("K8"),P("V"),P("sq"),P("sk"),P("bk"),0.1)))
Lp2=(S+31)//32*32; X.xfa_attentionv3(q,k,v); w2=X._ws[("v3",q.device.index if q.device.index is not None else 0,H,Lp2)]; P2=lambda n:w2[n].data_ptr()
for G,NB in ((2,4),(2,2),(2,3),(1,4),(1,2)):
    print("v2 attn only",G,NB, tm(lambda: L.xfa_attnv2(qp,P2("Q8"),P2("K8"),P2("V8"),P2("sq"),P2("sk"),P2("sv"),P2("bk"),P2("O"),H,Lp2,G,NB)))
print("v3 pack", tm(lambda: L.xfa_packv3(qp,q.data_ptr(),k.data_ptr(),v.data_ptr(),q.stride(0),H,S,Lp2,P2("Q8"),P2("K8"),P2("V8"),P2("sq"),P2("sk"),P2("sv"),P2("bk"),P2("am"),0.1)))
