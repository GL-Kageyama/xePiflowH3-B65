"""GEMM time budget per block-step (S=15491 tokens, 48 blocks x 2 steps = 96 block-steps). Times: MEASURED on card1 120 W by bench/xg_vs_intmm.py (docs/upstream_b60/COMPUTE_ANALYSIS_1210.md) for the kernel used in production;
bytes/FLOP/TOPS/roofline are computed here. Peak INT8 ~197 TOPS (quoted, 見積もり), VRAM copy 867 GB/s r+w (measured on card1) => ~435 GB/s per direction."""
M = 15491; HID = 5376
L = [  # name, M per call, N, K, calls, measured ms per call, kernel
 ("qkv_proj", 15491, 21504, 5376, 1, 25.53, "XG fused (INT8 DPAS)"),
 ("out_proj", 15491, 5376, 7168, 1, 7.97, "torch._int_mm + epilogue"),
 ("fc1 (gate+up fused)", 4096, 28672, 5376, 15491 / 4096, 8.12, "XG fused, 4096-row chunks"),
 ("fc2", 4096, 5376, 14336, 15491 / 4096, 3.85, "torch._int_mm + epilogue, 4096-row chunks"),
]
PEAK = 197e12; BW = 435e9; tot_ms = 0; rows = []
for nm, m, n, k, c, ms, ker in L:
    fl = 2.0 * m * n * k; byt = m * k + n * k + m * n * 2     # A int8 + W int8 + out bf16 (per call)
    t = ms * c; tot_ms += t; tops = fl / (ms * 1e-3) / 1e12; ai = fl / byt; tmem = byt / BW * 1e3; tcmp = fl / PEAK * 1e3
    rows.append((nm, ker, m, n, k, c, ms, t, tops, fl * c / 1e12, byt * c / 1e6, ai, tcmp, tmem))
print("| GEMM | kernel | M x N x K (per call) | calls/step | ms/call | ms/block-step | share | TOPS | TFLOP/block-step | MB moved (VRAM, min) | FLOP/B | peak-compute ms | VRAM ms | bound |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for r in rows:
    nm, ker, m, n, k, c, ms, t, tops, tf, mb, ai, tcmp, tmem = r
    print(f"| {nm} | {ker} | {m}x{n}x{k} | {c:.2f} | {ms:.2f} | {t:.1f} | {t/tot_ms*100:.0f}% | {tops:.0f} ({tops/197*100:.0f}% of peak) | {tf:.2f} | {mb:.0f} | {ai:.0f} | {tcmp:.2f} | {tmem:.2f} | {'COMPUTE (ridge %.0f FLOP/B)' % (PEAK/BW) if ai > PEAK/BW else 'MEMORY'} |")
print(f"\nTotal GEMM per block-step {tot_ms:.1f} ms; x96 = {tot_ms*96/1e3:.2f} s of the 23 s denoise (card0/200 W record) ; at 120 W the whole denoise is ~26 s.")
print(f"Peak-bound floor: {sum(r[9] for r in rows)*1e12/PEAK*1e3:.1f} ms per block-step = {sum(r[9] for r in rows)*1e12/PEAK*96:.2f} s total; current/peak = {tot_ms/(sum(r[9] for r in rows)*1e12/PEAK*1e3)*100:.0f}%.")
