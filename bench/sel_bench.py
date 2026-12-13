"""Selector kernel bench (card1 only via gpu_guard/flock). usage: sel_bench.py LIB M [CAP]  (M = 16 or 32 sampled queries per 128-query group)
Builds bilinear d=32 projections on CPU (train = even query groups of the capture), projects/quantises on the GPU with torch (NOT yet fused: timed separately),
runs xsel_mass, checks the block mass against a torch fp32 reference computed from the SAME quantised data, and times kernel / projection."""
import sys, os, time, ctypes, math, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_nodes"))
lib = ctypes.CDLL(sys.argv[1]); M = int(sys.argv[2]); NHD = M // 16; dev = "xpu"; P = ctypes.c_void_p; I = ctypes.c_int
lib.xsel_mass.argtypes = [P] * 8 + [I] * 5 if False else [P] * 7 + [I] * 5
QG = 128; D = 32; F = "/data/xepiflow/qkv/s0_b10.pt"
d = torch.load(F, map_location="cpu"); q = d["q"][0].float(); k = d["k"][0].float(); H, S, _ = q.shape; G = (S + QG - 1) // QG; nkb0 = (S + 15) // 16; nkb = (nkb0 + 15) // 16 * 16; kbT = S // 16; Lp = nkb * 16
def msqrt(C, p):
    e, V = torch.linalg.eigh(C); e = e.clamp(min=1e-6 * e.max()); return (V * e.pow(p)) @ V.T
def bil(qh, kh, grp_tr):
    qt = qh[torch.isin(torch.arange(S) // QG, grp_tr)]; I_ = torch.eye(128); Sq = qt.T @ qt / len(qt); Sk = kh.T @ kh / S; Sq = Sq + 1e-3 * Sq.diagonal().mean() * I_; Sk = Sk + 1e-3 * Sk.diagonal().mean() * I_
    U, s, Vh = torch.linalg.svd(msqrt(Sq, 0.5) @ msqrt(Sk, 0.5)); return msqrt(Sq, -0.5) @ U[:, :D] * s[:D].sqrt(), msqrt(Sk, -0.5) @ Vh.T[:, :D] * s[:D].sqrt()
t0 = time.time(); AB = [bil(q[h], k[h], torch.arange(0, G, 2)) for h in range(H)]; print(f"projection matrices {time.time()-t0:.1f}s (CPU, offline)")
PA = torch.stack([a for a, _ in AB]).to(dev); PB = torch.stack([b for _, b in AB]).to(dev); qd = q.to(dev).to(torch.bfloat16); kd = k.to(dev).to(torch.bfloat16)
sc = 1 / math.sqrt(128) * 1.4426950408889634
idm = torch.arange(QG // M // 2, QG, QG // M)[:M]
QMAX = float(os.environ.get('QMAX', '127'))
def project():
    rows = (torch.arange(G, device=dev)[:, None] * QG + idm.to(dev)[None]).clamp(max=S - 1)           # [G, M]
    qs = qd[:, rows.flatten()].float()                                                                   # [H, G*M, 128]
    qp = torch.bmm(qs, PA); qsc = (qp.abs().amax(-1, keepdim=True) / QMAX).clamp(min=1e-12); qi = torch.round(qp / qsc).clamp(-QMAX, QMAX).to(torch.int8)
    kp = torch.bmm(kd.float(), PB); kp = torch.nn.functional.pad(kp, (0, 0, 0, Lp - S)).view(H, nkb, 16, D); ksc = (kp.abs().amax((-1, -2)) / QMAX).clamp(min=1e-12); ki = torch.round(kp / ksc[..., None, None]).clamp(-QMAX, QMAX).to(torch.int8)
    qi = qi.view(H, G, NHD, 16, M // (16 * NHD) if False else 1, 1, D) if False else qi
    # sampled row j of a group -> half j % NHD, lane j // NHD ; DPAS B layout [dw][n][4 dims]
    qi = qi.view(H, G, M // NHD, NHD, D).permute(0, 1, 3, 2, 4).contiguous().view(H, G, NHD, 16, 8, 4).permute(0, 1, 2, 4, 3, 5).contiguous()
    sq = (qsc * sc).view(H, G, M // NHD, NHD).permute(0, 1, 3, 2).contiguous()
    return qi, sq, ki, ksc
qi, sq, ki, ksc = project(); torch.xpu.synchronize()
if os.environ.get("GPUPROJ"):   # projection by the ESIMD bf16-DPAS kernels (replaces the torch path); torch result kept as the reference
    lib.xsel_projk.argtypes = [P] * 5 + [ctypes.c_long, I, I, I]; lib.xsel_projq.argtypes = [P] * 5 + [ctypes.c_long, I, I, I, I, I, I, ctypes.c_float]
    def packT(Pm): return Pm.to(dev).view(H, 8, 8, 2, 4, 8).permute(0, 4, 1, 5, 2, 3).contiguous().to(torch.bfloat16).view(torch.int32).contiguous()
    PTA = packT(torch.stack([a for a, _ in AB])); PTB = packT(torch.stack([b_ for _, b_ in AB]))
    Xq = q.transpose(0, 1).contiguous().view(S, H * 128).to(dev).to(torch.bfloat16); Xk = k.transpose(0, 1).contiguous().view(S, H * 128).to(dev).to(torch.bfloat16)
    qi_r, sq_r, ki_r, ksc_r = qi, sq, ki, ksc
    qi = torch.empty_like(qi_r); sq = torch.empty_like(sq_r); ki = torch.empty_like(ki_r); ksc = torch.empty_like(ksc_r)
    qp0 = torch.xpu.current_stream(torch.device(dev)).sycl_queue
    def projk(): lib.xsel_projk(qp0, Xk.data_ptr(), PTB.data_ptr(), ki.data_ptr(), ksc.data_ptr(), H * 128, S, H, nkb)
    def projq(): lib.xsel_projq(qp0, Xq.data_ptr(), PTA.data_ptr(), qi.data_ptr(), sq.data_ptr(), H * 128, S, H, G, NHD, QG // M, QG // M // 2 if NHD == 1 else QG // M // 2, sc)
    projk(); projq(); torch.xpu.synchronize()
    dk = ki.float() * ksc[..., None, None]; rk = ki_r.float() * ksc_r[..., None, None]; kref = torch.nn.functional.pad(torch.bmm(kd.float(), PB), (0, 0, 0, Lp - S)).view(H, nkb, 16, D)
    print(f"GPU projection check: keys kernel-vs-fp32 relL2 {((dk-kref).norm()/kref.norm()).item():.4f} (torch path {((rk-kref).norm()/kref.norm()).item():.4f})")
    # queries: dequantised int8 [H,G,NHD,8dw,16n,4] -> per query [n][32 dims]; scale sq = qsc*sc
    dq = qi.float().view(H, G, NHD, 8, 16, 4).permute(0, 1, 2, 4, 3, 5).reshape(H, G, NHD, 16, 32) * (sq / sc)[..., None]
    rq = qi_r.float().view(H, G, NHD, 8, 16, 4).permute(0, 1, 2, 4, 3, 5).reshape(H, G, NHD, 16, 32) * (sq_r / sc)[..., None]
    print(f"GPU projection check: queries kernel-vs-torch-path relL2 {((dq-rq).norm()/rq.norm()).item():.4f}")
bk = torch.zeros(Lp, device=dev); bk[S:] = -1e30
qp_ = torch.xpu.current_stream(torch.device(dev)).sycl_queue
mass = torch.zeros(H * G * NHD, nkb, device=dev)
def run(): lib.xsel_mass(qp_, qi.data_ptr(), ki.data_ptr(), sq.data_ptr(), ksc.data_ptr(), bk.data_ptr(), mass.data_ptr(), H, G, NHD, nkb, kbT)
def T(f, n=10):
    f(); torch.xpu.synchronize(); t = time.time()
    for _ in range(n): f()
    torch.xpu.synchronize(); return (time.time() - t) / n * 1000
run(); torch.xpu.synchronize()
# reference (heads 3, 31): exact softmax of the dequantised projected logits, per-16-key-block mass summed over the sampled queries of the thread
qf = qi.view(H, G, NHD, 8, 16, 4).permute(0, 1, 2, 4, 3, 5).reshape(H, G, NHD, 16, D).float()   # [H,G,NHD,16(n),D]
for h in (3, 31):
    lg = torch.einsum("gpnd,kd->gpnk", qf[h], ki[h].view(Lp, D).float()) * (sq[h][..., None] * ksc[h].repeat_interleave(16)[None, None, None])   # log2 units
    lg[..., S:] = -1e30; Pm = torch.softmax(lg / 1.4426950408889634, -1) if False else torch.softmax(lg * math.log(2), -1)
    ref = Pm.view(G, NHD, 16, nkb, 16).sum((2, 4)).view(G * NHD, nkb); got = mass[h * G * NHD:(h + 1) * G * NHD]
    err = ((got - ref).norm() / ref.norm()).item(); nz = (got.sum(1) / 16).mean().item()
    kk = nkb // 2; ov = []
    for i in range(0, G * NHD, 7):
        a = set(ref[i, :nkb0].topk(kk // 2 + 0).indices.tolist()); b = set(got[i, :nkb0].topk(kk // 2 + 0).indices.tolist()); ov.append(len(a & b) / len(a))
    print(f"head {h}: mass relL2 vs fp32 ref {err:.4f}   mean total mass/16 {nz:.4f} (1 = normalised)   top-50% overlap {sum(ov)/len(ov):.4f}")
tk = T(run); tp = T(project) if not os.environ.get("GPUPROJ") else T(lambda: (projk(), projq())); tpk_ = T(projk) if os.environ.get("GPUPROJ") else 0; tpq_ = T(projq) if os.environ.get("GPUPROJ") else 0
if os.environ.get("GPUPROJ"): print(f"fused projection kernels: keys {tpk_:.3f} ms, sampled queries {tpq_:.3f} ms")
print(f"M={M} threads={H*G*NHD}  selector kernel {tk:.3f} ms   (unfused torch projection+quantise+layout {tp:.3f} ms)   [card1/120W unless stated]")
# ---------------- chain: selector -> list -> pack -> sparse FAT (needs FATSP_LIB) ----------------
if os.environ.get("FATSP_LIB"):
    from xfa_guard import mk
    FR = float(os.environ.get("KEEP", "0.5")); NB_ = 12; QGS = 8; NQG = (nkb0 + QGS - 1) // QGS; assert NQG == G, (NQG, G); maxl = nkb; Kt = int(round(FR * nkb0))
    lib.xsel_list.argtypes = [P] * 4 + [I] * 6
    fl = ctypes.CDLL(os.environ["FATSP_LIB"]); fl.xfat_pack.argtypes = [P] * 4 + [ctypes.c_long, I, I, I] + [P] * 6 + [ctypes.c_float]; fl.xfat_attn_sp.argtypes = [P] * 8 + [I] * 3 + [P, P, I]; fl.xfat_mklist.argtypes = [P, P, P, I, I, I, I, I]
    qq, kk, vv = [d[x][0].transpose(0, 1).contiguous().to(dev) for x in ("q", "k", "v")]; Hh = H; Lp2 = (S + 31) // 32 * 32; n = Hh * Lp2 * 128; assert Lp2 // 16 == nkb0 or True
    w = dict(QB=mk((n // 4,), torch.int32, dev), KA=mk((n // 4,), torch.int32, dev), VT=mk((n // 2,), torch.int32, dev), sq=mk((Hh * Lp2,), torch.float32, dev), sk=mk((Hh * Lp2,), torch.float32, dev), bk=mk((Lp2,), torch.float32, dev), O=mk((Lp2, Hh * 128), torch.bfloat16, dev), LST=mk((Hh * G * maxl,), torch.int32, dev), CNT=mk((Hh * G,), torch.int32, dev))
    p = lambda k_: w[k_].data_ptr(); mul = (1.0 / math.sqrt(128)) * 1.4426950408889634
    def pack(): fl.xfat_pack(qp_, qq.data_ptr(), kk.data_ptr(), vv.data_ptr(), qq.stride(0), Hh, S, Lp2, p("QB"), p("KA"), p("VT"), p("sq"), p("sk"), p("bk"), mul)
    def lst(): lib.xsel_list(qp_, mass.data_ptr(), p("LST"), p("CNT"), Hh * G, NHD, nkb, nkb0, Kt, maxl)
    def attn(): fl.xfat_attn_sp(qp_, p("QB"), p("KA"), p("VT"), p("sq"), p("sk"), p("bk"), p("O"), Hh, Lp2, NB_, p("LST"), p("CNT"), maxl)
    pack(); fl.xfat_mklist(qp_, p("LST"), p("CNT"), Hh, Lp2, 100, 8, maxl); attn(); torch.xpu.synchronize(); Od = w["O"][:S].float().clone()
    run(); lst(); attn(); torch.xpu.synchronize(); Os = w["O"][:S].float().clone(); cn = w["CNT"].float()
    # per-head relL2 of the sparse output (dense = keep 100 % FAT-sparse path, bit-equal to dense FAT)
    rl = [((Os[:, h * 128:(h + 1) * 128] - Od[:, h * 128:(h + 1) * 128]).norm() / Od[:, h * 128:(h + 1) * 128].norm()).item() for h in range(Hh)]
    print(f"KEEP target {FR}  actual kept {cn.mean().item()/nkb0:.3f}  out relL2 vs dense: mean {sum(rl)/len(rl):.4f} max {max(rl):.4f}  (this capture, bilinear projections trained on even groups; eval = all groups)")
    tl = T(lst); tpk = T(pack); ta = T(attn); tm = T(run)
    def chain(): (projk(), projq()) if os.environ.get('GPUPROJ') else None; run(); lst(); attn()
    tc = T(chain); tcp = T(lambda: (pack(), chain()))
    print(f"[card1/120W] selector {tm:.2f} | list {tl:.2f} | pack {tpk:.2f} | sparse attn {ta:.2f} | proj+selector+list+attn {tc:.2f} | +pack {tcp:.2f} ms   (projection included only if GPUPROJ=1; dense FAT-sp keep100 ~107 ms incl. pack)")
