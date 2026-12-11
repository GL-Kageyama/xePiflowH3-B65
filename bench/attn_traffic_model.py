"""Traffic/occupancy model for attention structures A (Split-KV), B (K/V-centric), C (GEMM-based) vs FAI2 (Q-centric flash).
Measured inputs: VRAM copy BW (this script, card via ZE_AFFINITY_MASK), FAI2 time (autosearch, 120 W card1). Everything else is a MODEL (見積もり)."""
import torch, time
dev = "xpu"; x = torch.empty(1 << 30, dtype=torch.uint8, device=dev); y = torch.empty_like(x)
def T(f, n=10):
    f(); torch.xpu.synchronize(); t = time.time()
    for _ in range(n): f()
    torch.xpu.synchronize(); return (time.time() - t) / n
t = T(lambda: y.copy_(x)); bw_copy = 2 * x.numel() / t / 1e9            # read+write
t = T(lambda: x.sum(dtype=torch.int64) if False else x.view(torch.int32).sum()); bw_read = x.numel() / t / 1e9
print(f"VRAM copy (r+w) {bw_copy:.0f} GB/s; read-reduce {bw_read:.0f} GB/s")
S, H, D = 15491, 56, 128; L = (S + 15) // 16 * 16
fa_ms = 114.1; fa_ms_prod = 115.6
def row(name, l1grf, vram, note):
    print(f"{name:34s} L1->GRF {l1grf/1e9:7.0f} GB  VRAM {vram/1e9:6.1f} GB  | VRAM-time>= {vram/ (bw_copy*1e9)*1e3:6.1f} ms | {note}")
nthr = lambda G: H * (L // (8 * G))
nkb = L // 16
kvb = 16 * D * 1 + 16 * D * 2     # K int8 + V bf16 per 16-key block (bytes)
for G in (2, 3, 4):
    row(f"FAI2 G={G} (Q-centric)", nthr(G) * nkb * kvb, 0, f"bytes/row/kb={kvb/(8*G):.0f}; GRF-feasible={'yes (prod)' if G==2 else 'NO: spills (Oacc 8KB*G/2 + Q + ring > 16KB GRF)'}")
fa_l1 = nthr(2) * nkb * kvb
print(f"-> FAI2(2,*) {fa_ms:.1f} ms moves {fa_l1/1e9:.0f} GB L1->GRF = {fa_l1/(fa_ms*1e-3)/1e12:.2f} TB/s ({fa_l1/(fa_ms*1e-3)/160/1e9:.1f} GB/s per XVE; per Xe core(8 XVE) {fa_l1/(fa_ms*1e-3)/20/1e9:.0f} GB/s; B/clk @2.4GHz = {fa_l1/(fa_ms*1e-3)/20/2.4e9:.0f}, 見積もり assuming 20 Xe cores, 2.4 GHz)")
# A: Split-KV with NS splits: same bytes per row-block; adds merge traffic (m,l,O fp32 per row per split)
for NS in (2, 4):
    mrg = NS * H * L * (D * 4 + 8) * 2          # write+read partial O fp32 + (m,l)
    row(f"A Split-KV NS={NS} G=2", nthr(2) * nkb * kvb, mrg, "same L1->GRF as FAI2; adds partial-O round trip; helps only if occupancy-limited (it is not: %d threads vs ~1280 HW slots)" % nthr(2))
# B: K/V-centric: hold KV block of NK keys in GRF, loop over Q tiles of 8 rows: per (Q tile, KV block): load Q 1KB(int8,8 rows), read+write O state 8x128 fp32 + m,l
for NK in (16, 32):
    per_step = (8 * D) + 2 * (8 * D * 4 + 64)            # Q + O r/w
    steps = H * (L // 8) * (L // NK)
    kv_once = H * L * D * 3 * (L // 8 // 160 if False else 1)
    row(f"B KV-centric NK={NK} keys in GRF", steps * per_step + 0, steps * per_step, f"O-state r/w dominates: {per_step/(8*NK):.0f} B/row/key vs FAI2 {kvb/(8*2*16):.1f}; (traffic via L2/VRAM if state not L1-resident)")
# C: GEMM-based: P tile (R x L) materialised: write+read; bytes per P element
for nm, bp in (("C GEMM attn, P int8", 1), ("C GEMM attn, P bf16", 2), ("C GEMM attn, S int32 (torch _int_mm)", 4)):
    n = H * L * L
    row(nm, 0, n * bp * 2 + (n * 4 * 2 if bp == 4 else 0), f"P write+read; plus QK/PV compute not overlapped")
