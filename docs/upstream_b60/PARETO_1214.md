# 2026-12-14 sensitivity / approximate-compute study (card1, 120 W; nothing here is a 200 W number)

## Measured: dense FAT baseline, same session as the xsel runs (card1 120 W, seed 6, warm-up excluded)
24.75 / 24.88 / 24.85 s (warm-up run 29.96 s). Earlier note of 25.2 s was a different session.

## Measured: gate v2 (seeds 6-9, LPIPS mean minus floor; threshold 0.02) and denoise time, xsel both steps, card1 120 W
| config | LPIPS excess | dPSNR | denoise | vs dense 24.83 s |
|---|---|---|---|---|
| dense FAT | (reference config, passes) | | 24.83 s | 0 |
| xsel keep 0.6 m16 | +0.125 FAIL | -3.8 dB | 22.06 s | -2.77 s |
| xsel keep 0.5 m16 | +0.155 FAIL | -4.3 dB | 21.06 s | -3.77 s |
| xsel keep 0.5 m32 | +0.161 FAIL | -4.2 dB | 21.49 s | -3.34 s |
| xsel keep 0.4 m16 | +0.192 FAIL | -4.9 dB | 20.22 s | -4.61 s |
Older (gate v2, n=8, 200 W-era selector): E7 = step 0 dense/qk8, step 1 sparse rho 0.4: +0.0282 (SE 0.019) FAIL by 0.4 SE; E8 = step 0 sparse 0.6 + step 1 0.4: +0.1229 FAIL.

## Sensitivity (from existing E2E data; only whole-step granularity is observable - no per-layer/per-head E2E ablation exists)
- Sparsifying step 0 (first denoise step) is what breaks the gate: E7 -> E8 adds +0.095 by adding step-0 sparsity at 0.6. Step 1 alone at 0.4 costs about +0.03 (within noise, borderline).
- Non-uniform allocation by step therefore means "step 0 dense, step 1 sparse". Time effect (見積もり from the measured per-step savings above, half of the both-steps saving): about -1.4 s (keep 0.6) .. -2.3 s (keep 0.4) at 120 W, i.e. ~22.5-23.4 s of 24.83 s; not near 14.6 s-equivalent, and E7 shows keep 0.4 on step 1 is already marginal.
- Layer/head: no E2E data. Local error (seed 12, keep 0.5, m16; docs/xsel_err_s12_k50_m16.txt) is concentrated in blocks 34-49 (p99 up to 0.87, max 1.11 in blk 42-49) and a few heads (head 3 relL2 0.15-0.23 at blk 40); the E2E effect of these is unmeasured.
- Local relL2 vs final quality (CPU, 16 head x layer x step cases, relL2 at keep; E2E excess): keep 0.6: 0.055 -> +0.125; keep 0.5: 0.076 -> +0.155; keep 0.4: 0.105 -> +0.192. Monotone but the intercept is large: extrapolating, local error ~0.03 would still sit at ~+0.09, so local relL2 is a poor predictor of the gate (the gate is dominated by step 0 error accumulation), and even halving the local error is not evidence of passing.

## CPU study of approximate compute for the omitted tiles (bench/approx_cpu.py, approx_cpu2.py; seed 6 captures, P from seed 11; relL2 of attention output; mean over 4 heads x 4 (step,block))
| method (omitted tiles) | keep 0.6 | keep 0.5 | keep 0.4 | PV work on omitted |
|---|---|---|---|---|
| drop (sparse) | 0.0546 | 0.0764 | 0.1046 | none |
| tile mean-K mass + mean-V | 0.0527 | 0.0737 | 0.1007 | per tile |
| ORACLE exact tile mass + mean-V (ceiling of tile aggregation) | - | 0.0864 | - | per tile |
| ORACLE mass + first-order cov(v,k) tilt | - | 0.0767 | - | per tile |
| Gaussian cumulant mass (exp(mu+var/2)) | 0.96 | 1.09 | 1.20 | per tile (BROKEN: heavy-tailed logits) |
| per-key int8 d=32 bilinear logits, exact V | 0.0339 | 0.0454 | 0.0593 | FULL |
| per-key INT4 full-d logits, exact V | 0.0279 | 0.0369 | 0.0474 | FULL |
Conclusions: (1) aggregating omitted tiles (mean V, even with exact per-row masses) does not beat dropping them - V information is not recoverable from tile summaries; restoring only the mass fixes the denominator, not the numerator. (2) The only approximations that help (error -40..-55 %) keep an exact-V PV over all keys, so PV (half of the attention DPAS work, 3.44 TFLOP-eq of 6.88 per call) is not reduced; they only make QK cheaper for omitted tiles. (3) Not tested yet: INT4 DPAS on PV (needs P and V in 4 bit; W4A4 layer error history 0.06-0.35 is not encouraging), and any kernel/DPAS timing of INT4 (hardware support and throughput on Xe2 unmeasured here).

## Budget reality (card0 200 W trace, FAT 20.60 s): attention 7.94 s (39 %), XG int8 GEMM 5.29 s (26 %), rest ~7.4 s. Reaching 14.6 s needs -6.0 s: removing the whole attention would give ~12.7 s but any approximation here saves a fraction of it, and gate-passing configs found so far save 0 s.

## INT4 DPAS feasibility (existing measurements, not re-run today)
- docs/W4_PLAN.md: s4xs4 dpas issues at the same rate as s8xs8 and covers 2x K (probe xfa/dpas_probe.cpp, measured on card1). No s4xs8 mixed form compiles. The fused s4 GEMM build (-DS4) triggered a CCS engine reset on 2026-12-11 (docs/GPU_RESETS.md) and has no TOPS number; not re-run (risk).
- Attention consequence (計算; costs from the card0 trace, per call 81.0 ms, QK int8 17.5 ms + PV bf16 35 ms at peak): an INT4 QK for the omitted half saves at most ~half of the QK DPAS time of that half = ~4 ms/call = ~0.4 s/run (about 5 % of attention). The omitted keys still need exp(), the P tile and the exact-V PV: the "approximations that help" (per-key logits + exact V) save no PV and no exp work. INT4 for PV (4-bit P and V) has no accuracy evidence and would need s4xs4 with 4-bit P.
- Therefore: per-key approximation keeps accuracy but cannot reach the needed -6 s; tile dropping/aggregation reaches the time but fails the gate (step 0). No attention-only variant studied today is a viable path to 14.6 s at the unchanged gate.

## Step-0-dense / step-1-xsel gate attempt (card1 120 W, seeds 6-9): INVALID / INCONCLUSIVE - do not read the PASS lines as quality results
Config: step_cfg {"0": xfa dense, "1": xsel keep K m16}, dense_blocks [0,1]; K = 0.5, 0.4, 0.3. gate2_eval printed PASS (+0.005 / -0.002 / +0.003) but:
- per-seed LPIPS excess is IDENTICAL for the three keeps (seed 7: 0.030, seed 8: 0.001, seed 9: -0.015, seed 6: -0.022) => the three configs produced effectively the same videos; and
- denoise time did not depend on keep: 25.3-25.7 s (k0.4), 25.3 s (k0.3 seeds 6-8), 26.2-27.5 s (k0.5), i.e. NOT faster than the same-session dense FAT 24.83 s; step times from the progress bars: step 0 12.2-12.7 s (= dense), step 1 ~13 s (dense would be ~12.4 s).
=> the sparse step-1 path was not effective in this mixed configuration. Evidence of a problem: two jobs of the first config died with "XPU out of memory. Tried to allocate 42 MiB ... 41 MiB free" (seed 6 of k0.5 produced no video; removed from the gate manifest, backup manifest.txt.bak1214). Probable cause (unverified): in mixed mode xfa (step 0) and xsel (step 1) keep different workspace sets (xsel aligns Lp to 16, production xfa to its own XFA_LP_ALIGN) on a card that is already ~full. The xsel-both-steps results above (EXS_k*m*) were obtained with only xsel workspaces and are not affected.
- 2026-12-14 06:34:28 UTC card1: Engine memory CAT error + Engine reset + Timedout job during g2_9_EXS1_k30m16 -> QUARANTINED (evidence_20261214_0634_card1_CAT_xsel_k30). The k30 results are invalid by the standing rule; k50/k40 ended 06:25-06:32 before the window but are anyway inconclusive. Both CATs on card1 today (02:42, 06:34) happened on server instances that had already run xsel; the dense-only server (05:00-05:30, 4 runs) was clean. Hypothesis (not proven): an out-of-range access in the xsel / sparse-FAT path or after an OOM; must be debugged on CPU/kernel-only with the card healthy before any more server runs with mode xsel.

## 2026-12-14 lossless item L1: swiglu fused into the HQ2 prologue (fc2 input), card1 / 120 W (実測)
- Kernel `hq2s_prep` (xfa/f1_lib.cpp, libf1v3.so; libf1v2.so untouched). Input [M][2K] = [gate|up]; x = bf16(bf16(silu(gate))*up) formed in registers, then HQ2 unchanged. Wired in custom_nodes/int8fast.py `int8_swiglu_linear` + block_f1.mlp_core. Runtime switch: file /data/xepiflow/hqs.off disables (-> previous path).
- Kernel (bench/test_hq2s.py): int8 mismatch 1e-3 (|d|<=1, rounding ties; HQ2 itself 2e-3 vs torch), scale rel diff 6e-3 max; M=4096: silu+mul_+hq2 2.36 ms -> 1.30 ms; fc2 linear relL2 vs separate path 1.7e-3; whole fc2 8.29 -> 6.75 ms.
- E2E A/B in one server session (hqs.off toggled, alternating, 3 pairs, seed 6): A 24.74/24.82/24.92, B 24.47/24.51/24.66 => **-0.28 s** (mean 24.83 -> 24.55), paired diffs 0.27/0.31/0.26. Kernel log clean.
- Gate v2 (seeds 6-9, name EHQS, n=4): LPIPS-floor mean +0.0118 (SE 0.013), dPSNR +0.6 dB => PASS (threshold 0.02). n=8 completion pending (seeds 1,3,4,5).

## 2026-12-14 lossless item L2: head_dim-64 RMSNorm+RoPE fused (in-place Triton), plus final stack gate (card1 / 120 W, 実測)
- Finding: the 0.45 s "decoder _rms_rope1" of the budget is the in-place `rms_rope_split_half_` with q/k [1,S,32,64], rot 48 (custom_ops.py:503), which fell to the eager path because the fused Triton kernel was restricted to head_dim 128. Fix: allow D=64 (rms_rope_patch.py; same kernel, D/ROT constexpr). Kernel: 5.83 -> 1.14 ms (S=8105), relL2 vs eager 1.1e-5. Switch: file /data/xepiflow/rr1.off. (The interleaved `rms_rope1` variant added in rms_rope_fused.py is never called by this model: no `rr1 check` lines; kept, harmless.)
- A/B/C in one server (3 rounds, seed 6): A (hqs.off+rr1.off) 24.75/24.84/24.94 = 24.84; B (HQ2S only) 24.71/24.55/24.53 = 24.60; C (HQ2S + D64 rope) 24.48/24.53/24.55 = 24.52. HQ2S -0.24 (this series; -0.28 in the previous), D64 rope -0.08 (within the +-0.15 s E2E resolution, not significant).
- Total lossless so far A->C: **-0.32 s** at 120 W (24.84 -> 24.52). 200 W: not measured (card0 quarantined).
- Gate v2 on the final stack (name EL2, seeds 6-9 and 1,3,4,5, n=8): LPIPS-floor mean **+0.0138 (SE 0.012)**, dPSNR +0.0 dB => PASS (threshold 0.02, margin 0.006). Kernel log clean for all runs.
- Rejected: fc1 GEMM + SwiGLU epilogue (`xg_gemm_sw` stays in gemm_lib.cpp, unused, the experiment macros were reverted): correct (bf16 ulp) but 12.6 ms vs 10.9 ms plain GEMM at M=4096 (133 vs 155 TOPS); removing exp/rounding, 128 B stores, tile-interleaved weights, even the epilogue entirely left the main loop at 12.1-12.5 ms => not epilogue ALU, store width or weight layout; ISA of the loop looks the same as XG (64 dpas, numGRF 256, no spill). Cause unresolved. Net: negative vs HQ2S (fc1 +1.7 ms vs saving ~0.3 ms).
- Restore point: /data/xepiflow/best_1214/ (libf1v3.so + python files + start_c1_v3.sh, MANIFEST.md5). Rollback: touch hqs.off / rr1.off at runtime, or libf1v2.so + git 4dbf158.
