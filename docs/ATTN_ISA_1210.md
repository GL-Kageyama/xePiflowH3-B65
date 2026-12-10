# FAI2 (QK-int8 + bf16-PV FlashAttention, G=2 NB=4) — ISA-level measurements, 2026-12-10, GPU1 (level_zero:1), S=15491 H=56 D=128, 6.88 TFLOP/call
All numbers = attention kernel only (pack excluded), bench/test_xfa_bridge.py; builds in xfa/ via the macros in xfa_lib.cpp (ABL1-4, LAZY_TH, PFD, SWP).

| variant | kernel ms | TOPS-eq | reading |
|---|---|---|---|
| base | 113.3 | 60.7 | production FAI2 |
| LAZY_TH=8 (skip O rescale unless max grows >8) | 199 (G=2) / 155 (G=1) | – | **slower**: data-dependent branch breaks the software pipeline / adds spill; numerics identical (relL2 0.0099) |
| ABL1 (no O rescale, incorrect output) | 118.5 | 58 | rescale ALU is NOT the bottleneck |
| ABL2 (no exp2) | 121.8 | 56 | exp2 throughput is NOT the bottleneck |
| ABL3 (no softmax at all) | 84.7 | 81 | all softmax ALU together = 29 ms |
| ABL4 (no K/V loads in the loop) | 66.4 | 104 | K/V loads = 47 ms |
| ABL3+ABL4 (DPAS + loop only) | **39.5** | 174 | DPAS floor of this tile structure |
| PFD=2/4/8 (L1/L2 prefetch) | 106.8 / 110.2 / 110.3 | – | −6 % at best: load LATENCY from L2 is not the issue |
| SWP (QK(kb+1) overlapped with softmax(kb)) | 208 (G=2, spill 7.2 KB) / 152 (G=1) | – | numerics correct; **GRF capacity** (Oacc 8 KB of 16 KB) forbids double-buffered S |

Probes: L1->GRF load bandwidth 7.0 TB/s (512 B loads, 146 B/clk/core; 7.6 with DPAS interleaved) — bw_l1.cpp; K/V streaming with the real reuse pattern (968 threads walk one head's 6 MB K/V in lockstep) 6.7-9.9 TB/s — bw_l2.cpp. The kernel uses ≈2.8 TB/s ⇒ **raw load bandwidth is not the limit.**

Findings: (1) Floor 39.5 ms (DPAS+loop) + loads 45 ms + softmax 27 ms ≈ 112 ms: the three costs are ADDITIVE, i.e. DPAS, load and vector ALU do not overlap inside a thread; with large-GRF mode only 4 threads/EU are resident so cross-thread overlap is limited. (2) Making them overlap needs registers: S double buffering (+16 regs), deeper K/V ring, while Oacc (G=2: 128 regs) already takes half of the 256-reg file. (3) The monitor's hypothesis "exp2/rescale is the bottleneck" is refuted; the real bottleneck is the register-limited serialisation of load -> DPAS -> ALU -> DPAS.
Next hypotheses (not yet tried): (a) split Oacc over two threads of a work-group by output dims (64 each → Oacc 4 KB), share P/alpha through SLM, which frees ≈64 regs for S double buffering + a deeper ring; (b) PV in INT8 (FAJ2: 89 ms measured, relL2 0.032) halves V traffic — needs the quality gate; (c) 128-reg/8-thread mode with G=1 and the Oacc split (a) so 8 threads/EU hide latency; (d) fuse several heads' softmax... not applicable.

## Oacc split over a thread pair (FAI4/FAI5), measured 2026-12-10 GPU1, same shape (kernel ms; base FAI2 113.3)
| variant | kernel ms | relL2 | reading |
|---|---|---|---|
| FAI4 SLM-share (thread p: QK+softmax of q-tile p, P+alpha via SLM, PV on dims [64p,64p+64) of both tiles; Oacc 64 regs), ring NB4=2/4/8 | 153 / 149 / **138** | 0.0099 | correct; slower than base |
| FAI4 without the barrier (timing only, wrong output) | 115 | – | barrier + SLM round trip per 16-key block costs **~23 ms**; even a free barrier does not beat base (113) |
| FAI5 recompute (both threads do QK+softmax for both tiles, no SLM) NB4=4/8 | 158 / 155 | 0.0099 | duplicated QK+softmax costs +42 ms > communication (23 ms) |
Communication (23 ms) < recomputation (42 ms), but both lose to the single-thread G=2 kernel: halving Oacc did not translate into speed because the extra loads (K tile loaded by both threads: 12 -> 8 tiles per thread but 16 per pair vs 12) and the synchronisation cancel the register relief. Small-GRF (128 regs, 8 threads/EU) builds of FAI2 spill 1-12 KB and run 3-9x slower (1.0 s at G=2): the compiler cannot use the 8-thread mode for this kernel.
Conclusion, limited to what was tested (corrected 2026-12-10 on review): only the barrier-synchronised pair split (SLM share) and the full-recompute pair split lost. This does NOT show that GRF capacity is irrelevant: untested are barrier-free producer/consumer schemes (fine-grained named barriers / SLM flags), QK and PV on different threads, software pipelining across tiles with the freed registers, and 64-key softmax. Old wording was: "GRF capacity per thread is NOT what limits FAI2." Next hypotheses: (1) the cost is per-DPAS-issue dependency stalls (accumulator chains Oacc[g][dn] used back-to-back with short distance) -> interleave 4 independent chains per kb (already 16 per kb at G=2); (2) K/V loads issued as 512 B block loads: use 2D block loads (lsc 2D, cache-line aligned 64x? ) which reduce SEND count 4x; needs raw LSC intrinsics (lsc_load_2d) and tile layout changes; (3) INT8 P·V (FAJ2 91 ms) shows the fixed non-DPAS overhead is ~50 ms even for all-INT8 -> structure-limited, so a different structure (QK for 64 keys at once, one softmax per 64 keys instead of 16: 4x fewer max/rescale/barrier-like dependency points) is the next experiment.

## 64-key softmax (FAI6) and the load-traffic model, GPU1, 2026-12-10
* FAI6 (one row-max reduction / alpha / O-rescale per 64 keys instead of per 16): correct (relL2 0.0099); G=1: 157 ms (FAI2 G=1: 150), G=2: NB=2 208 ms, NB=3/4 2.8 s (register overflow). => **softmax reductions/rescales are not the cost** (consistent with ABL1/ABL2).
* Traffic model: per thread and 16-key block FAI2 (G=2) moves K 4 tiles x 512 B (int8) + V 8 tiles x 512 B (bf16) = 6 KB L1->GRF; whole call = 54,208 threads x 968 blocks x 6 KB = 313 GB; at the measured 7.0 TB/s L1->GRF probe = **45 ms = the ABL4 delta (47 ms)**.
* Direct test (bytes removed, output wrong, timing only): skip 4 of 8 V tiles (-2 KB): 113.3 -> 100.1 ms (-13); skip all 4 K tiles (-2 KB): 113.3 -> 104.4 ms (-9). ~6 ms per KB/block, linear, so the load term is bandwidth/issue-bound on L1->GRF, and DPAS (39.5 ms) + loads (45) add up because both are charged to the same thread issue/GRF-write path.
* Therefore bytes per FLOP is the lever: bytes ~ 1/(q rows per B-tile load). Ways to cut it (each needs a measurement): INT8 V (4->2 KB, FAJ2 measured 91 ms, relL2 0.032 -> per-layer/head mixed precision under the quality gate); rows-per-load x2/x4 by splitting Oacc over 2/4 threads with P exchange (needs a cheaper sync than the 23 ms barrier: named barriers per 4-block batch, SLM flags); bf16->fp8 V (not DPAS-native on Xe2).
