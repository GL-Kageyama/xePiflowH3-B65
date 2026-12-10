# End-to-end record (PiFlow 2-step H3 864x480x124, models loaded, prompt pre-encoded). Metric = "[denoise]" line (first predict_noise -> end of sample), GPU0 (0000:03:00.0, 200 W), E6 config (QK-INT8 + bf16 PV, dense), XG fused GEMM on.
Why the metric changed (2026-12-10): under `--cache-none` the 21.8 GB weight upload (230 copies of 36-147 MB, 0-9.0 s of the trace window) happens INSIDE CFGGuider.sample before the first FAI2 kernel, so memwatch "< sample" = 32.5 s = ~8.5 s upload + 24 s denoise. Earlier cache-on numbers (25.05 s) excluded the upload because the model was already resident. The 7.7 s gap is protocol, not a regression: trace after last big copy: span 25.09 s, device busy 23.51 s.
| date | change | denoise s (A/B alternating, n) | notes |
|---|---|---|---|
| 12-08 | E6 baseline (cache-on) | 25.05 (n=8, memwatch sample) | old protocol, equivalent to denoise-only |
| 12-10 | E6, F1 off | 24.07 / 23.99 (n=2) | --cache-none, full load |
| 12-10 | E6, F1 on | 23.48 / 23.65 (n=2) | -0.4 s; quality gate v2 pending |
First-use repack+self-check of 108 fused layers is inside the denoise window: 0.5 s steady, 1.2-2.1 s on the first sample after restart (should move to model load).
Hash note: first two runs after a restart can differ from steady-state runs (f1off1 = warm hash, f1off2 = new hash); compare only steady-state runs.
