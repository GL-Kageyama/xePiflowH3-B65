# GPU-free work, 2026-12-08 (no GPU used; CPU emulation on captured Q/K/V in /data/xepiflow/qkv; scripts: bench/emu_smooth.py, bench/emu_sparse.py)

## 1. Plan A (smooth V / smooth K) — emulation, relative L2 error of attention output vs fp32
3 files (s0_b2, s0_b25, s1_b10) x 8 heads x 768 random video query rows x all 15491 keys. Errors are per attention call. Emulation caveat: uniform random dither and offline row-max scaling for P
(the kernel uses deterministic dither and lazy running-max rescale), so absolute numbers are indicative, ratios are what matter.
| component | current | smoothed | reduction |
|---|---|---|---|
| QK int8 (per-row Q,K), float P,V | 0.0052 | 0.0052 (K-mean removed) | x1.01 |
| V int8 static per-channel, exact P | 0.0029 | 0.0029 (V-mean removed, Vmean added exactly) | x1.02 |
| uint8 P, float V | **0.0088** | - | - |
| uint8 P + int8 V | 0.0093 | 0.0084 | x1.10 |
| QK int8 + uint8 P + int8 V (all) | 0.0108 | 0.0100 | x1.08 |
V has no outlier channels (channel amax max/median 1.8x; |mean|/std median 0.37; amax shrinks only 1.02x after mean removal). sum(p8)/(255 l) is unbiased (1.0001) with 0.5% row-to-row std.
**Conclusion: the dominant error of the full-INT8 path is the uint8 quantisation of P (0.9%), not V or K. Smooth-V/K gains <= 1.1x -> not worth implementing.** The passing configs (E4/E6/E7) keep bf16 P·V.
Splitting P into two uint8 DPAS passes (hi + residual) would remove the P error but costs as much as one bf16 PV pass (s8 DPAS runs at 2x the bf16 rate) -> no speed gain.

## 2. Plan B (Reblock + Reweight sparse) — emulation, relative L2 vs dense (float, no int8)
3 files x 4 heads x 20 random video query tiles (64 tokens), tile-mean top-k, representative tiles with log-mass bias, exact sinks (text/audio/tail).
| rho | no Reblock | Reblock (recursive 2-way split of cosine-normalised keys) | gain |
|---|---|---|---|
| 0.2 | 0.1293 | 0.1295 | x1.00 |
| 0.3 | 0.0876 | 0.0935 | x0.94 |
| 0.4 | 0.0604 | 0.0676 | x0.89 |
**Reblock gives no gain here (slightly worse) -> keep it dropped.** Sparse error vs LPIPS gate: rho 0.2 (13%) FAIL, rho 0.4 (6%) PASS: pass threshold sits somewhere between ~6% and ~9% attention error per call
(useful as a cheap pre-screen). Not tried: sparse on step 1 (rho 0.5-0.6) — needs the GPU gate.

## 3. N=5376 fused GEMM tuning (out: K=7168, fc2: K=14336), baseline 140-149 TOPS vs torch._int_mm 184 TOPS; to be MEASURED after GPU resume
Current kernel: tile GMxGN = 4x4 (32 rows x 64 cols), acc 128 GRF, A 4x4 + B 4x8 GRF per stage x2 stages (96) -> ~224/256 GRF, SMR=64 super-rows.
| # | change | GRF estimate | extra memory | expected effect / risk |
|---|---|---|---|---|
| 1 | finer SMR sweep (24, 48, 96) and swap WG-fast dimension (n fastest vs m fastest) | same | none | cheap; L2 reuse for N=5376 (84 n-tiles) |
| 2 | prefetch ring: `lsc_prefetch` of A/B tile ks+4 (L2) in addition to the register double buffer | +0 | none | hides L2->L1 latency on long K; low risk |
| 3 | 3-stage register buffer with tile 2x4 (acc 64, A 8, B 32 -> 40 x3 = 120) | ~190 | none | more loads in flight; intensity drops (2*256+4*512)/8 = 320 B/dpas vs 192 now |
| 4 | tile 4x3 / 3x4 (acc 96) for N=5376 (112 n-tiles of 48) | ~170 | none | finer waves; intensity (4*256+3*512)/12 = 213 B/dpas (worse) |
| 5 | WG-level sharing through SLM (8 threads load one 64x(8*... ) A/B slab cooperatively) | +0 GRF | 20-40 KB SLM per WG (A 64 rows x 64 B + B 256 cols x 64 B per k-step x 2 buffers) | cuts L1/L2 traffic 4-8x; barrier cost; largest effort, most likely route to 185 TOPS |
| 6 | split-K (2) for fc2 only (K=14336) to double the tile count | same | fp32 partial 2 x M x N x 4 B (not acceptable: 667 MB) | rejected on VRAM |
Order: 1 -> 2 -> 3 (each a one-line macro change + test_xgemm.py on 15520x5376x{7168,14336}); 5 only if 1-3 stay below ~165 TOPS. Success = fused >= torch._int_mm + epilogue (7.6 ms out, 14.1 ms fc2).

## 4. Precomputed conditioning (no text encoder on the diffusion server)
- Why: the text-encoder (24.3 GB) -> diffusion-model (21.6 GB) swap costs D2H 11.7 s + H2D 61.6 s per cold start / per --cache-none run, and both GPU faults of today (09:48 TLB, 13:09 CAT bcs) happened in/after it.
- Code (written, NOT run): custom_nodes/h3_cond_cache.py (H3CondSave, H3CondLoad), bench/encode_cond.py (encode-only graph), run_pih3.py with COND_CACHE=1 (node 6 -> H3CondLoad, CLIPLoader removed).
- Procedure after GPU resume: (1) fresh server (no diffusion model loaded) -> encode_cond.py (loads only the text encoder, writes cond/<sha1>.pt); (2) bit-exactness check: encode the same prompt twice and compare the saved tensors; compare H3CondLoad output with the
  in-graph MiniMaxH3ImageToVideo conditioning (tensor equality); (3) restart once WITHOUT ever loading the text encoder (graphs use COND_CACHE=1) -> every generation (also --cache-none) skips the swap: per-generation time ~100 s -> ~30 s.
- The server that ran the encode step has the text encoder resident: either restart once (an extra start/stop boundary, risky today) or run encode_cond.py on the OTHER card in a separate server (GPU1 use = human decision; proposal only).
- Practical note: for a new prompt the user pays ~73 s (swap) outside the 14.6 s figure; whether the vendor's 14.6 s is a warm number is unverified.

## 5. Server operation proposal (human decision pending)
- Start the server ONCE per session and reuse it; no restarts between experiments. Knobs that need no restart already exist as files read per call: sparse.cfg (attention modes/rho), xg.cfg (fused GEMM on/off, with in-place re-layout), mlp_chunk.cfg (MLP row chunk).
  Build-time options stay environment variables (XG_LIB, XFA_LIB, INT8_CHUNK_MB). Add one script `bench/cfg.sh key value` to write these files atomically so A/B drivers never touch env or process state.
- Alternating A/B, quality-gate generations and steady-state measurements all run on that one server; stop only at the end of the session (restart.sh refuses when the kernel log shows a GPU error in the last 10 min).
- Resets today clustered at server start/stop and model swaps, so fewer start/stop boundaries = fewer chances.

## 3b. N=5376 GEMM sweep — MEASURED (2026-12-09 ~01:10-01:28 UTC, GPU0 03:00.0, 200 W, server stopped, health check clean before, kchk clean after)
30 variants (GM 2/4 x GN 3/4/6 x SMR 16..128) x {out K=7168, fc2 K=14336}, M=15520, N=5376; all numerically equal to the _int_mm reference (rel 1e-5).
Best: GM4 GN4 SMR48 = 8.55 ms / 140 TOPS (K=7168); GM4 GN4 SMR32 = 15.82 ms / 151 TOPS (K=14336); the current default (SMR64) is within 0.5-3% of best. torch._int_mm alone: 6.5 ms / 184 TOPS and 12.9-13.1 ms / 185 TOPS (without the epilogue).
GM=2 variants 87-100 TOPS, GN=3/6 <= 129 TOPS. **Parameter tuning of this kernel structure is exhausted: no variant beats the default meaningfully, and none reaches _int_mm.** Remaining route = design item 5 (SLM sharing, large effort) or keep the hybrid (fused only for N >= 16384).

## 6. Stage-1 re-prioritisation (monitor review 2026-12-09; GPU-free, 見積もり unless marked)
**N=5376 fused GEMM dropped from the time table.** out+fc2 = 3.6 T of 12.0 T per layer (30%), already on torch._int_mm at ~185 TOPS (faster than our 140-151). Fusing them would only save the int32 write-back: epilogue total 1.72 s x output-element share ~18% = ~0.3 s, at most ~0.5 s even if the kernel matched _int_mm. SLM-sharing (large effort) is therefore NOT pursued (< 0.5 s).

**Element-wise chain per DiT block (from comfy/ldm/minimax/model.py DiTBlock.forward; R = one [15491 x 5376] bf16 tensor = 166.5 MB; B60 ~400 GB/s -> one R-pass ~0.42 ms; LayerNorm avg 0.87 ms = 2R matches):**
| # | current kernels (per block-step) | traffic | fusion candidate | measured time now (prof.txt, 2 steps, older profile) | est. saving |
|---|---|---|---|---|---|
| F1 | RMSNorm(x) -> h.mul_(1+scale).add_(shift) per modality segment -> ConvRot Hadamard -> `_quant_rows` (feeds qkv, again for fc1) | 2R + 4R + 2R + 1.5R = 9.5R | ONE ESIMD kernel: read x (+ per-row scale/shift of its segment), RMSNorm, modulate, Hadamard, row-quant, write packed A8p + sa: 1.5R | LayerNorm 0.30 s + Binary mul/add 0.73 s + share of `_k` 0.72 s (Hadamard) and `_quant_rows` 0.45 s ~0.6 s | **~1.3 s** (192 instances x ~3.3 ms, minus new kernel cost) |
| F2 | fc1 out [M,28672] -> SiLU x gate (swiglu) -> Hadamard -> quant (fc2 input) | 5.3R w + 5.3R r + 2.7R w + 5.3R + 4R ~ 22R | fc1 epilogue emits swiglu directly (2.7R bf16), then one Hadamard+quant row kernel; (needs gate/up in the same tile: fc1 weight rows interleaved at repack time) | SiluFunctor 0.29 s + share of `_k`/`_quant_rows` ~0.5 s | **~0.5 s** |
| F3 | out_proj / fc2 output -> `_mod_gate` addcmul_ (x += gate*out) | write R + 3R | gate-residual in the GEMM epilogue (read x, write x; per-row gate by segment) | AddcmulFunctor 0.29 s | **~0.2 s** |
| F4 | q/k RMSNorm + rope (comfy_kitchen rms_rope_split_half_, in place) -> pack_q/k/v + seg_* (attention packing) | 4R + packing | merge rope output into pack_q/pack_k (write packed directly) | pack 0.38 s + seg 0.26 s + rms/reduce ~0.3 s | ~0.3-0.5 s |
| F5 | D2H/H2D copies (unpatch_model 917 / partially_unload 209 / _quantized_apply 56 calls; D2H 1.6 s, H2D 0.57 s) | - | identify which are needed when weights are resident (PROF_STACK run) and skip the rest; overlap with compute is unmeasured | 2.2 s (overlap unknown) | 0-2.2 s (bounded below by unknown overlap) |
Sum F1-F4 ~2.3-2.5 s (computed from byte counts and the older profile; to be MEASURED), F5 unknown: stage-1 total ~ -2.5 s to -4.5 s => sample 23 s -> ~18.5-20.5 s, i.e. the stage-1 target (~20 s) is reachable from these known items, N=5376 GEMM not needed.
Next measurable step (needs the GPU, server running with PROF=1 PROF_STACK=1, one profiled generation): a time-ordered kernel trace of one block to confirm the chain above and find who calls the D2H copies.

## 7. Priority (decision-ready)
1. F1 (norm+modulate+Hadamard+quant fused) ~1.3 s, medium effort (one ESIMD kernel, bandwidth-bound, easy to verify against the existing path).
2. F5 D2H call-site audit: 0-2.2 s, low effort (profile + skip), also reduces copy-engine activity around the GPU-fault-prone path.
3. F2/F3 epilogue extensions ~0.7 s, medium effort (needs gate/up interleave at repack).
4. Attention to 4-5 s on one card: no known route; two-card token split (docs/TWO_CARD_ESTIMATE.md) is the only candidate -> human decision (GPU1 use, 120 -> 200 W cap).

## 8. F1 fused kernel — implemented and unit-tested on GPU1 (2026-12-09; level_zero:1 = 08:00.0, cap 120 W unchanged; server on GPU0 untouched; kchk clean before/after each run)
Files: xfa/f1_lib.cpp (`f1_prep`: RMSNorm -> per-row modulate (sc1 = bf16(1+bf16(scale)), sh = bf16(shift) tables + per-row mod index) -> ConvRot Hadamard 256 as 4 radix-4 butterfly stages in registers -> row int8 quant + DPAS packing; one thread per row, 3 passes, bf16 intermediate roundings as in the torch path), bench/test_f1.py.
- Numerics vs the torch path (M=15491, K=5376, outlier channel included): row scale rel error 0 (exact); int8 values equal 99.978%, max |dq| = 1, 0 elements with |dq| >= 2 (the 0.02% are rounding ties from the different fp32 summation order of the 256-point transform vs the bf16 matmul). Pad rows get scale 1 and zeros.
- Speed (GPU1, 120 W cap, so absolute numbers are NOT GPU0 numbers): fused 2.08 ms vs CURRENT model path (rms_norm + per-segment mul_/add_ + Hadamard matmul in 4096-row chunks + xg_quant) 4.88 ms = x2.35, saves 2.8 ms per instance x 192 instances (qkv and fc1 inputs, 96 block-steps) = **~0.54 s** (見積もり for GPU0; the earlier -1.3 s estimate was too high: the current chain is already only 4.9 ms, not ~9). Bandwidth bound is 0.62 ms (1.5R at 400 GB/s) -> the kernel runs at 120 GB/s: one thread per row is latency-bound (15491 threads, 3 passes, Hadamard recomputed in pass 3). Upper bound of this item if tuned to the bandwidth limit: (4.88-0.62) x 192 = ~0.8 s.
- NOT integrated yet. Integration (next server restart, together with PROF=1 trace and the quality-gate precompute): patch DiTBlock.forward so norm1/mod/qkv-input quant (and norm2/mod/fc1-input quant) call f1_prep and hand (Ap, sa) to the fused GEMM; needs the fused GEMM entry that accepts pre-quantised activations (fused_linear currently quantises inside), the per-row mod index from mod_segments, and a fallback to the old path when K/N conditions fail.

## 9. Trace measured (2026-12-09 02:19-02:24 UTC, GPU0 03:00.0 200 W, server restarted once with PROF=1 PROF_STACK=1 PROF_TRACE=1; 2nd generation profiled = 1 sample, 2 steps, E7 + fused GEMM + MLP chunk; kchk clean, journal clean; profiled wall 150 s because tracing, device times are real)
Trace file /data/xepiflow/prof_trace.json (636 MB, not committed). Device time by kernel family (device busy 24.0 s of 26.0 s span):
| family | s | calls | note |
|---|---|---|---|
| fused GEMM XG (qkv, fc1) | 5.35 | 564 | |
| attention FAI2 / FAS | 4.90 / 1.95 | 49+49 | |
| torch._int_mm GEMMs (out, fc2; >1 ms) | 2.86 | 909 | |
| **Hadamard matmuls (torch gemm <1 ms)** | **1.41** | 7129 | ConvRot 256-point rotation as 15488x256 @ 256x256 matmuls, 4096-row chunks: F1 removes the qkv/fc1 part, F2 the fc2 part |
| other elementwise/copy | 1.31 | 28547 | many 1-10 us kernels (mod-vector prep etc.) |
| elementwise Binary (mul/add: modulate, swiglu mul) | 0.92 | 4283 | |
| `_k` Triton (3.57 ms x2 per block in the attention phase) | 0.88 | 739 | not yet identified: runs between qkv GEMM and pack_q/k: candidate = rms/rope or sparse builder |
| memcpy D2H / H2D / D2D | 0.57 / 0.48 / 0.10 | 1765 / 1230 / 877 | |
| micro_sdpa, Addcmul (gate), seg_*, _epilogue, LayerNorm, cat, SiLU, _quant_rows, Reduce, pack_q/k/v, XQ, radix sort | 0.39, 0.34, 0.31, 0.31, 0.30, 0.29, 0.29, 0.30, 0.23, 0.22, 0.19, 0.14 | | |
**F5 (D2H) revised: 0.57 s D2H + 0.48 s H2D total, all at the very start of the sample (t < 0.8 s, GPU otherwise idle) except one 20 ms copy at the end.** Callers: `Module._apply -> Parameter.to` (905 calls, 0.20 s), `_quantized_apply -> Parameter.to` (56 calls, 0.21 s), 8 large `copy_` of 154 MB tensors (0.14 s). The earlier 1.6 s figure came from a different (swap-containing) profile. => F5 worth <= ~1.0 s, not 2.2 s; it is serial startup cost (ModelPatcher moving parameters although everything is resident).
**New finding (not in the earlier table): 42 `F.linear` calls of shape [15491,7168]x[7168,5376] run in bf16 through `forward_comfy_cast_weights` (aten::mm 543 ms, 12.9 ms each) plus 172 weight-sized `cast_to` copies of [5376,7168] (432 ms)** = ~1.0 s (device time, overlap unknown). These are out-projection-shaped layers that are NOT on the int8 fast path (bf16 weights or an unpatched module in the model); which modules they are is not yet identified (needs module names at call time). If they can legitimately run int8 (or at least skip the weight cast copy) the saving is ~0.5-1.0 s; quality-sensitive (these layers are bf16 in the checkpoint on purpose?) -> check the checkpoint first.
Time-ordered chain of one block-step (from the trace, step 1): FAI2 -> out_proj int_mm 12.7 ms -> 3x Addcmul gate (1.2 ms main) -> LayerNorm 1.37 ms -> ~14 tiny mod-vector kernels + 2x Binary 0.8 ms (modulate) -> [qkv: 7-9 chunks of Hadamard matmul 0.12 + XQ 0.12 -> XG 21.8 ms] -> 2x `_k` 3.57 ms -> pack_q 1.9 / pack_k 1.6 / pack_v 2.6 ms -> attention. MLP per 4096-row chunk: Hadamard 0.12 + XQ 0.12 -> XG 7.7 ms -> SiLU 0.64 + Binary mul 0.89 -> Hadamard 0.31 + _quant_rows 0.26 -> int_mm 1.85 + _epilogue 0.19 (x2 for K=14336 split) -> D2D copy 0.21 (chunk concat; avoidable by writing into out slices) -> Addcmul gate.
Updated stage-1 table (all 見積もり, from this trace): F1 ~0.5-0.8 s (Hadamard matmul 1.41 s + XQ/_quant_rows part + LN + Binary part replaced), F2 ~0.5 s (SiLU+mul+Hadamard+quant of fc2), F3 ~0.2 s, D2D chunk-concat removal 0.1 s, F5 <= 1.0 s, new bf16-layer item <= 1.0 s (needs checkpoint check), `_k` 0.88 s unidentified (investigate next: if it is the Hadamard/quant Triton for N=5376 layers it folds into F1/F2). Sum of identified items ~2.3-3.5 s -> sample 23 s -> ~19.5-20.7 s: stage 1 (~20 s) remains reachable but with less margin than the earlier table claimed.

## 10. Device-timeline gap analysis of prof_trace.json (2026-12-09; bench/trace_gaps.py, bench/trace_xfer.py; GPU-free)
- Sampling window 26.04 s: device busy (union) 24.01 s, idle 2.04 s = **7.8 %** (> the 5 % threshold for graph/command-list work). Gaps: >1 ms: 171 gaps = 989 ms; 100 µs–1 ms: 3097 = 682 ms; 20–100 µs: 5542 = 286 ms; <20 µs: 49 038 = 78 ms. Kernel durations do not overlap (overlap factor 1.000; single in-order queue).
- Biggest idle contributions precede/follow host<->device copies (Memcpy D2M 1765 calls 566 ms, M2D 1230 calls 482 ms) and CatArrayBatchedCopy (302 ms gap before M2D).
- Call-site attribution (time-containment on the issuing thread): ComfyUI weight-cast machinery dominates: `cast_bias_weight/forward_comfy_cast_weights` 346 copies 180 ms + 394 ms idle; QuantizedTensor `_handle_copy_` 42 copies 285 ms; `_quantized_apply` 56 copies 206 ms; `uncast_bias_weight` 8 copies 140 ms; scalar/.item/.cpu copies without python frame 1262 copies 219 ms + 249 ms idle. Total ≈1.05 s copy + ≈0.87 s preceding idle ≈ **1.9 s (見積もり: not all removable)**.
- Interpretation: these are per-op weight casts of the offloaded/partially-loaded modules (part of the VRAM-pressure state of that trace run) plus a few scalar syncs. Under a verified FULL load (today's gate-v2 state) most of them should vanish; verify with a fresh PROF trace in the next restart bundle (PROF_TRACE=1) rather than assume.
- Remaining 7.8 % idle excluding those: small gaps (<100 µs, 54 k gaps, ≈0.36 s) are launch latency → addressed only by graph/command-list replay (design-only; SYCL graph with in-place xfa kernels is nontrivial because the kernels take raw queue pointers).
- Device time by kernel (window): XG 5344 ms (564), FAI2 4903 (49), gemm_kernel(_int_mm) 4268 (8038), FAS 1949 (49), VectorizedElementwise<8> 1414 (4310), rms_rope `_k` 714 (200), micro_sdpa 392 (452: DWD/Sol attention), D2M+M2D 1048, _epilogue 310, _quant_rows 297, LayerNorm 302.
