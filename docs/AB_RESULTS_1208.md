# Alternating A/B on ONE server (cache-on, E7 config), 2026-12-08 15:44-16:08 UTC, GPU0 (03:00.0, 200 W cap), n=8 pairs each, kchk clean after every run
Server started once (restart.sh gate), warm-up generation incl. text-encoder swap: clean. Wall times have 1 s resolution (run_pih3 prints rounded seconds). Raw log: docs/ab13_alternating_AB_1208.log.
| factor | wall median off -> on | sample median off -> on | paired result | peak alloc off -> on | reserved (steady) off -> on |
|---|---|---|---|---|---|
| MLP row chunk (4096) | 25.6 -> 26.0 s (first off run 129 s = outlier) | 22.74 -> 22.95 s | on faster in 1/8, median -0.4 s | 23.87 -> 23.20 GB | 24.74 -> 24.20 GB (94.3%) |
| fused GEMM (N>=16384) | 27.0 -> 26.0 s | 24.23 -> 23.09 s | **on faster in 8/8, median +1.0 s** | 23.32 -> 23.20 GB | 24.51 -> 24.20 GB |
Conclusions: fused GEMM = -1.0 s wall (-1.1 s sample), confirmed; MLP chunking costs ~0.2 s but saves 0.67 GB peak / 0.5 GB reserved (kept: reserved <= 95% target met, 94.3%).
Reserved max of 25.95 GB (101%) in the log comes from the first (post warm-up) run's allocator pools, not from steady state. Not covered: interaction of the two factors (each A/B ran with the other factor ON).
