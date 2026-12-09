# GPU engine resets (xe driver) — log kept per the monitor's request

Source: `journalctl -k -b --utc` (boot of 2026-12-07 09:38 UTC). Cards: 03:00.0 = level_zero:0 (200 W cap), 08:00.0 = level_zero:1 (120 W cap).
Rule: any new CAT error / engine reset / "reset failed" / TLB fence timeout => stop GPU work immediately, record here, report to the human.
Procedure since 2026-12-08 05:xx: `bench/kchk.sh mark|check` around every GPU job (gate.sh does it); servers are stopped only through
`bench/safe_stop.sh` (refuses while run_pih3/gate/ab drivers are alive, waits for an empty queue, SIGTERM, waits for exit); `restart.sh` calls it.

## Events (UTC) and what was running
| time | card | engines | what was running (best knowledge) |
|---|---|---|---|
| 12/07 22:05 | 08:00.0 | ccs+bcs | earlier session (before the summary); not re-derived |
| 12/07 22:19 | 03:00.0 | ccs+bcs | same |
| 12/08 00:34 | 03:00.0 | bcs | host-OOM / server kill period |
| 12/08 00:48 | 03:00.0 | TLB invalidation fence timeout | same period |
| 12/08 01:15 | 08:00.0 | bcs | server restart (old server killed via restart.sh SIGTERM) |
| 12/08 01:44 | 08:00.0 | ccs | server restart (old server killed) |
| 12/08 03:36:33 | 03:00.0 | ccs+bcs, CAT error [18] class=bcs | `systemctl stop` of a server in the middle of emulation work (no custom kernels loaded) |
| 12/08 05:06:17 | 03:00.0 | ccs+bcs + page-fault responses | `safe_stop.sh` run while an A/B driver (ab_e2e.sh) was still alive: server SIGTERMed between two runs, next request (model load/H2D) in flight. Driver check added afterwards. |
| 12/08 09:48:43 | 03:00.0 | TLB invalidation fence timeout (seqno=102490 recv=102489); no engine reset line, no CAT error | **No process was killed.** quality_more.sh (--cache-none server, 4 gens/SALT) was in the dense_a run for SALT 505 (run began 09:47:50; generation produced its mp4, driver aborted at kchk). Preceding 404 runs (dense_a/b, E6, E7) were clean. First event with no kill/stop in flight; VRAM was at ~100% (reserved 25.7 GB) with per-run model reload from --cache-none. |
| 12/08 13:09:42 | 03:00.0 | Fault response -EBUSY, **Engine memory CAT error [18] class=bcs** (guc_id=13), engine reset, `Timedout job ... in python [2257752]` (the NEW server itself), devcoredump created | **No kill in flight.** Previous server stopped by safe_stop (queue idle, no driver) at 13:08:05; new server started 13:08:24 (19 s later); model load 13:08:44-13:09:27 (alloc 24.3 GB, vram_used 24.8/25.7 GB = 96%); the error came at 13:09:42, 1 s after `> sample` + inner `load_models_gpu`/`unpatch_model` began (D2H copies on the bcs copy engine) at 13:09:41, with VRAM ~96% used. A generation (mh1) hung afterwards; measurements from this server are INVALID. |
| 12/08 14:43:25 | 03:00.0 | ccs + bcs Engine reset, Fault response Unsuccessful -ENOENT x2 (Faulted Address 0x0000c001fcd60000 / 0x0000c001fcac0000, FaultLevel 4) | **Idle server stopped normally**: restart.sh -> safe_stop sent SIGTERM at 14:43:23 to a server whose queue had been empty for ~26 min (last generation ~14:17); reset 2 s later, during teardown. No custom kernel was running. Second server (scope 6145, started by the first restart.sh) was SIGTERMed idle at 14:44:20 with no error. 10th event today. |

## Counts
- 12/07: 2 events (22:05, 22:19). 12/08 so far: 10 events (incl. 09:48 TLB, 13:09 CAT, 14:43 stop-time reset) (6 listed below + 09:48 TLB timeout with NO kill in flight) (00:34, 00:48, 01:15, 01:44, 03:36, 05:06) -> frequency is NOT decreasing; every one coincides with a process kill/restart; none during custom-kernel execution (guard-region tests at real shapes clean).
- Open question: resets with an idle queue and no driver alive have not been observed yet. If one occurs, record time + last operation here (hypothesis would need revision).

## VRAM pressure finding (2026-12-08, not a reset but relevant to stability)
Weights 21.6 GB of 24.48 GB VRAM; with INT8_CHUNK_MB=768 the torch *reserved* size reached 26.7 GB (> physical 25.67 GB), i.e. ~1+ GB spilled to system RAM; walls drifted 33 -> 40 s and GPU power fell to ~110 W. INT8_CHUNK_MB=256 -> reserved 25.1 GB, walls stable (A 33.1 s, D 27.0 s median). expandable_segments:True OOMs at load (true need > 23.9 GiB). Driver VRAM usage readable via sudo cat /sys/kernel/debug/dri/0000:03:00.0/tile0/vram_mm (eviction counters not available).

## 09:48 TLB timeout follow-up (2026-12-08)
- Order of completed runs before the error (quality_more.sh, SALT 404): dense_a, dense_b, E6, E7 completed cleanly (kchk clean) -> usable. SALT 505 dense_a was running at 09:47:50-09:48:43 -> overlaps the error, DISCARDED (not in manifest).
- After safe_stop of the idle server: health check (bench/health_check.py: 2048^2 bf16 matmul relL2 0.0017, xfa FA S=2048 H=8 relL2 0.0098 vs SDPA; baseline 0.01-0.02) passed, journalctl clean after it.
- Hypothesis (unproven): large alloc/free with VRAM reserved ~100% (+ per-run model reload under --cache-none) delays TLB invalidation. Plan: epilogue fusion to drop int32 chunks and bring reserved < 90% before resuming the quality gate / --cache-none runs.

## 13:09:42 CAT error on the copy engine (2026-12-08)
- Timeline: 13:02:01 previous server stopped (SIGTERM, idle) -> 13:02:20 server 1477 up -> 13:08:05 stopped via safe_stop (idle) -> 13:08:24 server 5467 started -> 13:08:44 load start -> 13:09:27 load done (43 s) -> 13:09:41 sample start (+ load_models_gpu, unpatch_model) -> **13:09:42 CAT error bcs + engine reset** -> hung generation (still alive 9+ min later, left untouched pending a human decision).
- Interval previous-server-end -> new H2D start was 39 s, so a too-short gap is unlikely to be the cause; it is the first error with NO kill/stop near it and the first on the bcs (copy) engine during sample-start D2H (unpatch_model to_cpu) with VRAM ~96% used.
- Hypothesis (unproven): D2H/H2D copies on the copy engine while VRAM is ~full (alloc 24.3 + reserved pools) fault; consistent with the 09:48 TLB timeout (also VRAM ~100%). Mitigation order: reduce VRAM to <= ~95% before resuming; keep sample-start D2H small.
- restart.sh now: kchk mark -> safe_stop -> sleep XF_SETTLE (45 s) -> kchk check; refuses to start a new server if the kernel log shows a GPU error since the stop began.
- devcoredump (/sys/class/drm/card0/device/devcoredump/data) is root-only and expires within minutes: a human must save it with sudo if it should be analysed (agent could not read it).
- 13:42:49 hung server (PID 2257752, state Sl, wchan ep_poll, GPU ~39 W, queue stuck "running") stopped on the human's instruction with SIGTERM only (no SIGKILL); it exited after 2 s, no leftover process; journalctl -k clean during the stop. After 45 s settle, health_check.py passed (matmul relL2 0.00165, xfa small relL2 0.0098) and journalctl -k stayed clean. No new server started; GPU work resumes only with human confirmation.

## 14:43:25 reset at normal server stop (2026-12-08)
- Sequence: run_ab_all.sh (my script) started restart.sh at 14:43:21; its safe_stop SIGTERMed the idle server (xepi-comfy-1635) at 14:43:23 -> engine reset 14:43:25. My readiness check then wrongly matched the OLD server, so generations were POSTed against a stopping server (connection refused; no GPU work was in flight). A second restart.sh (fixed script) started 14:44:17 while the first was still in its settle phase; a server (scope 6145) that the first restart.sh had started was stopped idle at 14:44:20. At 14:45 I SIGTERMed run_ab_all.sh and both waiting restart.sh (bash only); no new server started. ab13 results discarded.
- Health check (server stopped) at ~14:46: matmul relL2 0.00166, xfa small relL2 0.0098, journalctl clean. No driver rebind / reboot / power-cap change was done.
- Pattern: resets now occur at server START/STOP boundaries with the full 24 GB / 21.6 GB model residency (13:09 text-encoder D2H swap; 14:43 teardown of a 21.6 GB process), not only on kills. Possibly teardown of a context with a lot of VRAM, or copy-engine activity at ~100% VRAM; unproven.
- restart.sh now also refuses to start/stop when the kernel log has an Engine reset / CAT / Timedout / TLB / Fault response in the last 10 min (XF_RECENT_MIN), independent of the kchk mark file (the mark is rewritten by every script and can hide an earlier error).

## 2026-12-08 16:10 note: 129 s outlier in ab13 (first mlp_off generation, 15:47:30-15:49:33) — NOT a GPU anomaly
- memwatch: this generation reloaded the 32B text encoder (load_models_gpu 41.4 s, alloc 24.3 GB at 15:48:15; new prompt-cache key after the warm-up) -> the text-encoder<->diffusion swap again (sample start 15:48:31 vram 25.7/25.7 G, alloc 16.1 G; sample 62.2 s, reserved 25.95 G = 101%).
- Host: system swapin/out counters moved by <400 pages over the run (13801118 -> 13801492), cgroup swap 0.0 G, RSS 31.8 -> 53 G (page cache/weights) — no host paging.
- journalctl -k 15:44-16:09: zero reset/CAT/Timedout/TLB/fault lines. Rule: any generation that (re)loads the text encoder is a swap run (~100 s+) and must be excluded from A/B; the cond-precompute (H3CondLoad) removes it.

## 2026-12-09 03:42:01 UTC — GPU0 (0000:03:00.0, 200 W) ccs engine reset, "Timedout job seqno=425 guc_id=9" in python [3824974] (ComfyUI server), devcoredump created
- Context: server up since ~03:15 (DETPROBE=1 v2, restart bundle), no kill/stop involved. Job = bench/det_hist.sh run R4 (dense after dense, SALT 22, FSS ulp3, detprobe.cfg {"record":true} → .item() syncs, **fill_nan NOT enabled**, sparse.cfg {"off":true}, xg on, MLP chunk 4096). comfy.log stops right after "0/2". GPU ~49 W idle after the reset; queue still "running".
- Same run: ModelPatcher loaded **partially** (17014 MB usable, 16720 MB loaded, 3275 MB offloaded, lowvram patches 130-ish). Per-run trend in comfy.log (loaded MB): 19996 (full, after restart) → 18673 → 18485 → 18301 → 18117 → 17934 → 17750 → 17529 → 17309 → 17014 → 16721; "buffer reserved" 183 → 220 → 294 MB; offloaded 1323 → 3275 MB. i.e. every generation leaves ~180-290 MB less VRAM for ComfyUI (leak/retention of ~200 MB per run), and the model drifts from full-load into the offload (weight H2D streaming) path.
- Determinism link: paired gate (bench/quality_paired.sh) had dense_a vs dense_b bit-identical for the first SALT (full-load state) and LPIPS 0.11/0.16/0.025 for later SALTs (offload amount growing); det_matrix (6 variants, all IDENTICAL) ran while still near full load. det_hist R1 dense = R3 dense (34ea688c58) → sparse-then-dense is NOT the trigger.
- Hypotheses (not yet verified): (1) offloaded-weight H2D on another stream not ordered against compute (missing event dependency) → non-determinism and, with a GPU-side hang, this timeout; (2) the ~200 MB/run retention (find which allocator: torch cache vs _ws/pool buffers vs det_probe lists) pushes the load into the offload path. Verify without GPU: static read of comfy.model_management/ops cast_to stream handling; with GPU (after human OK): run N dense generations with offload disabled by keeping load full (restart + free VRAM accounting each run) and check bit-identity + torch.xpu.memory_reserved trend.
- Actions: no new GPU jobs, no kill (waiting for human on SIGTERM-only stop).
