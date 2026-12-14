# GEMM limits, card1 (0000:08:00.0) 120 W cap, 2026-12-14 (measured via gpu_guard, server stopped, kchk clean)

## DPAS sustained peak (xfa/dpas_probe, run today)
The probe prints 24 TOPS for s8 and 49 for s4, but its op count uses `groups` (10240) while the kernel launches groups*8 work-items (81920): the printed numbers are 8x too small.
Corrected: s8xs8 = 8 x 24.4 = **~195 TOPS** (2.46 s), s4xs4 = ~390 TOPS-eq at K=64/dpas (same instruction time, 2x K). Clock during the run: act_freq 2400 MHz (sampled), i.e. 195 TOPS is the 2.4 GHz figure (=~ the quoted 197).
Under the 120 W cap the GPU does not hold 2.4 GHz during real GEMMs: act_freq samples during xg_vs_intmm: mean 2083 MHz, min 1783 MHz (only 4 samples, 250 ms sampling; weak evidence). Clock-scaled ceiling at 2083 MHz = ~169 TOPS.

## Real shapes, same session (bench/xg_vs_intmm.py, ms/call and TOPS)
| shape (M x N x K) | _int_mm + epilogue | XG fused | XG / 195 | XG / 169 (clock-scaled) |
|---|---|---|---|---|
| fc2 chunk 4096x5376x14336 | 3.88 ms, 163 | 4.14 ms, 152 | 78 % | 90 % |
| out_proj 15491x5376x7168 | 7.98 ms, 150 | 7.37 ms, 162 | 83 % | 96 % |
| fc1 chunk 4096x28672x5376 | 9.86 ms, 128 | 8.13 ms, 155 | 79 % | 92 % |
| qkv 15491x21504x5376 | 30.81 ms, 116 | 25.62 ms, 140 | 72 % | 83 % |
(Earlier docs, 200 W-era / other sessions: qkv 165 TOPS, out 178 for _int_mm. Today qkv is lower at 120 W: clock-limited, not a kernel regression - same XG library.)

## What this says
- At 120 W the INT8 GEMMs are within ~4-17 % of the clock-scaled DPAS ceiling; the dominant gap vs 195 TOPS is the power-limited clock, not DPAS issue efficiency. The remaining kernel headroom is ~5-15 % (qkv the largest) => 0.3-0.8 s of the 7.65 s GEMM time at 200 W (見積もり, assuming 200 W holds ~2.4 GHz: unmeasured, card0 quarantined).
- Per-factor split (XMX occupancy, SBID, GRF/spill, ALU address work) was NOT re-measured today; ISA-level data is in docs/ATTN_ISA_1210.md / fat_*_isa for attention, and for XG only the macro sweep (GM/GN/SMR/LWG) exists.
- INT8 -> INT4 hi/lo split (cost 0.5 + 1.5 c vs INT8 1.0) is a dead end: see docs/W4SPLIT_1214.md (CPU study, 12 layers): error follows sqrt(1-c) x E(W4A4); error <= 0.03 needs c >= 0.70-0.98 => cost 1.73-1.97 x INT8; even with a hypothetical s8 fallback + 0.15 overhead every layer is >= 1.0. Cut off per the stop rule.
