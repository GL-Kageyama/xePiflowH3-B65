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
