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
