"""accuracy of FAT (transposed) vs FAI2 and vs torch SDPA (row subset), on all captured real q/k/v (steps 0/1, blocks 2,10,25,40,48)."""
import sys, os, glob, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
import xfa_attn as X
for f in sorted(glob.glob("/data/xepiflow/qkv/s*_b*.pt")):
    d = torch.load(f, map_location="cpu"); q, k, v = [d[x][0].transpose(0, 1).contiguous().to("xpu") for x in ("q", "k", "v")]; S = q.shape[0]
    a = X.xfa_attention(q, k, v, 2, 4).clone(); os.environ['XFAT_LIB'] = os.environ['FATLIB']; b = X.xfa_attention_T(q, k, v).clone(); del os.environ['XFAT_LIB']; torch.xpu.synchronize()
    rows = torch.arange(0, S, 97, device="xpu")[:128]
    ref = torch.nn.functional.scaled_dot_product_attention(q[rows].transpose(0, 1).unsqueeze(0), k.transpose(0, 1).unsqueeze(0), v.transpose(0, 1).unsqueeze(0)).squeeze(0).transpose(0, 1).float()
    g = lambda o: ((o.view(S, *q.shape[1:])[rows].float() - ref).norm() / ref.norm()).item()
    af, bf = a.float(), b.float()
    print(f"{os.path.basename(f):12s} S={S} relL2 vs SDPA: FAI2 {g(a):.5f} FAT {g(b):.5f} | FAT vs FAI2 {((af-bf).norm()/af.norm()).item():.2e} equal {(a==b).float().mean().item():.5f} nonfinite {int((~torch.isfinite(bf)).sum())}", flush=True)
