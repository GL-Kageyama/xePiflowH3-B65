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
