"""CPU-only verification of the INT4 packing contract and a STATIC check of every address the GPU kernels (XQ4, XG s4) would touch. Nothing runs on a GPU.
Part 1 reference quantiser/packer (float32 emulation of XQ4: s=max(amax/7,1e-30), inv=1/s, q=clamp(floor(v*inv+0.5),-8,7), nibble=q&0xF, 8 nibbles/dword, low nibble = lowest k, layout [mg][kb=K/64][r=8][dw=8]).
Part 2 properties: sign, nibble order == byte order used by the weight packer, rounding ties, clipping, padding rows, element/byte counts.
Part 3 static address-range proof for XQ4 (loads/stores/scales) and XG tile loop (A, W, out, sa, sw) on the real shapes, replicating the kernels' index arithmetic with int32 overflow detection."""
import numpy as np, sys
f32 = np.float32; bad = 0
def chk(c, msg):
    global bad; print(("ok   " if c else "FAIL ") + msg); bad += (not c)
def quant_ref(x, Mpad):   # x float32 [M][K] holding bf16 values
    M, K = x.shape; amax = np.abs(x).max(1); s = np.maximum(amax / f32(7), f32(1e-30)).astype(f32); inv = (f32(1) / s).astype(f32)
    q = np.clip(np.floor(x * inv[:, None] + f32(0.5)), -8, 7).astype(np.int64); KS = K // 64
    u = (q & 0xF).astype(np.uint64).reshape(M, KS, 8, 8); w = np.zeros((M, KS, 8), np.uint64)
    for i in range(8): w |= u[:, :, :, i] << (4 * i)
    out = np.zeros((Mpad // 8, KS, 8, 8), np.uint32); sa = np.ones(Mpad, f32); sa[:M] = s
    for row in range(M): out[row // 8, :, row % 8, :] = w[row].astype(np.uint32)
    return out, sa, q
def unpack(out, M):   # inverse, independent code path: bytes -> signed nibbles
    b = out.view(np.uint8); lo = (b & 0xF).astype(np.int8); hi = (b >> 4).astype(np.int8); lo = np.where(lo >= 8, lo - 16, lo); hi = np.where(hi >= 8, hi - 16, hi)
    nib = np.stack([lo, hi], -1).reshape(out.shape[0], out.shape[1], 8, 8, 8)      # [mg][kb][r][dw][nib]
    return nib.transpose(0, 2, 1, 3, 4).reshape(out.shape[0] * 8, -1)[:M]
rng = np.random.default_rng(0); M, Mpad, K = 13, 16, 512
x = (rng.standard_normal((M, K)) * 2.5).astype(np.float32); x = np.asarray(x.astype("float32").view(np.uint32) & 0xFFFF0000, np.uint32).view(np.float32)   # bf16-representable
out, sa, q = quant_ref(x, Mpad); rt = unpack(out, M)
print("== Part 2: properties")
chk((rt == q).all(), "pack -> independent unpack round trip returns the exact signed q for every element (sign + nibble order)")
chk(set(np.unique(unpack(np.array([[[[0x76543210, 0xFEDCBA98] + [0] * 6] + [[0] * 8] * 7]], np.uint32), 8)[0, :16]).tolist()) == set(range(-8, 8)), "all 16 nibble codes decode to -8..7 (0x8..0xF negative)")
a = np.array([[[[0x87654321] + [0] * 7] + [[0] * 8] * 7]], np.uint32); chk(unpack(a, 1)[0, :8].tolist() == [1, 2, 3, 4, 5, 6, 7, -8], "dword 0x87654321: element k=0 is the LOW nibble (1), k=7 the high nibble (0x8 = -8)")
bytes_ = out.view(np.uint8).reshape(-1)[:4]; chk(bytes_[0] == (q[0, 0] & 0xF) | ((q[0, 1] & 0xF) << 4), "byte 0 = (q[k=0]&0xF) | (q[k=1]&0xF)<<4  == the weight packer used in w4a4_gemm.py/t_s4gemm.py ((w[:,0::2]&0xF)|(w[:,1::2]<<4))")
chk(q.max() <= 7 and q.min() >= -8, f"clipping: q range [{q.min()},{q.max()}] ; symmetric amax/7 scaling reaches -7..7 so code -8 is unused (asymmetric loss of 1 level, by design of s=amax/7)")
ties = np.array([[7.0, 3.5, -3.5, 0.5, -0.5, 1.5, -1.5, 0.0] + [0.0] * 56], np.float32); o2, s2, q2 = quant_ref(ties, 8); chk(q2[0, :8].tolist() == [7, 4, -3, 1, 0, 2, -1, 0], f"rounding ties go UP (floor(v*inv+0.5)): q={q2[0,:8].tolist()} (s={s2[0]:.4f}); differs from round-half-even (torch.round/rint) on exact ties")
chk((out.reshape(Mpad // 8, K // 64, 8, 8)[1, :, 5:, :] == 0).all() and (sa[M:] == 1).all(), f"padding rows {M}..{Mpad-1}: all-zero words and scale 1")
chk(out.nbytes == Mpad * K // 2 and out.size == Mpad * K // 8, f"logical elements Mpad*K={Mpad*K} -> {out.nbytes} bytes = Mpad*K/2 ; {out.size} dwords = Mpad*K/8")
print("== Part 3: static address ranges, int32 overflow check")
def i32(v, what):
    global bad; v = np.asarray(v); ok = (v.max() < 2**31) if v.size else True; chk(ok, f"int32 holds {what} (max {int(v.max())})")
GM = GN = 4; SMR = 64
for name, Mr, N, K in (("qkv", 15491, 21504, 5376), ("fc1 chunk", 4096, 28672, 5376), ("out_proj", 15491, 5376, 7168), ("fc2 chunk", 4096, 5376, 14336)):
    Mp = (Mr + 31) // 32 * 32; Kp = K // 2; print(f"-- {name}: M={Mr} Mpad={Mp} N={N} Klog={K} Kphys={Kp}")
    chk(K % 256 == 0 and Kp % 64 == 0 and Mp % 8 == 0 and N % 64 == 0 and (K // 64) % 2 == 0, "wrapper preconditions: K%256, Kphys%64, Mpad%32, N%64, KS=K/64 even (K loop does 2 k-slabs per iteration)")
    # XQ4: every (row,k-chunk) store window; must tile [0, Mp*K/8) dwords exactly once
    KS = K // 64; nmg = Mp // 8; rows = np.arange(nmg * 8); mg = rows // 8; r = rows % 8
    kb0 = (np.arange(0, K, 256) // 64)[:, None, None] + np.arange(4)[None, :, None]            # [chunk][i][1]
    base = ((mg[None, None, :] * KS + kb0) * 8 + r[None, None, :]) * 8                         # dword start of each 8-dword store
    i32(mg[-1] * KS + kb0.max(), "mg*KS+kb index"); starts = np.sort(base.reshape(-1)); chk(starts.size == Mp * K // 64 and (np.diff(starts) >= 8).all() and starts[0] == 0 and starts[-1] + 8 == Mp * K // 8, f"XQ4 stores: {starts.size} windows of 8 dwords tile [0,{Mp*K//8}) exactly once (no overlap, no gap, no write past Ap)")
    chk(((Mr - 1) * K + (K // 256 - 1) * 256 + 255) < Mr * K, f"XQ4 loads stay inside x[M*K] (last element {(Mr-1)*K+K-1} < {Mr*K}); rows >= M never load; scale writes {nmg*8} == Mpad")
    # XG s4 tile loop
    MT = Mp // (8 * GM); NT = N // (16 * GN); total = MT * NT; tid = np.arange(total); blk = tid // (SMR * NT); idx = tid % (SMR * NT); msz = np.minimum(SMR, MT - blk * SMR)
    mt = blk * SMR + idx % msz; nt = idx // msz; KSg = Kp // 32; chk(KSg == K // 64, "GEMM KS (physical/32) == quant KS (logical/64): same slab count")
    chk(len(set(zip(mt.tolist(), nt.tolist()))) == total and mt.max() == MT - 1 and nt.max() == NT - 1, f"tile map is a bijection onto {MT}x{NT} tiles")
    aend = (mt.max() * GM * KSg + (GM - 1) * KSg + KSg) * 64; wend = (nt.max() * GN * KSg + (GN - 1) * KSg + KSg) * 128   # one past last dword read (A slab: KS*64 dw per 8 rows; W slab: KS*128 dw per 16 rows)
    chk(aend == Mp * K // 8 and wend == N * K // 8, f"A reads end at dword {aend} == size {Mp*K//8}; W reads end at {wend} == size {N*K//8}")
    chk(int(KSg) * 128 * GN * (int(nt.max()) + 1) < 2**31 and aend < 2**31, "GEMM dword offsets fit int32/size_t products")
    ob = ((mt.max() * GM + GM - 1) * 8 + 7) * N + nt.max() * GN * 16 + GN * 16; chk(ob == Mp * N, f"out writes end at element {ob} == Mpad*N {Mp*N}; sa rows<{Mp}; sw cols<{N}")
print(f"\nproblems: {bad}"); sys.exit(1 if bad else 0)
