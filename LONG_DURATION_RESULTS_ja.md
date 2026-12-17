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
| 294 | 12.25s | **OK** | 361.0s（DiTロード込み） | 149.6s | 74.8 | loaded 577MB (usable 10817MB, lowvram 0) | 27.48GB* | 3.07GB* | 5.44MB | 294 | 12.25s | `piH3_1_5_DWD_B65_cached_294f_12.3s.json` |
| 311 | 12.96s | FAIL（XPU Engine reset） | — | — | — | — | — | — | — | — | — | 未作成 |
| 345 | 14.38s | 中断（OSカーネルクラッシュ） | — | — | — | — | — | — | — | — | — | 未作成 |
| 362 | 15.08s | FAIL（XPU device lost） | 163.2s | — | — | — | 27.48GB* | 3.07GB* | — | — | — | 未作成（864×480は失敗） |
| **362 (768×448)** | **15.08s** | **OK** | **156.3s**（ウォーム） | **142.6s** | **71.3** | loaded 577MB (usable 10817MB, lowvram 0) | 27.48GB* | 3.07GB* | **5.82MB** | **362** | **15.08s** | **`piH3_1_5_DWD_B65_cached_362f_15.1s_768x448.json`** |

- 294f（864×480）: 成功。ウォーム換算のデノイズは149.55s（74.6s/it）。cold DiTロード込みwall 361.0s。**864×480での実用上限候補**。
- 311f（864×480）: サンプリング中に `xe ... Engine reset / Timedout job`（20:00:38、ccs engine）。GPUハングのためプロセスkillし復旧。出力なし。
- 345f（864×480）: 実行中にOSがカーネルクラッシュ（19:40頃、`/var/crash/linux-image-7.0.0-48-generic-202612171941.crash`）。結果なし。
- 362f（864×480）: `RuntimeError: level_zero backend failed with error: 20 (UR_RESULT_ERROR_DEVICE_LOST)`（19:34、sampling中）。出力なし。計算量を抑えるため **768×448** で再挑戦予定。

## Phase 2: 品質・音声同期・モチーフ横断
（未実行）

## Phase 3: 15秒超（I2V continuation）
（未実行）

## メモ・決定事項
- 2026-12-17 19:40 頃、345f実行中にUbuntuが再起動（`/var/crash/linux-image-7.0.0-48-generic-202612171941.crash` = KernelCrash、2.5GBダンプ、boot -1は19:41:20〜19:42:30の短命ブート、現ブートは19:42:45開始）。直前の362fでは `UR_RESULT_ERROR_DEVICE_LOST` と `xe Timedout job / Engine reset` も発生。
- 高フレーム域は不安定なため、フォールバックを細分化: **311f（12.96s）→328f（13.67s）→345f（14.38s）** の段階で上限探索し、各成功ごとにワークフロー化。さらに必要なら解像度を下げて362f（15.08s）を再挑戦する。
- 検証再開時はサーバーをクリーン再起動（`XF_IGNORE_RECENT=1`）し、キュー0・メモリ解放を確認してから1本ずつ実行する。
- **15秒達成（2026-12-17 20:21）**: 362f @ **768×448** が成功（wall 156.3s、デノイズ142.57s、5.82MB、`long_balloon_w768_362f_s42_salt1_00001_.mp4`）。計算量は294f@864×480と同程度（画素0.83倍×フレーム1.23倍）。**864×480の実用上限候補は294f（12.25s）**（311fでEngine reset、362fでDevice lost、345fでOSカーネルクラッシュ）。
