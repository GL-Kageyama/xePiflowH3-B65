# Alternating A/B on ONE server (cache-on, E7 config), 2026-12-08 15:44-16:08 UTC, GPU0 (03:00.0, 200 W cap), n=8 pairs each, kchk clean after every run
Server started once (restart.sh gate), warm-up generation incl. text-encoder swap: clean. Wall times have 1 s resolution (run_pih3 prints rounded seconds). Raw log: docs/ab13_alternating_AB_1208.log.
| factor | wall median off -> on | sample median off -> on | paired result | peak alloc off -> on | reserved (steady) off -> on |
|---|---|---|---|---|---|
| MLP row chunk (4096) | 25.6 -> 26.0 s (first off run 129 s = outlier) | 22.74 -> 22.95 s | on faster in 1/8, median -0.4 s | 23.87 -> 23.20 GB | 24.74 -> 24.20 GB (94.3%) |
| fused GEMM (N>=16384) | 27.0 -> 26.0 s | 24.23 -> 23.09 s | **on faster in 8/8, median +1.0 s** | 23.32 -> 23.20 GB | 24.51 -> 24.20 GB |
Conclusions: fused GEMM = -1.0 s wall (-1.1 s sample), confirmed; MLP chunking costs ~0.2 s but saves 0.67 GB peak / 0.5 GB reserved (kept: reserved <= 95% target met, 94.3%).
Reserved max of 25.95 GB (101%) in the log comes from the first (post warm-up) run's allocator pools, not from steady state. Not covered: interaction of the two factors (each A/B ran with the other factor ON).

## E6 vs E7 alternating A/B (same server, 16:13-16:30 UTC, GPU0 200 W, n=8, fused GEMM + MLP chunk on, kchk clean after every run)
| config | wall median | sample median | reserved max |
|---|---|---|---|
| E6: QK-INT8 + bf16 PV both steps (dense step 2) | 28.0 s | 25.05 s | 23.85 GB |
| E7: step 1 same, step 2 sparse rho 0.4 | 26.0 s | 23.22 s | 24.21 GB |
E7 faster in 8/8 pairs: -2.0 s wall, -1.8 s sample (wall has 1 s resolution). Quality: both pass the LPIPS gate on n=3 SALTs (E7 margin 0.0012, thin). Raw: /data/xepiflow/ab14.log

## INT8_ROWS 4096 vs 2048 (2026-12-09 01:34-01:55 UTC, same restarted server, GPU0 200 W, n=8, int8_rows.cfg runtime override, kchk clean)
First pair excluded (post-warm-up allocator state: off 30.1 s with reserved 25.19 GB = 98%; on 27.0 s). Pairs 2-8: wall 26.0 vs 26.0 s (1 s resolution), sample median 22.90 (4096) vs 23.07 s (2048): no speed difference (+0.17 s for 2048 within noise). peak alloc 23.59 vs 23.19 GB at first pair then both 23.19; steady reserved 24.10 GB in both. Keep INT8_ROWS=4096. Server restarted 01:30 (restart.sh gate, int8fast.py with int8_rows.cfg deployed); warm-up generation 122.5 s clean.

## QUALITY GATE UPDATE 2026-12-09 — E7 FAILS with more SALTs (decision rule unchanged: mean LPIPS(approx,dense) <= mean LPIPS(dense_a,dense_b) + 0.02, LPIPS alex, 8 frames)
- Original manifest (cache-none protocol, SALTs 101-404): noise 0.1059 -> threshold 0.1259. E6 (QK-INT8 + bf16 PV both steps, no sparse): 0.1073 PASS (n=4). **E7: 0.1347 FAIL (n=4)** (the earlier "pass by 0.0012" was on n=3 and did not hold with the 4th SALT). D, E1-E5 FAIL as before.
- New cache-on runs (SALT bases 510-560, 6 SALTs, unique SALT per run; deviation from the old protocol: dense_a/dense_b are two executions with different SALT, noise per SALT [0.106, 0.106, 0.026, 0.117, 0.133, 0.124] -> mean 0.102, threshold 0.122): E7 0.1644 FAIL, **E8 (step 1 sparse rho 0.6 + step 2 sparse rho 0.4) 0.3081 FAIL (far)**. The noise value 0.026 at base 530 shows this variant's noise floor is erratic, so absolute levels are not comparable with the old protocol; the verdicts (E7 FAIL, E8 FAIL) hold in both.
- **Consequence: E7 is NOT an adopted configuration. The only quality-passing attention configuration is E6 (QK-INT8 + bf16 PV in both steps, dense): measured 28.0 s wall / 25.05 s sample (alternating A/B, n=8) on GPU0 at 200 W.** Sparse attention (any rho tried) fails the gate.
E7 speed (26.0 s) must not be quoted as a quality-passing result.

## QUALITY GATE v2 (2026-12-09, deterministic server) — supersedes the dense_a/dense_b gate
- Server state requirements found today: `--cache-none` + `COND_CACHE=1` (text encoder never loaded) + `release_ws.py` (workspaces freed after each sample) → every run is a FULL model load (20.0 GB, ~40 s wall per job). Any partial load (lowvram offload) makes dense non-reproducible; the gate script aborts on a non-full load.
- Dense is bit-reproducible in that state: 7/7 identical frames (hash 6a0abe0957) + controls dense_a==dense_b bit-identical in all 5 seeds checked (LPIPS 0.0000).
- Old noise floor (0.10–0.13) was NOT randomness: it is the sampler's amplification of any numerical difference. A numerically equivalent dense (fused GEMM off; rel diff ~1e-4) gives LPIPS 0.154 mean (PSNR 23.3 dB) vs dense over 8 seeds → the old absolute rule "≤ 0.02 above noise-free dense" is unreachable even by equivalent implementations.
- Gate v2 rule (fixed before the n=8 data): PASS iff mean over 8 seeds of [LPIPS(approx,dense) − LPIPS(dense_xgoff,dense)] ≤ 0.02.
- Result (bench/gate2.sh, bench/gate2_eval.py; seeds 1,3,4,5,6,7,8,9): E6 +0.0167 (SE 0.021, dPSNR −0.5 dB) PASS (low power: seed 3 +0.132); E7 +0.0282 (SE 0.019, −0.7 dB) FAIL (≈0.4 SE above the line, not decisive); E8 +0.1229 (SE 0.016, −3.7 dB) FAIL (all seeds worse). Note: SALT does not change outputs (float32 resolution) and run_pih3 argv[5] is the SEED (earlier "seed" experiments all ran seed 2).
- Consequences: (1) previous E6-pass / E7-fail conclusions were made under a mis-specified noise floor; E6 remains the only config that passes, E7 is borderline (needs more seeds or a better statistic), E8 clearly fails. (2) Sparse-allocation search (T3) can now run against this gate; use head-wise/layer-wise allocations between E7 and E8 in strength.

## F1 quality gate v2 (E6 + block F1, seeds 6-9, 2026-12-10)
E6_F1on per-seed (LPIPS-floor) [-0.013, 0.024, -0.026, -0.006] mean -0.0051 (SE 0.011) n=4, dPSNR vs floor +0.4 dB -> PASS (E6 itself on the same 4 seeds: -0.021,0.062,-0.059,0.015; mean -0.0007). Low power (n=4); same pre-registered rule.

## Mixed-precision attention (INT8 P.V on selected blocks) under gate v2, 2026-12-10 (stack: E6 + F1 + HQ2 + F1-DPAS, step 1 and 2 dense-QK8)
| config | n | per-seed LPIPS-floor (seeds 6,7,8,9 | 1,3,4,5) | mean (SE) | verdict | denoise s |
|---|---|---|---|---|---|
| P8e: INT8 PV on blocks 1-35 | 8 | 6-9: .015 .020 .029 .006 | 1,3,4,5: -.021 .061 .098 .020 | +0.0284 (0.013) | **FAIL** | 21.3 |
| P8a: INT8 PV on blocks 1-49 | 8 | 6-9: .023 .015 .025 .002 | 1,3,4,5: -.014 .081 .103 .020 | +0.0319 (0.014) | **FAIL** | 20.65 |
At n=4 (seeds 6-9) both looked like PASS (+0.017); the pre-registered extension to the other 4 seeds reversed that (seeds 3,4: +0.06..+0.10). Not adopted. Real-q/k/v per-block relL2 (bench/attn_sens.py): bf16 PV 0.0055-0.0106, INT8 PV 0.0093-0.0167 (blocks 40/48 worst), so relL2 alone does not predict the gate outcome; seeds 3 and 4 are also the seeds where E6 itself deviates most (+0.132 on seed 3).
