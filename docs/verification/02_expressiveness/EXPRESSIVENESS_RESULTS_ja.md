# MiniMax H3 表現の幅 検証結果（2026-12-18）

- 計画: `~/xePiflowH3-B65/docs/verification/02_expressiveness/EXPRESSIVENESS_PLAN_ja.md`
- 調査: `~/xePiflowH3-B65/docs/verification/02_expressiveness/EXPRESSIVENESS_RESEARCH_ja.md`
- 環境: Arc Pro B65 (VRAM 32GB) / RAM 30GB + swap 8GB / `--fast-disk` / `XF_MEM_MAX=26G` / `XF_SWAP_MAX=8G` / `XPU_INT8=1` / `XPU_INT8_FUSED=0` / `RMSROPE=0`
- 実行: ComfyUI 0.47.0 (port 8189) + pi-H3 1.5 DWD 2step/4step、FL2VA pruned int8、TE int8、video VAE int8、audio VAE fp32
- 登録: `scripts/verify_expressiveness.py`（一括条件付けエンコード／生成／評価／即時ワークフロー化）、`scripts/make_expressiveness_workflows.py`、`custom_nodes/h3_frame_cond_cache.py`、`scripts/run_pih3_framed_cached.py`、`scripts/eval_s0_extra.py`
- 生データ: `$XEPI_ROOT/verify_express/results.jsonl`、`$XEPI_ROOT/verify_express/eval/`、ログ `$XEPI_ROOT/verify_express/batch.log`
- 出力動画: `$XEPI_ROOT/ComfyUI/output/pih3/expr_s0_*.mp4`
- 条件付けキャッシュ: テキスト29件 `cond/`、フレーム2件 `cond_frame/`

## Stage 0: プロンプト表現マトリクス（38/38 成功）

### 結果サマリー
- **38/38 ケースが成功**（status=success、映像＋音声あり、OOM/GPUリセットなし）。合計 wall 33.6分。
- 2step 5秒（124f）のウォーム実行は **41〜45秒**（デノイズ 36.7〜39.4秒）。209f（8.7s）は 86.1秒（デノイズ77.8秒）。FL2VA/L2VA は 45〜48秒。
- 4step は初回アダプタロード込み 211.0秒、以降 **77〜78秒**（デノイズ73.8〜74.1秒、2stepの約1.9倍）。
- 全ケースで 124f/209f、音声 AAC 2ch/32kHz、音声尺は映像尺と一致（±0.05秒以内）。解像度も指定どおり（21:9=960×416、9:16=416×960、1:1=640×640、4:3=736×544）。
- すべての成功ケースで **その場でワークフローJSONを生成・検証・配置**（B65 `workflows/` と `$XEPI_ROOT/ComfyUI/user/default/workflows/` の両方、計38本）。

### グループ別の所見

#### S0-A プロンプト形式（公式H3形式 vs 短い自然文）
- 両方ともカフェの雨の窓辺・コーヒー・女性のカットを生成。公式形式は「短い黒髪」「白いカップ」「ゆっくり寄る」など指定細部の再現が安定。短い自然文も破綻なく成立するが、髪型・服装などはモデル裁量で変わる。
- 2stepでも公式形式のプロンプトは十分機能する。短いプロンプトは手軽だが細部固定は弱い。

#### S0-B マルチショット/カット
- **s0_b1（5s・2カット、指定 2.500s）**: フレーム差分の最大ピークが **2.54s（diff 93.12）**。映像も 0〜25% が港のワイド、50%以降が船体アップに切替わり、カット成立。
- **s0_b2（8.7s・3カット、指定 2.800s / 5.800s）**: 差分ピークが **2.88s（diff 41.23）** と **6.04s（diff 60.83）**。映像も 港→漁師→カモメの3ショットに切替わり、カット成立（2カット目は約0.24秒遅れ）。
- 4step の s0_i1 も **2.58s（diff 90.90）** にカットピーク。2step/4step ともマルチショット指示は有効。
- 注意: 船体の文字は指示していないのに擬似文字（"RAWRLIIT" 等）が生成された。画面文字を指定しない場合は予期せぬ文字が出ることがある。

#### S0-C カメラワーク
- **明確に効いた**: c1 Push In（人物へ寄る）、c3 Pan Right（右の市場へ大きく振れる）、c4 Arc Shot（背景が回り込む）、c6 Roll Clockwise（画面が大きく回転）。
- **部分的**: c2 Pull Out（引きはやや控えめ、diff平均4.71）、c5 POV（完全な一人称ではなく後方追従/肩越し気味になった）、c7 Shake Strongly（コンタクトシートでは揺れが判然としない。diff平均1.28・max4.40・std0.99で、静止画より動画での確認が必要）。
- カメラ語彙は概ね機能するが、POV/Shake はプロンプト記述や追加指示の工夫余地あり。

#### S0-D 台詞・話者・音声
- 映像面: d1（日本語1話者・女性）、d2（日本語2話者）、d3（英語1話者・男性）、d4（歌唱・女性）で口の動き・話者切替・歌唱ポーズが確認できた。d5（SFX＋スコア）は嵐の帆船、d6（無音指定）は雪の森とキツネ。
- 音声レベル（mean/max dB）: d1 -23.9/-7.7、d2 -34.2/-13.9、d3 -21.9/-4.2、d4 -28.4/-14.1、d5 -18.4/-2.7、d6 -35.3/-15.8。
  - d2（2話者日本語）は相対的に音量が小さめ。d6 は「N/A」指定でも**完全無音ではなく微弱な環境音**が生成された（mean -35.3dB、max -15.8dB）。
  - **台詞の内容・発音・言語の正確さ、リップシンク精度は人間の聴取確認が必須**（本自動評価では未判定）。音声ファイルは上記出力mp4に含まれる。
- 4step比較: d1(2step) -23.9dB → i2(4step) -18.4dB と 4step の方が音声が強い。台詞系は 4step の方が有利な可能性（聴取確認後に確定）。

#### S0-E 画面文字
- e1 日本語「営業中」、e2 英語「OPEN LATE」、e3 中国語「营业中」をいずれも生成。
- コンタクトシート確認: e1/e3 はネオン看板として明瞭に読める。e2 はガラス反射と重なりつつも「OPEN LATE」と読める。**英語二重引用符＋原文逐語**の指示が機能。
- 副作用: e2 は文字がやや大きく画面を占有し、反射で一部隠れる。文字サイズ・位置の追加指定が有効そう。

#### S0-F スタイル/用途
- 8スタイルすべて生成成功。統計（輝度/彩度/エッジ）も明確に分かれた:
  - live-action: 67.1 / 0.480 / 0.136
  - anime 2D: 92.7 / 0.393 / 0.157
  - 3D CG: 69.1 / 0.458 / 0.111
  - claymation: 52.3 / 0.645 / 0.128
  - watercolor: 137.9 / 0.252 / 0.153
  - vintage film: 59.5 / 0.550 / 0.120
  - product ad: 19.2 / 0.591 / 0.045
  - music video: 130.2 / 0.354 / 0.046
- 目視確認: live-action（赤コート女性）と anime 2D は画風の差が明確。product ad（AURA香水瓶）は暗背景＋金色リムライト、music video（屋上シンガー）は逆光＋夕景で用途通り。
- スタイル語彙はプロンプトのみで実用的に切り替え可能。細部の質感はLoRA追加でさらに強化できる見込み。

#### S0-G FL2VA / L2VA（先頭・末尾フレーム制御）
- **FL2VA（先頭＋末尾の2枚）**: 出力先頭フレームは入力 first と MAE 7.20 / PSNR 29.64dB（誤参照 last とは MAE 65.36 / PSNR 9.92dB）。出力末尾は入力 last と MAE 6.21 / PSNR 30.07dB（誤参照 first とは 60.76 / 10.48dB）。映像も気球→粒子→クジラ型気球へ遷移し、先頭・末尾の両方に強く一致。
- **L2VA（末尾のみ）**: 出力末尾は入力 last と MAE 6.58 / PSNR 29.72dB（誤参照 first とは 60.65 / 10.50dB）。気球からクジラ型気球へ遷移して末尾フレームに着地。
- 追加実装した `H3FrameCondSave/Load` により、FL2VA/L2VA も DiT のみのキャッシュ実行で 45〜48秒（TE/VAE再ロードなし）で再現可能。

#### S0-H アスペクト比
- 21:9（960×416）、9:16（416×960）、1:1（640×640）、4:3（736×544）すべて成功、フレーム数124、音声尺一致。紙の舟のシーンがいずれも生成された。解像度・アスペクトの変更はキャッシュ済みテキスト条件付けを再利用して実行可能。
- 注: コンタクトシートは 320×180 固定で並べるため縦長映像は見かけ上圧縮される。動画自体の寸法は ffprobe で正常。

#### S0-I 2step vs 4step
| 比較 | wall 2step→4step | denoise 2step→4step | audio mean dB 2step→4step | diff平均 2step→4step |
|---|---|---|---|---|
| マルチショット（b1→i1） | 42.1→211.0s（初回ロード込み） | 38.65→74.13s | -34.9→-25.6 | 3.93→3.08 |
| 日本語台詞（d1→i2） | 42.1→77.2s | 38.59→73.95s | -23.9→-18.4 | 1.10→1.99 |
| 画面文字（e1→i3） | 45.1→78.1s | 38.66→73.81s | -14.8→-14.0 | 6.66→7.21 |
| カメラArc（c4→i4） | 43.1→77.2s | 38.63→73.78s | -33.3→-20.2 | 15.17→14.37 |

- 4step は denoise が約1.9倍。音声の平均レベルは 4step で +0.8〜+13.2dB 高く、特にマルチショット/カメラ/台詞で音声がしっかり出る。映像のカット・カメラ・画面文字も同様に成立。
- **Stage 0 判断ゲート（暫定）**: 速度優先・下書きは **2step**、音声/台詞重要ケースは **4step を選択肢に**（聴取確認で最終決定）。既定は従来どおり 2step を維持し、4step ワークフローも検証済みとして用意。

### 成果物
- 検証済みワークフロー（38本）: `workflows/02_express_s0_prompt_matrix/piH3_1_5_DWD_B65_express_s0_*.json`（実環境 `user/default/workflows/` にも同梱、階層は `workflows/README.md` 参照）
- 各ケースのコンタクトシート: `$XEPI_ROOT/verify_express/eval/contact_expr_s0_*.png`
- グループ別モンタージュ: `$XEPI_ROOT/verify_express/eval/montage_s0_{A..I}.png`
- 追加客観評価: `$XEPI_ROOT/verify_express/eval/extra_s0.json`
- プロンプト: `prompts/express/s0_*.txt`、マニフェスト `prompts/express/s0_manifest.json`

### 未確認・申し送り
- 音声の**聴取確認**（日本語/英語の台詞内容、発音、2話者の声の区別、歌唱、リップシンク、2step/4stepの聞こえ方）は未実施。動画を試聴して判定する必要がある。
- POV / Pull Out / Shake の映像的な効きはコンタクトシートでは限界があるため、動画での確認が望ましい。
- 画面文字は e1/e3 が明瞭、e2 は反射の影響あり。文字指定の追加検証余地あり。
- 段階ゲート: Stage 0 は技術的に完了。次は Stage 1（Embedding/LoRA/Upscaler/Anti-Burn）へ進む。Stage 1 DL 前に H3 サーバーをクリーン再起動する。

## Stage 0 全ケース結果表

| ID | ケース | steps | 解像度 | frames | wall | denoise | size | diff avg / last10 | audio mean/max dB | ワークフロー |
|---|---|---|---|---|---|---|---|---|---|---|
| s0_a1 | official_format | 2 | 864x480 | 124 | 128.8s | 47.65s | 1.31MB | 2.25 / 2.47 | -22.6 / -1.2 | `piH3_1_5_DWD_B65_express_s0_a1_official_format.json` |
| s0_a2 | short_prompt | 2 | 864x480 | 124 | 44.1s | 38.95s | 1.58MB | 2.83 / 2.69 | -21.3 / -2.3 | `piH3_1_5_DWD_B65_express_s0_a2_short_prompt.json` |
| s0_b1 | 2cut_5s | 2 | 864x480 | 124 | 42.1s | 38.65s | 1.22MB | 3.93 / 6.01 | -34.9 / -15.3 | `piH3_1_5_DWD_B65_express_s0_b1_2cut_5s.json` |
| s0_b2 | 3cut_8.7s | 2 | 864x480 | 209 | 86.1s | 77.79s | 2.23MB | 5.44 / 7.07 | -25.8 / -12.3 | `piH3_1_5_DWD_B65_express_s0_b2_3cut_8.7s.json` |
| s0_c1 | push_in | 2 | 864x480 | 124 | 42.1s | 38.42s | 1.82MB | 2.58 / 2.39 | -34.0 / -13.3 | `piH3_1_5_DWD_B65_express_s0_c1_push_in.json` |
| s0_c2 | pull_out | 2 | 864x480 | 124 | 42.1s | 38.43s | 2.22MB | 4.71 / 3.55 | -34.4 / -14.8 | `piH3_1_5_DWD_B65_express_s0_c2_pull_out.json` |
| s0_c3 | pan_right | 2 | 864x480 | 124 | 42.1s | 38.43s | 2.78MB | 17.94 / 8.22 | -34.4 / -15.2 | `piH3_1_5_DWD_B65_express_s0_c3_pan_right.json` |
| s0_c4 | arc | 2 | 864x480 | 124 | 43.1s | 38.63s | 2.51MB | 15.17 / 22.16 | -33.3 / -16.4 | `piH3_1_5_DWD_B65_express_s0_c4_arc.json` |
| s0_c5 | pov | 2 | 864x480 | 124 | 42.1s | 38.58s | 1.22MB | 3.27 / 3.6 | -34.5 / -15.5 | `piH3_1_5_DWD_B65_express_s0_c5_pov.json` |
| s0_c6 | roll_cw | 2 | 864x480 | 124 | 42.1s | 38.43s | 2.81MB | 8.35 / 7.88 | -14.3 / -0.1 | `piH3_1_5_DWD_B65_express_s0_c6_roll_cw.json` |
| s0_c7 | shake | 2 | 864x480 | 124 | 42.1s | 38.45s | 1.13MB | 1.28 / 0.38 | -31.7 / -14.6 | `piH3_1_5_DWD_B65_express_s0_c7_shake.json` |
| s0_d1 | ja_single | 2 | 864x480 | 124 | 42.1s | 38.59s | 0.88MB | 1.1 / 0.66 | -23.9 / -7.7 | `piH3_1_5_DWD_B65_express_s0_d1_ja_single.json` |
| s0_d2 | ja_two | 2 | 864x480 | 124 | 42.2s | 39.39s | 0.81MB | 1.8 / 0.97 | -34.2 / -13.9 | `piH3_1_5_DWD_B65_express_s0_d2_ja_two.json` |
| s0_d3 | en_single | 2 | 864x480 | 124 | 42.1s | 38.61s | 0.99MB | 2.46 / 1.47 | -21.9 / -4.2 | `piH3_1_5_DWD_B65_express_s0_d3_en_single.json` |
| s0_d4 | singing | 2 | 864x480 | 124 | 42.1s | 38.51s | 1.15MB | 2.64 / 3.69 | -28.4 / -14.1 | `piH3_1_5_DWD_B65_express_s0_d4_singing.json` |
| s0_d5 | sfx_score | 2 | 864x480 | 124 | 42.1s | 38.51s | 1.89MB | 3.94 / 3.28 | -18.4 / -2.7 | `piH3_1_5_DWD_B65_express_s0_d5_sfx_score.json` |
| s0_d6 | silence | 2 | 864x480 | 124 | 41.1s | 38.43s | 1.05MB | 0.5 / 0.34 | -35.3 / -15.8 | `piH3_1_5_DWD_B65_express_s0_d6_silence.json` |
| s0_e1 | ja_sign | 2 | 864x480 | 124 | 45.1s | 38.66s | 2.16MB | 6.66 / 6.95 | -14.8 / -1.4 | `piH3_1_5_DWD_B65_express_s0_e1_ja_sign.json` |
| s0_e2 | en_sign | 2 | 864x480 | 124 | 42.1s | 38.71s | 1.56MB | 3.67 / 2.48 | -21.3 / -3.2 | `piH3_1_5_DWD_B65_express_s0_e2_en_sign.json` |
| s0_e3 | zh_sign | 2 | 864x480 | 124 | 43.1s | 39.43s | 2.16MB | 7.27 / 8.17 | -15.8 / -0.0 | `piH3_1_5_DWD_B65_express_s0_e3_zh_sign.json` |
| s0_f1 | live_action | 2 | 864x480 | 124 | 42.1s | 38.43s | 1.13MB | 3.54 / 3.14 | -22.8 / -5.1 | `piH3_1_5_DWD_B65_express_s0_f1_live_action.json` |
| s0_f2 | anime2d | 2 | 864x480 | 124 | 42.1s | 38.47s | 1.30MB | 2.92 / 2.96 | -23.1 / -7.7 | `piH3_1_5_DWD_B65_express_s0_f2_anime2d.json` |
| s0_f3 | 3dcg | 2 | 864x480 | 124 | 42.1s | 38.58s | 1.24MB | 3.16 / 3.21 | -31.5 / -16.4 | `piH3_1_5_DWD_B65_express_s0_f3_3dcg.json` |
| s0_f4 | claymation | 2 | 864x480 | 124 | 42.1s | 38.68s | 1.33MB | 5.38 / 4.68 | -27.3 / -4.5 | `piH3_1_5_DWD_B65_express_s0_f4_claymation.json` |
| s0_f5 | watercolor | 2 | 864x480 | 124 | 42.1s | 38.46s | 2.40MB | 5.19 / 6.37 | -27.9 / -11.5 | `piH3_1_5_DWD_B65_express_s0_f5_watercolor.json` |
| s0_f6 | vintage | 2 | 864x480 | 124 | 42.1s | 38.48s | 1.18MB | 3.68 / 3.25 | -35.3 / -14.5 | `piH3_1_5_DWD_B65_express_s0_f6_vintage.json` |
| s0_f7 | product_ad | 2 | 864x480 | 124 | 42.1s | 38.48s | 0.66MB | 0.8 / 0.79 | -14.1 / -0.0 | `piH3_1_5_DWD_B65_express_s0_f7_product_ad.json` |
| s0_f8 | music_video | 2 | 864x480 | 124 | 42.1s | 38.55s | 1.16MB | 5.04 / 3.88 | -14.1 / -2.3 | `piH3_1_5_DWD_B65_express_s0_f8_music_video.json` |
| s0_g1 | fl2va_balloon | 2 | 864x480 | 124 | 48.1s | 44.1s | 1.93MB | 5.27 / 5.66 | -17.7 / -3.4 | `piH3_1_5_DWD_B65_express_s0_g1_fl2va_balloon.json` |
| s0_g2 | l2va_balloon | 2 | 864x480 | 124 | 45.1s | 41.38s | 2.04MB | 6.54 / 6.58 | -16.3 / -3.3 | `piH3_1_5_DWD_B65_express_s0_g2_l2va_balloon.json` |
| s0_h1 | 21x9 | 2 | 960x416 | 124 | 42.1s | 37.97s | 1.71MB | 6.45 / 6.83 | -22.2 / -7.6 | `piH3_1_5_DWD_B65_express_s0_h1_21x9.json` |
| s0_h2 | 9x16 | 2 | 416x960 | 124 | 40.1s | 36.72s | 1.85MB | 7.07 / 5.78 | -17.7 / -3.1 | `piH3_1_5_DWD_B65_express_s0_h2_9x16.json` |
| s0_h3 | 1x1 | 2 | 640x640 | 124 | 41.1s | 37.89s | 1.67MB | 5.21 / 5.65 | -17.0 / -1.5 | `piH3_1_5_DWD_B65_express_s0_h3_1x1.json` |
| s0_h4 | 4x3 | 2 | 736x544 | 124 | 40.1s | 36.8s | 1.72MB | 5.17 / 4.99 | -16.3 / -0.1 | `piH3_1_5_DWD_B65_express_s0_h4_4x3.json` |
| s0_i1 | 4step_multishot | 4 | 864x480 | 124 | 211.0s | 74.13s | 1.09MB | 3.08 / 3.18 | -25.6 / -11.9 | `piH3_1_5_DWD_B65_express_s0_i1_4step_multishot.json` |
| s0_i2 | 4step_ja_dialogue | 4 | 864x480 | 124 | 77.2s | 73.95s | 1.20MB | 1.99 / 0.79 | -18.4 / -2.0 | `piH3_1_5_DWD_B65_express_s0_i2_4step_ja_dialogue.json` |
| s0_i3 | 4step_screen_text | 4 | 864x480 | 124 | 78.1s | 73.81s | 2.08MB | 7.21 / 6.86 | -14.0 / -2.1 | `piH3_1_5_DWD_B65_express_s0_i3_4step_screen_text.json` |
| s0_i4 | 4step_camera_arc | 4 | 864x480 | 124 | 77.2s | 73.78s | 2.22MB | 14.37 / 16.34 | -20.2 / -4.5 | `piH3_1_5_DWD_B65_express_s0_i4_4step_camera_arc.json` |

## Stage 1: Embedding / LoRA / 標準Turbo / 継続補正（41/41 成功）

- 追加DL: Stage 1 36ファイル中35ファイル取得（**SOLRICKS/3D-Animation-Style** のみ HF 401 gated で取得不可）。内訳: Embeddings 10、Latent Upscaler 3D、LoRA 24本。DLログ `$XEPI_ROOT/dl_express/dl_stage1.log`。
- 検証: `scripts/verify_expressiveness.py run --phase s1`。**41/41 最終成功**（うち s1_l_horror20s_10 は初回 `UR_RESULT_ERROR_DEVICE_LOST`、クリーン再起動後の再試行で成功）。成功時は即ワークフロー化し、**41本**（pi-H3系37本＋標準経路4本）を配置。
- 詳細なLoRA別結果・トリガー・推奨強度・対応ワークフローは **`LORA_MATRIX_ja.md`** に記載。

### 1A. Embeddings 10種（pi-H3 2step、5s/864×480、すべてOK）
`embedding:minimaxh3_<name>` をプロンプト先頭に付与して生成。全10種が normal にエンコード・生成され、各エフェクトのシーンが生成された（wall 42〜43秒、初回のみDiTロード込み217.5秒）。

| 埋め込み | wall | denoise | diff avg | audio mean/max dB | ワークフロー |
|---|---|---|---|---|---|
| art_is_explosion | 217.5s（初回ロード込み） | 48.65s | 6.44 | -14.0/-1.7 | `piH3_1_5_DWD_B65_express_s1_e01_art_is_explosion.json` |
| blooming_flowers | 42.2s | 38.68s | 2.95 | -16.9/-1.6 | `piH3_1_5_DWD_B65_express_s1_e02_blooming_flowers.json` |
| bullet_time | 42.1s | 38.47s | 5.16 | -17.8/-1.9 | `piH3_1_5_DWD_B65_express_s1_e03_bullet_time.json` |
| dark_magic | 42.2s | 38.58s | 11.22 | -18.4/-3.2 | `piH3_1_5_DWD_B65_express_s1_e04_dark_magic.json` |
| fire_breath | 43.2s | 39.16s | 2.68 | -29.2/-15.1 | `piH3_1_5_DWD_B65_express_s1_e05_fire_breath.json` |
| four_seasons | 43.3s | 39.31s | 2.72 | -16.0/-3.2 | `piH3_1_5_DWD_B65_express_s1_e06_four_seasons.json` |
| kiss_camera | 42.1s | 38.51s | 3.23 | -18.9/-2.2 | `piH3_1_5_DWD_B65_express_s1_e07_kiss_camera.json` |
| spiral_ascent | 42.1s | 38.68s | 6.71 | -30.8/-16.1 | `piH3_1_5_DWD_B65_express_s1_e08_spiral_ascent.json` |
| storm_magic | 42.1s | 38.55s | 4.17 | -16.9/-2.0 | `piH3_1_5_DWD_B65_express_s1_e09_storm_magic.json` |
| truman_show | 42.1s | 38.52s | 9.29 | -46.2/-24.6 | `piH3_1_5_DWD_B65_express_s1_e10_truman_show.json` |

### 1B. LoRA 検証（Stage 1 24本）
- **全24本がロード・生成成功**。ベース（FL2VA pruned int8）＋pi-H3 1.5 DWD 2step で外部LoRAが併用可能。
- 適用順序の改善: `UNETLoader → pi-H3 Adapter → LoraLoaderModelOnly` の順に変更したことで、LoRA切替時のwallが165秒→**63〜165秒**（denoiseは38〜48秒でほぼ一定）に短縮。切替ごとにモデル再ロードが発生するため、多数LoRAの一括検証は時間がかかる。
- 代表的な所見:
  - **360° Orbit LoRA**: 同一画像を first/last に与えた比較で diff平均 **3.26（ベース）→19.30（LoRA）** と大きく増加し、カメラオービットが活性化。※入力が非正方形（864×480→768×768）で first=stretch / last=center crop の幾何が一致しなかったため、**終端フレーム一致の検証は正方形入力で再試験が必要**。
  - **スタイル系**（s1_l_*）: 画像統計で明確に分離。anime2d は輝度104.9/エッジ0.040、sketch は輝度107.6/彩度0.285/エッジ0.048、horror80s は輝度33.0、horror20s は彩度0.036（白黒）、monet は輝度95.2/エッジ0.034、claymation は彩度0.559。ベース（s0_f1: 輝度67.3/彩度0.480/エッジ0.023）と差が出た。
  - **Realism系**: realism_people は 0.6/1.0 とも成功（diff 1.21/1.44 vs base 0.95）、facial_realism 0.8（diff 1.53）、digicam 1.0（diff 2.96）。音声・尺は正常。
  - **Camera/Action系**: camera_motion 0.8（diff 13.62、音声 -16.1）、handheld 1.0（diff 8.50）、wushu_action 0.5（diff 5.21）、fight_flow 1.0（diff 10.36）、spatial_physics 0.5（diff 4.81）、temporal_expansion 1.0（diff 8.76）。temporal_expansion は本来 de-rope/windowed パス前提のため、本パイプラインでの効果は限定的と見られる。
  - **Style Transfer**: Ref2VA専用のためStage1のT2Vテストはロード互換確認のみ（統計変化も小さい）。本検証はStage2でRef2VAと組み合わせて実施。
  - **Anti-Burn / Motion Repair（継続B cond）**: baseline・motion_repair 0.9・antiburn 0.5/0.6 すべて成功。5秒単区間では diff（18.71→18.58〜19.06）・音声に大きな差は出ず、**顔焼け低減の本評価は長い連結チェーン（10クリップ等）で要検証**。
  - **1920s Horror**: 初回 `UR_RESULT_ERROR_DEVICE_LOST`（05:28頃）。クリーン再起動後の再試行で成功（wall 187.9s、denoise 48.09s）。再現性にやや注意。
- 出力: `$XEPI_ROOT/ComfyUI/output/pih3/expr_s1_*.mp4`、評価 `$XEPI_ROOT/verify_express/eval/`、モンタージュ作成済み（`/tmp/s1_*.jpg` は一時、永続化は `verify_express/eval/`）。

### 1C. 標準経路（LightX2V / larry Turbo / rzgar motion enhancer）
`scripts/run_h3_standard.py`（res_multistep + simple + VAEデコード、LoRAあり）で検証。すべて success。pi-H3 DWD（42〜46秒）より遅いが、**外部LoRA互換のフォールバック経路**として確立。

| ケース | steps | LoRA | wall | denoise | diff avg | audio mean/max | ワークフロー |
|---|---|---|---|---|---|---|---|
| s1_std_lightx_4 | 4 | LightX2V 4step v1.3 | 160.8s | 70.5s | 9.18 | -35.8/-19.2 | `h3_express_s1_std_lightx_4_lightx2v_4step.json` |
| s1_std_lightx_8 | 8 | LightX2V 8step v1.2 | 242.8s | 140.83s | 6.27 | -19.2/-1.3 | `h3_express_s1_std_lightx_8_lightx2v_8step.json` |
| s1_std_larry_6 | 6 | larry Turbo v4 step600 EMA | 167.3s | 105.43s | 12.82 | -15.3/-1.2 | `h3_express_s1_std_larry_6_larry_6step.json` |
| s1_std_rzgar_4 | 4 | rzgar 4Step motion enhancer | 136.6s | 70.25s | 15.73 | -17.7/-1.2 | `h3_express_s1_std_rzgar_4_rzgar_motion_4step.json` |

- 8step（LightX2V v1.2）は4stepより音声meanが +16.6dB 強く（-35.8→-19.2）、台詞・音声重視では8stepが有利。速度は約1.5倍（denoise 70.5→140.8秒）。
- 標準経路のワークフローはGUIで再現可能な構成（UNETLoader→LoRA→BasicScheduler/Guider→SamplerCustomAdvanced→VAEDecode/VAEDecodeAudio→CreateVideo→SaveVideo）で生成済み。

### 1D. Stage 1 の未完了・申し送り
- **Latent Upscaler 3D**（0.69GB）はDL済み。追加検証（1E）で `scripts/run_h3_latent_upscale.py` による864×480/73f→1296×720/refine2stepの検証に成功（1728×960/124fはrefineが極端に遅く中断）。
- **Anti-Burnの長尺効果**（30.5秒 D追加、10連結）と **360° Orbitの正方形入力での終端一致** は追加検証が必要。
- **Style Transfer** はStage2（Ref2VA）で本検証。
- Stage 2（Ref2VA / AddGuide / Fun ControlNet Union 2.0 / R2V LoRA 5本）はDL・検証とも未着手（`bash scripts/dl_express.sh stage2` 準備済み、約32.8GB）。
- 変更スクリプト: `scripts/run_pih3.py` / `scripts/run_pih3_i2v_cached.py` / `scripts/run_pih3_framed_cached.py` にLORA環境変数、`scripts/run_h3_standard.py` 新規追加、`scripts/make_expressiveness_workflows.py` にLoRA注入・I2V cond・標準経路ワークフロー生成を追加。

### 1E. Stage 1残項目の追加検証（Orbit正方形入力・30.5秒チェーン）
- **360° Orbit正方形入力（2026-12-18）**: `portrait_first.png` を中心クロップして768×768正方形化（`express/portrait_square.png`）し、first=last=同画像で `cond_frame/s1_360_orbit_sq.pt` を新規保存（73f/768×768）。baseは diff avg 0.26（ほぼ静止）、LoRAは **diff avg 17.08 / max 21.57 / last10 16.87** でオービット運動が活性化。終端一致は base first-last PSNR41.55 / LoRA35.8、入力正方形とのPSNRは base 33.15/33.87、LoRA 29.57/28.55（幾何不一致の旧検証から改善）。出力 `expr_s1_l_360_orbit_sq_base_00001_.mp4` / `expr_s1_l_360_orbit_sq_lora_00001_.mp4`（各3.042s、wall 42.1s / 155.2s）。旧非正方形の知見は「1B LoRA検証」参照。
- **30.5秒チェーン（2026-12-18）**: `last_cont_c.png`＋`cond_i2v/balloon15_cont_d.pt` を保存（TE/VAEロード込み255.4s）→クリーン再起動→D継続124f/768×448を生成（wall248.2s、`long_cont_d_124_00001_.mp4`）。A(362f)+B(124f)+C(124f)+D(124f)を連結し **`long_concat_A_B_C_D_30s.mp4`（734 frames、video 30.583s / audio 30.633s）**。diff avg 10.05 / max 43.34 / last10 4.31。継ぎ目MAE/PSNR: A-B 2.26/32.79、B-C 5.87/25.04、C-D 4.26/27.47、D先頭 vs C末尾 11.84/20.95。
- **Anti-Burn長尺比較（2026-12-18）**: 同じD継続条件（25〜30.5秒位置）でAnti-Burn 0.5/0.6を生成（wall127.6s/66.1s、`long_cont_d_ab0.5_00001_.mp4` / `long_cont_d_ab0.6_00001_.mp4`）。Dクリップ指標（last10）: base 輝度67.3/彩度0.404/高周波lap331.3、ab0.5 67.7/0.408/333.4、ab0.6 68.2/0.411/429.1（avg lap: base202.3 / ab0.5 196.6 / ab0.6 203.8）。base比で明確な焼け低減は見られず、0.6は高周波・彩度がやや増加。目視・顔領域評価は要確認。
- **Latent Upscaler 3D（2026-12-18）**: `scripts/run_h3_latent_upscale.py` を実装。標準fl2va+LightX2V 4step（4step）で864×480/73fを生成→`MiniMaxH3LatentUpscaleWithModel`で **1296×720** へアップスケール→低denoise refine（2step, denoise=0.25）→VAEデコード。**成功** wall265.1s、`up_test_1296_00001_.mp4`（1296×720/24fps/73f/3.042s、音声AACあり、diff avg14.27/max26.15、lap_var898.8）。色・音声・尺は正常。**1728×960（2倍）** はrefine 1stepが数分以上かかり実用外（中断）、124f/1296×720もrefineが極端に遅く中断（73fで検証）。
- **SDPose前処理→ControlNet Pose（2026-12-18・ブロック）**: `SDPoseKeypointExtractor` のVAEエンコード時にXPUで `xe ... FaultLevel 4 / Engine reset: engine_class=ccs` が発生しComfyUIがクラッシュ（動画batch8・単画像batch1の両方で再現）。SDPoseはこのXPU環境では不安定/非対応のため、ControlNet Pose一気通貫はCPU等の別環境で要検証。スクリプト `scripts/run_sdpose_extract.py` / `scripts/run_sdpose_image_test.py` は実装済み。

## Stage 2: R2V / 条件付けキャッシュ（コア検証）

### 2A. Stage 2 DL（完了）
- 完了: `minimax_h3_ref2va_pruned_int8_convrot.safetensors`（20.97GB）、`minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors`（1.96GB）、`minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot.safetensors`（4.53GB）、SDPose 2点（1.92+0.12GB）、R2V LoRA 5本（計3.34GB）。ログ `$XEPI_ROOT/dl_express/dl_stage2.log`。
- 実装: `custom_nodes/h3_r2v_cond_cache.py`（`H3R2VCondSave` / `H3R2VCondLoad`、`cond_r2v/<name>.pt`）。`MiniMaxH3ReferenceToVideo`（およびAddGuide込み）の positive conditioning を保存し、TE/VAE なしで DiT サンプリング可能。`scripts/encode_r2v_cond.py`（画像・動画・音声・AddGuide対応）、`scripts/run_h3_standard.py` に `COND_TYPE=r2v`（Ref2VA base + optional LoRA）を追加。
- 条件付け保存: identity 265.6s（初回TE+VAEロード込み）、style 7.1s、video 34.0s、audio 10.0s、addguide 4.0s（TEが残っている間は高速）。5件すべて `cond_r2v/` に保存済み。

### 2B. R2Vコア6ケース（Ref2VA + Ref2V Turbo 4step、5s/864×480、6/6成功）
| ID | 参照 | wall | denoise | diff avg / last10 | audio mean/max dB | ワークフロー |
|---|---|---|---|---|---|---|
| s2_r2v_identity | 画像（portrait_first）で同一性参照 | 341.9s（初回モデルロード込み） | 79.70s | 10.52 / 6.39 | -39.4 / -23.4 | `h3_express_s2_r2v_identity_r2v_identity.json` |
| s2_r2v_style_base | 画像（anime2dフレーム）でスタイル参照、LoRAなし | 114.2s | 74.31s | 4.59 / 5.05 | -37.3 / -18.9 | `h3_express_s2_r2v_style_base_r2v_style_base.json` |
| s2_r2v_style_lora | 同条件＋Style Transfer DS LoRA 1.0 | 182.3s | 74.15s | 6.28 / 1.51 | -51.6 / -38.0 | `h3_express_s2_r2v_style_lora_r2v_style_lora.json` |
| s2_r2v_video | 3秒パン動画（ref_pan.mp4）でカメラ/モーション参照 | 244.3s | 149.04s | 26.02 / 19.80 | -28.2 / -14.9 | `h3_express_s2_r2v_video_r2v_video_motion.json` |
| s2_r2v_audio | 日本語音声（voice_ref.wav）で声質参照＋新規台詞 | 112.2s | 72.26s | 4.47 / 4.10 | -24.1 / -7.5 | `h3_express_s2_r2v_audio_r2v_audio_voice.json` |
| s2_r2v_addguide | AddGuide: fl2_first@frame0＋fl2_last@frame120 | 114.2s | 74.09s | 12.90 / 13.37 | -19.9 / -5.6 | `h3_express_s2_r2v_addguide_r2v_addguide.json` |

- 全ケース 124f（5.167s）、864×480、音声 AAC 2ch/32kHz、音声尺一致、OOM/GPUエラーなし。
- **R2Vが機能**: 画像参照・動画参照・音声参照・AddGuide込みの条件付けがすべて生成成功。TE/VAEなしのキャッシュ経路で DiT サンプリングできることを確認。
- **スタイル統計**: 参照画像（anime2d）は輝度105.2/彩度0.348/エッジ0.044。LoRAなしR2V出力は輝度111.5/彩度0.388/エッジ0.041で参照に近い。Style Transfer LoRA併用時は輝度153.2/彩度0.285/エッジ0.025と大きく変化（LoRAが効いているが、参照スタイルへの一致度は目視確認が必要）。
- **AddGuide**: 先頭フレームはguide0と PSNR 32.31dB（guide1とは9.98dB）、末尾はguide1と PSNR 17.58dB（guide0とは10.25dB）。先頭アンカーは強く一致、末尾アンカーは中程度の一致（4step turboのためか、ガイド強度/ステップ余地あり）。
- **動画参照**: diff平均26.02（大きいカメラ/被写体運動）で、動画参照が動きに影響。denoise149秒と長い（参照動画トークン増で4stepでも時間増）。
- **音声参照**: 新規日本語台詞を生成、音声mean -24.1dB。声質類似・発話内容の精度は聴取確認が必要。
- 制限: 今回はすべて **Ref2V Turbo 4step** で実施。カード推奨の20〜25stepとの品質比較は未実施。Style TransferはRef2VAで動作したが、R2V LoRA 5本（Character Swap / CrossView Warp / ref2va motion enhancer / Anime2Realism / Wushu R2V）と **Fun ControlNet Union 2.0（Pose/Depth/Canny/Inpaint）** は未検証。
- 成果物: 出力 `$XEPI_ROOT/ComfyUI/output/pih3/expr_s2_*.mp4`、評価コンタクトシート `$XEPI_ROOT/verify_express/eval/contact_expr_s2_*.png`、検証済みワークフロー6本（`workflows/04_express_s2/r2v_core/h3_express_s2_*.json`、実環境にも配置）。

### 2C. Fun ControlNet Union 2.0＋Inpaint（4/4成功）
公式サンプル制御動画（alibaba-pai v2 assets）を864×480/24fps/124fに正規化して検証。Ref2VA + Ref2V Turbo 4step + Union 2.0 int8 patch（strength 1.0、guidance CFG1）。

| ID | 制御 | wall | denoise | diff avg | audio mean/max dB | ワークフロー |
|---|---|---|---|---|---|---|
| s2_cn_canny | Canny制御動画 | 445.5s（初回ロード込み） | 144.73s | 10.29 | -61.6/-39.3 | `h3_express_s2_cn_canny_controlnet_canny.json` |
| s2_cn_depth | Depth制御動画 | 168.2s | 123.86s | 13.40 | -47.3/-30.1 | `h3_express_s2_cn_depth_controlnet_depth.json` |
| s2_cn_pose | Pose制御動画（骨格） | 164.2s | 121.51s | 2.28 | -26.4/-8.7 | `h3_express_s2_cn_pose_controlnet_pose.json` |
| s2_cn_inpaint | source＋mask（ImageToMask red） | 195.2s | 151.40s | 1.50 | -34.1/-18.9 | `h3_express_s2_cn_inpaint_controlnet_inpaint.json` |

- **制御追従の客観評価**（出力と制御動画のエッジマップ相関、自分の制御 vs 他制御）:
  - Canny: own **0.2341** vs other 0.0204
  - Depth: own **0.2466** vs other 0.0120
  - Pose: own **0.0336** vs other -0.0003（Poseはエッジ相関が小さく、骨格追従の評価は目視確認が望ましい）
- **Inpaint**: マスク領域64%（白領域）で、マスク外MAE **17.87** vs マスク内MAE **64.72**。マスク内が大きく再生成され、マスク外が相対的に保持されていることを確認（4step turboのため完全固定ではなく残差あり）。
- 実装: `scripts/run_h3_controlnet.py`（`MiniMaxH3FunControlNetApply`＋`ModelPatchLoader`、制御/マスク/ソース動画対応）、`scripts/make_expressiveness_workflows.py` にControlNet用GUIワークフロー生成（`h3_express_s2_cn_*.json` 4本）を追加。`MiniMaxH3ReferenceToVideo`のダイナミック入力はAPIでは `ref_images.ref_image_0` 等のドット記法で渡せることを確認。
- 注意: ControlNet実行は1本150〜450秒（初回ロード込み）。Poseは事前抽出済み制御動画で検証し、SDPoseサブグラフ自体は未使用（SDPoseモデルはDL済み）。InpaintはImageToMask(red)でMASK化。Canny/Depthの音声は非常に小さい（-61.6/-47.3dB）。

### 2D. R2V LoRA 5本＋20step比較（6/6成功）
すべてRef2VA base＋条件付けキャッシュ（TE/VAEなし）で実行。LoRA 5本はTurbo 4step併用（motion enhancerのみ8step単体）。

| ID | LoRA / 設定 | wall | denoise | diff avg | audio mean/max dB | ワークフロー |
|---|---|---|---|---|---|---|
| s2_r2v_charswap | Character Swap V1.5 1.0 ＋ Turbo 4step（動画ref_pan＋画像portrait） | 409.0s（初回ロード込み） | 157.76s | 22.00 | -24.9/-4.9 | `h3_express_s2_r2v_charswap_charswap_1.0.json` |
| s2_r2v_crossview | CrossView Warp 0.8 ＋ Turbo 4step（trigger crossview） | 136.5s | 76.59s | 7.60 | -23.9/-10.3 | `h3_express_s2_r2v_crossview_crossview_0.8.json` |
| s2_r2v_anime2real | Anime2Realism 1.0 ＋ Turbo 4step（animeフレーム参照） | 149.7s | 77.01s | 16.18 | -47.0/-28.0 | `h3_express_s2_r2v_anime2real_anime2real_1.0.json` |
| s2_r2v_wushu | Wushu R2V v7 0.8 ＋ Turbo 4step（wushu_action） | 131.3s | 75.90s | 8.51 | -14.1/-0.1 | `h3_express_s2_r2v_wushu_wushu_r2v_0.8.json` |
| s2_r2v_motion8 | Ref2VA 8Step Motion Enhancer 1.0（8step単体） | 213.9s | 152.09s | 6.41 | -35.1/-13.9 | `h3_express_s2_r2v_motion8_motion_enhancer_8step.json` |
| s2_r2v_identity_20step | 20step（LoRAなし、identity cond） | 449.5s | 380.75s | 11.34 | -41.1/-15.5 | `h3_express_s2_r2v_identity_20step_r2v_identity_20step.json` |

- 全6件 success（124f/5.167s、864×480、音声AAC 2ch/32kHz、尺一致、OOM/GPUエラーなし）。Stage 2合計 **16/16成功**、検証済みワークフロー **16本**（`workflows/04_express_s2/{r2v_core,r2v_loras,controlnet}/h3_express_s2_*.json`）。
- **Character Swap V1.5**: 2段LoRA（Character Swap→Turbo 4step）で動作。source `<Video 1>`（ref_pan.mp4）＋`<Picture 1>`（portrait_first.png）。diff平均22.00と大きい。
- **CrossView Warp**: trigger `crossview`＋画像参照で生成成功。本来のマゼンタ未観測領域マスクは未使用のため、視点変更の本来性能はマスク入力で再検証余地あり。
- **Anime2Realism**: animeフレーム参照から実写風出力を生成（diff16.18）。
- **Wushu R2V v7**: カードは未pruned int8 DiT向けだが、pruned ref2va＋Turbo4stepでもロード・生成成功。音声mean -14.1dBと強い。
- **Ref2VA 8Step Motion Enhancer**: 8step単体で成功（wall213.9s、denoise152.1s）。Turbo4stepより遅い。
- **20step比較**: 20step（wall449.5s、denoise380.75s）はTurbo4step（identity wall341.9s、denoise79.7s）の約 **4.8倍のdenoise時間**。20step出力は別途保存済み（`expr_s2_r2v_identity_20step_*`）。品質差の目視評価は要確認。

### 2E. 次のステップ
1. SDPose前処理→ControlNet PoseはXPUクラッシュのためCPU等の別環境で再検証（既存の事前抽出pose動画でのCN Poseは4/4成功済み）。
2. R2V/Center系の目視評価（Character Swap同一性、CrossView視点、Anime2Realism、20step vs 4step品質、Style Transfer A/B、Anti-Burn長尺の顔領域評価）。
3. Latent Upscaler 3Dを5秒/124fで使う場合の軽量化（refine1step、解像度調整、または別経路）を検討。
4. 必要ならR2V LoRAの強度・ステップ調整とワークフローNote更新。

