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
