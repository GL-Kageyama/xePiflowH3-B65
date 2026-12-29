# End-to-end record (PiFlow 2-step H3 864x480x124, models loaded, prompt pre-encoded). Metric = "[denoise]" line (first predict_noise -> end of sample), GPU0 (0000:03:00.0, 200 W), E6 config (QK-INT8 + bf16 PV, dense), XG fused GEMM on.
Why the metric changed (2026-12-10): under `--cache-none` the 21.8 GB weight upload (230 copies of 36-147 MB, 0-9.0 s of the trace window) happens INSIDE CFGGuider.sample before the first FAI2 kernel, so memwatch "< sample" = 32.5 s = ~8.5 s upload + 24 s denoise. Earlier cache-on numbers (25.05 s) excluded the upload because the model was already resident. The 7.7 s gap is protocol, not a regression: trace after last big copy: span 25.09 s, device busy 23.51 s.
| date | change | denoise s (A/B alternating, n) | notes |
|---|---|---|---|
| 12-08 | E6 baseline (cache-on) | 25.05 (n=8, memwatch sample) | old protocol, equivalent to denoise-only |
| 12-10 | E6, F1 off | 24.07 / 23.99 (n=2) | --cache-none, full load |
| 12-10 | E6, F1 on | 23.48 / 23.65 (n=2) | -0.4 s; quality gate v2 pending |
First-use repack+self-check of 108 fused layers is inside the denoise window: 0.5 s steady, 1.2-2.1 s on the first sample after restart (should move to model load).
Hash note: first two runs after a restart can differ from steady-state runs (f1off1 = warm hash, f1off2 = new hash); compare only steady-state runs.
| 12-10 | E6 + F1 + HQ2 (DPAS H16xH16 Hadamard+quant for out_proj/fc2), hq.cfg off/on alternating, n=3 (+warm-up) | off 23.48/23.49/23.50 -> on 23.14/23.18/23.15 | **-0.33 s**, deterministic (hash eca689b6 vs 1d652833, each 3/3); PSNR(off,on)=23.7 dB (= noise floor); quality gate v2 pending |
| 12-10 | + F1 Hadamard on DPAS (f1_prep2), HQ2 on in both, n=3 | f1dpas off 23.17/23.24/23.25 -> on 23.07/23.00/23.02 | -0.2 s; **current best E6: 23.0 s** (from 24.0 at F1 off/HQ off, i.e. -1.0 s total); hash deterministic 3/3; quality gate v2 for the combined config running |
| 12-10 | **E6 + F1 + HQ2 + F1-DPAS: gate v2 PASS** (E6_F1HQ2on n=4, seeds 6-9: per-seed LPIPS-floor -0.011,-0.014,-0.024,-0.0; mean -0.0123, SE 0.005, dPSNR +0.7 dB) | 23.0 s denoise (23.00-23.07, n=3) | best quality-passing config so far (E6 = QK-INT8 + bf16 PV, dense, both steps); wall incl. load ~39 s |
| 12-10 | (not adopted) E6 stack + INT8 PV blocks 1-35 / 1-49 | 21.3 / 20.65 s | gate v2 n=8 FAIL (+0.028 / +0.032 > 0.02); speed shown only to size the attention-bytes lever (INT8 V = -2.3 s) |
| 12-10 | + `_sig` content-signature cache per (data_ptr, numel) per run (removes a GPU->CPU sync + gather per fused linear call), sgc.cfg off/on alternating, n=3 | off 23.14/23.05/23.08 -> on 23.03/22.96/22.97 | **-0.10 s**, bit-identical output (hash 53e8fd50), no quality gate needed. Tests the hypothesis "per-call host syncs cost seconds": rejected, 0.1 s. **current best: 23.0 s (22.97-23.03)** |
Launch-env note (2026-12-10): a restart WITHOUT `XPU_INT8=1 SPARSE_ATTN=1 MLP_CHUNK=4096 MLP_CHUNK_RT=1 MEMWATCH=1` loads and runs but the fused path is off (`[firstuse] 0 layers`): denoise 34 s. The first A/B of sgc.cfg ran in that wrong configuration and was discarded; see memory `server-launch-env`.

## 2026-12-10 Phase 3: dedicated DiTBlock engine, cursor method removed (card0 level_zero:0, 200 W)
- block_f1.py: `fwd_engine` calls fused kernels directly (F1 prologue -> XG GEMM with explicit row offsets into the F1 pool -> RMS/rope -> attention -> out_proj via HQ2/_int_mm -> MLP chunks with fc1 XG, swiglu, fc2). `_PRE` / `pre_marker` / `_pre_linear` cursor and stride-marker code removed from int8fast.py; sparse_xpu block-index/layout side effects are now invoked explicitly via `mm._note_block_hooks`.
- Correctness: check mode rel err 3.31e-3 / 3.47e-3 / 1.32e-3 (same as before), output video hash 53e8fd50 identical to pre-engine.
- Speed: denoise 22.96-23.13 s (6 runs) = unchanged vs cursor version (22.95-23.04): the cursor wrapper was not a seconds-scale cost. Engine is now the base for layout/fusion work.
- Pitfall: a first engine attempt without the sparse hook silently ran dense attention (hash 997bc280, 22.6 s) -- a faster-looking but different result; direct runs without the A/B script cfg give 24.1 s (dense torch attention). Always compare hashes.
- Remaining Phase 3: offline weight packing + dedicated loader (needs bake through LakonLab adapter patches), HQ2->GEMM layout unification (GEMM-level measured no gain for out_proj/fc2).

## 2026-12-10 Phase 3: load-phase prepack (card0 level_zero:0, 200 W; sparse.cfg {"dense_blocks":[0],"mode":"xfa","sparse_steps":[0,1]}, f1/hq/f1dpas/sgc on, 864x480x124, same seed, bench/prepack_ab.sh PAIRS=3)
- block_f1.prepack_all: after weights are resident and BEFORE the first predict_noise, relayout the 100 fused-eligible layers (qkv, fc1) to the XG layout in place and self-check each against torch._int_mm with a synthetic activation (same 2e-3 criterion). Enabled by file /data/xepiflow/prepack.on (hook in release_ws predict_noise).
- Result: [denoise] off 23.12/23.09/23.04 s -> on 22.45/22.51/22.40 s (-0.6 s), output hash 53e8fd50 identical in all 7 runs.
- Honest accounting: the work is moved, not removed: load-phase prepack cost 0.77 s per model load (outside the [denoise] window, which by definition starts when weights are on device). Total load+denoise is 23.12 -> 23.2 s (no E2E gain); only the in-window metric improves. A true offline bake (packed weights on disk, no relayout at load) would remove the 0.77 s from load too -- not yet done.

## 2026-12-10 Phase 3: offline bake + dedicated loader (card0 level_zero:0, 200 W; UNVERIFIED after GPU error)
- block_f1.bake_dump (bake.on): writes final post-adapter tensors of every patched key (LoRA-merged+requantised INT8 out/fc1/fc2, adaln set-patches incl. bias) + XG-packed qkv/fc1 -> /data/xepiflow/baked/h3_pi2step_xg.safetensors (19.4 GB, 661 tensors, 100 packed layers) + .json manifest.
- custom_nodes/baked_weights.py "Load Baked Weights": per-layer assign (a whole-model load_state_dict resets absent mixed-precision Linears to weight=None -> crash, found and fixed), drops the corresponding patches, tags the model object (`dm._xepi_baked`) so prepack skips relayout; BAKED=<prefix> in run_pih3.py inserts the node.
- Pitfall found: a process-global env flag made an UNbaked run skip relayout -> wrong output (hash 4123df6b). Replaced with per-model tag.
- Results before the GPU error: baked runs [denoise] 22.42-22.64 s, hash 53e8fd50 identical to unbaked (7 of 8 runs); one baked run gave hash 35470d11 (cause unknown, not reproduced in 3 repeats, kchk clean at that time). load-phase relayout 0.76 s -> 0 layers; first-use repack 8 layers ~0.05 s remain.
- 2026-12-10 09:08 UTC: card0 engine reset (ccs, timedout job seqno=80 in server pid) during an unbaked 'nby' run. Results from that point are INVALID; bake/loader acceptance needs re-verification after the human recovers the GPU. No SIGKILL / reset done by Claude.

## 2026-12-11 bake re-verification on card1 (0000:08:00.0, 120 W -- NOT comparable with the 200 W rows above)
sparse.cfg {"dense_blocks":[0],"mode":"xfa","sparse_steps":[0,1]}, f1/hq/f1dpas/sgc/prepack on, 864x480x124, seed 1, COND_CACHE=1, bench/bake_ab.sh (alternating nb = unbaked, bk = baked), kchk clean every run:
| run | [denoise] | load-phase relayout | hash |
|---|---|---|---|
| warm (nb) | 32.37 s | 100 layers 2.56 s | 53e8fd50 |
| nb1/nb2/nb3 | 25.76 / 26.19 / 26.29 s | 100 layers 0.77 s | 53e8fd50 x3 |
| bk1/bk2/bk3 | 26.12 / 26.18 / 26.19 s | 0 layers 0.01 s | 53e8fd50 x3 |
Result: baked output is bit-identical to the unbaked path (7/7 runs); denoise window equal (both prepacked); the 0.77 s load-phase relayout is gone. The earlier single 35470d11 hash (card0, before the engine reset) did NOT reproduce in 3 baked + 3 unbaked repeats here; cause unresolved (card0 data, not excluded to be related to the card0 fault).
120 W baseline for this configuration: ~26.2 s.
