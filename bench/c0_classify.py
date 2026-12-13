import pickle,collections,re,json
o=pickle.load(open('/tmp/c0_win.pkl','rb'))
def cls(e):
    n,op=e[2],e[4]
    if n.startswith('FAT'): return 'Attention: FAT kernel'
    if n.startswith('pack_'): return 'Attention: pack q/k/v'
    if n.startswith('micro_sdpa'): return 'Attention: micro_sdpa (decoder)'
    if n=='XG': return 'XG GEMM (qkv/fc1 fused)'
    if n=='gemm_kernel': return 'gemm_kernel (_int_mm out/fc2, small, bf16 mm)'
    if n in('HQ2','F1','XQ') or n=='_epilogue': return {'HQ2':'Quant+Hadamard (HQ2, F1)','F1':'Quant+Hadamard (HQ2, F1)','XQ':'Quant+Hadamard (HQ2, F1)','_epilogue':'int8 dequant epilogue (_epilogue)'}[n]
    if n=='_k2' or 'LayerNorm' in n or op in('aten::_fused_rms_norm','aten::native_layer_norm'): return 'Norm + RoPE (_k2, rms)'
    if 'Memcpy D2M' in n: return 'Memory: D2H copy (sync source)'
    if 'Memcpy' in n: return 'Memory: H2D/D2D memcpy'
    if op in('aten::silu',) or (op=='aten::mul_' ) : return 'Elementwise: swiglu (silu, mul_)'
    if op in('aten::addcmul_','aten::addcmul','aten::add','aten::sub'): return 'Elementwise: modulate/gate (addcmul)'
    if op in('aten::cat','aten::index','aten::_index_put_impl_','copy_if_xpu') or 'Cat' in n or 'Gather' in n or 'IndexKernel' in n: return 'Memory: cat/index/gather'
    if op=='aten::copy_' or 'Copy' in n: return 'Memory: copy_ (dtype/layout)'
    return 'Other elementwise/reduce'
agg=collections.defaultdict(lambda:[0.0,0,0.0,0])
for e in o:
    k=cls(e); a=agg[k]; a[0]+=e[1]; a[1]+=1
tot=sum(a[0] for a in agg.values())
for k,a in sorted(agg.items(),key=lambda x:-x[1][0]): print(f"{a[0]/1e6:7.3f} s {100*a[0]/tot:5.1f}%  n={a[1]:6d}  mean {a[0]/a[1]:9.1f} us  {k}")
print("total",tot/1e6)
# ---- FLOPs / bytes per class (shape based; bytes assume bf16 for elementwise = estimate)
import math
def numel(d):
    try: return math.prod(d) if d else 1
    except Exception: return 0
fl=collections.defaultdict(float); by=collections.defaultdict(float)
for e in o:
    k=cls(e); dims=e[5] or []
    if e[2]=='gemm_kernel' and e[4] in('aten::_int_mm','aten::mm') and len(dims)>=2 and len(dims[0])==2:
        m,kk=dims[0]; n=dims[1][1]; fl[k]+=2.0*m*kk*n; by[k]+=m*kk+kk*n+m*n*(4 if e[4]=='aten::_int_mm' else 2)
    elif e[2]=='XG' and e[1]>15000:
        S=15491; K=5376; N=21504 if e[1]<26000 else 28672; fl[k]+=2.0*S*K*N; by[k]+=S*K+K*N+S*N*2
    elif k.startswith(('Elementwise','Memory: copy','Memory: cat','Other','Norm')) and dims:
        ins=[numel(d) for d in dims if isinstance(d,list) and d]; 
        if ins: by[k]+=2.0*(sum(ins)+max(ins))
for k in sorted(agg,key=lambda x:-agg[x][0]):
    t=agg[k][0]/1e6
    s=f"{t:7.3f} s n={agg[k][1]:5d}"
    if fl[k]: s+=f"  {fl[k]/1e12:7.1f} T  {fl[k]/t/1e12:6.1f} TOPS"
    if by[k]: s+=f"  {by[k]/1e9:8.1f} GB  {by[k]/t/1e9:6.0f} GB/s"
    print(s,k)
