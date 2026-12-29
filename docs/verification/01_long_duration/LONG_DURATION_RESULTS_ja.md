# MiniMax H3 長尺動画 検証結果（2026-12-17）

- 計画: `~/xePiflowH3-B65/docs/verification/01_long_duration/LONG_DURATION_PLAN_ja.md`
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

### 技術評価（ffprobe + フレーム差分）
| 動画 | frames | 動画尺 | 音声尺 | fps | 解像度 | frame diff 平均 | diff 終盤10平均 | contact sheet |
|---|---|---|---|---|---|---|---|---|
| 124f @864×480 | 124 | 5.167s | 5.167s | 24 | 864×480 | 9.44 | 9.99 | `verify_long/eval/contact_long_balloon_124f_...png` |
| 294f @864×480 | 294 | 12.250s | 12.250s | 24 | 864×480 | 7.21 | 4.82 | `verify_long/eval/contact_long_balloon_294f_...png` |
| **362f @768×448** | **362** | **15.083s** | **15.075s** | **24** | **768×448** | **7.38** | **3.54** | `verify_long/eval/contact_long_balloon_w768_362f_...png` |

- 音声は全件AAC 2ch/32kHz、動画との尺差は362fで0.008秒（良好）。
- フレーム差分は終盤で上昇せず（362f: 平均7.38→終盤10平均3.54）、終端での破綻・フリーズ・焼けの兆候は統計上見られない。15秒はテンポが緩やかになるため平均diffは5秒より低い。
- contact sheet: `$XEPI_ROOT/verify_long/eval/contact_*.png`（0/25/50/75/98%フレーム）。

### モチーフ横断（362f @768×448、既存cond・seed各値）
- 対象: `01_balloon_live`(seed1001) / `05_deepsea_live`(1005) / `09_neoncity_live`(1009) / `13_sakura_live`(1013)
- 実行: `python3 scripts/verify_long.py motifs --length 362 --cases 1,5,9,13 --width 768 --height 448`
- 結果: **4/4 success**（768×448・362f・15.08s、音声15.075s、全てAAC 2ch/32kHz）

| case | seed | 結果 | wall | denoise | size | frames/duration | frame diff 平均 / 終盤10平均 |
|---|---|---|---|---|---|---|---|
| 01_balloon_live | 1001 | OK | 152.4s | 143.9s | 5.3MB | 362 / 15.083s | 4.23 / 2.34 |
| 05_deepsea_live | 1005 | OK | 153.2s | 143.6s | 7.7MB | 362 / 15.083s | 8.36 / 5.18 |
| 09_neoncity_live | 1009 | OK | 153.2s | 143.4s | 7.9MB | 362 / 15.083s | 10.24 / 6.60 |
| 13_sakura_live | 1013 | OK | 153.2s | 142.8s | 10.0MB | 362 / 15.083s | 8.82 / 2.69 |

- 出力: `long_m_01_balloon_live_362f_s1001_w768_00001_.mp4` 〜 `long_m_13_sakura_live_362f_s1013_w768_00001_.mp4`
- コンタクトシート: `$XEPI_ROOT/verify_long/eval/contact_long_m_*.png`
- 全モチーフで終盤のフレーム差分は平均以下（破綻・フリーズ・焼けの統計的兆候なし）。15秒は4モチーフすべてで安定して生成できた。


## Phase 3: 15秒超（I2V continuation）

### 0) 訓練範囲外グリッド 379f @768×448
- **OK**（wall 164.2s、デノイズ153.3s、15.79s、音声15.79s、5.8MB、GPUエラーなし）。ただし訓練範囲外の探索であり実用候補にはしない。

### 1) I2V continuation の実装・検証
- フルI2V（CLIPLoader+動画VAE+MiniMaxH3ImageToVideo）: TE+VAE搭載後のDiT切替時に **XPU Engine reset（bcs, 20:51:44）** → 失敗。
- 対策として **I2V条件付けキャッシュ** を実装（`custom_nodes/h3_i2v_cond_cache.py`: H3I2VCondSave/H3I2VCondLoad、`cond_i2v/<name>.pt`）。サンプリング時はDiTのみ（TE/VAE不要）。
  - `balloon15_cont_b.pt` 保存成功（15MB、265.2s）。
  - 継続クリップB 124f（5.17s）@768×448: **成功**（wall 247.1s＝DiTロード込み、2.5MB、`long_cont_b_124_00001_.mp4`）。
  - **20秒連結成功**: A（15.08s T2V）+ B124（5.17s I2V継続）→ `long_concat_A_B124_20s.mp4`（486 frames、video 20.25s / audio 20.299s、8.0MB）。**1クリップ上限15秒を超える20秒動画をI2V継続で達成**。
  - 継続クリップB 362f（15s）: 1回目はB124後のGPUリセット影響でハング→中断。クリーン再起動後の再挑戦でも **カーネルクラッシュ（21:20、`/var/crash/202612172122`、1.1GBダンプ）**。bcsエンジンのFault（21:17:36）も記録。**高フレームI2Vは不安定なため採用しない**。

### 2) 再開方針（安全なセグメント連結）
- 高フレーム（311f以上）の単発実行はリスクが高いため、Phase 3は **15秒A + 5秒I2V継続クリップ（124f）を順次連結** する方式で延長する。
- 目標: A(15s) + B(5s) + C(5s) = 約25.4s（成功後、余力があれば D追加で30.5s）。
- **継続C 124f（5.17s）**: I2V cond `balloon15_cont_c.pt` 保存（15MB、267.1s）→ 生成成功（wall 230.0s、DiTロード込み、2.5MB、`long_cont_c_124_00001_.mp4`）。
- **25.4秒連結成功（2026-12-17）**: A（15.08s T2V）+ B124（5.17s I2V継続）+ C124（5.17s I2V継続）→ `long_concat_A_B_C_25s.mp4`（610 frames、video 25.417s / audio 25.466s、10MB）。
  - 技術評価: frame diff 平均11.02 / 最大43.34（クリップ継ぎ目）/ 終盤10平均4.81、contact sheet `verify_long/eval/contact_long_concat_A_B_C_25s.png`。
- **30.5秒連結成功（2026-12-18）**: `last_cont_c.png` から `cond_i2v/balloon15_cont_d.pt` を保存（TE/VAEロード込み255.4s）→クリーン再起動→D継続124f/768×448を生成（wall248.2s、`long_cont_d_124_00001_.mp4`）→ A(362f)+B(124f)+C(124f)+D(124f) を連結し **`long_concat_A_B_C_D_30s.mp4`（734 frames、video 30.583s / audio 30.633s）**。diff avg 10.05 / max 43.34 / last10 4.31、継ぎ目MAE/PSNR: A-B 2.26/32.79、B-C 5.87/25.04、C-D 4.26/27.47、D先頭 vs C末尾 11.84/20.95。高フレーム単発は引き続き非推奨（5秒I2V継続の連結方式で段階延長）。
- **Anti-Burn長尺比較（2026-12-18）**: 同じD継続条件（25〜30.5秒位置）で `h3_antiburn_universal_v1.safetensors` 0.5/0.6 を生成（wall127.6s/66.1s）。last10の高周波lap: base331.3 / ab0.5 333.4 / ab0.6 429.1、彩度: base0.404 / ab0.5 0.408 / ab0.6 0.411。base比で明確な焼け低減は見られず、0.6は高周波・彩度がやや増加。顔領域・目視評価は要確認。


## メモ・決定事項
- 2026-12-17 19:40 頃、345f実行中にUbuntuが再起動（`/var/crash/linux-image-7.0.0-48-generic-202612171941.crash` = KernelCrash、2.5GBダンプ、boot -1は19:41:20〜19:42:30の短命ブート、現ブートは19:42:45開始）。直前の362fでは `UR_RESULT_ERROR_DEVICE_LOST` と `xe Timedout job / Engine reset` も発生。
- 高フレーム域は不安定なため、フォールバックを細分化: **311f（12.96s）→328f（13.67s）→345f（14.38s）** の段階で上限探索し、各成功ごとにワークフロー化。さらに必要なら解像度を下げて362f（15.08s）を再挑戦する。
- 検証再開時はサーバーをクリーン再起動（`XF_IGNORE_RECENT=1`）し、キュー0・メモリ解放を確認してから1本ずつ実行する。
- **15秒達成（2026-12-17 20:21）**: 362f @ **768×448** が成功（wall 156.3s、デノイズ142.57s、5.82MB、`long_balloon_w768_362f_s42_salt1_00001_.mp4`）。計算量は294f@864×480と同程度（画素0.83倍×フレーム1.23倍）。**864×480の実用上限候補は294f（12.25s）**（311fでEngine reset、362fでDevice lost、345fでOSカーネルクラッシュ）。
