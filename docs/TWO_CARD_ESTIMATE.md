# Two-card token-row split on 2 x B60 — computation estimate only (no GPU used, nothing implemented; 見積もり, to be measured)
Baseline (GPU0, 200 W, E7, fused GEMM + MLP chunk): wall ~26 s = sample ~23 s + ~3 s fixed (VAE decode, load of cached conditioning, saving).

## Design
(a) Linear layers: each card owns half of the L=15491 token rows (rows ~7.7k each). All weights (21.6 GB) on BOTH cards; no communication for qkv/out/fc1/fc2; activations halve (VRAM headroom: reserved would drop well below today's 24.1 GB).
(b) Attention: each card computes its own query rows against ALL keys/values. Each layer a card must receive the other card's K,V half: 15491/2 x 56 x 128 x 2 (K,V) x 2 B = **222 MB per layer per direction** (444 MB for the full K+V).
   P2P is unavailable (kernel: "cannot be used for peer-to-peer DMA ... do not share an upstream bridge"), so exchange goes through pinned host memory: D2H on the sender, H2D on the receiver, both directions concurrently.
(c) Exchanges: 49 attention calls per step x 2 steps = ~98 per sample (each both ways). Sparse step: tile means of K (small) are exchanged too; selection per query tile stays local.

## Communication time (PCIe effective bandwidth is an ASSUMPTION, to be measured with a pinned-memory D2H/H2D test)
| effective one-way staged bandwidth | per layer | per sample (98 calls), no overlap |
|---|---|---|
| 10 GB/s | 22 ms | 2.2 s |
| 20 GB/s | 11 ms | 1.1 s |
| 25 GB/s | 9 ms | 0.9 s |
With the local-keys-first / remote-keys-second order (flash-attention merge via log-sum-exp of the partial (m, l, O)), the transfer can overlap the local half of the attention: 50-90% hidden -> 0.1-0.5 s. That needs a kernel change (state save/merge across two launches).

## Expected wall time (sample 23.0 s halves where split; GPU1 is capped at 120 W vs 200 W on GPU0, so an even split is paced by GPU1; a balanced split gives GPU1 fewer rows)
Let r = speed of GPU1 relative to GPU0 (unmeasured for the current code; 0.6-0.8 is a guess from earlier throttling). Balanced split: sample = 23.0/(1+r) + comm; wall = 3 + sample.
| case | comm 0.1 s (overlapped) | comm 1.1 s (not overlapped) | same, after stage-1 (-5 s of sample) |
|---|---|---|---|
| r = 0.6 | 17.5 s | 18.5 s | 14.3 - 15.3 s |
| r = 0.8 | 15.9 s | 16.9 s | 13.1 - 14.1 s |
| r = 1.0 (GPU1 cap 200 W: needs human permission) | 14.6 s | 15.6 s | 12.1 - 13.1 s |
(An even split with r<1 would be paced by GPU1: sample = 11.5/r + comm, i.e. 19+ s at r=0.6.)
=> Two cards alone reach ~16-18 s; with the stage-1 single-card items (N=5376 GEMM, elementwise fusion, ~-5 s) the estimate is ~13-15 s (r=0.6: 14.3-15.3; r=0.8: 13.1-14.1), i.e. around the 14.6 s target, but only with GPU1 near 0.8-1.0x of GPU0.

## Costs / risks (not in the numbers)
- Engineering: ComfyUI is single-device; this needs two processes (one per card) or a dedicated engine, a per-layer barrier + shared pinned buffers, and a merge kernel for split-key attention. Largest item so far.
- Both cards load 21.6 GB of weights (host RAM 60 GB, cgroup 52 GB: two loads must be staggered); VAE decode/text/audio segments stay on one card or are replicated.
- Reliability: all 10 GPU events today were on GPU0 (03:00.0) at start/stop and model-swap boundaries; GPU1 (08:00.0) behaviour under heavy load is unknown, and two cards double the exposure.
- GPU1's power cap (120 W) and the use of the second card at all are human decisions; nothing here changes caps or touches GPU1.

## CORRECTION 2026-12-09 — measured on GPU1 (08:00.0, 120 W cap; bench/gpu1_probe.py, kchk clean)
The earlier table assumed 10-25 GB/s host-staged bandwidth. **Measured: pinned D2H 3.6 GB/s, H2D 3.3 GB/s on GPU1 (222 MB: 65-70 ms).** Cause (from sysfs/boot log): GPU1 sits behind a PCIe 3.0 **x4** root port (0000:00:1b.4, ~31.5 Gb/s available, card capable of 32 GT/s x8); GPU0 is on PCIe 3.0 **x8** (0000:00:01.0, ~63 Gb/s ~ 7 GB/s, not measured here because the server owns GPU0). The per-card sysfs "2.5 GT/s x1" is the card's internal switch, not the host link.
GPU1 speed: torch._int_mm 148-150 TOPS (qkv shape 24.2 ms, fc2 shape 16.0 ms) vs 185 TOPS on GPU0 => r = 0.80 (not 0.6 as feared).
Consequence for the K/V exchange (a card must receive 222 MB/layer-call in bf16; host-staged = D2H on one card then H2D on the other): GPU1's x4 link needs ~65 ms per exchange direction; 98 exchanges = **6.4 s if not hidden** — larger than the gain. With int8 K (xfa already quantises K per row; 28 MB per half) + bf16 V (55 MB per half) = 83 MB -> ~24 ms per exchange on GPU1's link = 2.3 s per sample unhidden.
Recomputed (balanced split by r = 0.8, sample 23 s now, 20 s after stage 1, fixed 3 s, 見積もり):
| exchange payload / overlap | comm per sample | wall now-code | wall after stage 1 |
|---|---|---|---|
| bf16 K+V, no overlap | 6.4 s | 22.2 s | 19.4 s |
| bf16 K+V, 70% hidden | 1.9 s | 17.7 s | 14.9 s |
| int8 K + bf16 V (83 MB), no overlap | 2.3 s | 18.1 s | 15.3 s |
| int8 K + bf16 V, 70% hidden | 0.7 s | 16.5 s | 13.7 s |
(compute term: 23.0/1.8 = 12.8 s (now) or 20.0/1.8 = 11.1 s (after stage 1), plus 3 s fixed.) => The 14.6 s target is reachable only with BOTH stage 1 done AND the K/V exchange largely hidden behind compute (local-keys-first merge kernel); an exchange in the critical path misses it. The sparse step (FAS ~20 ms per half-call) cannot hide a 24-65 ms transfer, so step 2 would have to exchange K/V during the preceding linear layers (qkv GEMM output is only available right before attention) -> in practice hiding is hard; a realistic outcome is 15-16 s. Moving GPU1 to an x8 slot (hardware, human) would cut every transfer time by ~2 (x4 -> x8) and is the single most valuable hardware change for this plan.
