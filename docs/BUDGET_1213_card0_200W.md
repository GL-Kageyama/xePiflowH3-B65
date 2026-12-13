# Time budget of the FAT production run, card0 0000:03:00.0, 200 W (2026-12-13)
Trace: PROF=1 PROF_RUN=2 PROF_STACK=1 PROF_TRACE=1 (CPU+XPU profiler, shapes+stacks), server restart.sh default (FAT, XFAT_NB=12), seed 6, same config as pf_e2e.sh. Runs of the same server: run0 26.76 s (warm-up, not used), run1 (profiled) , run2 (unprofiled, same server) **20.67 s** (baseline 20.60 s, n=6). Files: /data/xepiflow/prof_trace.json (card0), prof.txt, prof_stack.txt (the card1/120 W traces were renamed *_1212_card1*). Scripts: bench/c0_budget.py (window), bench/c0_classify.py (classes, FLOP, bytes), bench/trace_other_win.py (call sites, window-restricted).

## Window and overheads (what is counted, what is not)
- Window = first F1 kernel (start of the first block of the first predict_noise) to the last kernel before the 295 ms gap that ends the sample. Events before it (22 938 events, 0.446 s device time) are the load-phase prepack self-check (outside [denoise]; excluded).
- Device time in window: sum of kernel durations 20.176 s; union (overlapping events counted once) 20.095 s => **0.081 s is concurrent (copy engine under compute), not double counted below by using the union only in this sentence; the class table uses sums, so it over-counts by ≤0.08 s (0.4 %)**.
- Profiled device timeline span 20.47 s: idle between kernels 0.38 s (1.8 %). Unprofiled wall 20.67 s: the profiled span is within 1 % of it, i.e. the profiler (CPU+XPU+shapes+stacks) does not lengthen the device timeline measurably (the GPU runs behind the host, host ≥ not the bottleneck). The only profiler cost is outside the window (the profiled call took 143 s wall incl. profiler start/stop/analysis; not used).
- => **CPU/GPU synchronisation + host gaps ≤ 0.57 s of 20.67 s (2.8 %): upper bound on any host-side saving. Nothing here is sync-bound.** The 70 D2H copies (0.214 s) are the visible sync points.

## Budget by class (device time inside the window; n = kernel launches; FLOP/bytes from traced shapes; elementwise bytes assume bf16 = 見積もり)
| class | s | % | n | work | effective | bound | omit-completely bound | realistic (見積もり) |
|---|---|---|---|---|---|---|---|---|
| Attention FAT (98 calls, 81.0 ms mean) | 7.935 | 39.3 | 98 | 6.88 TFLOP-eq/call (QK int8 3.44 + PV bf16 3.44) = 674 T | 85 TOPS-eq; ideal at peak 52.6 ms (QK 17.5 + PV 35) => 65 % of peak | compute (XMX + softmax ALU); ABL5/NOSTORE ablations: not store-bound | 7.9 | −0.5…−1.0 (kernel work so far: PIPE, LWG, SLM, ADDR all ≤0.1 s) |
| XG GEMM qkv/fc1 (int8) | 5.287 | 26.2 | 272 | 836 T | 158 TOPS (qkv 160, fc1 165 on the large calls) vs 197 peak = 80 % | compute (0.04 TB/s of 0.456) | 5.3 | −0.5…−0.9 (ideal at 197 TOPS 4.24 s) |
| gemm_kernel (_int_mm out_proj/fc2, small, bf16 mm) | 2.359 | 11.7 | 2 697 | 328 T | 139 TOPS (large shapes 170-178) | compute | 2.4 | −0.2…−0.4 (earlier XG-for-out/fc2 test: no gain) |
| Quant + Hadamard (HQ2, F1) | 0.672 | 3.3 | 2 760 | – | – | latency/bandwidth mix | 0.7 | −0.1 |
| Attention pack q/k/v | 0.591 | 2.9 | 294 | read 3x222 MB, write packed | ≈ 4.8 ms/call | bandwidth | 0.59 | −0.3 (fuse into rope/qkv epilogue) |
| Elementwise swiglu (silu, mul_) | 0.577 | 2.9 | 282 | ≈220 GB | ≈380 GB/s = 84 % of 456 | bandwidth | 0.58 | −0.35…−0.45 (fuse into fc1 epilogue / HQ2 prologue) |
| Other elementwise/reduce | 0.456 | 2.3 | 9 245 | 40 GB | 88 GB/s, 49 µs mean | launch/latency | 0.46 | −0.2 |
| Norm + RoPE (_k2, rms) | 0.427 | 2.1 | 339 | 8 GB | 19 GB/s | latency (1.26 ms/call) | 0.43 | −0.1 |
| cat/index/gather | 0.385 | 1.9 | 1 964 | (shape-based bytes unreliable: 509 GB/s > peak) | – | bandwidth/launch | 0.39 | −0.2 |
| int8 dequant epilogue (_epilogue) | 0.365 | 1.8 | 2 320 | – | 157 µs/call | bandwidth | 0.37 | −0.3 (absorb in GEMM) |
| micro_sdpa (Sol/DWD decoder) | 0.353 | 1.7 | 450 | small shapes | – | latency | 0.35 | −0.1 |
| modulate/gate addcmul | 0.311 | 1.5 | 1 050 | 102 GB | 330 GB/s | bandwidth | 0.31 | −0.2 (fuse) |
| copy_ dtype/layout | 0.230 | 1.1 | 3 419 | 58 GB | 250 GB/s | bandwidth/launch | 0.23 | −0.15 |
| D2H copy (sync points) | 0.214 | 1.1 | 70 | – | 3 ms mean | **sync** | 0.21 | −0.2 |
| H2D/D2D memcpy | 0.014 | 0.1 | 790 | | | | 0.01 | 0 |
| sum of device durations | 20.176 | | | | | | | |
| host gaps / not device-busy (20.67 − 20.095) | ≈0.57 | 2.8 | | | | sync/host | 0.57 | −0.2 |

Call sites of the non-GEMM/attention time in the window (1.97 s attributed, bench/trace_other_win.py): swiglu `apply_input_act` mul_/silu 0.28+0.20+0.05+0.04 s; `uncast_bias_weight` copy_ 0.22 s (375 copies; weight-cast machinery still present in the window); `_mod_row` addcmul_ 0.21 s; rope for the Sol/DWD decoder `_rms_rope1` (copy/mul/cat/mean/pow/addcmul) ≈0.45 s; `refine@sol_h3` ≈0.13 s; rope_freqs cat 0.06 s.

## Time budget for the remaining −6.0 s (20.60 -> 14.6 s)
Lossless / equivalence-only items (numerics differ only in rounding; gate v2 reruns once for the final stack): realistic sum of the column above ≈ −2.5 s (optimistic −3.8 s): attention kernel −0.5…−1.0, XG/_int_mm −0.7…−1.3, fusions (pack, swiglu, epilogue/dequant, modulate, rope, copies, D2H) −1.5…−2.0 — every item needs its own kernel work, each is 0.1…0.5 s, i.e. at or below the E2E resolution (±0.15 s) individually.
=> 14.6 s is NOT reachable by lossless kernel work alone: ≥ 2.2 s must come from reducing the computation itself.

## The five compute-reduction hypotheses against the evidence (this session's measurements marked *)
1. **Adaptive attention sparsification** (attention = 8.9 s incl. pack/decoder). Prior gate v2 results (E6 stack): E7 (step 2 sparse rho 0.4) +0.0282 (SE 0.019, n=8, FAIL by 0.4 SE), E8 (0.6/0.4) +0.1229 FAIL; speed of E7 vs E6 −1.8 s. Only this lever has a plausible 2-2.5 s. Being retested on the FAT stack in this session (see results appended below).
2. **Inter-step reuse** (PiFlow has 2 steps): *measured relL2 between step-0 and step-1 q/k/v of the same block, 5 blocks (s0_/s1_ captures, S=15491): q 0.57-0.93, k 0.56-0.83, v 0.66-1.39 => step-1 tensors are NOT close to step-0 ones; reuse of K/V, scores or block outputs has no basis. Rejected, not implemented.
3. **Layer/step-wise INT4/INT8**: existing results (W4_PLAN Results 2-5): W4A4 layer error 0.06-0.35 (budget ≈0.03), W8A4 with the best scheme 0.04-0.2, only W4A8-GPTQ reaches 0.012-0.055 but there is no s4xs8 DPAS (no compute saving), K-split f=0.1 on qkv only saves ≈0.15 s. INT8-PV (attention) failed gate v2 (+0.028/+0.032). Not repeated.
4. **MLP activation sparsity**: *measured on real fc2 inputs (blocks 2/25/47, 2048 rows x 14336, raw basis): dropping the lowest-energy tiles of 256 channels x {1, 32, 128} rows gives activation error 0.14-0.29 at 10 % dropped and 0.25-0.42 at 20 % (per-token 1 x 256 tiles are the best case and are not DPAS-friendly). Budget ≈ 0.03 => rejected by ~5-10x.
5. **Removing inter-kernel data movement**: the whole movement/elementwise/epilogue/launch cluster is 3.2 s (16 %); realistic removal ≈ −1.5…−2.0 s (table). Lossless; this is the largest safe item.

## Result of the E7-on-FAT retest (card0 0000:03:00.0, 200 W) and a GPU fault — STOPPED at the fault
Config E7 = {"dense_blocks":[0],"step_cfg":{"0":{"mode":"xfa"},"1":{"mode":"xfa_sparse","rho":0.4}}} on the FAT stack (libfat.so mapped, hash 30ceebc7 != dense FAT 64c56a2b, 0 xfa errors). Completed before the fault: preflight run 22.66 s, seed 6 **21.65 s** (dense FAT baseline 20.60 s) => the existing sparse path (xfa_sparse2 + FAS kernel of the FAI2 lineage + selection staging) is **0.9-1.1 s SLOWER than dense FAT**; its earlier −1.8 s gain was measured against the slower FAI2 dense kernel. Hypothesis 1 therefore needs a FAT-based sparse kernel to have any speed value, and its quality status is unchanged (E7 +0.0282 n=8 FAIL, E8 FAIL). No gate score was produced (seed 7 job never completed).
**03:37:06 UTC card0: "Engine memory CAT error [18] class=ccs guc_id=9" + 862 "Fault response: Unsuccessful -ENOENT" lines, devcoredump created** during the seed-7 generation of that gate (the server then hung; client + gate scripts were SIGTERMed by me, the server was NOT touched, no SIGKILL, no reset/rebind). Evidence: /data/xepiflow/quarantine/evidence_*_card0_E7FAT_seed7/ (kernel log, logs; devcoredump not readable by this user). Results overlapping the window are invalid by the standing rule; seed 6 + preflight were completed before it. Cause not identified: the job was running the sparse config for the first time on this stack, but a fault in the sparse kernel is a hypothesis, not a finding.

## 2026-12-13 FAT-native sparse attention (card1 0000:08:00.0, 120 W only; kernel-only, no server, no 200 W number)
card0 recovery check: NOT recovered — the server from the E7 gate (pid 1318024) is still running with queue_running since 03:36 and the CAT-error window of 03:37:06 is unresolved; I did not stop it (safe_stop would SIGTERM a hung GPU job) and did not start a card0 job. card1: gpu_health ALL PASS. Because restart.sh/safe_stop act on the single ComfyUI server, no server-based E2E (and so no fusion E2E) was run; kernel-level work only.
**Design (xfa/fat_lib.cpp -DSPARSE, libfat_sp.so, production libfat.so untouched):** per (head, group of QGS=8 query blocks = 128 queries) a compact list of kept 16-key block indices + count (built by xfat_mklist; K/V/V^T packing layout unchanged = no KV rearrangement, no gather buffer). The kb loop runs over the list (outer loop, trip count cnt), the DPAS body is the FAT body unchanged (24 DPAS/block, no branch inside), ring/prefetch NB=12 keeps its depth: the block index of the next block (knext) is read two blocks ahead from the list and used for the j>=24 prefetches. ISA of the loop (FATILi12EE, -DSPARSE): 331 instr (dense FAT 326), dpas 24, mov 37 (30), load 27, no spill stores, numGRF 256.
**Correctness:** keep 100 % list: output bit-equal to dense FAT (all elements); keep 50 % / 25 %: relL2 vs a float masked-softmax reference built from the same lists 0.0051 / 0.0059 mean (max 0.0107 / 0.0091), same level as the dense kernel (0.0075).
**Micro-benchmark (bench/fat_sp_bench.py; fixed pseudo-random mask, NOT a quality configuration; real q/k/v of block 10 step 0, S=15491 H=56; mask-list generation 0.3-0.6 ms INCLUDED in total; pack (5-6 ms, packs ALL K/V) included; ms per call, card1/120 W):**
| keep | run=8 blocks: attn / pack+mask+attn (5-call) / sustained mean (60 calls) | run=1 (scattered): same |
|---|---|---|
| 100 % | 92.7-100.3 / 103.4-107.1 / 107.5 | 92.6-100.1 / 103.5-106.7 / 107.5 |
| 75 % | 74.6-79.8 / 84.0-85.8 / 86.5 | 72.9-77.3 / 81.7-83.6 / 84.1 |
| 50 % | 54.8-55.0 / 60.8 / 61.2 | 52.9-53.1 / 58.9-59.1 / 59.4 |
| 25 % | 28.4 / 34.5 / 34.6 | 27.5-27.7 / 33.7-33.8 / 34.0 |
=> time falls linearly with the kept fraction (no occupancy/prefetch penalty), the 100 % list build costs nothing vs dense FAT (107.5 sustained both). Floor at 25 % keep is the fixed 6 ms pack + 0.3 ms mask. Rough size: skipping 50 % of the KV tiles in all 98 calls = about −46 ms x 98 = −4.5 s (card1/120 W units; the 200 W figure is not measured, the ratio is not assumed).
**Which tiles can be skipped (offline, bench/sp_est.py, fp32, 10 real q/k/v files x 8 heads = 80 head-samples, group 128 queries x 16-key blocks, relL2 of the attention output vs dense; the dense INT8 FAT kernel itself has ~0.0075; relL2 is a proxy, no gate result):**
| rule | keep | mean relL2 |
|---|---|---|
| oracle exact block mass, top-f | 0.75 / 0.50 / 0.25 | 0.012 / 0.039 / 0.100 |
| oracle top-p (1−δ mass) δ=0.005 / 0.02 / 0.05 | 0.71 / 0.55 / 0.42 | 0.0056 / 0.019 / 0.045 |
| pooled mean-q·mean-k, top-f | 0.75 / 0.50 / 0.25 | 0.040 / 0.083 / 0.173 |
| sampled m=8 queries, top-f | 0.75 / 0.50 / 0.25 | 0.030 / 0.066 / 0.140 |
| sampled m=32 (25 % of QK work) top-f | 0.75 / 0.50 / 0.25 | 0.018 / 0.047 / 0.114 |
| sampled m=32 top-p δ=0.005 / 0.02 / 0.05 | 0.70 / 0.54 / 0.41 | 0.012 / 0.030 / 0.061 |
Reading (this data only): even the exact-mass oracle at this granularity needs keep ≈0.55 for relL2 0.019; the cheap estimators lose a factor 1.5-3 in error at equal keep; the estimator, not the kernel, is the bottleneck. Per-head spread is large (earlier sparse_alloc.json: p10 head error ≈0.00-0.02 at rho 0.4 vs median 0.06-0.15), so head-adaptive keep is the lever. Whether a given relL2 passes gate v2 is NOT known (E7 FAS rho 0.4: median relL2 0.04-0.15, gate +0.0282 FAIL at n=8).

## 2026-12-13 offline granularity / selector studies (card1 0000:08:00.0, fp32 torch, 10 captured (step,block) files x 6-8 heads, ONE generation (seed 6); no kernel change, no server; files docs/sp_gran_1213.txt, docs/sp_proj_1213.txt; scripts bench/sp_gran.py, sp_gran_eval.py, sp_proj.py)
**Oracle keep fraction at equal error vs query-group size QG and KV tile KT** (exact block mass, smallest set covering 1-delta; upper bound for any selector; 60 head-samples; mean keep at attention relL2 <= 0.01 / 0.02 / 0.04):
| QG \ KT=16 | 0.01 | 0.02 | 0.04 | KT=32 @0.02 | KT=64 @0.02 |
|---|---|---|---|---|---|
| 128 | 0.660 | 0.565 | 0.450 | 0.595 | 0.621 |
| 64 | 0.621 | 0.524 | 0.412 | 0.556 | 0.584 |
| 32 | 0.595 | 0.498 | 0.385 | 0.531 | 0.560 |
| 16 | 0.564 | 0.468 | 0.359 | 0.506 | 0.537 |
| 8 | 0.523 | 0.430 | 0.326 | 0.475 | 0.507 |
=> shrinking QG 128 -> 8 lowers the oracle keep at relL2 0.02 from 0.565 to 0.430 (−24 % relative, −0.135 absolute); larger KV tiles are worse (16 -> 64: +0.056). No granularity gives a large step: the "union of KV tiles grows with the Q group" effect exists but is moderate; the oracle itself needs keep ≈ 0.43-0.57 for 0.02 error. Out_proj view (head contribution / ||Y_total||, same grid): keep for 0.005 is 0.395 (QG128,KT16) ... 0.276 (QG8,KT16); NB per-head contributions of different heads add roughly in quadrature (56 heads: x ~7.5 if all heads are sparsified at the same level). Per file (QG128/KT16, 0.02): 0.42 (s1_b2) ... 0.79 (s0_b40 first run)/0.66 (s1_b40): block 40 is the least sparse, block 2 the most. Residual-stream error NOT evaluated (hidden states/gates were not captured). Even/odd query-group parity: relL2 0.0235 vs 0.0246 (a consistency check only; NOT a seed split — a seed split needs captures from a second generation).
**Low-dimensional selector (QG128, KT16, top-p delta 0.02 on estimated mass; m strided sampled queries per group; selector cost = m/128 * d/128 of the dense QK work):**
| estimator | keep | mean relL2 (p90) | cost |
|---|---|---|---|
| oracle (reference) | 0.55 | 0.019 | exact P |
| PCA(K) d=128, m=32 | 0.540 | 0.030 (0.057) | 25 % |
| PCA d=64, m=32 | 0.588 | 0.027 (0.039) | 12.5 % |
| PCA d=32, m=32 | 0.626 | 0.035 (0.049) | 6.3 % |
| PCA d=16, m=32 | 0.685 | 0.037 (0.066) | 3.1 % |
| PCA d=8, m=32 | 0.757 | 0.047 (0.112) | 1.6 % |
| PCA d=64, m=8 | 0.550 | 0.055 (0.103) | 3.1 % |
| random proj d=64, m=32 | 0.507 | 0.075 (0.115) | 12.5 % |
| top-variance channels d=64, m=32 | 0.263 | 0.190 (0.478) | 12.5 % |
(Random / channel selectors under-estimate mass and stop early at the same delta; at equal error they would need far more keep than PCA — PCA dominates in this data, d=64 loses nothing vs d=128, d<=16 degrades; random d<=16 and channels are unusable.)
**Back-of-envelope, NOT a measurement:** PCA d=64, m=32: keep 0.59 + selector ~12.5 % of the QK third of the attention (~4 %) => attention ≈ 0.63 x dense => ≈ −30 ms x 98 calls ≈ −2.9 s (120 W units from the micro-benchmark proportionality; not measured at 200 W, projection / mask / PCA-basis / list-build cost not yet measured), at relL2 ≈ 0.027 (3.6x the dense INT8 kernel's 0.0075; the earlier E7 FAS runs had median 0.04-0.15 and FAILED gate v2 at +0.0282). With the −2.5 s lossless estimate that is ≈ 15.2 s: still above 14.6 s and with unknown gate outcome.
**Blocked / not done:** full-layer/step capture and per-(layer, head, step) Pareto + budget optimisation need a server run (the hung card0 server still occupies the single-server slot; stopping it was not authorised by the answer given) ; seed-separated calibration/evaluation; residual-stream error; fusion/data-movement E2E; selector fusion into FAT; skipping the packing of unused KV tiles.

## 2026-12-13 (later) non-uniform allocation and selector cost (card1, 120 W class; offline; docs/sp_alloc_1213.txt, bench/sp_alloc.py, bench/sp_sel_time.py)
**Allocation of the keep fraction over (step x block, head)** on the oracle Pareto points (5 delta points per head, out_proj-contribution error energy sum(e^2) as the budget, Lagrangian choice; 10 files x 6 heads; fitted and evaluated on the SAME capture, not seed-separated; oracle selector = upper bound): at the total error of uniform delta=0.03 the mean keep falls QG128/KT16 0.546 -> 0.479 (per file) / 0.481 (global), QG32 0.492 -> 0.421, QG8 0.431 -> 0.357; at uniform delta=0.1: 0.359 -> 0.254 (QG128, global), 0.264 -> 0.182 (QG8). Non-uniform allocation is worth ~0.07-0.10 keep at equal error energy; combined with QG 8 the oracle reaches ~0.36 keep at the error of uniform delta 0.03 (out_proj contribution error per head ~0.003-0.005 of ||Y||). Not extrapolated to unseen layers/heads.
**Selector cost, measured (unfused torch prototype, S=15491, H=56, m=32, d=64, bf16; card1):** PCA covariance 9.3 ms (bmm fp32) + eigh 30 ms (CPU fallback; static per-layer bases would remove it, stability unmeasured) + K projection 1.0 ms + sampled logits/softmax/block mass/top-p **397 ms** (everything materialised per head). That is 5x the attention itself: a fused kernel is mandatory, the torch prototype says nothing about achievable cost except that the exp/softmax of the sampled rows is the dominant item.
**Revised cost model (見積もり, not measured):** the sampled rows (m/128 = 25 %) need the QK at d/128 but the FULL softmax exponentials over all keys, i.e. 25 % of FAT's exp work, which does not shrink with d. If exp+QK are ~2/3 of the FAT time, the fused selector costs ≈ 0.25 x (0.35 + 0.33 x 0.5) ≈ 13 % of a dense attention call (≈ 10 ms at 200 W) rather than the 4 % assumed before; net for keep 0.59: ≈ −22 ms x 98 ≈ −2.2 s (not −2.9 s). Lower-cost variants to test: m=16, block-level pooled logits instead of per-key exp, or sharing the selection across the 2 steps' queries (not shown to be valid: q/k change 0.55-1.4 between steps).
**Status vs 14.6 s:** best case chain ≈ 20.6 − 2.2 (sparse, relL2 ≈ 0.027, gate unknown) − 2.5 (fusions) ≈ 15.9 s at 200 W (estimate). Not reached. The gating unknown is the mapping error budget -> gate v2 pass, which needs real generations with a fixed-mask-like emulation (server).

## 2026-12-13 Phase 1/2 (CPU only, no GPU touched; bench/sp_phase1.py, sp_phase2.py; docs/sp_phase1_1213.txt, sp_phase2_1213.txt)
Setup: 40 head-samples (10 captured step x block files, heads 3/17/31/45), keep 0.5 (top-f), 128-query groups, 16-key blocks, m=32 sampled queries per group, fp32. Train / evaluation split = even / odd query groups of the SAME generation (seed 6) — NOT a seed split (no second generation exists); 'xfer' = projections from the other step of the same block/head (step 0 <-> 1 shift). Metric: relL2 of the sparse attention output on the evaluation groups; recall = true attention mass inside the selected blocks. Oracle (exact block mass) 0.0302 / 0.958; full 128-d sampled-query estimator 0.0426 / 0.952.
| projection | d=8 | 16 | 32 | 64 |
|---|---|---|---|---|
| PCA(K) (same P for q,k) own | 0.1446 | 0.1042 | 0.0533 | 0.0437 |
| bilinear low-rank (P_q != P_k, closed form from Sq, Sk second moments) own | 0.1236 | 0.0659 | 0.0444 | 0.0426 |
| bilinear, projections from the other step (xfer) | 0.1422 | 0.0799 | 0.0526 | 0.0448 |
| PCA xfer | 0.1526 | 0.1024 | 0.0751 | 0.0496 |
| bilinear + key weights = true column attention mass (teacher) | 0.1242 | 0.0693 | 0.0446 | 0.0426 |
| learned (Adam, KL(true block mass || estimate), 40 steps, init bilinear; trained on even groups) | – | **0.0465** (recall 0.948) | – | – |
=> a covariance-aware bilinear projection with DIFFERENT P_q/P_k halves the d=16 error of PCA (0.104 -> 0.066) and reaches the 128-d quality at d=32 (0.0444 vs 0.0426); learning against the true block mass brings d=16 to 0.0465, i.e. 128-d quality with 1/8 of the dimensions. Cross-step transfer of fixed projections costs +0.003..+0.015 (d>=32: small), so static per-layer/head projections are plausible but NOT validated across seeds. Teacher weighting by column mass gave no gain over the plain bilinear form.
**Phase 2 (two-stage selection, d1 coarse -> boundary band b re-evaluated at d2=64, bilinear projections):** d8+64: 0.113 / 0.103 / 0.087 (b=0.1/0.2/0.4) — worse than single d16; d16+64: 0.0611 / 0.0579 / 0.0519 vs single d16 0.0659 and single d64 0.0426. At equal QK work the two-stage form is NOT better than a single better projection (d16+64 b=0.2 ≈ 29 effective dims -> 0.058, single bilinear d32 -> 0.044; learned d16 -> 0.0465). The exp work of the coarse pass is unchanged by the band. => two-stage selection rejected in this form (the under-estimation correction only reorders inside the band, which was the part that mattered).
**Phase 3 (analysis, nothing implemented/measured):** (i) RoPE: q/k used for the logits are post-RoPE (the captures are the attention inputs); RoPE rotates channel pairs by position-dependent angles, so a fixed projection does NOT commute with it: the projection must be applied after RoPE, i.e. fused into the epilogue of the existing rms+RoPE kernel (_k2) or into pack_q/pack_k, not into the QKV GEMM. (ii) d=32 uses exactly one int8 DPAS K-step (K=32): bilinear d=32 (quality of 128-d) needs no padding; d=16 (learned) would pad to 32 unless two heads/groups share a DPAS. (iii) the selector's cost is dominated by the exponentials of the m=32 sampled rows over all keys (25 % of FAT's exp work), not by d; d only shrinks the QK part. (iv) selection before packing allows packing only the kept K/V tiles: at keep 0.5 about half of the 6 ms pack per call (≈ −3 ms x 98 ≈ −0.3 s, estimate); requires pack_k/pack_vt to take the block list. None of this has been built or timed; the measured GPU facts remain: FAT sparse kernel time ∝ keep (card1/120 W), unfused torch selector 397 ms.

## 2026-12-13 Phase 1b (CPU only; card0 server still hung, nothing on GPU; bench/sp_phase1b.py, docs/sp_phase1b_1213.txt): INT8 selector, sampled-query count, keep sweep
Bilinear d=32 projection (even groups train, odd groups evaluated; same generation seed 6, 40 head-samples), relL2 of the sparse output vs dense, mean:
| keep f | oracle | m=32 fp32 | m=32 INT8 | m=16 INT8 | m=8 INT8 |
|---|---|---|---|---|---|
| 0.3 | 0.0725 | 0.0945 | 0.0945 | 0.1079 | 0.1270 |
| 0.4 | 0.0465 | 0.0642 | 0.0641 | 0.0747 | 0.0913 |
| 0.5 | 0.0302 | 0.0444 | 0.0443 | 0.0528 | 0.0672 |
| 0.6 | 0.0190 | 0.0300 | 0.0299 | 0.0373 | 0.0477 |
=> per-row INT8 quantisation of the projected sampled queries and keys costs nothing measurable (0.0443 vs 0.0444): the selector can run on INT8 DPAS. Halving the sampled rows costs about +0.008 (m 32 -> 16) and +0.023 (-> 8) at f=0.5; the exp work of the selector is proportional to m. Reading (error only): f=0.6/m=16 (0.0373) is more accurate than f=0.5/m=32 (0.0443) and halves the selector's exp work; with the unmeasured selector-cost estimate of ~10 ms per 32 rows (200 W) the attention cost per call would be f*81 + 10*m/32 ms: f0.5/m32 ≈ 50 ms, f0.6/m16 ≈ 54 ms, f0.5/m16 ≈ 46 ms (estimate only, selector cost unmeasured). The error budget that gate v2 tolerates is still unknown, so no operating point is chosen.

## 2026-12-13 PM: fused INT8-DPAS tile selector (card1/120 W kernel-only; NO 200 W measurement, NO E2E, NO quality gate)
Conditions: card1 (0000:08:00.0, 120 W), gpu_guard/flock, capture s0_b10 (H=56, L=15491, nkb=970, 122 groups of 8 blocks), bilinear d=32 projections trained on EVEN query groups of the same capture (not a seed split). All ms below are card1/120 W kernel timings (mean of 10 calls). Dense FAT-sp (keep 100 %) incl. pack = 107.5 ms on the same card.
Server: the hung card0 server was stopped with bench/safe_stop.sh (SIGTERM) after the human's authorisation. At 12:39:31 UTC (right after the SIGTERM) card0 logged `Engine reset engine_class=bcs guc_id=13` + `Fault response -ENOENT`; card0 is QUARANTINED (/data/xepiflow/quarantine/card0.json, evidence_20261213_1239_card0_server_stop_enginereset); no job was submitted to it. No error on card1 (0000:08:00.0) during any of the runs below.

### Kernels (xfa/sel_lib.cpp, not production)
- `xsel_mass`: S^T = K·Q^T, ONE int8 DPAS K-step (d=32), 2 DPAS / 16-key block / 16 sampled queries; logits stay in registers. Pass A: per-lane max over an SA-strided block sample (reference only), pass B: normaliser l over an SB-strided sample, pass C: p = exp2(s - (max + log2 l)) (normalisation folded into the exponent: one mad per row), per-block lane sum and a 16-block butterfly lane reduction -> block mass (fp32, 16 contiguous blocks per store). No logits buffer in global memory. Keys are quantised with ONE scale per 16-key block (so the per-row key scale disappears from the inner loop).
- `xsel_projk` / `xsel_projq`: bilinear projection as bf16 DPAS (32 DPAS per 16 rows), per-block (keys) / per-query (sampled queries) int8 quantisation and the DPAS-ready layout written directly.
- `xsel_list`: log-domain bisection (8 steps) for the count threshold (no sort), ascending compaction of kept block indices, last block always kept; writes the LST/CNT format of the FAT-native sparse kernel.
### Correctness
- SA=SB=1 (exact normaliser): block mass relL2 vs a torch fp32 reference on the same quantised data = 0.0000 (heads 3 and 31). SA=SB=4: mass relL2 0.15-0.25 (normaliser estimate) but the selected tiles overlap 0.96-0.97 with the exact selection; the CPU study (docs/sp_phase1c_1213.txt) shows the output-error cost of the sub-4 normaliser is +0.0004 relL2 (0.0447 vs 0.0443 at m=32, f=0.5), fp16 exp is lossless, a max-only normaliser costs +0.002.
- Projection kernels: keys relL2 0.0083 vs fp32 projection (same as the unfused torch path), sampled queries 0.0051 vs the torch path.
### Selector timing (m=16 sampled queries, kernel only, 120 W)
| step | ms |
|---|---|
| first version (256 GRF), m=32 | 12.6 |
| 128-GRF mode (8 threads/EU instead of 4) m=32 / m=16 | 9.0 / 5.5 |
| pass A on every 4th block (max is only a reference) m=16 | 4.08 |
| branch-free fast chunk + K-tile register ring PD=2 (ISA showed a per-block branch that serialised load->DPAS->math) m=16 | 3.5-3.6 |
| m=32, one thread handles 2 halves (K tile loaded once for 4 DPAS) | 5.7 (m=32 one half/thread 6.5) |
Ablations: removing exp2 from pass C does not change the time (4.06 vs 4.17 ms): the kernel is issue/latency-bound (~64 instr per 16-key block, 2 of them DPAS: DPAS-pipe occupancy ~8 %), not math-bound; fp16 exp/mad gave no speed-up (4.07 vs 4.09). m=8 gives no hardware saving with 16-lane DPAS (needs two groups packed in one lane set; not implemented). No spill in any variant (128 GRF).
### Projection and list
| | torch, unfused | ESIMD (120 W) |
|---|---|---|
| keys (56 heads x 15491 rows) | ~9.5 ms (all torch ops incl. layout) | 0.84 ms |
| sampled queries (m=16 / 32) | (included above) | 0.12 / 0.25 ms |
| tile list (8-step log bisection + compaction) | - | 0.90 ms |
### Total chain, one attention call (card1/120 W, projection+selector+list+pack+sparse FAT; error = per-head mean of relL2 of the sparse output vs dense, this capture)
| m | keep target (actual) | out relL2 mean / max-head | proj+sel+list+sparse attn | +pack | vs dense 107.5 ms |
|---|---|---|---|---|---|
| 16 | 0.3 (0.308) | 0.0948 / 0.238 | 35.6 | 42.6 | -60 % |
| 16 | 0.4 (0.408) | 0.0675 / 0.202 | 46.0 | 53.2 | -51 % |
| 16 | 0.5 (0.507) | 0.0492 / 0.184 | 56.6 | 63.5 | -41 % |
| 16 | 0.6 (0.607) | 0.0353 / 0.172 | 66.8 | 73.8 | -31 % |
| 32 | 0.4 (0.408) | 0.0612 / 0.170 | 48.9 | 55.9 | -48 % |
| 32 | 0.5 (0.508) | 0.0438 / 0.152 | 59.2 | 66.1 | -38 % |
Selector chain alone (projection + selector + list) m=16: ~4.3 + 0.1 + 0.9 = ~5.3 ms at 120 W (kernel-only selector 3.5). 200 W figures would be ~0.82x (the FAT 120 W -> 200 W ratio 25.2 -> 20.6 s) = about 4.3 ms: ESTIMATE only, not measured.
### What this does and does not show
- Measured: the selector costs ~5 ms/call at 120 W, i.e. ~7-8 % of a dense attention call and the sparse chain is -41 % at keep ~0.5 (m=16). Time is linear in keep as in the fixed-mask benchmark.
- NOT measured / unknown: gate-v2 pass at any keep (the relL2 above is a local metric), the per-layer/step behaviour (one capture, one layer, one step), the pack cost reduction (the union of kept tiles over 122 groups covers ~all key blocks, so skipping the packing of unused KV tiles gives ~nothing at these keep rates), E2E time. Estimated E2E at 200 W if every call behaved like s0_b10 at keep 0.5/m=16: attention+pack 8.5 s -> ~5.3 s, 20.6 -> ~17.4 s (ESTIMATE; 14.6 s needs keep ~0.25-0.3 on average, where the local error is 0.09-0.1+).

### Two-stage adaptive selection (CPU, docs/sp_phase1d_1213.txt; 40 head-samples, odd groups of the same generation, f=0.5, bilinear d=32 INT8)
Stage 1 = 8 sampled queries; top `ck` of tiles confident-keep, bottom `cd` confident-drop, the middle (u) re-scored with +24 queries and fills the keep budget. Cost = exp work relative to fixed m=32 = (8+24u)/32.
| config | relL2 | cost | oracle top-f tiles lost (stage-1 confident-drop set; for fixed rows: all tiles missed) |
|---|---|---|---|
| oracle | 0.0302 | - | 0 |
| fixed m=8 / 16 / 32 | 0.0639 / 0.0530 / 0.0443 | 0.25 / 0.50 / 1.0 | 0.131 / 0.100 / 0.077 |
| 2-stage ck=cd=0.25 | 0.0481 | 0.625 | 0.018 |
| 2-stage ck=cd=0.30 | 0.0495 | 0.55 | 0.028 |
| 2-stage ck=cd=0.35 | 0.0515 | 0.475 | 0.042 |
| 2-stage ck=0.2, cd=0.4 | 0.0551 | 0.55 | 0.062 |
Reading: at equal exp cost the two-stage rule is only ~0.0035 better than fixed m (0.0495 @0.55 vs 0.0530 @0.50), and it would add a second, irregular pass (re-scoring only the uncertain tiles, list-driven) to a kernel that is already issue-bound; the stage-1 confident-drop set loses 2-4 % of the oracle tiles. NOT adopted; a better lever is the non-uniform keep per layer/head (docs/sp_alloc_1213.txt: -0.07..-0.10 keep at equal error energy) and the cost of the selector is already ~5 ms/call at 120 W.

### Pack split and adaptive top-p (2026-12-13, after the selector)
- Pack parts (card1/120 W, s0_b10, kernel-only, `bench/pack_parts.py`, lib built with -DPACKPARTS): pack_qb 1.04 ms, pack_ka 1.25 ms, pack_vt 2.45 ms (sum 4.72 ms). Bandwidth bound for qb/ka ~0.6 ms, vt ~1.0 ms (reads 222 MB each, vt also writes 222 MB): potential ~2 ms/call (~0.18 s E2E at 200 W, ESTIMATE), mostly pack_vt (scalar 2-byte strided reads, one thread per (h,kb,j)). Not implemented.
- Adaptive top-p on the selector mass (CPU, docs/sp_phase1e_1213.txt, 40 head-samples, same-generation split): at equal mean keep it is NOT better than fixed-f (m=16: top-p 0.409 keep -> 0.0752 vs fixed 0.4 -> 0.0747; top-p 0.300 keep -> 0.1249 vs fixed 0.3 -> 0.1079). With a per-group variable list length it would also add load imbalance. Not adopted; fixed count threshold stays.

### pack rewrite (card1/120 W, kernel-only, bit-compared against the production pack on s0_b10)
- `-DPVT2` (thread per (head, 16-key block), 16 contiguous 256 B row loads, register transpose, contiguous 4 KB store): pack_vt 2.45 -> 1.29 ms, output **bit-identical** (VT compared word by word); whole xfat_pack 4.73 -> 3.57 ms (-1.16 ms/call ≈ -0.1 s E2E at 200 W, ESTIMATE). Not rebuilt into the production libfat.so (needs md5 change + gate/E2E decision).
- `-DPQK2` (ESIMD thread-per-row qb/ka): REJECTED: 6.5 ms each (5x slower, per-row scalar reductions) and not bit-identical (scales differ) -> do not use.

### m=8 lane-packing (two groups per 16-lane set): decided not to build (analysis from measured numbers)
Selector kernel m=16 = ~3.5 ms (120 W); packing two groups' 8 queries each into one lane set would halve it (~1.8 ms, -1.7 ms/call = -2.7 % of the 63.5 ms chain). CPU error at f=0.5: m=8 0.0639-0.067 vs m=16 0.0530 (+0.011..0.014). Spending the same 1.7 ms on keep instead (0.5 -> ~0.527 on the sparse attention slope, 0.9 ms per +0.01 keep... ) lowers the error by ~0.004-0.005. Net: m=8 saves 2.7 % time for +0.011 relL2; not a good trade at the error levels that matter, so m=16/32 stay.
The sparse FAT call itself (45 ms at keep 0.507 vs ~102 ms dense) already scales slightly better than linear in keep; remaining speed-ups now need keep to drop, i.e. selection quality / per-layer allocation / gate, which need the model server.
