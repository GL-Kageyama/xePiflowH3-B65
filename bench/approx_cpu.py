# CPU study: sparse (omit tiles) vs approximate-compute of omitted tiles. Per head/(step,blk) on captured q,k,v (seed 6), P trained on seed 11.
# All methods keep numerator and denominator consistent (same reference max, same tile statistics).
import torch, math, sys, json
torch.manual_seed(0); QG=128; KT=16; HEADS=[3,17,31,45]; NG=12
KEEP=float(sys.argv[1]) if len(sys.argv)>1 else 0.5
def q8(x, ax=1):
    s=(x.abs().amax(ax,keepdim=True)/127).clamp(min=1e-12); return torch.round(x/s).clamp(-127,127), s
def qn(x, bits, ax):
    mx=2**(bits-1)-1; s=(x.abs().amax(ax,keepdim=True)/mx).clamp(min=1e-12); return torch.round(x/s).clamp(-mx,mx)*s
res={}
for st_,b in ((0,10),(1,10),(0,40),(1,40)):
    P=torch.load(f"/data/xepiflow/xsel/P_{st_}_{b}.pt"); d0=torch.load(f"/data/xepiflow/qkv/s{st_}_b{b}.pt",map_location="cpu")
    for h in HEADS:
        q=d0["q"][0,h].float(); k=d0["k"][0,h].float(); v=d0["v"][0,h].float(); S=q.shape[0]; sc=1/math.sqrt(128); nkb=(S+KT-1)//KT; nqg=S//QG
        A=P["PA"][h]; B=P["PB"][h]; kt=k@B                           # projected keys [S,32]
        Sp=nkb*KT; pad=Sp-S
        kp=torch.nn.functional.pad(k,(0,0,0,pad)); vp=torch.nn.functional.pad(v,(0,0,0,pad)); ktp=torch.nn.functional.pad(kt,(0,0,0,pad))
        valid=torch.arange(Sp)<S
        kb=kp.view(nkb,KT,128); vb=vp.view(nkb,KT,128); kbt=ktp.view(nkb,KT,32); vm=valid.view(nkb,KT).float()
        cnt=vm.sum(1).clamp(min=1)
        kbar=(kbt*vm[...,None]).sum(1)/cnt[:,None]; vbar=(vb*vm[...,None]).sum(1)/cnt[:,None]
        dk=(kbt-kbar[:,None])*vm[...,None]; dv=(vb-vbar[:,None])*vm[...,None]
        Ck=torch.einsum('bia,bic->bac',dk,dk)/cnt[:,None,None]               # [nkb,32,32] tile key cov (projected)
        Cvk=torch.einsum('biv,bia->bva',dv,dk)/cnt[:,None,None]               # [nkb,128,32] cov(v,k~)
        kq,ks=q8(kt); kqp=torch.nn.functional.pad(kq,(0,0,0,pad)); ksp=torch.nn.functional.pad(ks,(0,0,0,pad),value=1.0)
        acc={m:[0.,0.] for m in ("sparse","agg_mean","agg_cumulant","lowrank_all_V","int4_qk_omit","int8lr_kept_exact+omit_lr")}
        gs=torch.linspace(1,nqg-2,NG).long()
        for g in gs.tolist():
            qg=q[g*QG:(g+1)*QG]; L=(qg@k.T)*sc; Mx=L.amax(1,keepdim=True); E=torch.exp(L-Mx); O=(E@v)/E.sum(1,keepdim=True)
            # selection (as in server): 16 sampled queries, int8 projected logits, per-tile mass
            idm=torch.arange(4,QG,8); qs=qg[idm]@A; qq,qsc=q8(qs); Ls=(qq@kq.T)*qsc*ks.T*sc; Ps=torch.softmax(Ls,-1)
            e=torch.nn.functional.pad(Ps,(0,pad)).view(16,nkb,KT).sum((0,2)); kk=int(round(KEEP*nkb)); sel=torch.zeros(nkb,dtype=torch.bool); sel[e.topk(kk).indices]=True
            keym=sel.repeat_interleave(KT)[:S]
            Ek=E*keym; den_k=Ek.sum(1,keepdim=True); num_k=Ek@v
            def rel(Oa): return ((Oa-O).norm()/O.norm()).item()
            acc["sparse"][0]+=rel(num_k/den_k)
            qt=qg@A                                                            # projected queries [128,32]
            # omitted-tile statistics via tile summaries (cost: per row per omitted tile, not per key)
            om=~sel
            mu=torch.einsum('ra,ba->rb',qt,kbar[om])*sc                         # [128,nom]
            var=torch.einsum('ra,bac,rc->rb',qt,Ck[om],qt)*sc*sc
            c_=cnt[om][None]
            # mean-only (no variance correction)
            w0=c_*torch.exp(mu-Mx); num0=w0@vbar[om]; den0=w0.sum(1,keepdim=True)
            acc["agg_mean"][0]+=rel((num_k+num0)/(den_k+den0))
            # cumulant (2nd order): mass = c exp(mu+var/2); numerator tilted by cov(v,k~) q~ sc
            w1=c_*torch.exp(mu+0.5*var-Mx); num1=w1@vbar[om]+torch.einsum('rb,bva,ra->rv',w1,Cvk[om],qt)*sc
            acc["agg_cumulant"][0]+=rel((num_k+num1)/(den_k+w1.sum(1,keepdim=True)))
            # hybrid: omitted keys use int8 bilinear d=32 logits per key (exp of approx logit) with exact V
            qq2,qsc2=q8(qt); Lap=(qq2@kq.T)*qsc2*ks.T*sc; Eap=torch.exp(Lap-Mx)*(~keym)
            acc["lowrank_all_V"][0]+=rel((num_k+Eap@v)/(den_k+Eap.sum(1,keepdim=True)))
            # omitted keys with INT4 per-row q / per-key k full d=128 logits, exact V
            L4=(qn(qg,4,1)@qn(k,4,1).T)*sc; E4=torch.exp(L4-Mx)*(~keym)
            acc["int4_qk_omit"][0]+=rel((num_k+E4@v)/(den_k+E4.sum(1,keepdim=True)))
            # int4 on projected d=32 logits for omitted keys
            qt4=qn(qt,4,1); kt4=qn(kt,4,1); L44=(qt4@kt4.T)*sc; E44=torch.exp(L44-Mx)*(~keym)
            acc["int8lr_kept_exact+omit_lr"][0]+=rel((num_k+E44@v)/(den_k+E44.sum(1,keepdim=True)))
        for m in acc: res.setdefault(m,[]).append(acc[m][0]/NG)
        print(f"step{st_} blk{b} head{h}: "+" ".join(f"{m}={acc[m][0]/NG:.4f}" for m in acc),flush=True)
print("MEAN over 16 (head,layer,step) cases, keep",KEEP)
for m,x in res.items(): print(f"  {m:28s} {sum(x)/len(x):.4f}")
