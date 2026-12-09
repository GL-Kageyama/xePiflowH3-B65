# INT4 (s4 x s4 DPAS) design plan — criteria FIXED before any result (2026-12-09)
Hardware fact (measured, GPU1): s4xs4 `dpas` runs at the same instruction rate as s8xs8 and covers 2x K, and the existing fused GEMM kernel with s4 operand type has the same time (21.4 ms) for 2x logical K => up to 2x GEMM throughput.
Quality is the only open question. Plain ConvRot W4A4 (per-row int4 [-7,7], weights requantised from the int8 checkpoint) had layer error ~23% on SYNTHETIC activations (int8: 0.9%).
Decision criteria (not to be changed after seeing results):
1. Layer level, REAL activations (hook-captured layer inputs: blocks {2, 25, 47} x kinds {qkv, out, fc1, fc2}, 2048 rows each, taken during a normal generation): relative L2 output error vs the float reference
   (dequantised int8 weight x bf16 input). A kind is ELIGIBLE for INT4 iff err_int4 <= 3 x err_int8 (~3%) for ALL sampled blocks.
2. Eligible kinds only go to the real quality gate (3+ SALTs, LPIPS(approx,dense) <= noise(dense_a,dense_b) + 0.02, LPIPS alex, 8 frames), run once at the END of the single restart, all SALTs together.
3. Speed estimate = (eligible share of GEMM work) x 50% x (GEMM time); a kernel is only built for kinds that pass 1 AND 2.
Variants under test (emulation first, GPU only for the emulation): A W8A8 (baseline), B W4A8 (4-bit weights, 8-bit acts: no s4xs8 DPAS, memory benefit only), C W8A4, D W4A4 plain, E W4A4 + SVD low-rank branch r=32 (bf16) on the weights (SVDQuant-style), F W4A4 with group-128 weight scales.

## Result 1 (2026-12-09, GPU1 emulation, REAL int8-checkpoint weights, SYNTHETIC heavy-tailed activations; bench/w4_decomp.py): relative layer output error
| layer | A W8A8 | B W4A8 (weights only) | C W8A4 (acts only) | D W4A4 | F W4A4 w-group128 | E W4A4 + SVD r=32 branch |
|---|---|---|---|---|---|---|
| blocks.2 fc1 | 0.0089 | 0.161 | 0.161 | 0.228 | 0.200 | 0.226 |
| blocks.25 fc1 | 0.0089 | 0.161 | 0.162 | 0.229 | 0.201 | 0.228 |
| blocks.25 qkv | 0.0089 | 0.160 | 0.161 | 0.228 | 0.200 | 0.226 |
| blocks.25 fc2 | 0.0094 | 0.170 | 0.171 | 0.241 | 0.208 | 0.240 |
| blocks.40 out | 0.0091 | 0.178 | 0.164 | 0.243 | 0.203 | 0.239 |
Decomposition: weights 4-bit alone and activations 4-bit alone each cost ~16%, combined ~23% (= sqrt(0.16^2+0.16^2)); both are equally responsible. The SVD low-rank branch (r=32) removes only ~1% (these weights have no low-rank outlier structure after the ConvRot rotation), group-128 weight scales ~3%.
=> W4A8 (4-bit weights unpacked to s8 in registers, compute unchanged) ALSO has 16% error from the weights alone, so it is not a free memory win either. Criterion 1 (<= ~3% on real activations) is out of reach by ~5x for plain rounding; the weight error is independent of the activation distribution to first order, so real activations are not expected to change the verdict. INT4 without quantisation-aware training is not viable for this checkpoint. Real-activation capture (ACT_CAPTURE=1, custom_nodes/int8fast.py) stays in the restart bundle only to confirm (cheap); the end-to-end INT4 gate is NOT run unless criterion 1 passes.
