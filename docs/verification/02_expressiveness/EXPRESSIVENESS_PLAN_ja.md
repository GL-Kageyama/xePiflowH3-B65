# MiniMax H3 表現の幅 検証計画（2026-12-18）

関連: `EXPRESSIVENESS_RESEARCH_ja.md`（調査結果）、`../01_long_duration/LONG_DURATION_PLAN_ja.md` / `../01_long_duration/LONG_DURATION_RESULTS_ja.md`（尺の検証）

## 目的

- 尺に続く第2の検証軸として、MiniMax H3 の **表現の幅（プロンプト制御・音声/台詞・スタイル・参照入力・ControlNet・LoRA/Embedding・高解像度化・継続補正）** を体系的に検証する。
- 「何ができるか」だけでなく、**再現可能な設定（ステップ・解像度・LoRA強度・参照の組み方）と限界** を実測し、成功した構成をすべて検証済み ComfyUI ワークフロー化する。
- 追加ダウンロードは承認済み。Stage 1（軽量）→ Stage 2（R2V/ControlNet）の順に導入し、各段階で効果を確認してから次へ進む。

## 前提・制約（2026-12-18 時点）

- 環境: Intel Arc Pro B65 (VRAM 32GB) / RAM 30GB + swap 8GB / `--fast-disk` / `XF_MEM_MAX=26G` / `XF_SWAP_MAX=8G` / `XPU_INT8=1` / `XPU_INT8_FUSED=0` / `RMSROPE=0`。
- ComfyUI 0.47.0（`$XEPI_ROOT/ComfyUI`、port 8189）。HDD はマウント済み（空き約1.65TB）。調査時点で H3 サーバーは停止中。
- 導入済み: `fl2va_pruned_int8`、TE int8、video VAE int8、audio VAE fp32、pi-H3 1.5 DWD 2step/4step（FL2VA専用）。
- ネイティブノードは存在: `MiniMaxH3ImageToVideo` / `MiniMaxH3ReferenceToVideo` / `MiniMaxH3AddGuide` / `MiniMaxH3ContextWindows` / `MiniMaxH3FunControlNetApply` / `MiniMaxH3LatentUpscaleWithModel` 等。**重みがない機能は DL 後に有効化**。
- **ネガティブプロンプト不可**（CFG=1）。音声は低ステップで劣化しやすい（ベースは12step以上推奨）。B65 XPU では Sage / sol-attn / Spark / FastH3 VSA は使えない。
- **安定性制約**: 864×480 は294f超（311f〜）で GPUリセット/クラッシュ実績、高フレームI2V（362f）も不安定。表現検証は原則 **124f（5.17s）** を基本とし、長さが必要な場合のみ 209f/277f/294f（864×480）または362f（768×448）。**重い構成の前後はサーバーをクリーン再起動**。
- **pi-H3 は FL2VA 専用**。R2V / ControlNet / 音声参照は `ref2va` が必須。pi-H3 DWD と外部LoRAの併用は未検証のため、互換性テストと代替（LightX2V Turbo 4step またはベース20step）を計画に含める。
- ライセンス: 生成物・派生LoRAは MiniMax H3 Community License。商用利用条件（地域・売上・Comfyライセンス）に注意。

## ダウンロード計画（追加DLあり）

配置先はすべて `$XEPI_ROOT/ComfyUI/models/` 配下。DLは `$XEPI_ROOT/dl_express/` にログ・レジューム（`.part`）を残し、**原則サーバー停止中または生成バッチ間**に実行（SMR HDD の同時読み書きを避ける）。DL後にサイズ照合と最小ロードチェックを行う。

### Stage 1: 軽量な表現追加（目安 約10.8GB：コア0.69GB＋LoRA約10.15GB/25本）
| ファイル | 取得元 | サイズ | 配置先 | 用途 |
|---|---|---|---|---|
| `minimaxh3_*.safetensors` ×10 | Comfy-Org/MiniMax-H3 `embeddings/` | 極小 | `embeddings/` | プロンプト埋め込み10種 |
| `minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors` | LBH-123-AI/Minimax_h3_latent_Upscaler | 0.69GB | `latent_upscale_models/` | Latent 2倍アップスケール＋仕上げ |
| LoRA 25本（下記「LoRA検証セット」参照） | 各HFリポジトリ | 約10.15GB | `loras/` | 高速化・リアリズム・カメラ/アクション・スタイル |

### Stage 2: R2V・ControlNet（目安 約32.8GB：コア29.5GB＋R2V LoRA約3.34GB/5本）
| ファイル | 取得元 | サイズ | 配置先 | 用途 |
|---|---|---|---|---|
| `minimax_h3_ref2va_pruned_int8_convrot.safetensors` | Comfy-Org/MiniMax-H3 `diffusion_models/` | 20.97GB | `diffusion_models/` | R2V / AddGuide / ControlNet / 音声参照 |
| `minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors` | Comfy-Org/MiniMax-H3 `loras/` | 1.96GB | `loras/` | R2V 4step（厳密参照は20〜25stepも比較） |
| `minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot.safetensors` | Comfy-Org/MiniMax-H3 `model_patches/` | 4.53GB | `model_patches/` | ControlNet Union 2.0（Canny/Depth/HED/MLSD/Pose/Scribble/Layout/Gray＋インペイント） |
| `sdpose_wholebody_fp16.safetensors` | Comfy-Org/SDPose `checkpoints/` | 1.92GB | `checkpoints/` | ポーズ抽出（SDPoseサブグラフ） |
| `rt_detr_v4-x-hgnet_fp16.safetensors` | Comfy-Org/SDPose `diffusion_models/` | 0.12GB | `diffusion_models/` | 人物検出（SDPoseサブグラフ） |

- 任意（結果次第で追加）: Pika-H3-Flex Comfy LoRA（FL2VA/Ref2VA 各1.96GB、計3.92GB）、latent upscaler 2D版（0.36GB＋カスタムノード）。FastH3（各22GB、VSA必須）は XPU 非対応のため**今回は導入しない**。
- 参考入力素材（小さい）: Comfy-Org/workflow_templates のサンプル（`h3_frame_ref_1..4.png`、`red_superboy_on_city_roof.png`、`mecha_dragon_lightning.png`、`dancer_field_pose.mp4` 等）を `$XEPI_ROOT/ComfyUI/input/express/` へ。自作の参照キャラクターシート・音声クリップも同所に用意する。
- 合計 DL 目安: **約43.7GB**（Stage 1 約10.8GB＋Stage 2 約32.8GB、HDD空き1.65TBで余裕あり）。ネットワーク実測 ~8-9MB/s 前提で Stage 1 約20分、Stage 2 約70分（計約1.5時間）。レジューム可。

### LoRA検証セット（Stage 1向け・FL2VA/T2V/I2V系 25本／約10.15GB）

| カテゴリ | ファイル（取得元リポジトリ） | サイズ | 検証観点・備考 |
|---|---|---|---|
| 高速化/継続 | `h3_antiburn_universal_v1.safetensors`（Imagineer13/H3-Anti-Burn-LoRA） | 0.31GB | D追加30.5秒、0.5/0.6で顔焼け低減 |
| 高速化 | `minimax_h3_turbo_v4_step600_ema.safetensors`（larryvrh/MiniMax-H3-Turbo-Lora） | 0.78GB | 4〜8step、6〜8stepを比較 |
| 高速化 | `minimax_h3_fl2v_turbo_4step_v1.3_768p_comfyui_bf16.safetensors`（lightx2v/Minimax-h3-Turbo） | 1.96GB | 標準4step・LoRA互換の基準 |
| 高速化 | `minimax_h3_fl2v_turbo_8step_v1.2_768p_comfyui_bf16.safetensors`（lightx2v/Minimax-h3-Turbo） | 2.12GB | 8step品質/速度比較 |
| 高速化+モーション | `minimax-h3_fl2v_4Step_motion_enhancer.safetensors`（rzgar/minimax-h3_fl2v_8Step_motion_enhancer） | 1.38GB | 4step＋動き強化 |
| モーション | `minimax_h3_temporal_expansion_step375_r16.safetensors`（MATLOWAI/MiniMax-H3-Motion-Adapter） | 0.06GB | 時間方向の動き拡張（step375を代表に） |
| モーション補正 | `Motion_Repair_V2.safetensors`（JOKER141/MiniMax-H3-General-Motion-Continuity-Repair） | 0.16GB | I2V継続・破綻補正 |
| リアリズム | `h3-realism-people-t2v-i2v-r2v.safetensors`（fal/MiniMax-H3-Realism-People-LoRA） | 0.13GB | `r34l1sm`、0.6/1.0 |
| リアリズム | `minimax-h3-facial-realism-closeup-cp2000.safetensors`（prithivMLmods/MiniMax-H3-Facial-Realism-CloseUp） | 0.07GB | 顔アップ・肌質 |
| リアリズム | `Minimax-H3-Digicam-Realism Improve Lora.safetensors`（RunningHubAI/rh-minimax-h3-digicam-realism-improve-lora） | 0.16GB | デジカメ風質感 |
| カメラ | `camera_motion_h3_lora_v1_3000_pruned.safetensors`（Jojocodex/minimax-h3-Camera-Motion-lora） | 0.16GB | Push/Pan/Arc等との相性 |
| カメラ | `minimax_h3_flf2v_lora_v1.safetensors`（pablodawson/MiniMax-H3-360-Orbit-LoRA） | 0.16GB | 360°オービット |
| カメラ | `handheld_h3_100.safetensors`（neph1/minimax_h3_handheld_shaky_camera） | 0.08GB | 手持ちシェイク |
| アクション | `wushu_spatial_physics_clean_3000_pruned.safetensors`（Jojocodex/minimax-h3-spatial-physics-lora） | 0.16GB | 空間物理・身体挙動 |
| アクション | `old/wushu_action_h3_lora_v5_3000_fl2va_no-adaln.safetensors`（Jojocodex/minimax-h3-wushu-action-lora） | 0.16GB | 武術アクション（no-adalnでpruned互換） |
| アクション | `H3_Fight_Flow_V2.safetensors`（JOKER141/H3-Fight-Flow-Fight-Interaction-LoRA） | 0.16GB | 格闘・接触インタラクション |
| モーション | `MiniMax-H3-I2V-Anime-Motion-LoRA-1400.safetensors`（prithivMLmods/MiniMax-H3-I2V-Anime-Motion-LoRA） | 0.07GB | I2Vアニメ的動き |
| スタイル | `Style_transfer_DS_step1080.safetensors`（Ashmotv/H3-Style-Transfer-LoRA） | 0.16GB | スタイル転送 |
| スタイル | `checkpoints/anime_anime2d_h3_v1_anime2d_h3_v1_000001750.safetensors`（akhaliq/MiniMax-H3-Anime-2D-Style-LoRA） | 0.16GB | 2Dアニメ |
| スタイル | `checkpoints/full_claymation_h3_v1_claymation_h3_v1_000001750.safetensors`（akhaliq/MiniMax-H3-Claymation-Style-LoRA） | 0.16GB | クレイメーション |
| スタイル | `3dsrx_minimax_h3_rank16-step00001250.safetensors`（SOLRICKS/3D-Animation-Style-MiniMax-H3） | 0.30GB | 3Dアニメーション |
| スタイル | `minimax-h3-monet-style-lora.safetensors`（neonforestmist/Minimax_H3_Monet_Style_LoRA） | 0.07GB | モネ風絵画 |
| スタイル | `minimax_h3_looping_sketch_anime_v1.safetensors`（Inner-Reflections/MiniMax-H3-Looping-Sketch-Anime） | 0.60GB | ループする手描きアニメ |
| スタイル | `1980s_horror_2_h3_185.safetensors`（neph1/1980s_horror_movies_lora_minimax_h3_v2） | 0.31GB | 1980年代ホラー |
| スタイル | `1920s_horror_h3_140.safetensors`（neph1/1920s_horror_movies_minimax_h3） | 0.31GB | 1920年代ホラー |

- 取得前に各モデルカードで対象タスク（FL2VA/Ref2VA/T2V/I2V）、トリガーワード、推奨strength、ライセンスを確認し、`LORA_MATRIX` に記録。ファイル名・推奨stepが更新されている場合は最新推奨を優先。NSFW/無検閲系は今回の検証対象から除外する。
- **Stage 2向け R2V LoRA 5本（約3.34GB）**: `h3_character_swap_v1.5.safetensors`（akatz-ai、0.16GB、キャラ差し替え）、`MiniMax-H3_Ref2VA-LoRA-CrossView-Warp_v1_3500.safetensors`（Cseti、0.60GB、視点変更）、`minimax-h3_ref2va_8Step_motion_enhancer.safetensors`（rzgar、1.96GB、R2V動き強化）、`Anime2Realsim__H3.safetensors`（LiseTY/Minimax-H3-ref2v_Anime_2_Realism、0.31GB、アニメ→実写）、`wushu_h3_r2v_v7_2000.safetensors`（Jojocodex/wushu-action-v7-minimax-h3-fl2va-ref2va-lora、0.31GB、武術R2V）。Stage 2でR2Vと組み合わせて検証。
- 追加の任意LoRA: Pika-H3-Flex（各1.96GB）、Acc-LoRA（8step）、DMAD 4step、Character Sheet系など。まず上記30本を完走し、結果を見て拡張する。

## ワークフロー化・記録の原則（各検証直後・必須）

- **検証済み（合格）のものは、フェーズ完了を待たず、その検証の直後（結果確認・合格判定のタイミング）に随時ワークフローJSON化する。** 1ケース実行 → 評価 → 合格判定 → その場でJSON生成・実環境配置・Note記入 → 次ケースへ、を基本サイクルとする（フェーズ末尾にまとめて作らない）。
- 不合格・失敗ケースはワークフロー化せず、`EXPRESSIVENESS_RESULTS_ja.md` に理由と再現条件だけを記録する。途中で設定を改良して合格した場合は、合格時点の最新設定でワークフロー化する。
- 成功した検証には**対応ワークフローJSONを作成**し、`~/xePiflowH3-B65/workflows/` と `$XEPI_ROOT/ComfyUI/user/default/workflows/` の両方へ配置（GUI F5で再現可能）。
- 命名:
  - pi-H3 ベース: `piH3_1_5_DWD_B65_express_<phase>_<key>.json`（例 `..._express_s0_dialogue_ja.json`）
  - R2V/ControlNet/標準4stepベース: `h3_express_<phase>_<key>.json`
  - 長尺継続の Anti-Burn 版: `piH3_1_5_DWD_B65_i2v_continuation_cached_antiburn.json`
- 各JSONの `MarkdownNote`（B65 Notes）に **検証日 / status / wall / デノイズ秒・s/it / 出力 / 入力素材 / cond sha1 / LoRA名・強度 / steps / 既知の注意** を記載。
- 結果は `~/xePiflowH3-B65/docs/verification/02_expressiveness/EXPRESSIVENESS_RESULTS_ja.md` にフェーズ別の表（ケース・設定・成否・時間・評価・対応ワークフロー）で記録。
- 素材・出力:
  - プロンプト: `~/xePiflowH3-B65/prompts/express/`
  - 参照画像/動画/音声: `$XEPI_ROOT/ComfyUI/input/express/`（大容量はリポジトリに入れない）
  - 生ログ/評価/コンタクトシート: `$XEPI_ROOT/verify_express/`
  - 出力動画: `$XEPI_ROOT/ComfyUI/output/pih3/expr_*.mp4`
  - 条件付けキャッシュ: `$XEPI_ROOT/cond/`（T2V/I2V）、Stage 2 で `cond_r2v/` を新設
- コミット/push はフェーズ単位（ワークフロー・プロンプト・スクリプト・結果ドキュメント）。各フェーズ完了時に RUNBOOK と Cline グローバル記憶も更新。

## 評価指標・合格基準

- 技術: `status=success`、映像＋音声あり、ffprobe でフレーム数・尺（音声尺差 ±0.05s 以内）・AAC 2ch/32kHz、wall/デノイズ秒/s/it、VRAM/RAM、GPUエラー有無。
- 視覚: 0/25/50/75/98% コンタクトシート、フレーム間差分の時系列（破綻・フリーズ・焼け検出）、プロンプト追従の主観チェック（要素ごとに 3段階: 明確/部分的/不可）。
- 音声: ffprobe/ffmpeg のラウドネス・無音区間・スペクトログラム、リップシンクと発話内容の主観確認（必要なら音声認識で補助）。**台詞の正確さは人間の聴取確認を必須**とする。
- 合格目安:
  - Stage 0: マルチショットのカットが認識可能、カメラ指示が識別可能、日本語/英語台詞が聞き取れる、画面文字が読める、スタイル差が明確、FL2VA補間が成立。
  - Stage 1: Embeddingの効果が視認できる、LoRAが形状エラーなくロードされ効果が出る、Anti-Burnで顔焼け指標が改善、Upscalerでディテール向上＋破綻なし。
  - Stage 2: R2Vで参照の同一性/スタイル/モーション/声質が保持される、AddGuideで指定フレームの構図が固定される、ControlNetでポーズ/深度/エッジが追従、マスクインペイントが局所編集として成立。

## Phase 0: 準備（目安30分・DLなし）

1. HDDマウント確認、H3サーバーをクリーン起動（`scripts/start_h3.sh`）、キュー0・`/object_info` でH3ノード確認。
2. 検証スクリプト `scripts/verify_expressiveness.py` を作成（`scripts/verify_long.py` を拡張）:
   - サブコマンド: `prompt`（T2V/FL2V バッチ、`--salt` でキャッシュ回避）、`compare`（2step/4step等）、`eval`（ffprobe/差分/コンタクトシート/音声統計）、`status`。
   - 条件付けは既存 `cond/` のキャッシュを再利用。プロンプトは `prompts/express/*.txt`、結果は `$XEPI_ROOT/verify_express/results.jsonl`。
3. ワークフロー生成スクリプト `scripts/make_expressiveness_workflows.py` を準備（結果テーブルからJSON生成＋構造チェック＋実環境コピー）。
4. 参照素材の準備: Comfyテンプレートのサンプル画像/動画、既存生成物からの静止画/キャラクターシート、音声クリップ（24fps・正しいフレーム長・2〜15秒に正規化する `prep_refs.sh` も用意）。
5. サーバー起動状態・ベースライン（既存5秒・864×480、pi-H3 2step）を1本再確認。

## Phase 1: Stage 0 プロンプト表現マトリクス（DLなし・目安1〜1.5時間）

基本条件: FL2VA + pi-H3 1.5 DWD 2step、864×480、124f（5.17s）、seed固定。長さは必要なケースのみ 209f/277f（864×480）または362f（768×448）。4step比較は同一プロンプト・同一seedで実施。

| ID | 検証項目 | ケース例 | 生成数 |
|---|---|---|---|
| S0-A | プロンプト形式 | 公式H3形式 vs 短い自然文（同一内容） | 2 |
| S0-B | マルチショット/カット | 5sで2カット（`At 00:02.500`）、8.7sで3カット | 2 |
| S0-C | カメラワーク | Push In / Pull Out / Pan Right / Arc Shot / POV / Roll Clockwise / Shake Strongly | 6 |
| S0-D | 台詞・話者・音声 | 日本語1話者、日本語2話者、英語1話者、歌声、SFX＋スコア、無音（N/A） | 6 |
| S0-E | 画面文字 | 日本語、英語、中国語の看板/UI/ロゴ | 3 |
| S0-F | スタイル/用途 | live-action、2Dアニメ、3D CG、claymation、watercolor、vintage film、製品広告風、MV風 | 8 |
| S0-G | FL2VA / L2VA | 先頭＋末尾の2枚指定、末尾のみ指定 | 2 |
| S0-H | アスペクト比 | 21:9、9:16、1:1、4:3（32倍数、0.4MP前後） | 4 |
| S0-I | 2step vs 4step | 代表4種（マルチショット、日本語台詞、画面文字、カメラ）を4stepで再生成 | 4 |

- 合計 約37本（大半5秒、1本あたりウォーム約42秒＋評価）。実行はバッチ化し、各ケースは独立seed/プロンプトファイルで管理。
- 重点確認:
  - **音声品質**: 2stepと4stepで日本語台詞・リップシンク・ノイズを比較。2stepで実用不可なら、以降の音声系は4stepまたは標準4step（Stage 1のLightX2V）を既定にする。
  - **画面文字**: 日本語/中国語の字形崩れ、終盤の文字化け（INT8 attention の影響）を確認。
  - **FL2VA**: 先頭と末尾が正しく一致するか、末尾画像の中央クロップ/アスペクト差の影響を確認。
- 成果物: `EXPRESSIVENESS_RESULTS_ja.md` に Stage 0 表、代表ワークフロー（少なくとも各カテゴリ A〜I の成功例）を `workflows/piH3_1_5_DWD_B65_express_s0_*.json` として追加。結果・スクリプト・ワークフローをコミット/push。
- **ワークフロー化タイミング**: S0-A〜S0-I の各ケースは、評価・合格判定が出た時点で**その場で** `workflows/piH3_1_5_DWD_B65_express_s0_<key>.json` を生成し、実環境へ配置・Note記入する。結果表も逐次追記する。
- 判断ゲート: Stage 0 の結果で「2step/4stepどちらを音声・文字・台詞の既定にするか」を決める。Stage 1 DLへ進む前にサーバーをクリーン再起動。

## Phase 2: Stage 1 軽量な表現追加（DL 約10.8GB・目安3〜4時間）

1. **DL**: Stage 1 ファイル（Embeddings 10種、Upscaler、LoRA 25本）を取得し、サイズ照合。サーバー停止中に実行。取得後、最小のロード確認（LoRA一覧/モデル一覧）。
2. **2A Embeddings 10種**（5s・864×480・pi-H3、10本）:
   - 各埋め込みの効果に合うプロンプトで `embedding:minimaxh3_*` を付与して生成。ベースライン（Stage 0 の同系プロンプト）と比較。
   - 効果が視認できるか、副作用（破綻・文字化け）がないかを記録。
3. **2B LoRA 互換性・大規模LoRAマトリクス検証（Stage 1 全25本）**:
   - 経路A: pi-H3 DWD（cached/full）に `LoraLoaderModelOnly` を追加して外部LoRAを併用できるか検証（形状エラー・スキップ・品質変化をログ確認）。
   - 経路B（フォールバック）: 標準経路（FL2VA + LightX2V Turbo 4step v1.3 / 8step v1.2、またはベース20step）にLoRAを適用。`MiniMaxH3ImageToVideo`＋標準sampler＋VAEデコードのワークフローを新規作成。
   - **対象は「LoRA検証セット Stage 1」の25本すべて**。まず `LORA_MATRIX_ja.md` を作成し、各LoRAの対象タスク（FL2VA/T2V/I2V）、トリガーワード、推奨strength、推奨step、rank/サイズ、ライセンス、pruned/adaln互換の事前情報を整理する。
   - **共通A/Bテスト**: カテゴリ別の基準プロンプト・固定seedを用意（Realism=人物ショット、Camera/Action=動作シーン、Style=共通シーン、I2V系=共通の先頭画像）し、**LoRA off（基準）vs on** を5秒・864×480で比較。強度は原則1.0、カテゴリ推奨値（0.6〜1.0）があれば併記。オフ側はカテゴリごとに共用してクリップ数を抑制。
   - **タイプ別検証**:
     - Turbo系（LightX2V 4step v1.3 / 8step v1.2、larry v4、rzgar 4Step motion enhancer）: 2/4/6/8stepで速度・品質・音声・動きの比較。
     - Motion系（Temporal Expansion、Motion Repair V2、Anime Motion）: I2V先頭画像または既存継続クリップで動きの変化・破綻補正を評価。
     - Realism系（Realism People、Facial Realism CloseUp、Digicam）: 顔・肌・質感・カメラ感を比較。
     - Camera/Action系（Camera Motion、360 Orbit、Handheld、Spatial Physics、Wushu Action、Fight Flow）: 同じ基準プロンプトで動き・カメラ・接触表現を比較。
     - Style系（Style Transfer、Anime 2D、Claymation、3D Animation、Monet、Looping Sketch、Horror 1980s/1920s）: スタイル差・一貫性・破綻を比較。
   - **強度スイープ**: 有望LoRA（少なくとも Realism People、Camera Motion、360 Orbit、Style Transfer、Wushu Action、Anti-Burn）は強度 0.5 / 0.8 / 1.0 を比較。
   - **スタックテスト**: 代表的な組み合わせ（例: Realism People × Style Transfer、Turbo × スタイルLoRA）を1〜2本試し、LoRA併用時の競合・破綻・強度調整を記録。
   - **記録項目**: load成否/警告（adalnスキップ等）、トリガー効果、プロンプト追従、所要時間、音声への影響、pruned互換、推奨strength/step、副作用。NSFW/無検閲系は対象外。
   - **ワークフロー化**: LoRAごとに合格時点で `piH3_1_5_DWD_B65_express_s1_lora_<name>.json` または `h3_express_s1_lora_<name>.json` を作成し、トリガー・strength・step・基準プロンプト・実測値をNoteに記入。`LORA_MATRIX_ja.md` の行にワークフローファイル名を追記する。
4. **2C Anti-Burn LoRA と長尺継続（D追加で約30.5秒）**:
   - 既存25.4秒（A+B+C）の C 最終フレームを `ffmpeg` で抽出→D用 I2V条件付け保存→クリーン再起動→D124生成→`scripts/concat_long_clips.sh` で連結。
   - D生成を「Anti-Burnなし」「Anti-Burn 0.5」「Anti-Burn 0.6」で比較（可能なら各1本、計3本）。継続は必ず124f区間＋クリーン再起動。
   - 評価: 顔領域の高周波（ラプラシアン分散）・彩度・フレーム差分・コンタクトシートで「焼け」を比較。継ぎ目と音声連続性も確認。
   - 成功時は `piH3_1_5_DWD_B65_i2v_continuation_cached_antiburn.json` を作成。
5. **2D Latent Upscaler 3D**:
   - 標準経路（LightX2V 4stepまたは20step）で5秒・864×480（latent）を生成→`MiniMaxH3LatentUpscaleWithModel` で 1728×960（2倍）→低denoise（0.1/0.25/0.35）で仕上げ→VAEデコード。
   - 音声がそのまま維持されること、ディテール向上、ゴースト/破綻、VRAM/RAM、所要時間を記録。必要なら `latent_upscale_models` のローダーノード接続を確認。
   - 成果物: `h3_express_s1_latent_upscale.json`、`workflows/piH3_1_5_DWD_B65_express_s1_*.json`。
6. **ワークフロー化タイミング**: 2A〜2D の各検証は、合格したその時点で対応ワークフロー（`piH3_1_5_DWD_B65_express_s1_*.json` / `h3_express_s1_*.json`）を生成・実環境へ配置し、Noteに実測値を記入する。Stage 1 の結果は逐次 `EXPRESSIVENESS_RESULTS_ja.md` に追記し、フェーズ完了時にコミット/push。サーバーをクリーン再起動して Stage 2 へ。

## Phase 3: Stage 2 R2V・AddGuide・ControlNet（DL 約32.8GB・目安5〜7時間＋DL約70分）

### 3-0. 準備・R2V条件付けキャッシュ
- Stage 2 をDL（`ref2va_pruned_int8`、`ref2v_turbo_4step`、`fun_controlnet_union_2.0_pruned_int8`、SDPose 2点、R2V LoRA 5本）。サーバー停止中に取得。
- **R2V条件付けキャッシュ**を実装: `custom_nodes/h3_r2v_cond_cache.py`（`H3R2VCondSave` / `H3R2VCondLoad`、`cond_r2v/*.pt`）。`MiniMaxH3ReferenceToVideo`（必要なら `MiniMaxH3AddGuide` も）の positive とAV latentを保存し、サンプリング時はDiTのみで実行できるようにする。I2Vキャッシュと同様にTE/VAEロード→保存→クリーン再起動→DiT生成の手順を確立。
- フルR2V実行が安定する場合も、反復検証はキャッシュ経路を優先（RAM 30GB・XPUリセット対策）。
- 入力素材の正規化: 参照動画は24fps・2〜15秒・17k+5長、参照音声は2〜15秒、画像は32倍数へ。`prep_refs.sh` で前処理。

### 3-A. R2V 参照検証（5秒・768p前後、まず各1〜2本）
| ID | 参照 | 検証内容 | 比較 |
|---|---|---|---|
| S2-A1 | 画像1枚（キャラクターシート/人物） | `<Picture 1>` の同一性保持、表情・衣装・構図 | 20〜25step vs Ref2V Turbo 4step、`ref_image_size=match` vs `max` |
| S2-A2 | 画像1枚（スタイル） | スタイル参照＋新規被写体の生成 | 同上 |
| S2-A3 | 動画1本（ダンス/カメラパン等） | `<Video 1>` のモーション/カメラ再現（被写体は新規） | 20〜25step vs Turbo 4step |
| S2-A4 | 音声1本 | `<Audio 1>` の声質/話し方を参照した新規台詞（日本語/英語） | 20〜25step、音声フィールド明記 |
| S2-A5 | 複合（画像＋動画＋音声） | キャラ＋動き＋声質の同時参照（上限: 画像≤9・動画≤3・音声≤3・合計≤12） | 成功可否とVRAM/RAM |
- 評価: 参照同一性（顔・衣装・色）、モーション追従、声質類似、プロンプト追従、音声同期、時間。参照が弱い場合はステップ増/強度・解像度・`ref_image_size` を調整。
- 代表成功例を `workflows/h3_express_s2_r2v_*.json` に。

### 3-B. AddGuide マルチフレーム参照
- R2V positive に `MiniMaxH3AddGuide` を直列接続し、`frame_idx` 0 / 36 / 72 / 120（24fps）などに参照画像（または短いクリップ）を固定。マルチショットの各カット頭、ポーズ固定、クリップ継続アンカーを検証。
- `MiniMaxH3AddGuide` は画像をVAEエンコードして conditioning に入れるため、R2Vキャッシュにガイド込みで保存できるよう拡張（保存時にVAEでエンコード→再起動後はDiTのみ）。難しければフル実行＋クリーン再起動で1本ずつ。
- 評価: 指定フレームの構図一致、カット遷移、音声の継続、ドリフト。`h3_express_s2_multiframe_*.json` を作成。

### 3-C. Fun ControlNet Union 2.0 + Inpaint
- 公式テンプレート `video_minimax_h3_fun_controlnet_union.json` を取得・解析し、ComfyUI 0.47.0 で `MiniMaxH3FunControlNetApply` に Union 2.0 int8 パッチを適用。モデルは `ref2va_pruned_int8`（fl2vaでも動作可）、`guidance_scale=1.0`、`strength=1.0` を基準。
- 検証:
  1. **Pose**: サンプル `dancer_field_pose.mp4` または SDPose サブグラフで骨格抽出→ダンスモーション再現。
  2. **Depth / Canny**: 制御動画（サンプルまたは自前生成）で構図・エッジ追従を確認。HED/MLSD は余力があれば。Scribble/Layout/Gray（v2新規）は探索的に1本ずつ。
  3. **Inpaint**: 生成済みクリップにマスク動画（1=再生成）を作成し、`source_video`＋`mask` で局所編集。マスク外が保持され、マスク内がプロンプト通り再生成されるか確認。音声への影響も確認。
- ステップ数は20〜25step（または Turbo 4step）で比較。5秒・0.4〜0.7MPで開始し、安定なら768p。
- 成功例を `workflows/h3_express_s2_controlnet_*.json` に。

### 3-D. R2V LoRA 検証（Stage 2向け5本）・応用
- **R2V LoRA 5本**（約3.34GB）をR2Vワークフローで検証し、合格ごとに `h3_express_s2_lora_<name>.json` を作成：
  - **Character Swap V1.5**（`<Video 1>`＋`<Picture 1>`、strength 1.0）: 差し替え同一性・タイミング・音声。簡易ワークフローまたは H3 Relay 2.0。1〜2本試す。
  - **CrossView Warp**（Ref2VA、視点変更）: 参照画像の視点違い生成・一貫性。
  - **rzgar ref2va 8Step motion enhancer**: 8stepでの動き強化と品質・速度。
  - **Anime 2 Realism**: アニメ参照→実写風変換。
  - **Wushu R2V v7**: 武術アクションの参照駆動。
  - 各LoRAはR2Vの基準プロンプト・参照素材でA/B比較し、対象タスク・トリガー・推奨strength・step・pruned互換を `LORA_MATRIX_ja.md` に追記。
- R2V 出力に Latent Upscaler を適用（高解像度仕上げ）。
- Pika-H3-Flex（fl2va/ref2va）は結果次第で追加DLし比較。

### 3-E. 記録・コミット
- **ワークフロー化タイミング**: 3-A〜3-D の各ケースも、評価・合格判定が出た直後に**その場で**対応ワークフロー（`h3_express_s2_*.json`）を生成し、B65と実環境へ配置・Note記入する（サブフェーズ末尾にまとめない）。結果表も逐次追記する。
- 各サブフェーズ（R2V / AddGuide / ControlNet / 応用）ごとに結果表・対応ワークフロー・プロンプト・入力素材一覧を追加し、コミット/push。`EXPRESSIVENESS_RESULTS_ja.md` に「何ができ、何が弱いか」「推奨設定」「限界」を明記。

## Phase 4（任意）: LoRA学習の実現性調査

- `ostris/ai-toolkit` の `extensions_built_in/diffusion_models/minimax_h3` をコード確認し、XPU 対応可否・必要VRAM・学習速度の見積もりを整理（実際の学習は行わない）。
- XPUで不可の場合は、外部CUDA/クラウドでの学習手順・コスト・必要データセット形式（画像/動画キャプション、24fps、rank等）を文書化。
- ローカルで推論適用できるコミュニティLoRAの一覧・選定基準（pruned互換、ライセンス、強度）を結果表に追記。

## リスクと対策

| リスク | 対策 |
|---|---|
| R2Vフル実行でRAM/VRAM不足・XPUリセット（TE+VAE+DiT同時ロード） | R2V条件付けキャッシュ（保存→再起動→DiTのみ）を必須手順に。5秒・0.4MP・参照数最小から開始。失敗時は解像度/長さ/参照数を下げる |
| pi-H3 DWD と外部LoRAの非互換・形状エラー | 経路A（pi-H3＋LoRA）を検証し、不可なら経路B（LightX2V Turbo 4step またはベース20step＋LoRA）を標準に。adalnスキップなどログを記録 |
| 2stepでの音声・台詞・画面文字の品質不足 | Stage 0 で2step/4step/標準4stepを比較し、音声系の既定stepを決定。R2V取得後は音声先出し2パスも評価 |
| LoRA/参照の競合・ドリフト | 参照は20〜25step、スタイルLoRA強度0.5前後から。LoRA off/on の同一seed比較を必須に |
| SMR HDDのDLと生成の同時実行で速度低下 | DLはサーバー停止中または生成バッチ間。レジューム使用、必要なら `ionice`/`nice`。大容量DL中は生成しない |
| ControlNetの前処理（Pose/Depth/Canny）が未整備 | 公式テンプレートのSDPoseサブグラフとサンプル制御動画を利用。自前動画は `prep_refs.sh` で24fps・17k+5へ正規化 |
| 参照形式の制約違反（24fps・2〜15秒・上限数） | `prep_refs.sh` で正規化。画像≤9、動画≤3（各2〜15秒・合計≤15秒）、音声≤3（各2〜15秒・合計≤15秒）、合計≤12をチェック |
| 高フレーム連続実行でのクラッシュ | 表現検証は124f基本。209f/277f/294fは864×480、362fは768×448のみ。311f以上の連続実行を避け、重い処理の前後でクリーン再起動 |
| 時間超過・検証過多 | コア（Stage 0 → Stage 1 LoRAマトリクス → R2V 3-A → ControlNet 3-C）を優先。LoRAはカテゴリごとに基準合格を出し、拡張枠（Pika/Acc/DMAD等）は後回し。各サブフェーズでコミットし中断可能に |
| 再起動・作業消失 | 出力・ログ・キャッシュはHDD側（`$XEPI_ROOT`）へ保存。プロンプト・ワークフロー・結果・スクリプトはB65へフェーズ単位でコミット/push |

## 実行順序とチェックポイント

1. **計画・調査の記録**: `EXPRESSIVENESS_RESEARCH_ja.md` と `EXPRESSIVENESS_PLAN_ja.md` をコミット/push（この計画書の確定）。
2. **Phase 0**: サーバー起動・スクリプト・素材準備・ベースライン確認。
3. **Phase 1（Stage 0）**: プロンプト表現マトリクス実行 → 評価 → `EXPRESSIVENESS_RESULTS_ja.md` 作成 → 検証済みワークフロー配置 → コミット/push → 結果報告。
4. **Phase 2（Stage 1）**: Stage 1 DL（LoRA 25本含む） → Embeddings → LoRA互換・大規模LoRAマトリクス（`LORA_MATRIX_ja.md`） → Anti-Burn＋D追加（30.5秒） → Latent Upscaler → 各合格の都度ワークフロー化・結果追記 → コミット/push → 報告。
5. **Phase 3（Stage 2）**: Stage 2 DL（R2V LoRA 5本含む） → R2Vキャッシュ実装 → 3-A R2V → 3-B AddGuide → 3-C ControlNet/Inpaint → 3-D R2V LoRA/応用 → 各合格の都度ワークフロー化 → サブフェーズごとにコミット/push → 報告。
6. **Phase 4（任意）**: LoRA学習の実現性調査を追記。
7. **完了時**: RUNBOOK・README・Clineグローバル記憶を更新し、最終サマリー（できること・弱いこと・推奨既定設定・限界）を提示。

## スケジュール目安

| フェーズ | DL | 実行・評価 | 合計目安 |
|---|---|---|---|
| Phase 0 準備 | なし | 30分 | 30分 |
| Phase 1 Stage 0 | なし | 1〜1.5時間 | 1〜1.5時間 |
| Phase 2 Stage 1 | 約10.8GB（約20分） | 3〜4時間 | 3.5〜4.5時間 |
| Phase 3 Stage 2 | 約32.8GB（約70分） | 5〜7時間 | 6〜8時間 |
| Phase 4（任意） | なし | 30〜60分 | 30〜60分 |
| 合計 | 約43.7GB | 8〜11時間 | **1〜2日（分割実行）** |

## 成果物・実行コマンド（予定）

- スクリプト:
  - `~/xePiflowH3-B65/scripts/verify_expressiveness.py`（prompt / compare / eval / status）
  - `~/xePiflowH3-B65/scripts/make_expressiveness_workflows.py`（結果→ワークフロー生成・構造チェック・実環境コピー）
  - `~/xePiflowH3-B65/prep_refs.sh`（参照素材の24fps/尺/解像度正規化）
  - `~/xePiflowH3-B65/scripts/dl_express.sh`（Stage 1/2 DL・レジューム・サイズ照合）
  - `~/xePiflowH3-B65/custom_nodes/h3_r2v_cond_cache.py`（R2V条件付けキャッシュ）
- 結果・記録:
  - `~/xePiflowH3-B65/docs/verification/02_expressiveness/EXPRESSIVENESS_RESEARCH_ja.md`（調査）
  - `~/xePiflowH3-B65/docs/verification/02_expressiveness/EXPRESSIVENESS_PLAN_ja.md`（本計画）
  - `~/xePiflowH3-B65/docs/verification/02_expressiveness/EXPRESSIVENESS_RESULTS_ja.md`（結果・対応ワークフロー・推奨設定）
  - `~/xePiflowH3-B65/docs/verification/02_expressiveness/LORA_MATRIX_ja.md`（LoRA 30本の対象タスク・トリガー・strength・step・互換性・結果・対応ワークフロー）
  - 生データ: `$XEPI_ROOT/verify_express/{results.jsonl,*.log,eval/}`
  - 出力: `$XEPI_ROOT/ComfyUI/output/pih3/expr_*.mp4`
- 検証済みワークフロー: `~/xePiflowH3-B65/workflows/` と `$XEPI_ROOT/ComfyUI/user/default/workflows/`
- 実行例:
  - `python3 scripts/verify_expressiveness.py prompt --phase s0 --cases all --seed 42`
  - `python3 scripts/verify_expressiveness.py compare --cases s0_i --steps 2,4`
  - `python3 scripts/verify_expressiveness.py eval --dir $XEPI_ROOT/ComfyUI/output/pih3`
  - `python3 scripts/make_expressiveness_workflows.py --phase s0`
  - `bash scripts/dl_express.sh stage1` / `bash scripts/dl_express.sh stage2`
  - `bash prep_refs.sh input.jpg input.mp4 input.wav`

## 完了条件（Definition of Done）

- Phase 1〜3 のコア検証が終了し、各成功ケースに対応するワークフローJSONが B65 と実環境に配置されている。
- `LORA_MATRIX_ja.md` にLoRA 30本（Stage 1 25本＋Stage 2 5本）の検証結果・推奨設定・対応ワークフローが記録されている。
- `EXPRESSIVENESS_RESULTS_ja.md` に成否・時間・評価・推奨設定・限界・対応ワークフローが記録され、フェーズごとにコミット/push 済み。
- 音声・台詞・画面文字・参照・ControlNet・LoRA・Upscaler について「実用上の既定設定」と「苦手なこと」が明文化されている。
- RUNBOOK・README・グローバル記憶が最新化されている。
