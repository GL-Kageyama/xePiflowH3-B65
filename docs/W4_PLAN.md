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

## Result 2 (2026-12-11, card1 120 W, REAL captured activations (2048 rows/layer, 75 % calibration / 25 % HELD-OUT evaluation rows), REAL int8-checkpoint weights; bench/w4_decomp.py, w4_mixed.py, w4_actsearch.py)
Relative output L2 error on held-out rows. (a) plain, 12 layers (blocks 2/25/47 x qkv/out/fc1/fc2): W8A8 0.004–0.016; W4A8(RTN) 0.07–0.20; W8A4 0.07–0.28; **W4A4(RTN) 0.10–0.35** (qkv least sensitive 0.10–0.16, out_proj of block 47 worst 0.35). Real activations did NOT change the earlier verdict for plain W4A4.
(b) **GPTQ weights** (Hessian from calibration rows, per-output-channel scale = DPAS-compatible): W4A8 error 0.112→**0.036** (b25 qkv), 0.134→0.070 (b25 fc2), 0.118→0.048 (b2 fc2), 0.199→0.077 (b47 out), 0.139→0.044 (b25 fc1). Calibration-row error is lower (0.012–0.028) than held-out (gap → needs more calibration rows; 2048 rows < K for fc2). GPTQ does not help the A4 part: GPTQ W4A4 (0.12–0.30) ≈ A4-only (0.11–0.28) — **activation 4-bit error dominates**.
(c) **Why "1 % outlier channels at INT8" did not help**: after the Hadamard-256 rotation the activation quantisation error energy is spread uniformly over input channels: share of output-error energy from the top-1 % |x| channels = 1.0 % (uniform would be 1 %), max/median per-channel error energy 1.2 (b25 qkv). There are no outlier channels left to fix; the error is the uniform-noise floor of 15 levels (4 bit) on a near-Gaussian row.
(d) **K-split mixed precision** (INT4 on the f lowest-sensitivity input channels, INT8 for the rest, separate per-token scales): f=0.1 -> error 0.027–0.039; f=0.25 -> 0.05–0.07; f=0.5 -> 0.08–0.11 (b25 qkv/fc2, b2 fc2, b47 out, b25 fc1). Error ~ sqrt(f) x (W4A4 error). With the layer budget ≤ ~0.03 only f ≈ 0.1 (qkv) fits, saving f/2 = 5 % of that layer's GEMM time (~0.1–0.4 s over the sample, 見積もり) — small.
(e) **Rotation block size**: A4-only error, Hadamard none/64/256/1024: b25 qkv 0.234/0.118/0.112/(K=5376 max block 256); b25 fc2 0.418/0.251/0.179/ (1024: see json); b2 fc2 0.323/0.160/0.135/**0.119**; b47 out 0.323/0.314/0.284/**0.192**. Larger rotation blocks help substantially where K allows (power-of-4 limit of the library builder; Sylvester power-of-2 sizes are covered in w4_actsearch.py).
(f) **A4 search (b25 qkv, N=21504 K=5376, 4096-channel subsample, held-out rows)** — rotation {none, Hadamard 64/256, block-PCA-256} x K-group {full, 256, 64} x static clip {1, 0.9, 0.8} x SmoothQuant channel scale alpha {0, 0.3, 0.5}: baseline (Had256, full-row scale) 0.1147 -> **full-row scale + alpha 0.5 + clip 0.8: 0.0796** (kernel-free: channel scale folds into the offline weights and the F1 prologue, clip is a constant); K-group 256: 0.0731; K-group 64: **0.0661** (needs per-group dequant in the DPAS loop = ALU cost, not built). Still 2x above the ~3 % layer criterion. Results for fc2/out/fc1 pending (queue aborted by the GPU reset below).
(g) **Hardware**: s4xs4 dpas runs at the same instruction rate as s8xs8 and covers 2x K (dpas probe, this session: both 0.018 s for identical issue counts). s4xs8 ESIMD compile attempt with the same operand shapes is rejected by the static asserts (ExecutionSize deduction) => the mixed form was NOT established; an s8-width operand would anyway fix the K-per-instruction at the s8 value (4 ops/channel), i.e. no compute gain for W4A8 (weights-only 4-bit = memory benefit only, and the layers are compute-bound: 3000–4000 FLOP/B vs ridge 453). [W4A8 speedup: none expected; unmeasured.]
(h) **GEMM time budget** (bench/gemm_budget.py; all four are compute-bound): per block-step qkv 25.5 ms (32 %), fc1 30.7 (39 %), fc2 14.6 (18 %), out_proj 8.0 (10 %) = 78.8 ms; x96 = 7.56 s; 77 % of INT8 peak. Same-harness XG numbers (libxg_test.so, s8): qkv 21.70 ms (165 TOPS), fc1 chunk 8.13 (155), out 8.01 (149), fc2 chunk 4.70 (134; _int_mm path is 3.85).
(i) **W4A4 kernel**: gemm_lib.cpp now has `-DS4` (dpas s4xs4, K arg = physical bytes = logical K/2) and a new `xg_quant4` (INT4 quantise + nibble pack in the slab layout). **The first run of the s4 build triggered a CCS engine reset on card1 (docs/GPU_RESETS.md, 2026-12-11 09:37 UTC). No W4A4 TOPS number exists yet.** Bisect needed before any further s4 run.

## Result 3 (SUPERSEDED by Result 5: scheme chosen and reported on the same rows) (2026-12-11, A4 activation-scheme search, held-out rows, W8 weights isolate the A4 error) — computed on the CPU
The three layer files first produced on card1 (fc2/out_proj/fc1, written 09:38 UTC) overlapped the 09:37:29 CCS error window -> **invalid by the standing rule**, moved to bench/autosearch_out/INVALID_gpu_error_window/ and recomputed on the CPU (W4_DEV=cpu, seed 0; the random 4096-channel output subsample differs from the GPU one, so numbers differ by ~±0.003 from the pre-fault GPU qkv run: 0.1147/0.0661 GPU vs 0.1186/0.0684 CPU). Files: bench/autosearch_out/w4_actsearch_cpu_<layer>.json. Search grid: rotation {none, Hadamard 64…8192 where K divides, block-PCA-256} x K-group {full, 1024, 256, 64} x static clip {1, 0.9, 0.8} x SmoothQuant-style alpha {0, 0.3, 0.5}.
| layer (K) | baseline Had256/full-row scale | best, full-row scale (kernel-simple) | best group-256 | best group-64 |
|---|---|---|---|---|
| b25 qkv (5376) | 0.119 | 0.083 (Had256 a0.5 clip0.8) | 0.075 | 0.068 (Had64 a0.5 c0.9) |
| b25 fc2 (14336) | 0.181 | 0.111 (Had2048 a0 c0.8) | 0.074 | 0.062 (Had64 a0.3 c0.9) |
| b47 out (7168) | 0.278 | 0.139 (Had1024 a0.5 c0.8) | 0.113 | 0.104 (Had1024 a0.5 c0.9) |
| b2 fc1 (5376) | 0.119 | 0.087 (Had256 a0.5 c0.8) | 0.077 | 0.069 (Had64 a0.5 c0.9) |
- Reading (tested range only): scale/clip/rotation choices cut the A4 error 1.4–2x for a full-row scale and 1.7–2.7x with 64-wide K-group scales, but every cell stays >= 0.062, i.e. 2x or more above the ~0.03 local budget. The per-row-scale variants are free in the kernel (alpha folds into offline weights/prologue; clip is a constant); the group-64 variants need a per-group int32->float rescale every 64 K (= one s4 dpas pair per group): extra ALU in the DPAS loop, not built or timed.
- Why "1 % outlier correction" failed, now for all four layers: error-energy share of the top-1 % |x| channels = 1.0 / 1.0 / 1.4 / 1.0 % (uniform = 1 %), max/median per-channel error ratio 1.2–2.1: the A4 error is spread, not concentrated (b47 out_proj has a mild tail, 1.4 %/2.1x, still far from the >30 % that a 1 %-correction would need to halve the error).
- Not concluded: the result concerns single-scale/rotation schemes at W8 weights; learned rotations / direct output-error minimisation, K-split mixed precision (Result 2d) and per-layer selection are still open.

## Result 4 (2026-12-11, card1 0000:08:00.0, 120 W, random bf16 activations / random s4 weights, XG kernel GM=GN=4 SMR=64, 3 repeats, `bench/w4a4_gemm.py`, staged via gpu_guard) — W4A4 real-shape kernel
Same harness, same GPU/power/shapes; TOPS counted with the LOGICAL K (2*M*N*K). GEMM time includes the fused per-row/per-column scale epilogue; "quant+pack" = xg_quant / xg_quant4 (amax pass + quantise + DPAS packing in one kernel).
| shape (per call) | s8 GEMM ms (TOPS) | s4 GEMM ms (TOPS) | s8 quant+pack | s4 quant+pack |
|---|---|---|---|---|
| qkv 15491x21504x5376 | 21.68 (165) | 10.8–11.0 (326–332) | 0.88 | 0.67–0.69 |
| fc1 4096-row chunk x28672x5376 (x3.78) | 8.13 (155) | 3.89–3.90 (323–324) | 0.25 | 0.19 |
| out_proj 15491x5376x7168 | 8.01 (149) | 3.72–3.74 (319–321) | 1.17 | 0.87 |
| fc2 4096-row chunk x5376x14336 (x3.78) | 4.69 (135) | 2.03–2.04 (310) | 0.79 | 0.60–0.61 |
- GEMM + activation quant/pack per block-step: **s8 84.2 ms -> s4 41.4–41.7 ms** (x96 = 8.08 s -> 3.99 s; the GEMM-only part of the 7.56 s budget measured the same way). **The 280 TOPS initial target is met by the real-shape kernel (310–332 TOPS logical, ~2.0x s8).** Build difference only (NOT an independent scale-application time): the EPI=1 build (epilogue without the scale multiply, a different kernel) took 41.3–41.4 ms vs 41.4–41.7 ms for the EPI=0 build, i.e. the two builds differ by <0.5 %.
- What this is NOT: random data, no Hadamard prologue, no SwiGLU/bias epilogue, no residual correction, no K-group scales; the activations quantised with a single per-row scale have the A4 error of Result 3 (>= 0.06 relative, local budget ~0.03), so W4A4 on every GEMM does not pass the quality criterion as is. The speed headroom (~4 s of the 7.6 s GEMM time if everything were s4) is therefore an upper bound on what a partial W4A4 can buy; the useful fraction depends on how much of the GEMM work tolerates it (K-split f~0.1, layer/step selection: not evaluated end to end).
- Verified on the GPU: xg_quant4 and the s4 GEMM are functionally correct on the tested shapes (exact for ternary input, bf16-rounding level otherwise); repeats stable (+-1 %). Unverified: end-to-end video quality, E2E time, behaviour with real weights/activations through the model path, K-group-scale kernels, mixed s4/s8 K-tile switching.


## Result 5 (2026-12-11, CPU fp32, REAL int8-checkpoint weights, REAL captured activations; bench/w4_eval.py; data in /data/xepiflow/w4eval/) — W8A4 / W4A8 / W4A4 on the same inputs, independent TEST rows
**Status of earlier tables**: Result 3 (and 2d/2e) chose the best scheme and reported its error on the SAME held-out rows, so its "best" numbers are selection-biased and describe the effect of A4 with W8 weights only (NOT W4A4). They are superseded by this table. Result 3's GPU-window files stay in bench/autosearch_out/INVALID_gpu_error_window/ (original records kept); the CPU recomputation is bench/autosearch_out/w4_actsearch_cpu_*.json (CPU, torch fp32, seed 0).
**Definitions** (full text in the docstring of bench/w4_eval.py): error = ||Y_q - Y_ref||_F / ||Y_ref||_F on TEST rows over a fixed random 4096-output-channel subsample; Y_ref = fp32 matmul of the un-quantised captured activation with the DEQUANTISED INT8 CHECKPOINT weights (original fp weights unavailable, so W8A8 is not 0). Rows: 2048 random rows of ONE forward pass (first step, one prompt/seed) split 1024 calibration (GPTQ Hessian, channel-scale stats) / 512 selection (scheme choice) / 512 TEST (never used for any choice). Split indices, output-channel subsample, grid, chosen schemes and the W4 codes+scales are saved per layer. Test rows are independent rows, NOT another video/step/prompt. W4 = per-output-row 4-bit (RTN or GPTQ derived IN the scheme's basis); W8 = checkpoint weights unrequantised in the scheme's basis (isolates activation error). Scheme P = production Hadamard-256/full-row scale; F = best full-row-scale scheme chosen on the selection rows; G = best K-group-64 scheme chosen on the selection rows. The ~0.03 per-layer figure is only a working guideline; the criterion is the final-video gate (gate v2).
| layer | scheme | W8A8 | W8A4 | W4A8 RTN | W4A8 GPTQ | W4A4 RTN | W4A4 GPTQ |
|---|---|---|---|---|---|---|---|
| b2.out | P: had256 a0 g0 c1.0 | 0.007 | 0.124 | 0.097 | 0.031 | 0.159 | 0.133 |
| b2.out | F: had1024 a0.5 g0 c0.8 | 0.004 | 0.064 | 0.092 | 0.023 | 0.113 | 0.071 |
| b2.out | G: had1024 a0.5 g64 c0.9 | 0.004 | 0.048 | 0.092 | 0.023 | 0.102 | 0.054 |
| b2.qkv | P: had256 a0 g0 c1.0 | 0.004 | 0.071 | 0.069 | 0.012 | 0.099 | 0.073 |
| b2.qkv | F: had256 a0.5 g0 c0.8 | 0.004 | 0.054 | 0.074 | 0.013 | 0.092 | 0.057 |
| b2.qkv | G: had64 a0.5 g64 c0.9 | 0.004 | 0.042 | 0.076 | 0.013 | 0.087 | 0.045 |
| b2.fc1 | P: had256 a0 g0 c1.0 | 0.006 | 0.117 | 0.118 | 0.018 | 0.167 | 0.120 |
| b2.fc1 | F: had256 a0.5 g0 c0.8 | 0.006 | 0.086 | 0.118 | 0.018 | 0.147 | 0.089 |
| b2.fc1 | G: had64 a0.5 g64 c0.9 | 0.006 | 0.068 | 0.121 | 0.018 | 0.138 | 0.071 |
| b2.fc2 | P: had256 a0 g0 c1.0 | 0.008 | 0.136 | 0.118 | 0.054 | 0.181 | 0.149 |
| b2.fc2 | F: had2048 a0.5 g0 c0.8 | 0.006 | 0.092 | 0.121 | 0.056 | 0.153 | 0.109 |
| b2.fc2 | G: had64 a0 g64 c0.9 | 0.009 | 0.055 | 0.119 | 0.055 | 0.130 | 0.077 |
| b25.out | P: had256 a0 g0 c1.0 | 0.012 | 0.216 | 0.143 | 0.035 | 0.260 | 0.223 |
| b25.out | F: had1024 a0.5 g0 c0.8 | 0.007 | 0.099 | 0.142 | 0.035 | 0.173 | 0.107 |
| b25.out | G: had1024 a0.5 g64 c0.9 | 0.007 | 0.076 | 0.142 | 0.035 | 0.160 | 0.085 |
| b25.qkv | P: had256 a0 g0 c1.0 | 0.006 | 0.114 | 0.114 | 0.038 | 0.162 | 0.123 |
| b25.qkv | F: had256 a0.5 g0 c0.8 | 0.006 | 0.081 | 0.118 | 0.042 | 0.143 | 0.093 |
| b25.qkv | G: had64 a0.5 g64 c0.9 | 0.006 | 0.067 | 0.120 | 0.042 | 0.137 | 0.081 |
| b25.fc1 | P: had256 a0 g0 c1.0 | 0.008 | 0.137 | 0.139 | 0.047 | 0.196 | 0.148 |
| b25.fc1 | F: had256 a0.5 g0 c0.8 | 0.007 | 0.100 | 0.147 | 0.051 | 0.178 | 0.114 |
| b25.fc1 | G: had64 a0.5 g64 c0.9 | 0.007 | 0.082 | 0.146 | 0.052 | 0.166 | 0.098 |
| b25.fc2 | P: had256 a0 g0 c1.0 | 0.010 | 0.177 | 0.135 | 0.072 | 0.223 | 0.194 |
| b25.fc2 | F: had2048 a0 g0 c0.8 | 0.008 | 0.112 | 0.135 | 0.072 | 0.176 | 0.135 |
| b25.fc2 | G: had64 a0 g64 c0.9 | 0.015 | 0.064 | 0.136 | 0.074 | 0.148 | 0.097 |
| b47.out | P: had256 a0 g0 c1.0 | 0.015 | 0.277 | 0.197 | 0.079 | 0.342 | 0.295 |
| b47.out | F: had1024 a0.5 g0 c0.8 | 0.010 | 0.139 | 0.188 | 0.067 | 0.235 | 0.157 |
| b47.out | G: had1024 a0.5 g64 c0.9 | 0.010 | 0.103 | 0.188 | 0.067 | 0.213 | 0.124 |
| b47.qkv | P: had256 a0 g0 c1.0 | 0.005 | 0.099 | 0.100 | 0.058 | 0.141 | 0.116 |
| b47.qkv | F: had256 a0.5 g0 c0.8 | 0.005 | 0.076 | 0.101 | 0.061 | 0.127 | 0.098 |
| b47.qkv | G: had64 a0.5 g64 c0.9 | 0.005 | 0.062 | 0.102 | 0.061 | 0.119 | 0.087 |
| b47.fc1 | P: had256 a0 g0 c1.0 | 0.008 | 0.144 | 0.145 | 0.082 | 0.205 | 0.168 |
| b47.fc1 | F: had256 a0.5 g0 c0.8 | 0.008 | 0.113 | 0.148 | 0.085 | 0.187 | 0.143 |
| b47.fc1 | G: had64 a0.5 g64 c0.9 | 0.008 | 0.091 | 0.150 | 0.087 | 0.174 | 0.126 |
| b47.fc2 | P: had256 a0 g0 c1.0 | 0.011 | 0.192 | 0.183 | 0.117 | 0.266 | 0.228 |
| b47.fc2 | F: had1024 a0 g0 c0.8 | 0.010 | 0.148 | 0.184 | 0.117 | 0.237 | 0.191 |
| b47.fc2 | G: had64 a0 g64 c0.9 | 0.012 | 0.102 | 0.185 | 0.119 | 0.210 | 0.156 |

Reading (12 layers = blocks 2/25/47 x qkv/out/fc1/fc2 of one capture; no generalisation to other blocks/steps/prompts):
- W4A4 with GPTQ weights, TEST error: P 0.073–0.295 (median 0.148); F 0.057–0.191 (0.108); G 0.045–0.156 (0.086). **No layer reaches 0.03 under any scheme tried**; the best single case is b2 qkv with G (0.045).
- W4A8 (GPTQ) alone is 0.012–0.119: below 0.03 only in b2 qkv/fc1/out (0.013/0.018/0.023–0.031); it is already above 0.03 in the deeper blocks (b47 up to 0.117). s4xs8 execution is not established, and weight-only 4-bit gives no compute gain on these compute-bound GEMMs.
- Errors rise with block depth in these three blocks (b2 < b25 < b47 for most ops); fc2 and out_proj are the worst ops. Only three depths were measured.
- Measured W4A4 (GPTQ) is within 1–4 % of sqrt(W8A4^2 + W4A8^2) in all 36 rows. This is an observation on these rows; it is NOT used as a predictor (every W4A4 number above is a direct measurement).
- GPTQ lowers the W4 error 2–6x versus RTN for W4A8, but for W4A4 the A4 term dominates (RTN->GPTQ: 0.159->0.133 in P, 0.102->0.054 in b2 out with G).
- Group-64 scheme G helps A4 by 1.2–1.8x vs the full-row scheme F but needs a per-64-K partial-sum rescale in the DPAS loop (kernel cost not yet measured; next step).


## Result 6 (2026-12-11, card1 0000:08:00.0, 120 W, random data, same harness as Result 4) — K-group-64 W4A4 kernels (`XG64` + `XQ4G` in xfa/gemm_lib.cpp, -DS4)
Design: one s4 dpas = exactly one 64-element K group; every dpas starts from a zero int32 accumulator, is converted to float and accumulated as `accf += float(dpas) * sag[row][group]` (per-row activation scale of that group, replicated across the 16 columns); weights keep one scale per output row (epilogue). Activation scales sag[mg][kb][r] come from `xg_quant4g` (scale = amax_group * clip / 7, clip static, here 0.9). Not included: the Hadamard / alpha channel-scale prologue and any SwiGLU/bias epilogue.
Register pressure: GM=GN=4 spills (7168 B, not timed); no spill for (GM,GN) = (2,2), (2,4), (4,2); (3,x) are not usable with Mpad%32. Staged bring-up through gpu_guard (bench/g64_stepwise.py: quant4g alone vs CPU reference, gemm_g64 alone on CPU-packed input, connection, perf; every step repeated) passed for all three builds with no GPU error: quant4g differs from the ideal rounding only at exact ties (0 unexplained; scales exact to 2e-7; pad rows zero/scale 1; sentinels intact); gemm_g64 bit-exact on ternary input (0 diff), 1.7e-3 relL2 (bf16 rounding) on the full range; connected path 1.66e-3.
| build | qkv GEMM ms (TOPS) | fc1 chunk | out_proj | fc2 chunk | GEMM+quant per block-step (x96) |
|---|---|---|---|---|---|
| INT8 XG (baseline, Result 4) | 21.68 (165) | 8.13 (155) | 8.01 (149) | 4.69 (135) | 84.2 ms (8.08 s) |
| s4 per-row scale (Result 4) | 10.8-11.0 (326-332) | 3.89 (323) | 3.72 (320) | 2.03 (310) | 41.4-41.7 ms (3.99 s) |
| **s4 K-group-64, GM=2 GN=4** | 18.9 (189) | 6.95-6.98 (182) | 6.59-6.60 (181) | 3.51 (180) | **70.6 ms (6.78 s)** |
| s4 K-group-64, GM=4 GN=2 | 20.96 (171) | 7.63 (166) | 7.29 (164) | 4.06 (156) | 78.1 ms (7.49 s) |
| s4 K-group-64, GM=2 GN=2 | 33.95 (105) | 12.06 (105) | 11.14 (107) | 5.97 (106) | 118.5 ms (11.37 s) |
- The group rescale (convert + multiply-add on 128 floats after each dpas, plus the scale loads) roughly halves the s4 throughput (~325 -> ~185 TOPS logical) and is the dominant cost; the best group-64 build is still 13.6 ms per block-step (16 %, ~1.3 s over 96 block-steps) faster than the INT8 XG GEMM+quant, measured on random data with the same harness. Quantisation + packing stay fused in one kernel (quant4g 0.25-1.18 ms per call).
- What the quality side says (Result 5, TEST rows): group-64 scheme G reached W4A4-GPTQ errors 0.045-0.156 (median 0.086) and the per-row scheme F 0.057-0.191 (0.108); none below the 0.03 working guideline. So the time saving of the group-64 kernel (<= ~1.3 s if every GEMM used it, before prologue costs) comes with a measured per-layer error well above the guideline; adoption would need the final-video gate and a per-layer selection. Not tested: gate v2, E2E time, other steps/prompts.

## Result 7 (2026-12-11, CPU, bench/w4_mixed_select.py; data /data/xepiflow/w4mixed/) — K-direction INT4/INT8 mixed: INT4-channel selection methods, 12 layers
Setup: production Hadamard-256 basis; INT4 set = rotated K channels (pack-time permutation), two per-token scales and two per-row weight scales; RTN weights (GPTQ not applied here); error definition/reference/row split/output subsample identical to Result 5; statistics from CALIBRATION rows only, TEST rows reported only. f = INT4 fraction of K in {0,.25,.5,.75,.875,1}. Methods: random, activation residual (scale-aware), weight norm, output contribution (r_k^2|w_k|^2 + x_k^2|dW_k|^2), error-correlation greedy (K x K).
Findings (TEST, 3 blocks x 4 ops, one forward pass/prompt/step — not generalised):
- Output-contribution selection was best at every f>0 in all 12 layers; random worst; correlation-greedy (this implementation) was between them, i.e. did NOT beat the simple contribution score.
- Error is far from sqrt(f): e.g. b2 out_proj 0.007/0.018/0.035/0.063/0.086/0.159 for f=0/.25/.5/.75/.875/1 (concave-in-f only at the INT8-dominant end; strongly layer dependent). b47 fc2: 0.011/0.108/0.165.
- Layer error <= 0.03 (working guideline, not the gate) is reached at f=0.25 only by block-2 out_proj (0.018); no other layer at f=0.25 (0.033 .. 0.108). f=0 floor 0.004-0.015 (checkpoint-reference floor).
- Time model (UNMEASURED for a mixed kernel; linear in f from the measured s8/s4 per-row numbers of Result 4): saving per block-step ~ f x 42.7 ms on all GEMMs. Under the 0.03 guideline the only admissible case saves ~1.1 ms/block-step (~0.1 s over 96). Even f=0.25 on every GEMM (errors 0.05-0.11) would save ~1.0 s.
