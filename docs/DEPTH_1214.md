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
