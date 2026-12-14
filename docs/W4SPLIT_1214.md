# W4SPLIT 2026-12-14: INT8 activation split a = 16*a_hi + a_lo, s4xs4 base + corrections (CPU-only study)

Script: `bench/w4split_cpu.py` (results json: `$W4SPLIT_OUT`, default scratchpad `w4split_<layer>.json`). Data: real captured activations (one forward pass, 2048 rows/layer), real int8 checkpoint weights, row split and output subsample from `w4eval_*.json` (selection on 1024 CALIBRATION rows, all numbers on 512 held-out TEST rows, 1024 output channels). Error = ||Y-Yref||_F/||Yref||_F, Yref = fp32 rotated X x dequantised INT8 W (INT8 itself 0.0035-0.016). 12 layers = blocks 2/25/47 x qkv/out/fc1/fc2. No second timestep/step exists in /data/xepiflow/acts (one capture per layer), so transfer is calibration rows -> held-out rows only.

## VERDICT
**NO. There is no (c, layer) with cost < 1.0 (including any overhead) and error <= 0.03.** For error <= 0.03 the minimal correction fraction is c = 0.82-0.98 (K-block, tile, row, RTN) / 0.70-0.98 (GPTQ). With the 4-product correction cost 0.5+1.5c this is 1.73-1.97x INT8 (slower than INT8). Even with the best-case "s8 fallback" for corrected units (cost 0.5+0.5c, requires int8 copies of a and w too) it is 0.91-0.99 before any overhead; adding a 0.15 allowance (packing a_hi/a_lo, offset epilogue terms, two weight copies, selection/branch) every layer is > 1.0. Dead end for the 0.03 budget; do not build.
Relaxed 0.05 budget: c = 0.56 (b2 qkv) ... 0.95; only b2 qkv with s8 fallback (0.78 + 0.15 = 0.93) and, with GPTQ, b2 qkv (c=0.24) pass cost < 1 - and that is the single least-sensitive layer (W4A4 0.079), a ~5-20 % gain on 1 of 12 layers at an error already above the working budget. Not worth a kernel.

## Task 1: exactness (representation)
Use a_hi = floor(a/16) in [-8,7] (s4), a_lo = a - 16 a_hi in [0,15] (u4); same for weights (w_hi s4, w_lo u4). Per-operand DPAS precision allows s4/u4 mixes (u4 x s4, u4 x u4). 256*hi*hi + 16*hi*lo + 16*lo*hi + lo*lo equals the INT8xINT8 integer result with max |difference| = 0 (float64, all 12 layers, 512x1024 outputs each). The per-token activation scale and per-row weight scale are identical for all four products (scale consistency trivial: only the integer part is split). Int32 range: worst int8 accumulator seen 1.3e6 (bound K*127^2 = 2.3e8 << 2.1e9); hi*hi partial <= 8.5e3 (bound K*64 = 9.2e5): no overflow; each product can be accumulated in int32 and combined by 256/16/16/1 weights (shifts) in the epilogue.
Base product must NOT use the floor nibble alone: 256*a_hi*w_hi has a +-7.5/16 floor bias, error 1.6-9.3 (garbage). Use mid-rise (16 a_hi+8)(16 w_hi+8) = 256 hi*hi + 128 rowsum(a_hi) + 128 colsum(w_hi) + 64K: one s4xs4 product plus rank-1 epilogue terms. This base equals plain W4A4 with step 16: error 0.079-0.326 (matches Result 5 W4A4 RTN 0.10-0.35 range). A signed-lo variant does not fit 4 bits (range up to [-8,15]).

## Tables (K-block 128, selection on calibration rows by observed output-error energy; error on held-out rows)
| layer | E_int8 | E_base (c=0) | err c=.25 | c=.5 | c=.75 | c=.9 | random c=.5 | sqrt-law c=.5 | min c for 0.03 / 0.05 |
|---|---|---|---|---|---|---|---|---|---|
| b2 out | .007 | .151 | .110 | .082 | .056 | .036 | .109 | .107 | 0.92 / 0.79 |
| b2 qkv | .004 | .079 | .067 | .054 | .036 | .023 | .056 | .056 | 0.82 / 0.56 |
| b2 fc1 | .007 | .155 | .134 | .107 | .072 | .046 | .111 | .110 | 0.94 / 0.88 |
| b2 fc2 | .008 | .165 | .138 | .111 | .077 | .047 | .115 | .116 | 0.94 / 0.88 |
| b25 out | .012 | .235 | .192 | .153 | .102 | .065 | .167 | .166 | 0.97 / 0.93 |
| b25 qkv | .006 | .136 | .117 | .094 | .065 | .041 | .097 | .096 | 0.93 / 0.84 |
| b25 fc1 | .007 | .164 | .142 | .114 | .078 | .049 | .116 | .116 | 0.95 / 0.90 |
| b25 fc2 | .010 | .199 | .165 | .133 | .092 | .058 | .141 | .141 | 0.96 / 0.92 |
| b47 out | .016 | .326 | .256 | .200 | .133 | .084 | .223 | .231 | 0.98 / 0.95 |
| b47 qkv | .005 | .107 | .092 | .074 | .051 | .032 | .075 | .076 | 0.91 / 0.76 |
| b47 fc1 | .007 | .156 | .135 | .109 | .075 | .047 | .111 | .110 | 0.94 / 0.89 |
| b47 fc2 | .011 | .241 | .205 | .166 | .117 | .073 | .170 | .170 | 0.97 / 0.94 |

Cost per layer from the min-c column: 4-product cost = 0.5+1.5c = 1.73 (b2 qkv) to 1.97 (b47 out) at 0.03, 1.34-1.93 at 0.05. s8-fallback cost 0.5+0.5c = 0.91-0.99 at 0.03, 0.78-0.98 at 0.05 (+0.15 overhead => 1.06-1.14 / 0.93-1.13).
Other granularities (min c for 0.03 / 0.05, ranges over the 12 layers): K-block 64 and 256 identical to 128 within 0.01; output tile 128: 0.83-0.99 / 0.54-0.97 (tile 256: only 4 tiles in the 1024-channel subsample, so c is quantised to {0,.25,.5,.75,1} and the interpolated 0.78-0.89 / 0.53-0.86 is a grid artefact, not a gain); token rows (runtime proxy s_tok^2): 0.81-0.98 / 0.53-0.94, best of all methods; random selection 0.84-0.99 / 0.59-0.97.
Row correction err at c=.5 (runtime s_tok^2 proxy): b25 fc2 0.085 (vs K-block 0.133), b25 out 0.127 (0.153), b2 fc2 0.098, b47 qkv 0.072; still 2-5x above 0.03.

## Task 2 findings
(a) K-block: selection by observed calibration energy beats random only marginally (c=.5: -1 to -9 %), error follows ~sqrt(1-c)*E(W4A4) (sqrt law within 3 %). Residual-energy proxy P1 = sum |a_lo-part|^2 is uncorrelated with true output error per block (Pearson -0.16..0.26): the a_lo residual energy is ~constant per element (uniform noise of step 16), exactly the "uniform spread" of Result 2c. Proxy P2 (residual x W-block energy + activation energy x w-residual) correlates 0.96-1.00 with true block error but selects no better than random-ish because the block errors differ by only CV 3-14 % (qkv/fc1/fc2; out_proj CV 25-65 %, top-10 % blocks carry 15-25 % of the error).
(b) tile (128/256 output channels): observed selection ~ random (errors uniform across outputs, CV small); tile 256 coarser. (c) rows: s_tok^2 (runtime-known, a_res energy constant => error ~ per-token scale) correlates 0.84-1.00 (Pearson) with true per-row error gain and equals the oracle selection; it is the best selector but still needs c >= 0.8.
(d) Bounds, not executable (no s4xs8 DPAS): A8 + w_hi plane only: 0.055-0.185; a_hi plane + W8: 0.056-0.26 -> even a perfect half-correction (cost 1.0) is 2-6x the budget. (Rows in the first table of the run: e.g. b25 out A8Whi 0.128, AhiW8 0.193.)
(e) GPTQ on the w_hi plane (Hessian from calibration rows; corrected columns re-quantised to int8, uncorrected to the 16q+8 grid; K-block 128, observed selection): c=0 error 0.057-0.275 (-15 to -30 % vs RTN, 0.087 b47 qkv, 0.057 b2 qkv), c=.5: 0.040-0.181, c=.75: 0.027-0.121, c=.9: 0.017-0.076. Min c for 0.03: 0.70 (b2 qkv), 0.87-0.98 others; for 0.05: 0.24 (b2 qkv), 0.64-0.94 others. Helps 15-30 % but does not cross c < 1/3 anywhere except b2 qkv at 0.05.

## Task 3: transfer
Selection chosen on calibration rows transfers perfectly to held-out rows (K-block energy: Pearson 0.98-1.00, Spearman 0.93-1.00; calibration-selected curve = oracle-on-test curve within 0.001) - but the selection is useless because block errors are nearly flat. Tile ranking transfer 0.69-1.00 (b25 fc2 0.69). Another timestep/step: no capture exists, not tested.

## Task 4 / reasoning in one line
Error after correction of a fraction c of K ~ sqrt(1-c) * E(W4A4), E = 0.08-0.33; to reach <= 0.03 requires 1-c <= (0.03/E)^2 = 0.8-14 % (c >= 0.86-0.99); for the 4-product scheme the break-even c < 1/3 would only give error >= 0.82 E = 0.065-0.27. Overhead allowance used: 0.15 x INT8 (extra a/w nibble planes + rank-1 offset epilogue + scale/selection + branching); not needed for the verdict since even the zero-overhead cost is >= 0.91 at the best-case s8 fallback and >= 1.73 for the 4-product scheme.
