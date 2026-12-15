# Depth-direction reduction study (PiFlow-style, applied to the Transformer depth) — 2026-12-14, card1 / 120 W

Quality gate v2 unchanged. Evaluation seeds (gate): 6-9, 1,3,4,5 -> **evaluation only**. Calibration / distillation data must use other seeds (11, 12, ...).
Model: MiniMax H3, 50 DiT blocks, hidden 7168, 2 steps (pass 0 / pass 1). Lossless stack running: HQ2S + D64 rope (best_1214).

## Instrumentation (実測 tooling)
- custom_nodes/block_f1.py `fwd_engine`: runtime file /data/xepiflow/depth.cfg {"skip":[[pass,block,"all|attn|mlp"]],"stats":true,"nblk":50,"stats_out":..}; pass counter = number of block-0 entries since the cfg changed. Off when the file is absent. Chunked fp32 statistics, one host sync per pass.
- custom_nodes/depth_dump.py (LatentDump output node: nested latent -> /data/xepiflow/depth/<tag>.pt), bench/depth_run.py (workflow up to LatentDump, no decode, ~41 s/run), bench/depth_sweep.py, bench/depth_cmp.py.
- Determinism check: reference run twice, the stats run and a warm-up run give **bit-identical** final latents (video (1,24,37,30,54), audio (1,32,2,207)).

## Phase 1 results so far (seed 6)
**Residual-stream statistics** (docs/depth_stats_seed6.json; per pass, per block: |x|, |d_attn|, |d_mlp|, |d_block|, cos(d_block, d_block_prev), cos(d_attn, d_mlp)):
- |x| grows from 2e4 (block 0) to 5e7-7e7 (block 49), dominated by massive-activation channels => the relative update norm |d|/|x| is a poor redundancy measure.
- relative update |d_block|/|x|: 0.04-0.07 in blocks ~7-14 (both passes), 0.09-0.13 at block 21, 0.36-0.60 in blocks 28-42, 0.4-1.1 at the end.
- cos(d_block, d_block_prev) is ~0 except blocks ~5-8 (+0.6-0.7): consecutive blocks do not push the stream in the same direction (no "slowly-varying" depth trajectory at the global level).
- cos(d_attn, d_mlp): +0.2 in blocks 7-14, **-0.6 ... -0.83 in blocks 28-42**: attention and MLP updates of the same block largely cancel there (pass 1 stronger than pass 0).
**Single-block skip, final latent error** (pass 0 only, blocks 0-34 completed, bench/depth_sweep.py; docs/depth_skip_all_s6_step0_b0-34.jsonl): relL2 of the final video latent vs the unskipped run: block 0/1 ≈ 1.0; blocks 2-5 0.40-0.54; **minimum 0.30 (block 15), median 0.45, max 0.64 (block 29)**; blocks 29-34 0.52-0.64. Audio latent 0.10-0.65.
- => no single block is individually "free": even blocks with 4-6 % relative residual update change the final latent by 30-45 %.
- **Numerical floor in latent space (実測, same seed 6, only HQ2S and D64-rope switched off = rounding-level change, run after a clean restart; post-restart determinism checked: ref_a == ref_c bit-identical): relL2 video 0.221, audio 0.064.** A change of ~1e-3 per linear thus moves the final video latent by 22 %: the single-block skip errors 0.30-0.45 are only 1.4-2x this floor (block 15: 0.30 = 1.4x), blocks 0/1 (1.0) and 29-34 (0.5-0.64) are clearly above it. The xg.cfg-off floor run crashed the card (see GPU_RESETS 13:30), so only this floor exists.
- (old note, now partly answered) Missing: the numerical floor in latent space (same seed, numerically equivalent implementation, e.g. xg.cfg off / hqs.off): the gate's own floor is large (LPIPS(dense_xgoff, dense) mean 0.154, PSNR 23.3 dB), i.e. this sampler amplifies rounding-level changes strongly, so 0.30-0.45 may be only 1-2x the floor. This must be measured before any conclusion (needs GPU; blocked, see below). Also missing: pass 1 sweep, attn-only / mlp-only skips, multi-block skips, gate-metric (LPIPS-floor) for the least harmful skips.

## GPU incident during the sweep
2026-12-14 12:56:01 UTC card1: "Engine memory CAT error [18] class=ccs guc_id=2" + engine reset (ccs), 310 kernel-log lines, during run sw_all_0_35 (skip block 35 of pass 0). Server job still queue_running (hung), server NOT killed, sweep driver SIGTERMed, card1 quarantined (evidence /data/xepiflow/quarantine/evidence_20261214_1256_card1_CAT_depth_skip35). Third CAT on card1 today (02:42 dense baseline run, 06:34 xsel run, 12:56 depth skip): **the faults occur on dense paths too, roughly every 4-6 h of heavy use (~100-150 full generations) — not specific to xsel/skip; likely a card1 / driver / PCIe-x4 issue, root cause unknown.** 35 skip runs + 5 reference runs before it were clean.

## Phase 2-4 plan (not started; needs the floor + gate-metric first)
Candidates: (a) layer merging by linear combination of existing weights (data-free; 2 blocks -> 1), (b) low-rank block merging (W_merged x + U V^T x), (c) 2->1 block distillation on teacher intermediate states + final output, (d) step-1-only light transformer. Phase 3: train/merge directly in the W4A4 domain (existing 310-332 TOPS INT4 GEMM), trajectory-level loss (final latent of both steps), not per-layer error.
Training estimate (見積もり, to be verified): teacher-state generation needs the full model per sample (~25 s at 120 W per 2-step sample, plus ~0.3 GB per stored block state of 15491x7168 bf16 = 222 MB per tensor) -> distilling one 2->1 block with ~200 samples of block I/O pairs: ~2 h of teacher runs + storage 0.2 TB if all states stored (stream instead); student training holds the block weights (INT8 ~0.7 GB + bf16 master 1.4 GB) + activations for one block (15491 tokens x 7168 x ~30 tensors ≈ 7 GB with checkpointing) -> fits 24 GB only when the teacher is not resident (offline states). Data: 200-1000 prompts/noise seeds (disjoint from gate seeds).

## Phase 4: time budget (理論値, 200 W basis 20.60 s; per block-pass ≈ (20.60 - ~1.0 non-block)/100 = 0.196 s, 見積もり from docs/BUDGET_1213_card0_200W.md; both passes reduced equally)
| blocks removed per pass | % | removed block-passes | saving (s) | 20.60 -> |
|---|---|---|---|---|
| 5 | 10 | 10 | 1.96 | 18.6 |
| 10 | 20 | 20 | 3.92 | 16.7 |
| 15 | 30 | 30 | 5.88 | 14.7 |
| 20 | 40 | 40 | 7.84 | 12.8 |
| 25 | 50 | 50 | 9.80 | 10.8 |
Overheads (見積もり): a merged block replaced by one block: 0; low-rank correction rank r on the 4 linears: 2*r*(K+N)/(2*K*N) of each GEMM => r=256: ~7 % of the merged block time (≈ +0.014 s per merged block-pass); a step-1-only light transformer replaces 50 blocks by its own cost.
Needed: 14.6 s needs -6.0 s. Implementation-only (lossless) work gives -0.32 s measured at 120 W (24.84 -> 24.52), estimated total -2.0...-2.5 s; the remainder -3.5...-4.0 s needs ~18-20 % fewer block-passes (~9-10 blocks per pass) **if** the error of removing them stays inside gate v2 — unknown; the single-block skip data above says plain removal is not enough (0.30-0.64 final-latent error before the floor is known).
Separation of effects: lossless implementation work (reported in PARETO_1214.md) vs model changes (this document) are tracked independently and never added before both are measured on the same stack.

## Phase 1, part 2: attn-only / mlp-only single skips, step 0 vs step 1 (seed 6, final-latent relL2 vs unskipped; floor = video 0.221 / audio 0.064; 実測, card1 120 W)
Files: docs/depth_skip_attn_s6_b5-20.jsonl (blocks 5-20, both passes, 32 runs), docs/depth_skip_mlp_s6_partial.jsonl (pass 0: blocks 5-20; pass 1: blocks 5-11 only, run stopped by a fault).
| skipped part | pass | n | video min / median / max | audio min / median / max |
|---|---|---|---|---|
| attn | 0 (step 0) | 16 | 0.28 / 0.40 / 0.50 | 0.08 / 0.17 / 1.45 |
| attn | 1 (step 1) | 16 | **0.10 / 0.12 / 0.16** | 0.04 / 0.12 / 1.13 |
| mlp  | 0 (step 0) | 16 | 0.24 / 0.36 / 0.46 | 0.07 / 0.13 / 0.36 |
| mlp  | 1 (step 1) | 7  | **0.07 / 0.09 / 0.11** | 0.04 / 0.06 / 0.08 |
- Step 1 is much less sensitive than step 0: every single attn-only or mlp-only skip in blocks 5-20 of step 1 changes the final video latent by less than the numerical floor (0.22). Step 0 skips are 1.1-2.3x the floor. (Part of this is structural: the step-1 policy output enters the final latent with the final step size, the step-0 output also determines the step-1 input.)
- Audio latent: most step-1 skips 0.04-0.12 (floor 0.064), outliers when attn is skipped in blocks 5 (1.13), 12 (0.59), 14 (0.32), 18 (0.37), 20 (0.40); block 5 attn also hurts audio in step 0 (1.45) -> keep blocks <= 5 and these attention blocks.
- **Consequence for the time budget**: removing work in step 1 only is the promising direction (a per-step depth schedule / "step-1-only light transformer"). Single skips are NOT additive: multi-block step-1 skips (all, attn-only, mlp-only; e.g. blocks 6-20, 5-29) must be measured next (bench/depth_multi.py is ready), then the gate (LPIPS-floor, 8 seeds) for the candidates that stay near the floor. Estimated saving of k blocks removed in step 1 only: k x 0.196 s (200 W basis; 見積もり): 10 blocks 1.96 s, 15 blocks 2.9 s, 25 blocks 4.9 s; attention-only skips save about 0.125 s per block (見積もり: FAT 81 ms + pack + qkv/out GEMMs).

## Fault log of the study (card1, all on the 120 W card; card0 remains quarantined)
12:56 CAT (skip all block 35, pass 0, after 40 runs of the server session); 13:30 abort (xg.cfg off, 3rd run of the session); **14:22 CAT (skip mlp block 12, pass 1, after ~55 runs of the session)**. With the 02:42 and 06:34 faults: 5 faults in 12 h. Observation (not a proof): CAT 12:56 and 14:22 each occurred after ~40-55 consecutive full generations in one server session with the model reloaded each time (--cache-none, ~20 GB weights streamed per run; peak reserved 24.5-25.1 GB of 25.7 GB = >95 % warning on every run). Hypothesis to test later: resource/fragmentation drift over many reload cycles. Mitigation to try: restart the server every <= 20 runs (costs ~2.5 min each).

## Phase 1 (daf4 #3): multi-block skips in step 1 only (seed 6, measured 2026-12-15, card1/120 W)
Step 0 untouched. Values = relL2 of the final latent vs the unskipped run of the same seed (floor: video 0.221, audio 0.064). Protected (never skipped): attn of 5,12,14,18,20. Raw: docs/depth_multi_s6.jsonl.

| id | skipped in step 1 | #blocks (all-equiv.) | video | audio |
|---|---|---|---|---|
| A1 | attn 6-11 | 6 attn | 0.174 | 0.131 |
| A2 | attn 6-21 minus protected | 12 attn | 0.193 | 0.451 |
| M1 | mlp 6-11 | 6 mlp | 0.142 | 0.150 |
| M2 | mlp 6-20 (contiguous) | 15 mlp | 0.162 | 0.426 |
| M3 | mlp 6,8,..,20 (non-contiguous) | 8 mlp | 0.151 | 0.146 |
| B1 | all 6-11 | 6 | 0.183 | 0.124 |
| P13/P15/P16/P17 | B1 + one block | 7 | 0.181/0.184/0.179/0.185 | 0.129/0.207/0.208/**0.604** |
| N10 | all 6-11,13,15-17 | 10 | 0.188 | 0.619 |
| N15 | N10 + 19,21-24 | 15 | 0.239 | 0.544 |
| N20 | N15 + 25-29 | 20 | 0.398 | 0.718 |
| N25 | N20 + 30-34 | 25 | 0.430 | 0.630 |

Findings: (1) video stays at/below the floor up to ~10 blocks, leaves it at 15 (0.24), 1.8x floor at 20; (2) audio is NOT additive: block 17 alone raises audio 0.12 -> 0.60 -> protect 17 (and 15,16 mildly: ~0.21); (3) non-contiguous beats contiguous for audio (M3 0.146 vs M2 0.426); (4) the gate (LPIPS-floor, PSNR) has NOT yet been run for any candidate: latent relL2 is only a screening metric. Time numbers here are whole-job wall clock (incl. load), not the E2E metric.
Server note: first prompt after a restart once failed with "The program was built for 1 devices" (JIT, no kernel error); a retry passed. card1: SIGTERM stop of the hung server 137215 produced a bcs engine reset at 08:42:36 (teardown); guard PASS at 08:53.

## Modality-asymmetric skips (daf4 #4), step 1 only, seed 6, card1/120 W  [measured: latent relL2; EMULATION, no time saved yet]
Model structure (read from comfy/ldm/minimax/model.py): ONE packed stream [text 92 | cond | audio 414 | video 14985] = 15491 rows, shared weights in all 50 blocks; modality enters only via the adaLN tag (3 mod rows) and RoPE positions. Video = 96.7 % of rows, audio 2.7 %. Video rows are the LAST segment -> "non-video rows" = contiguous slice x[:va]. MLP/norm/out_proj are row-wise, so a video-row skip drops them exactly; audio queries need K/V of ALL rows, so K/V (2/3 of the qkv GEMM output = 20 % of the block GEMM MACs) of video rows must still be produced.
Modes (custom_nodes/block_f1.py, exact emulation of the real implementation: video rows keep their value, text/audio rows run the full block, K/V of video rows still computed): vmlp = video MLP update skipped; vattn = video attention update skipped; vall = both.
| id | spec (step 1) | video | audio |
|---|---|---|---|
| V1 | vmlp 6-20 | 0.155 | 0.104 |
| V2 | vattn 6-20 | 0.218 | 0.109 |
| V3 | vall 6-20 (15 blocks) | 0.236 | 0.154 |
| V4 | vall 6-11,13,15-17 (10 blocks, incl. 17) | 0.175 | 0.123 |
| V5 | vall 6-29 (24 blocks) | 0.636 | 0.526 |
| V6 | vall 6-34 (29 blocks) | 0.425 | 0.493 |
| V7 | vall 5-34 (30 blocks) | 0.438 | 0.509 |
Comparison, same blocks, whole-row skip (all rows incl. audio): N10 audio 0.619 vs V4 audio 0.123 -> the audio collapse came from skipping the AUDIO rows, not from the video update. M2 (mlp, all rows, 6-20) audio 0.426 vs V1 0.104.
Estimated saving per fully skipped video-row block (vall), 200 W basis, NOT measured: per block-pass 0.196 s minus the K/V GEMM (~20 % of GEMM MACs) minus the 506-row audio/text work -> ~0.17-0.18 s; V4 (10 blocks) ~1.7-1.8 s, V3 (15 blocks) ~2.6 s. Implementation still to do: sliced rows for MLP/out_proj (M=506), K/V-only qkv (needs a weight-row-sliced or split GEMM), q_len=506 attention (FAT assumes q_len = kv_len; fallback SDPA 506x15491 per head).
Non-monotone: V5 (6-29) is worse than V6 (6-34): errors interact; blocks 21-29 hurt video. Not yet gated: LPIPS-floor/PSNR for any V-config.
Process note: the server loads custom nodes from /data/xepiflow/ComfyUI/custom_nodes/ (a COPY, not the repo): copy block_f1.py there before restart (first V1/V2 runs without the copy were no-ops, relL2 exactly 0, discarded).
