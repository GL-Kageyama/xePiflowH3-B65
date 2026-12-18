# xePiflowH3 — pi-H3 (MiniMax H3, 2-step) on Intel Arc Pro B60

A port and speed-up of **pi-H3 1.5** (2-step pi-Flow distillation of MiniMax H3, with the DWD decoder-free head) to an
**Intel Arc Pro B60 (Battlemage, 24 GB)** running PyTorch XPU on Linux, via ComfyUI + [ComfyUI-piFlow](https://github.com/Lakonik/ComfyUI-piFlow).

It generates a **5 s, 24 fps video with synchronized audio in 2 denoising steps**. On the B60 (single card):

| 5 s clip, warm, models loaded | stock ComfyUI on XPU | this repo | 
|---|---|---|
| 864x480  | 50.7 s (4 runs: 50.1-51.1) | **38.0 s** (5 runs: 37.1-40.1) — 1.33x |
| 1344x768 | 169.3 s (1 run) | **152.2 s** (2 runs: 151.2, 153.2) — 1.11x, VRAM-bound (see below) |

Cold start (first run after launching the server: load the 27 GB text encoder + 21 GB DiT) is about 200-250 s.
For reference, the earlier 8-step Turbo-LoRA setup on the same card took ~16 s/step at 864x480 (404 s cold).

![comparison](docs/assets/pih3_gpu_comparison.png)

> **Honest comparison with NVIDIA.** The NVIDIA bars are *published* numbers from the pi-H3 announcement pages
> (RTX 3090: 14.6 s at 864x480 and 34.6 s at 1344x768; H100 about 6.2 s and B200 3.8 s at ~768p). They were **not measured here**
> and use the Spark sparse-attention kernel, while the B60 runs use dense attention. **The B60 does not beat an RTX 3090 on this model**
> (about 2.6x slower at 864x480, 4.4x at 1344x768). See "Why not faster" below.

## Samples

Same seed (102), same prompt, 864x480, 5 s with audio (`samples/`):

| stock ComfyUI XPU path | this repo (native int8 + fused kernels) |
|---|---|
| [`baseline_864x480_5s_seed102.mp4`](samples/baseline_864x480_5s_seed102.mp4) | [`optimized_864x480_5s_seed102.mp4`](samples/optimized_864x480_5s_seed102.mp4) |

![frame 60](samples/frame60_stock_vs_optimized_seed102.png)

The two videos are not bit-identical (PSNR 24.5 dB between them; a stock-vs-stock rerun of the same seed gives 23-30 dB, because
ops are not deterministic and int8 activation quantization adds noise), but content and quality are the same.
Prompt (MiniMax H3 prompting format) is in `scripts/run_pih3.py`.
Generated with MiniMax H3 / pi-H3 weights: see the licenses below.

## B65 local setup (this fork — 2026-12-17)

This working copy is the **B65 fork** `GL-Kageyama/xePiflowH3-B65` (upstream `shi3z/xePiflowH3` is read-only; do not edit/commit upstream).
It runs on **Intel Arc Pro B65 (32 GB VRAM) / 30 GB RAM / Ubuntu 26.04 / PyTorch 2.15.0+xpu** with an independent ComfyUI 0.47.0 in
`/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow` (`XEPI_ROOT`, HDD). Detailed records (Japanese):

- `docs/verification/PLAN_ja.md` — install plan / environment / measurements / GUI instructions
- `docs/verification/VERIFY_MATRIX_ja.md` — 4 motifs × 4 styles = 16-case CLI verification (16/16 success)
- `docs/verification/DURATION_RESEARCH_ja.md` — 15-second limit research (official + GIGAZINE sources) and local 17k+5 frame grid
- `docs/verification/LONG_DURATION_PLAN_ja.md` / `docs/verification/LONG_DURATION_RESULTS_ja.md` — long-duration (up to 15 s and >15 s via I2V continuation) verification
- Full machine runbook: `/home/kage/ComfyUI/RUNBOOK.md` (section "MiniMax H3 動画生成")

### Repository layout
- `scripts/` — all Python/shell scripts (see [`scripts/README.md`](scripts/README.md))
- `docs/verification/` — verification plans, results and matrices (see [`docs/README.md`](docs/README.md))
- `docs/` — optimization/research notes; `docs/assets/` — documentation images
- `workflows/` — ComfyUI workflow JSON (source of truth at repo; mirrored into `$XEPI_ROOT/ComfyUI/user/default/workflows/`)
- `prompts/`, `bench/`, `custom_nodes/`, `tools/`, `xfa/`, `samples/` — existing project assets

### Quick start
```bash
# HDD must be mounted: udisksctl mount -b /dev/sdb
~/xePiflowH3-B65/scripts/open_h3_comfyui.sh      # start ComfyUI on :8189 + open browser (desktop: ~/デスクトップ/ComfyUI-H3.desktop)
~/xePiflowH3-B65/scripts/start_h3.sh             # server only (port 8189, ready ~25-35 s)
~/xePiflowH3-B65/scripts/gen_h3.sh NAME 864 480 124 42   # CLI generation using cached conditioning (5 s)
~/xePiflowH3-B65/scripts/gen_h3.sh long15 768 448 362 42 # 15 s clip (768x448 recommended)
pkill -f 'main.py --listen 127.0.0.1 --port 8189' # stop
```
- Validated launch env (`scripts/start_h3.sh`): `--fast-disk`, `XF_MEM_MAX=26G`, `XF_SWAP_MAX=8G`, `ONEAPI_DEVICE_SELECTOR=level_zero:0`, `XPU_INT8=1`, `XPU_INT8_FUSED=0`, `RMSROPE=0` (no C compiler, so Triton fused kernels are disabled).
- Keep **torch 2.15.0+xpu** (2.16 breaks ComfyUI-piFlow with `torch.jit.script` errors):
  `uv pip install --python $XEPI_ROOT/.venv/bin/python --index-url https://download.pytorch.org/whl/xpu 'torch==2.15.0+xpu'`
- Do not run together with the normal ComfyUI (`~/ComfyUI`, port 8188).

### GUI workflows (`workflows/` and mirrored `$XEPI_ROOT/ComfyUI/user/default/workflows/`)
`workflows/` is categorized by phase/category; see [`workflows/README.md`](workflows/README.md) for the layout and management policy. The repo copy is the source of truth and the same relative paths are mirrored into ComfyUI's user workflow directory.

| Path | Purpose |
|---|---|
| `00_base/piH3_1_5_DWD_B65_cached.json` | 5 s cached T2V (no text encoder; default balloon+VFX prompt) |
| `00_base/piH3_1_5_DWD_B65_full.json` | Any prompt (loads TE; slow on 30 GB RAM) |
| `00_base/piH3_encode_cond_B65.json` | Precompute conditioning for a new prompt (CLIPLoader + H3CondSave) |
| `01_long_duration/piH3_1_5_DWD_B65_cached_209f_8.7s.json` | 8.71 s cached workflow |
| `01_long_duration/piH3_1_5_DWD_B65_cached_277f_11.5s.json` | 11.54 s cached workflow |
| `01_long_duration/piH3_1_5_DWD_B65_cached_294f_12.3s.json` | 12.25 s cached workflow (practical max candidate at 864×480) |
| `01_long_duration/piH3_1_5_DWD_B65_cached_362f_15.1s_768x448.json` | **15.08 s** cached workflow (768×448) |
| `01_long_duration/piH3_1_5_DWD_B65_i2v_continuation_cached.json` | I2V continuation clip using I2V conditioning cache (`H3I2VCondLoad`) |

Expression verification workflows live under `02_express_s0_prompt_matrix/`, `03_express_s1/{embeddings,loras,standard}/`, and `04_express_s2/{r2v_core,r2v_loras,controlnet}/`.

### Measured results on B65 (summary)
- 5 s @864×480 warm: **~42 s** (denoise ~38 s); 8.7 s: 92 s; 11.5 s: 133 s; 12.25 s @864×480: 361 s cold (denoise 149.6 s).
- **15.08 s @768×448 (362f)**: **156.3 s warm** (denoise 142.6 s), audio 15.075 s, 4-motif cross-check 4/4 success.
- **16-case matrix**: 4 motifs (balloon / deep sea / neon city / sakura shrine) × 4 styles (live-action / anime / illustration / 3D) = 16/16 success, warm avg **44.4 s/clip** (`scripts/verify_batch.py`).
- **>15 s**: I2V continuation via cached conditioning (`custom_nodes/h3_i2v_cond_cache.py`, `scripts/encode_i2v_cond.py`, `scripts/run_pih3_i2v_cached.py`) + `scripts/concat_long_clips.sh` → **A(15.08s)+B(5.17s)+C(5.17s) = 25.42 s** (`long_concat_A_B_C_25s.mp4`).
- **Stability warning**: 864×480 above ~294f (311f/345f/362f) and high-frame I2V (362f) caused XPU engine resets / device lost / OS kernel crashes (`/var/crash`). Avoid >294f at 864×480 and avoid consecutive high-frame runs; always restart the server cleanly (`scripts/start_h3.sh`) and prefer 5 s (124f) I2V continuation segments for >15 s.
- Note: `--fast-disk` + 8 GB swap + `XF_MEM_MAX=26G` are required on 30 GB RAM; `cond/` and `cond_i2v/` must not be deleted.

### B65 helper scripts
All scripts live in `scripts/` (see [`scripts/README.md`](scripts/README.md)): `start_h3.sh`, `restart_local.sh`, `open_h3_comfyui.sh`, `gen_h3.sh`, `encode_cond.py`, `make_b65_workflows.py`, `verify_batch.py`, `make_verify_prompts.py`, `verify_long.py`, `make_long_workflows.py`, `encode_i2v_cond.py`, `run_pih3_i2v.py`, `run_pih3_i2v_cached.py`, `concat_long_clips.sh`; `bench/safe_stop_local.sh` remains under `bench/`.

## Current status (2026-12-15) — read this first

The 38.0 s figures above are from the earlier stack. The current production stack (FAT attention + fused INT8 ESIMD GEMMs + fused F1/HQ2 prologues/epilogues) runs the **same model** at **20.60 s** (card0, 200 W) and **~24.5 s** (card1, 120 W power-limited); the goal (single B60 faster than an RTX 3090's 14.6 s, quality gate v2 unchanged) is **not reached**. Details: `docs/PARETO_1214.md`, `docs/DEPTH_1214.md`, `docs/GPU_RESETS.md`.

**Quality samples** (seed 6, 864x480, 5 s, with audio; `samples/quality_seed6/`): dense reference, the numerical floor (dense with the custom GEMM off: only rounding-level differences, yet LPIPS 0.154 / 23.3 dB mean over 8 seeds because the 2-step sampler amplifies them) and the current best lossless stack (EL2, gate v2 PASS: LPIPS-floor +0.0138, SE 0.012, n=8).

| dense reference | numerical floor | EL2 (current best stack) |
|---|---|---|
| [`dense_reference_seed6.mp4`](samples/quality_seed6/dense_reference_seed6.mp4) | [`dense_xgoff_numerical_floor_seed6.mp4`](samples/quality_seed6/dense_xgoff_numerical_floor_seed6.mp4) | [`EL2_current_best_stack_seed6.mp4`](samples/quality_seed6/EL2_current_best_stack_seed6.mp4) |

**Depth-direction research (step 1 only; latent screening, gate v2 not yet run for these):** the single-stream DiT packs `[text 92 | audio 414 | video 14985]` rows through shared weights. Skipping whole blocks in step 1 is cheap for the video latent up to ~10 blocks, but skipping the *audio rows* too collapses audio (block 17: 0.12 -> 0.60 relL2). Skipping only the video rows (text/audio rows and video K/V still computed) keeps both modalities near the floor for 10-15 blocks (video 0.18-0.24, audio 0.12-0.15 vs floor 0.22 / 0.064). Estimated saving ~0.17-0.18 s per block (200 W basis, not measured; the skip is currently an exact emulation, no time is saved yet). See `docs/DEPTH_1214.md`.

## What was done

1. **Port.** ComfyUI 0.47 + ComfyUI-piFlow run on XPU unmodified. Pipeline: `pi_h3_1_5_2step_dwd_adapter_int8_convrot` on the
   `minimax_h3_fl2va_pruned_int8_convrot` DiT, Qwen3-VL-32B int8_convrot text encoder, `pi-Flow Scheduler` (`max_raw_t=1.0`,
   `final_step_size_scale=0.5`), `euler`, DWD decode (no video-VAE decoder), `MiniMaxH3SigmaShift` 12/3.
   `scripts/run_pih3.py` builds the API graph (equivalent to `pi-H3-1_5-DWD.json`, minus the CUDA-only sparse-attention node).
2. **Native int8 on XPU** (`custom_nodes/xpu_int8.py`). ComfyUI hard-disables int8 compute on Intel XPU, so the int8_convrot weights were
   dequantized to bf16 and run through bf16 GEMM. `torch._int_mm` on the B60 reaches ~150-177 TOPS vs ~96 TFLOPS for bf16 matmul
   (measured, 15488x5120x5120), so enabling it matters. But comfy-kitchen's eager int8 path is *slower* than bf16 end to end
   (54 s vs 50 s) because per-row activation quantization and output scaling are many elementwise passes.
3. **Fused int8 linear** (`custom_nodes/int8fast.py`, hooked in by `xpu_int8.py`). ConvRot Hadamard rotation (batched matmul) →
   one Triton kernel for per-row abs-max + quantize → `torch._int_mm` on the *transposed view* of the weight (no copy) →
   one Triton epilogue (int32 × row-scale × channel-scale + bias → bf16), chunked along M so the int32 accumulator is capped (768 MB).
   Per layer, at the real model shapes (M=15488, `bench/bench_lin.py`): 1.3-1.9x faster than bf16 matmul and ~2x faster than the eager int8 path.
   Accuracy vs an fp32 reference: 0.93% relative error (stock eager int8: 0.98%).

End to end this takes sampling from ~23.5 s/step to ~17.2 s/step at 864x480.

## Profile (864x480, device time, 2 steps)

| | stock (bf16 emulated int8) | this repo |
|---|---|---|
| GEMM | 19.5 s (39%) | `_int_mm` 10.5 s (30%) + quant/epilogue ~2.3 s |
| attention (oneDNN `micro_sdpa`) | 15.9 s | 14.8 s (42%) |
| casts / cat / elementwise / norms | ~9 s | ~7 s |
| total device time | 49.7 s | 35.2 s |

Measured peaks on this card: int8 `_int_mm` ~150-177 TOPS, bf16 matmul ~96 TFLOPS, oneDNN SDPA ~53 TFLOPS (bf16, head_dim 128).

## Why not faster (and why the RTX 3090 is out of reach here)

* int8 GEMM alone is ~10.5 s of the ~35 s of device time, already close to what this card delivers (measured 150-177 TOPS; vendor peak is roughly
  197 TOPS for the B60 vs ~284 TOPS int8 for an RTX 3090 — approximate spec-sheet figures, not measured here).
  The GEMM alone is ~70% of the 3090's *total* published time (14.6 s), which would leave ~4 s for attention (14.8 s dense today) and everything else.
* Attention is dense: ComfyUI's Sol-Attn / Spark-Attn need CUDA kernels and fall back to dense on XPU.
* 1344x768: the 20 GB DiT plus activations do not fit in 24 GB, about 5 GB of weights are offloaded over PCIe Gen3 x8 every step.

## Experiments that did not pay off

* `--enable-triton-backend` of comfy-kitchen alone: no gain (54 s).
* Eager native int8 alone: slower (54 s).
* Caching transposed int8 weights: doubled weight memory, offload thrash, 2x slower. (Fixed by `_int_mm(q, w.t())`, which accepts the view.)
* Hand-written Triton flash-attention with plain pointers: ≤18 TFLOPS vs 53 for oneDNN. (`bench/fa_triton.py`, not used.)
* **Experimental sparse attention** (`custom_nodes/sparse_attn.py`, `sparse_xpu.py`, **off by default**): Sol-Attn-style adaptive block-sparse
  attention (per head/query block top-k key blocks by pooled q·k, one batched oneDNN SDPA after a contiguous `index_select` gather;
  the optional summary term for unselected blocks rides in a 128→192 extra head-dim channel, verified against an explicit reference: cos 1.0000).
  - Kernel-level: attention 130 ms → ~34 ms per call at kk=3 (20% of keys) in isolation.
  - End to end, sparse in **both** steps: ~14.1 s/step (32 s wall at 864x480) but video quality collapses (PSNR 16-17 dB vs dense; composition changes,
    on-screen text breaks). The summary term did not fix it (16.6 dB) and was slower.
  - Sparse in the **second step only** keeps quality (PSNR 23.6 dB for kk=3 and 24.3 dB for kk=6 with dense first/last blocks, vs 23-26 dB for
    dense-vs-dense reruns), but its wall-clock gain was **not cleanly measured** (the server's allocator degraded after many shape changes and a
    clean re-run was lost to a crash). Expected gain is a few seconds. Treat as unvalidated, n=1 per config.

## Reproduce

```bash
# hardware: Intel Arc Pro B60 (or other Battlemage), Level Zero driver, Linux; ~70 GB disk; git, uv, hf CLI
XEPI_ROOT=/data/xepiflow ./scripts/setup.sh            # ComfyUI 237920dcc, ComfyUI-piFlow f259c78, torch 2.15.0+xpu, triton 3.9.0, weights
XPU_INT8=1 ./scripts/restart.sh                         # optimized (omit XPU_INT8 for the stock path); GPU index via ONEAPI_DEVICE_SELECTOR (default level_zero:1)
$XEPI_ROOT/.venv/bin/python scripts/run_pih3.py demo 864 480 124 1     # NAME W H FRAMES SEED; FRAMES = 17k+5 (124 = 5 s at 24 fps)
```

* Use a new seed per run when timing (ComfyUI returns an identical graph from cache in ~2 s). `SALT=<n>` perturbs the graph without changing results materially.
* `SPARSE_ATTN=1 XPU_INT8=1 ./scripts/restart.sh` plus a `sparse.cfg` JSON in `$XEPI_ROOT` enables the experimental sparse path (see `custom_nodes/sparse_xpu.py`).
* `PROF=1` (`prof_patch.py`) dumps a torch.profiler table of the second sampling run to `$XEPI_ROOT/prof.txt`.
* Micro-benchmarks and checks: `bench/` (`bench_lin.py` per-layer linear, `chk.py` accuracy, `bench_sdpa.py`, `bench_sparse.py`, `test_sparse.py`, ...).
* `scripts/qual.py REF.mp4 TEST.mp4` prints PSNR of two same-seed videos; `scripts/plot_compare.py` draws the chart.

## Environment of the measurements

Intel Arc Pro B60 24 GB (one of two in the box, used alone), PCIe 3.0 x8 link, i7-8700, 60 GB RAM, Ubuntu (kernel 7.0), Level Zero 1.34,
PyTorch 2.15.0+xpu, Triton 3.9.0, Python 3.12. Wall time = request to finished mp4 via the ComfyUI API, models resident, prompt encoding cached.
Sample sizes are small (n=1 to 5); no confidence intervals.

## Licenses

Weights are **not** included. MiniMax H3 is under the MiniMax H3 Community License; the pi-H3 adapters are derivatives of it
(see [Lakonik/pi-H3](https://huggingface.co/Lakonik/pi-H3)). The sample videos were generated with those weights and are subject to the same terms.
ComfyUI (GPL-3.0) and ComfyUI-piFlow keep their own licenses. No license has been chosen yet for the code in this repository.
