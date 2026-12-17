# MiniMax H3 長尺動画 検証結果（2026-12-17）

- 計画: `~/xePiflowH3-B65/LONG_DURATION_PLAN_ja.md`
- 環境: Arc Pro B65 (VRAM 32GB) / RAM 30GB + swap 8GB / `--fast-disk` / `XF_MEM_MAX=26G` / `XF_SWAP_MAX=8G` / `XPU_INT8=1` / `XPU_INT8_FUSED=0` / `RMSROPE=0`
- プロンプト: 既定の気球＋AI VFX（`prompts/default_prompt.txt`, cond `07d50f6b5672878df15d001162bdcc6d48558e2a.pt`）
- 解像度/step: 864×480 / 2step（pi-H3 1.5 DWD adapter）/ seed 42 / COND_CACHE（TE不使用）
- 生データ: `$XEPI_ROOT/verify_long/results.jsonl`、`$XEPI_ROOT/verify_long/batch.log`

## Phase 1: フレーム数スイープ
| frames | 秒(@24fps) | 結果 | wall | denoise | s/it | VRAM loaded/offload | cgroup peak | swap peak | size | video_frames | audio_dur | 対応ワークフロー |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 124 | 5.17s | OK | 45.1s | 41.2s | 20.6 | — | 27.48GB* | 3.07GB* | 2.75MB | 124 | 5.17s | 既存 `piH3_1_5_DWD_B65_cached.json`（基準） |
| 209 | 8.71s | OK | 92.2s | 83.3s | 41.6 | loaded 577MB (usable 10810MB, lowvram 0) | 27.48GB* | 3.07GB* | 4.23MB | 209 | 8.70s | `piH3_1_5_DWD_B65_cached_209f_8.7s.json` |

- *memory.peak / memory.swap.peak は scope 累積値（リセット不可のため同値）。実行ごとのメモリはログのVRAM loaded/offloadedとcgroup currentで補足。
- 計測は ComfyUI キャッシュ回避のため `SALT=1`（shift_video を微差化、結果への影響は軽微）で実行。プロンプト cond は既存気球 `07d50f6b…` を共用（TE未ロード、COND_CACHE=1）。
- 生成ファイル: `long_balloon_124f_s42_salt1_00001_.mp4`、`long_balloon_209f_s42_salt1_00001_.mp4`
| 277 | 11.54s | OK | 133.2s | 123.0s | 61.5 | loaded 577MB (usable 10817MB, lowvram 0) | 27.48GB* | 3.07GB* | 5.44MB | 277 | 11.54s | `piH3_1_5_DWD_B65_cached_277f_11.5s.json` |
| 362 | 15.08s | | | | | | | | | | | |

## Phase 2: 品質・音声同期・モチーフ横断
（未実行）

## Phase 3: 15秒超（I2V continuation）
（未実行）

## メモ・決定事項
- （実行後に記入）
