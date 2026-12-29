# MiniMax H3 第三者拡張（X等で話題の実証）検証計画（2026-12-29）

関連: `../02_expressiveness/EXPRESSIVENESS_PLAN_ja.md` / `../02_expressiveness/LORA_MATRIX_ja.md` / `../01_long_duration/LONG_DURATION_RESULTS_ja.md` / `../07_3min_silent_film/H3_VAE_GRID_NOTE_ja.md` / `workflows/README.md` / `/home/kage/third_party/README.md`

改訂: 2026-12-29 初版 / 同日 レビュー反映（V1の pi-H3 経路、V6 ブロッカー解消、A/A 対照、BypassLoRA 比較、候補 V9/V10 追加、Phase 順序をリスク順に変更、見積り修正）/ **同日 重点検証 A0（Singularity V3 本体・Alissonerdx）を追加し最優先に組込み** / **同日 A0 検証完了（T0〜T6、結果は `THIRD_PARTY_EXT_RESULTS_ja.md`）** / **同日 A0-4 追試完了（§0.5）と EverWorld-Omni 検証（A1・§0.6）の計画欄を追加** / **同日 §0.6 を完全自走プロトコル（人間判断なし・各段階で AI 観測ゲート・最後に人間確認パック）に改訂**

## 目的

- 2026年12月時点で X / Reddit / GitHub / Hugging Face で話題の MiniMax H3 **第三者製の拡張実装**（ランナー・カスタムノード・重み）を少数精鋭で採り上げ、**B65（Intel Arc XPU）で実際に動くか／既存の我々の結果を上回るか** を実測で確認する。
- 宣伝文句（「速い」「2K相当」「スメア解消」）は環境差が大きいため、**同一seed・同一condのA/B** と **サーバーログ実測** を正とする。
- 既存の検証領域（表現 Stage 0〜2、尺、アニメ、複数人、3分映画）と重ならない追加価値だけを見る：**時系列スメア修復 / デコード品質 / 学習不要加速 / クリップ連結 / 統合ファインチューンのLoRA化**。
- 合格した構成だけを検証済みワークフロー化し、`THIRD_PARTY_EXT_RESULTS_ja.md` に再現手順・限界・既定値を記録する。

## 0. 重点検証 A0（最優先）— Singularity V3 本体／Alissonerdx

**2件を「重要検証」として最優先で実証する。** 時間枠は **DL込み 3〜4時間**（打ち切り条件付き）。V1〜V6 より先に実施する。

### 時間枠（タイムボックス）

| 段階 | 内容 | 目安 | 状態 |
|---|---|---:|---|
| T0 | HDDマウント・ディレクトリ作成・DL開始 | 5分 | **完了（13:33 着手）** |
| T1 | A0 のDL（約25GB: Alissonerdx 小物 1.7MB＋LoRA 1.5GB＋upscaler 0.69GB＋Singularity 20.97GB＋DMD LoRA 2.29GB 任意） | 50〜90分 | **完了（14:19 `a0_dl.done`）** |
| T2 | `custom_nodes`／site-packages スナップショット、**動画ガイド用 cond 保存**（A0-2/3: LoadVideo→AddGuide→H3R2VCondSave、TEロード込み）、A/A 対照 2本 | 25〜40分 | **完了**（スナップショット、`a0_charswap.pt` 253s・`a0_lms.pt` 35s、A/A は stage1b で実施） |
| T3 | **A0-1 Singularity V3 本体**（8本） | 20〜35分 | **完了（8/8 success）** |
| T4 | **A0-2 Character Swap v1.1**（2〜4本） | 15〜25分 | **完了（2/2 success、s42+off。s43 は OS クラッシュで中断）** |
| T5 | **A0-3 LMS LoRA／LMS latent upscaler**（3〜4本） | 15〜25分 | **LMS 完了（s42 success、s43 はキャッシュ応答）。upscaler は DEVICE_LOST で失敗（2回）** |
| T6 | 評価（VLM 8B＋指標＋目視）・結果記録・WF化 | 30〜45分 | **完了**（`THIRD_PARTY_EXT_RESULTS_ja.md`、WF 2本） |
| A0-4 | 追試（観点別 18本・§0.5） | 60〜80分 | **完了（2026-12-29 20:45、17/18 success）。結果 §9・WF 3本追加** |
| A1 | EverWorld-Omni 検証（E0〜E6・§0.6、自走） | 2〜3時間 | **完了（2026-12-29 22:55）。E0-E2/E5 合格、E3 条件付き、E4 不合格、E6 未実施。結果 §10・WF 3本** |
| — | **合計** | **3〜4時間** | **完了（13:33–18:00、OSクラッシュ・GPUリセット待機含む）** |

- **結果**: [`THIRD_PARTY_EXT_RESULTS_ja.md`](THIRD_PARTY_EXT_RESULTS_ja.md) — 採用: Character Swap v1.1（`alissonerdx/h3_tp_charswap_v11.json`）・LMS r64（`alissonerdx/h3_tp_lms_v1.json`）。見送り: Singularity V3 本体（VLM 2勝2敗・指標混在）。不採用: LMS latent upscaler（`UR_RESULT_ERROR_DEVICE_LOST`）。
- **中断記録**: 15:12 `tp_a0_charswap_s43` 実行中に OS クラッシュ→再起動。16:20 upscaler で xe engine reset（ハング→16:49 kill、10分ガード後に再開）。T0〜T6 は再起動後の手動再開で完走（`/tmp/a0_resume.sh` → `/tmp/a0_stage1b2.sh`）。

- **自律進行（2026-12-29 追加）**: 人間の判断待ちはしない。T0→T6 を**自動で走り切る**。判定は本計画の合否基準＋客観指標で自律的に行い、採用/不採用・既定値は結果ドキュメントに記録する（人間は後から確認）。止めるのは「DL失敗・ロード不可・同一XPUエラー2回連続・時間枠超過」のハード障害のみ。
- **打ち切り条件**: DL が90分超／同一 XPU エラーが2回連続／ロード不可 → 時点の結果を `THIRD_PARTY_EXT_RESULTS_ja.md` に記録して中断。
- DLログ: `$XEPI_ROOT/dl_thirdparty/logs/a0_dl.log`（完了マーカー `a0_dl.done`）。DL先: LoRA/upscaler は `$XEPI_ROOT/ComfyUI/models/`、docs/workflows は `$XEPI_ROOT/verify_thirdparty/alissonerdx/`。

### A0-1 Singularity V3 本体（`DataifyResearch/Minimax-h3_Singularity_V3`）

| 項目 | 内容 |
|---|---|
| 使うもの | `Minimax-h3_Singularity_ref2va_v3_pruned_int8.safetensors`（**20.97GB**）を `models/diffusion_models/` へ。当方 base `minimax_h3_ref2va_pruned_int8_convrot.safetensors` と **同型**（tensors 932 / I8 200 + U8 200 / F32・BF16）であることを Range 取得で確認済み → 同じ `UNETLoader` で差し替え可能の見込み |
| 経路 | Ref2VA ＋ `minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors` 4step、864×480 / 124f / seed 42。cond は既存 `cond_r2v/` の **identity / style_base / video / audio** の4ケースを再利用（新規 encode 不要） |
| 比較 | **base ref2va vs Singularity V3**（同一 seed・同一 cond・同一ステップ）。4ケース×2モデル＝**8本** |
| 評価 | `scripts/qual.py` PSNR（base 対 Singularity）、diff 平均、`grid_metric.py` 16px、VLM 8B 匿名A/B、人手目視、wall/denoise（ログ）、音声 RMS |
| 合否 | 8/8 完走（ロード可・破綻なし）。改善点・劣化点を定性記録し、**改善が確認できた場合のみ採用** |
| 備考 | 作者推奨は「Ref2VA として使う」。プロンプトは主体・スタイル・多人数の記述を明示。X で最大の話題（835k DL / 542 likes） |
| 前提確認 | 当方 `cond_r2v/s2_r2v_{identity,style,video,audio}.pt` を再利用（条件付け encode 不要）。`run_h3_standard.py` は `UNET=<file>`・`COND_TYPE=r2v`・`COND_NAME=<name>`・`LORA=minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors` で実行可能 |

### A0-2 Alissonerdx Character Swap v1.1

| 項目 | 内容 |
|---|---|
| 使うもの | `minimax_h3_character_swap_v1.1_ref2va_fro.safetensors`（**80.7MB** / trigger `body_swap:` / strength 1.0）。手順は同梱 `docs/character-swap.md` と `workflows/minimax_h3_character_swap_workflow_native_nodes_v1.1.json` を参照 |
| 経路 | Ref2VA ＋ 既存クリップ（5s/124f/864×480 の当方検証出力1本）を `MiniMaxH3AddGuide`（`frame_idx=0`）でガイド、参照人物は既存 `anime/characters/*_neutral.png` 等を `<Picture 1>`。プロンプトは docs の v1.1 テンプレート（`{details}` に参照人物の記述）。**`MiniMaxH3AddGuide` は image 入力の多フレームバッチを「クリップ」として扱う仕様（5,22,39,…17k+5 に切り詰め）→ 動画ガイドは `LoadVideo`→`GetVideoComponents`→`AddGuide` の新規 cond 保存が必要**（既存 `encode_r2v_cond.py` は単一画像 guide のみ対応） |
| ステップ | 設計は 8step＋DMD turbo LoRA。**DMD LoRA（`minimax_h3_dmd_ref2va_8step_turbo_pruned.safetensors` 2.29GB, RunningHubAI）を任意DL**。無ければ当方 `ref2v_turbo_4step` 4step で代替（差は注記） |
| 比較/本数 | LoRA 1.0 vs 0.0（2 seeds、計4本）。`Generate Text` ノードは使わず当方テンプレートで代替。同梱WFは依存カスタムノードが多い（`TextGenerateV2`, `VHS_*`, `KJNodes`, `ComfySwitchNode`, `BlockSparseAttention`, `MinimaxH3LatentUpscaler3D`, `BiRefNetRMBG` 等。ノード数 217）→ **同梱WFは参考に、当方の API グラフ（UNETLoader / LoraLoaderModelOnly / MiniMaxH3ReferenceToVideo / MiniMaxH3AddGuide 等）を自前構成**する |
| 評価 | VLM 8B（参照人物の一致／元の構図・動きの保持）＋目視＋`qual.py` PSNR（元クリップ対）＋diff |
| 合否 | 入れ替えが視認でき、構図・動きが保持されること。人物が不安定なら不採用として記録 |

### A0-3 Alissonerdx LMS（シャープ化 LoRA／latent upscaler）

| 項目 | 内容 |
|---|---|
| 使うもの | `minimax_h3_lms_v1.0_r64.safetensors`（**1.24GB**）＋ caption `Enhance this video with sharp, crisp details while preserving a natural photorealistic appearance.`／`h3_upscaler_lms_v0.1.safetensors`（**690.6MB**、LBH 3D upscaler と同サイズ＝同型見込み。`models/latent_upscale_models/`） |
| 経路 | LMS: Ref2VA＋`MiniMaxH3AddGuide`（frame_idx=0、出力解像度・フレーム数は source に一致。動画ガイドは A0-2 と同じ新規 cond 保存を共用）。upscaler: 既存 `MiniMaxH3LatentUpscaleWithModel`（2×: 864×480→1728×960、refine 低 denoise）。必要なら `minimax_h3_lms_v1.0_repair_fro99.safetensors`（106MB）も |
| 本数 | LMS 2本／upscaler 1〜2本。同梱WF（`minimax_h3_lms_workflow.json` 103 nodes / `minimax_h3_lms_repair_workflow_v1.0.json` 33 nodes）は `AIToolkitMiniMaxH3RefVideo`・VHS・KJNodes 依存 → 当方 API グラフで `MiniMaxH3AddGuide` + `LoraLoaderModelOnly` + `MiniMaxH3LatentUpscaleWithModel` を自前構成 |
| 評価 | `grid_metric.py`（Laplacian・16px blockiness）、`qual.py` PSNR（source 対）、VLM 8B、目視 |
| 合否 | 16px格子・過剰シャープの悪化がないこと。改善が明確なら採用 |
| 対象外（次回） | Motion Transfer v2 / TARA（`ComfyUI-BFSNodes` 依存）、Face Motion（`ComfyUI-MFM` 依存）、H3-Image 系（別モデル）。時間枠外として記録のみ |

### ワークフロー化（合格結果のみ・検証直後）

既存の運用（`workflows/README.md`）に合わせ、**合格した結果は検証直後にワークフロー化**する。不合格・劣化・失敗は `THIRD_PARTY_EXT_RESULTS_ja.md` に記録し、WF にしない。

- 正本: `workflows/08_thirdparty_ext/{singularity,alissonerdx}/` に JSON 配置（例: `h3_tp_singularity_v3_{identity,style,video,audio}.json`、`h3_tp_charswap_v11.json`、`h3_tp_lms.json`、`h3_tp_upscaler_lms.json`）
- 実環境ミラー: `$XEPI_ROOT/ComfyUI/user/default/workflows/08_thirdparty_ext/...`（同階層・同相対パス、F5 で再読込）
- 生成スクリプト: `scripts/make_thirdparty_workflows.py --phase a0`（正本＋ミラーを同時書き込み）
- 各 JSON の `MarkdownNote` に: 検証日 / status / wall・denoise / 出力ファイル / 使用モデル（UNET・LoRA名・強度）/ cond名 or sha1 / steps・sampler / 由来（上流 repo @commit）/ 既知の注意
- `workflows/README.md` の分類表・本数・builder 対応表を同じコミットで更新
- 第三者の example WF JSON は取り込まない（当方 WF のみ。§6 の運用に従う）
- 一時停止・再開時も、合格済みのものは**都度** WF 化する（後でまとめて、はしない）

## 0.5 追試 A0-4（観点を変えた複数パターン）— 2026-12-29 追加

A0 の結果（`THIRD_PARTY_EXT_RESULTS_ja.md`）で「筋が良い」と判断した 3 系統（**Singularity V3 / LMS / Character Swap v1.1**）を、設定・入力・ケースを変えた複数パターンで追試する。upscaler は低解像度で 1 回だけ再試行。基準は 864×480/124f/seed42・標準経路（`scripts/run_h3_standard.py`、4step + `ref2v_turbo_4step`）で、変えるのは表の「観点」列のみ。所要 60〜80分（生成 18 本＋新規 cond 2本の encode＋評価）。1本ずつ順次実行し、モデル切替はブロック単位にする。

| Block | ID | cond | モデル/LoRA | steps / 強度 / seed | 観点 |
|---|---|---|---|---:|---|
| S | `tp_a4_base_style_s43` | s2_r2v_style | base + turbo4step | 4 / 1.0 / **43** | seed 一貫性（基準） |
| S | `tp_a4_sing_style_s43` | s2_r2v_style | Singularity + turbo4step | 4 / 1.0 / **43** | seed 一貫性（Singularity） |
| S | `tp_a4_base_wushu` | s2_r2v_wushu | base + turbo4step | 4 / 1.0 / 42 | 別ケース: 速い動き |
| S | `tp_a4_sing_wushu` | s2_r2v_wushu | Singularity + turbo4step | 4 / 1.0 / 42 | 別ケース: 速い動き（Sing） |
| S | `tp_a4_base_anime2real` | s2_r2v_anime2real | base + turbo4step | 4 / 1.0 / 42 | 別ケース: 画風変換 |
| S | `tp_a4_sing_anime2real` | s2_r2v_anime2real | Singularity + turbo4step | 4 / 1.0 / 42 | 別ケース: 画風変換（Sing） |
| L | `tp_a4_lms_s05` | a0_lms | base + lms_r64→turbo4step | 4 / **0.5** / 42 | 強度スイープ |
| L | `tp_a4_lms_s15` | a0_lms | base + lms_r64→turbo4step | 4 / **1.5** / 42 | 強度スイープ |
| L | `tp_a4_lms_8step` | a0_lms | base + lms_r64→turbo4step | **8** / 1.0 / 42 | ステップ数（作者WFは8step） |
| L | `tp_a4_lms_s43` | a0_lms | base + lms_r64→turbo4step | 4 / 1.0 / **43** | seed 一貫性 |
| L | `tp_a4_repair` | **a0_lms_repair**（新規） | base + lms_repair→turbo4step | 4 / 1.0 / 42 | 修復 LoRA（滑り・縞の修復）単独 |
| C | `tp_a4_cswap_4step` | a0_charswap | base + charswap→turbo4step | **4** / 1.0 / 42 | ステップ削減（8→4、DMD なし） |
| C | `tp_a4_cswap_4step_s08` | a0_charswap | base + charswap→turbo4step | 4 / **0.8** / 42 | 強度 |
| C | `tp_a4_cswap_4step_s125` | a0_charswap | base + charswap→turbo4step | 4 / **1.25** / 42 | 強度 |
| C | `tp_a4_cswap_4step_s43` | a0_charswap | base + charswap→turbo4step | 4 / 1.0 / **43** | seed 一貫性 |
| C | `tp_a4_cswap_c04` | **a0_charswap_c04**（新規） | base + charswap→turbo4step | 4 / 1.0 / 42 | 参照人物を変える（男性キャラ） |
| U | `tp_a4_up_lms_1296` | H3CondLoad(default prompt) | FL2VA + fl2v turbo + `h3_upscaler_lms_v0.1` | 4+refine4 / denoise 0.25 / 42 | upscaler 低解像度再試行（864×480/73f→1296×720） |
| U | `tp_a4_up_lbh_1296` | 同上 | 同上（LBH 3D upscaler 対照） | 同上 | 対照 |

- 新規 cond（`scripts/encode_r2v_cond.py`、TE ロード込み 1回目約200s・2回目約35s）:
  - `a0_lms_repair`: prompt `prompts/thirdparty/a0_lms_repair.txt`（同梱 WF の PrimitiveStringMultiline 既定文）＋ guide `thirdparty/a0_guide_src.mp4`
  - `a0_charswap_c04`: prompt `prompts/thirdparty/a0_charswap_c04.txt`＋ ref `anime/characters/c04_man_neutral.png`＋ guide
- 判定（自律）: 各 Block で既存（A0/A0-4）と比べ、①`grid_metric` 系の block16 / lap_var / diff_mean ②VLM 8B ブラインド A/B ③破綻の有無。改善が確認できれば WF を追加・更新（例: charswap の 4step 版、LMS の 8step 版）。小さな差は記録のみ。
- 実行順: encode 2本 → サーバー再起動 → base ブロック（S基準3＋C5＋L5）→ Singularity ブロック（3）→ 再起動 → U 2本 → サーバー停止。
- 状態: **完了（2026-12-29 20:45）**。結果: `THIRD_PARTY_EXT_RESULTS_ja.md` §9。18本中 17本 success（`tp_a4_cswap_4step_s125` のみ DEVICE_LOST で未完）。判定: Singularity V3 は style 系・速い動きとも高評価（wushu は人間目視で Sing を高評価、RESULTS §9.6 で判定修正・A2 §0.7 で深掘り）、LMS は **強度 1.0・4step 推奨**（1.5・8step に利なし）、**LMS repair は第二パス採用**、**CharSwap は 4step 高速版を採用**、**LMS upscaler は 1296×720/73f で成功**（WF は未作成・記録のみ）。WF 追加 3本: `alissonerdx/h3_tp_charswap_v11_4step.json`、`alissonerdx/h3_tp_lms_repair.json`、`singularity/h3_tp_singularity_v3_style.json`。新 cond: `a0_lms_repair`・`a0_charswap_c04`（消さない）。事故: 18:31 に OS 再クラッシュ→19:11 再開、20:12 に DEVICE_LOST→20:34 に再開して完走。

## 0.6 EverWorld-Omni 検証（A1）— 2026-12-29 追加（計画）

A0（Singularity V3 / Alissonerdx）とは別系統の第三者モデル **EverWorld-Omni-1.0**（EverWorld、2026-12-21〜。HF ComfyUI リポは 48 likes / 82,506 DL）を検証する。MiniMax-H3 の 33B フルファインチューンで、H3 と同一アーキテクチャのまま **T2VA / I2VA / FL2VA / REF2VA を 1 チェックポイントに統合**し、**Compose2VA**（始点・終点フレーム＋画像/動画/音声参照）、**6step Turbo（ネイティブ蒸留）**、**AdaLN-pruned 19.68GiB 単一ファイル**を特徴とする。調査資料（README・COMFYUI.md・VRAM_BENCHMARK.md・WEIGHTS.md・FAQ.md・SERVING_AND_GGUF.md・LORA_TRAINING.md・MULTIREF_TURBO.md・公式 WF 5本・SHA256SUMS）は `$XEPI_ROOT/verify_thirdparty/everworld_omni/` に保存済み。

**基本方針: このモデルならではの観点（H3 との差分・Omni 独自機能）を E0→E6 の順に 1 つずつ検証し、各段階の結果を見て次へ進む／止めるを自律判定する。** 既存 H3 と同じ一般的な観点を並べるのではなく、「単一チェックポイント化」「AdaLN pruning」「ネイティブ 6step Turbo」「Compose2VA」「モード横断 LoRA」という **Omni 固有の主張を順番に実証**していく。

**進行は完全自走（人間の判断は不要）。要所で AI 観測（客観指標＋VLM＋出力画像確認）を経て合否を出し、最後に一度だけ人間が確認する。** 人間の承認・確認待ちでは止めない。ハード障害（DL 失敗・ロード不可・同一 XPU エラー 2 回連続・時間枠超過）でのみ中断し、そこまでの結果を記録する。詳細は次節「自律進行プロトコル」。

### モデル要点（調査メモ）

| 項目 | 内容 |
|---|---|
| 素性 | `EverWorld/EverWorld-Omni-1.0`（Base 50step）/ `-1.0-Turbo`（6step）。MiniMaxAI/MiniMax-H3 の finetune。33B、50 main blocks＋2 token-refiner、56 heads×128、hidden 5376（H3 と同一） |
| モード | T2VA / I2VA / FL2VA / REF2VA / **Compose2VA**（first+last frame＋refs）。24fps 映像＋32kHz ステレオ音声 |
| ComfyUI 重み | **推奨 `everworld_omni_1.0_turbo_pruned_int8_convrot.safetensors` 19.68GiB（21,135,268,568 B）**、fp8_scaled 19.67GiB、非pruned int8/fp8 31.7GiB、bf16 61.73GiB。GGUF（pruned, Q4_K_M 11.97〜Q8_0 20.12GiB）も 12-29 公開 |
| AdaLN pruning | `adaln_proj`＋`time_embedder`（13.0B）を FP32 `adaln_t_table [1025,12]` に置換（rel_L2 2.27e-6）。-12.02GiB |
| Turbo 設定 | 6step `lcm`、`ManualSigmas` = `1.0, 0.972973, 0.923077, 0.8, 0.571429, 0.333333, 0`、CFG 1、`BasicGuider`。Base は 50step `euler`（`BasicScheduler`）。出発点 768×448 / 124f / `ref_image_size=match` |
| 禁止事項 | **Turbo に外部高速 LoRA（LightX2V / PDD / 当方 `ref2v_turbo_4step` 等）を重ねない**（二重加速で劣化） |
| 流用 | TE は当方 `qwen3vl_32b_minimax_h3_int8_convrot`、VAE は `minimax_h3_video_vae_int8_convrot`＋`minimax_h3_audio_vae_fp32`（公式 nvfp4 TE は NVIDIA 専用なので使わない）。カスタムノード不要（公式 WF は comfy-core のみ: UNETLoader/CLIPLoader/VAELoader/MiniMaxH3*Video/MiniMaxH3AddGuide/ManualSigmas/KSamplerSelect/BasicGuider/RandomNoise/SamplerCustomAdvanced/VAEDecode(++Audio)/CreateVideo/SaveVideo/PrimitiveBoolean/ComfySwitchNode） |
| ベンダー主張 | OmniVBench 768P: Base 71.79 / Turbo 70.52 / H3 Ref2VA 70.43。MultiRef-Compass 300例: Turbo 4.5406 / Base 4.5414 / H3 4.4941（/5）、6step は 50step の約 7.2倍速（L20Z）。**当機で再測する** |
| ライセンス | コード・WF・変換 script = Apache-2.0。重み = MiniMax H3 Community License（EU/UK/韓国/米国除外。A0 と同じ扱い） |

### 当機での事前確認（ローカルコードで確認済み）

- ComfyUI 0.47.0（`$XEPI_ROOT/ComfyUI`）に `adaln_t_table` / `adaln_curve_grid` の検出（`comfy/model_detection.py` 420・1074行）と `MiniMaxH3ImageToVideo` / `ReferenceToVideo` / `AddGuide` / `ManualSigmas` / `MiniMaxH3LatentUpscaleWithModel` が**既にある** → カスタムノード追加なしで pruned 単一ファイルが読める見込み（要実測）。
- VRAM: pruned は常駐 19.64GiB → B65 31.9GiB に収まる（当方 ref2va int8 20.97GB が full load 実績あり）。RAM 64GB。
- API 実行は当方の自前グラフ（`scripts/run_h3_standard.py` 系を Omni 用に派生）で行い、`ComfySwitchNode`（フロント専用）には依存しない。
- 未確認: XPU での 6step lcm 実測速度、HDD からの 21GB ロード時間、既存 `cond_r2v/*.pt` の流用可否、既存 H3 LoRA との併用。

### 自律進行プロトコル（人間の判断なし・要所で AI 観測・最後に人間が確認）

- **人間の判断は入れない（完全自走）**: 承認待ち・確認待ちをせず、AI が E0→E6 を連続実行する。各段階の終わりに「AI 観測ゲート」を通し、合否と次段階へ進む可否を AI が判定・記録する（判定根拠は数値＋VLM＋画像で残す）。
- **AI 観測ゲート（各段階の終わりに必ず実施）**: ①サーバーログ／`results.jsonl`（status・wall・denoise・VRAM・ロード時間） ②客観指標（`a4_eval.py` 系: block16 / lap_var / diff_mean / PSNR） ③VLM 8B の項目別チェック（破綻の有無・意図一致・参照一致。**右列バイアス対策で A/B は 2 回カウンタバランス**、食い違えば「不明」として指標優先） ④AI 自身による出力画像/コンタクトシートの確認（読める範囲で）。曖昧な場合は「合格にしない」ではなく **「条件付き／記録のみ」ラベルを付けて先へ進む**（止めない）。
- **段階を止めるのはハード障害のみ**: DL 失敗（再試行 2 回）／ロード不可（3 回試行）／同一 XPU エラー 2 回連続／時間枠超過。止めた場合も、そこまでの結果と原因を記録し、残段階は「未実施」として結果ドキュメントに残す。
- **最後に人間が確認する（一度だけ）**: 自走完了後、人間が確認できる「**最終確認パック**」を残す:
  1. `THIRD_PARTY_EXT_RESULTS_ja.md` §10 の **判定サマリ表**（E0〜E6 の合否・採用/不採用・WF・注意点・未解決）
  2. 出力一覧＋**コンタクトシート**（`$XEPI_ROOT/verify_thirdparty/eval/a1_contact_*.png`）、`a1_metrics.json`、`a1_vlm.json`
  3. 合格分の検証済み WF（`workflows/08_thirdparty_ext/everworld/`、正本＋ミラー）と `workflows/README.md` の更新
  4. 再現コマンド・既定値・ライセンス注意
  5. コミット・プッシュ（`GL-Kageyama/xePiflowH3-B65`）
  人間はこのパックを見て採用/保留だけを判断すればよい（途中の意思決定は不要）。

### 検証観点（このモデルならではの差分を順番に AI 観測→自律判定）

| 段階 | 観点（Omni 固有） | 内容 | AI 観測（ゲート） | 自律判定（合格ライン） | 状態 |
|---|---|---|---|---|---|
| E0 | **DL・読込・AdaLN-pruned 互換** | pruned int8_convrot（21.1GB）を HDD `models/diffusion_models/` へ。`UNETLoader` でロード可か（`use_adaln_curves` 検出）、ロード時間・常駐 VRAM | status/wall、サーバーログの `adaln_t_table` 検出・loaded サイズ、smoke 1本のフレーム数/音声、VLM 破綻チェック | ロード成功＋smoke success＋破綻なし。不可なら原因記録し E1 以降を保留 | **完了・合格** |
| E1 | **単一チェックポイント化（4モード統一）** | 同じ 1 ファイルで T2VA / I2VA / FL2VA / REF2VA を 1 本ずつ（768×448/124f/seed42、6step lcm） | status、出力の解像度/フレーム/音声、I2VA・FL2VA の先頭（末尾）一致 PSNR、REF2VA の VLM 参照一致（2回）、破綻チェック | 4/4 完走、先頭（末尾）PSNR ≥ 20dB（既存 Stage0 は約 30dB）、VLM で参照/意図一致、破綻なし | **完了・合格（4/4、FL2VA末尾 19.55dB は僅か未達を記録）** |
| E2 | **ネイティブ 6step Turbo（外部 LoRA なし）** | Turbo 6step vs Base 50step（同一 prompt/seed）で wall・画質・音声を比較。当方 H3 4step の実測（864×480 117s）とも比較。**外部 turbo LoRA を重ねない** | wall/denoise、lap_var/block16/diff_mean、VLM QUALITY（2回）、音声 RMS | Turbo 完走・破綻なし・wall ≤ 600s（768×448/124f、初回ロード除く）。Base との差は記録（劣化が明確なら条件付き） | **完了・合格（Turbo 148〜151s / Base 1404s、Base 非推奨）** |
| E3 | **Compose2VA（始点＋終点＋refs）** | `MiniMaxH3AddGuide` を frame_idx=0 と -1、ref 画像/音声を併用 | 始点/終点フレーム PSNR（vs 入力）、VLM（始点・終点一致・ref 反映・破綻、2回）、音声有無 | 始点 ≥ 25dB かつ 終点 ≥ 20dB、VLM pass。未達なら「部分成功」として記録 | **完了・条件付き（VLM 全yes、PSNR 20.3/19.6dB で閾値未達）** |
| E4 | **モード横断 LoRA 互換** | 既存 H3 LoRA（Alissonerdx charswap v1.1 / LMS / LMS repair）を Omni に適用。AdaLN 層対象 LoRA は非互換の可能性を注記 | LoRA 適用時のエラー/警告、出力 vs LoRA なしの PSNR・lap_var、VLM 効果確認（2回） | エラーなく完走できること。効果は「無し/弱/明確」で記録。不可なら理由を記録 | **完了・不合格（adaln_proj ERROR、repair は内容崩壊）** |
| E5 | **音声・口パク／既存 cond 流用** | 32kHz ステレオ音声の品質（長さ・チャンネル・RMS・無音区間）。既存 `cond_r2v/*.pt` が Omni で再利用できるか | 音声トラック情報（av/ffprobe）、RMS、口パクは VLM/波形で補助、cond 再利用の成否 | 音声長＝映像長±1f・32kHz stereo・破綻なし。cond 再利用の可否を記録 | **完了・合格（32kHz/2ch/5.167s、cond 流用可）** |
| E6 | （任意）**GGUF Q4_K_M 11.97GiB** | `ComfyUI-GGUF` の `UnetLoaderGGUF` が XPU で動くか | ロード可否・エラーログ | 動けば記録、XPU 不可なら不採用として記録 | **未実施（時間枠外）** |

### 実行順・資源・記録

- 実行順: E0（DL 21.1GB → ロード確認）→ E1 → E2 → E3 → E4 → E5 → E6（任意）。各段階の **AI 観測ゲートで合否を出して自動で次へ**（ハード障害時のみ停止して記録）。
- 追加DL: `everworld_omni_1.0_turbo_pruned_int8_convrot.safetensors`（21.1GB）＋（E2/Base 比較用）`everworld_omni_1.0_int8_convrot.safetensors`（31.7GB、任意。まずは Turbo のみで可）。取得は `wget` か `hf`（`~/.local/bin/curl` は SIGFPE で不可）。HDD 空き 1.4TB。
- 共通条件は §2 に準拠（まず 768×448/124f/seed42、6step lcm＋ManualSigmas、CFG 1）。サーバーは `scripts/start_h3.sh`、生成後停止。XPU エラー後は 10 分待って再起動。
- 評価（AI 観測）: 客観指標（`a4_eval.py` 系）＋VLM 8B（右列バイアス回避のため A/B 2 回）＋AI の画像確認。A0-4 の教訓（DEVICE_LOST は高解像度・upscaler で出やすい）を踏まえ、まず 768×448 で小さく。
- ワークフロー化: 合格した段階ごとに `workflows/08_thirdparty_ext/everworld/` へ即時 WF 化（`scripts/make_thirdparty_workflows.py` に Omni ケース追加。正本＋`$XEPI_ROOT/ComfyUI/user/default/workflows/` ミラー）。第三者の example WF JSON は取り込まない。
- 結果記録先: `THIRD_PARTY_EXT_RESULTS_ja.md` §10 以降に「EverWorld-Omni 検証（A1）」として追記（**最終確認パック**を含む）。調査資料は `$XEPI_ROOT/verify_thirdparty/everworld_omni/`。
- 打ち切り条件: DL 失敗（再試行2回）／ロード不可（3回試行）／同一 XPU エラー 2 回連続／時間枠（DL込み目安 3〜4時間）超過 → 時点の結果を記録して中断。
- 状態: **完了（2026-12-29 22:55、自走実行・E6 のみ任意未実施）**。人間確認済み（RESULTS §10.9）: compose2va WF は条件付き参考として残す／Base 重み 32GB は HDD に残す／音声の主観聴取は未実施のままで可。結果: `THIRD_PARTY_EXT_RESULTS_ja.md` §10。判定: E0 合格 / E1 合格 4/4 / E2 合格（Turbo 148〜151s, Base 1404s 非推奨）/ E3 条件付き（部分成功: VLM 全 yes、PSNR 20.3/19.6dB）/ E4 不合格（H3 LoRA は adaln 非互換・repair は崩壊）/ E5 合格（32kHz stereo、cond 流用可）/ E6 未実施。WF 3本追加（`everworld/h3_tp_omni_{t2va,ref2va,compose2va}.json`、compose は条件付き参考）。DL: Turbo 21.1GB＋Base 34.0GB（sha256 一致）。追加: `scripts/run_omni.py`、`scripts/make_omni_workflows.py`、`prompts/thirdparty/a1_*`。**cond 追加なし**（既存 `a0_lms.pt` を流用可確認）。


## 0.7 A2 高速モーション検証（Fast-Motion Deep Dive）— 2026-12-29 追加（rev2・計画）

A0-4 の wushu 出力（`tp_a4_sing_wushu`）を人間が高評価したことを受け（RESULTS §9.6: 機械指標/VLM による「base 有利」判定は撤回）、**Singularity V3 の高速モーション表現を多次元マトリクス（被写体・複数／性別／年齢／人以外・場所・動き・スタイル）で評価する計画**。**base との A/B は行わない**（`tp_a4_base_wushu` のやり方はこの検証では不要）。詳細は専用ファイル **[`FAST_MOTION_PLAN_ja.md`](FAST_MOTION_PLAN_ja.md)** を参照（**45 cond・45 runs**＋任意 8step 3 runs、約3.5〜4時間、自走＋AI 観測ゲート＋最終人間確認。**F2 クロスを 18 本に拡大**＝style×被写体×場所×動きの横断カバレッジ、猫 c07 追加）。**動きも場所も偏らせず多様化**（動き: ダッシュ／跳躍／舞踏スピン／ダンス／投擲／落下・着地／縄跳び／急ターン／棒術／スケートボード／水しぶき／飛行／追走／カメラウィップ／布・髪。場所: 道場は baseline の1回のみ、街/海/森/屋上/商店街/駅/体育館/公園/倉庫/山/埠頭/プール）。評価は画像・目視（rubric）を主とし、数値（diff/lap 等）は記述用に降格。**WF 化は `make_thirdparty_workflows.py --phase a2` フック準備済み（FAST_MOTION_PLAN §10）、人間確認は完了後のみで進行を止めない（自走完遂可）**。状態: **完了（2026-12-30 03:30 自走）**。結果 [`FAST_MOTION_RESULTS_ja.md`](FAST_MOTION_RESULTS_ja.md): 45/45 成功、pass 36 / conditional 9 / fail 0、WF 8 本追加。

## 1. 調査サマリ（2026-12-29時点）と採否

x.com はJS必須で本文を直接取得できないため、Brave検索の X 投稿スニペット・Reddit・GitHub検索・HF trending/API で裏取りした。候補と採否:

| ID | 名前 / 出所 | 日付目安 | サイズ | 採否 | 理由 |
|---|---|---|---|---:|---|
| V1 | Temporal Upscaler 4x **V3**（`BobMcoy/MinimaxH3_Temporal_Upscaler4x` ＋ ノード `HyRo34/Minimax-H3-Temporal-Latent-Upscaler` 116★） | 12/23頃 | 0.69GB | **採用** | 時間4倍圧縮由来のスメア/ゴースト修復。純PyTorch・8GB VRAM。Pass-1 に `piflow_4step` 系プリセットがあり **pi-H3 経路のパスあり**（Phase 0 で確認）。重みは CC BY-NC 4.0 |
| V2 | **CrispVAE**（`indhic-ai/MiniMax-H3-CrispVAE`、コード同梱） | 12/25頃 | 2.23GiB | **採用** | デコード高速化＋16px格子/ディテールの変化を測れる。XPU未検証なので要注意 |
| V3 | **Spectrum**（`xmarre/ComfyUI-Spectrum-MiniMax-H3` 735★） | 12/29更新 | 0 | **採用** | 重み不要・純Pythonのスキップ加速。標準経路のサンプラのみ対応 |
| V4 | **Motion-Context**（`NikoDemon80/ComfyUI-H3-Motion-Context` 1.6k★, v1.0.0） | 12/29更新 | 0 | **採用** | 連結で動き・音声を継続。既存の「最終フレームI2V＋ffmpeg連結」の上位互換候補 |
| V5 | **Singularity V3 LoRA**（`t8star/Minimax-h3_Singularity_V3_Loras` Enhance R32） | 12/21頃 | 0.31GB | **採用（A0の後に余力があれば）** | Singularity V3 の差分を LoRA で既存 ref2va に載せる近似。A0-1（本体）との比較にも使える。作者は生成検証未実施 |
| V6 | kentskooking **Motion LoRAs** 4本（Anim2D/StopMot/AnimateDiff V2, MIT） | 12/26頃 | 4×94.6MB | **採用候補** | 前提ノードは `Kentskooking/ComfyUI-MiniMaxH3-Experiment`（MIT, v0.5.0, 139★, 依存 numpy/scipy/Pillow）で特定済み。同 pack の `H3ExperimentsBypassLoRA` は V5 の比較にも使う |
| V7 | `AIMixer/ComfyUI_MiniMaxH3_Director`（3.2k★, Apache-2.0） | — | 0 | 保留 | 自前CLI（`run_h3_standard.py` 等）と機能重複。GUIの多段作業を自動化したくなった時点で |
| V8 | `SOLRICKS/MiniMax-H3-Upscaler` | 12/24頃 | — | 保留 | V1/V2 と対象が重なる（潜在アップスケール＋refiner LoRA） |
| V9 | **`Alissonerdx/Minimax-H3-ComfyUI`**（1k likes / 346k DL / 12-27更新） | 12/27 | 選択DL 約2.1GB（総29.7GBは取得しない） | **重点 A0** | LoRA集＋workflow（Character Swap v1.1 / **LMS** / **LMS upscaler** / Motion Transfer v2+TARA / Face Motion / Head Swap / Style Transfer / VFX Edit）。**A0-2/A0-3 で Character Swap・LMS・upscaler を先行検証（§0）**。Motion Transfer v2 / Face Motion は依存ノードのため次回 |
| V10 | `smhfacct/Minimax-H3-fl2va-ref2va-hybrid-models`（451 likes） | 8月 | 20.97GB | 保留（V5の代替） | ref2va の素の品質問題への drop-in 解（`adaln_proj` のみ差し替え）。V5（LoRAで近似）の結果が弱ければ次に試す |
| V11 | **Singularity V3 本体**（`DataifyResearch/Minimax-h3_Singularity_V3`, pruned int8） | 12/20 | 20.97GB | **重点 A0** | **A0-1 で base ref2va と4ケースA/B（§0）**。835k DL / 542 likes。形式は当方 base と同型を確認済み |
| — | FreeVideo / tela / QuantFunc 4-bit / AmaFloat / ModelsLab Looped / h3-ncnn-vulkan / OliviaRossi系 | — | — | **不採用** | FreeVideo/tela は NVIDIA・Apple 限定、QuantFunc は NVIDIA SM 限定、AmaFloat は保存形式のみ、Looped は別パイプライン、ncnn-vulkan は 128GB の別エンジン、OliviaRossi系は gated(401) |

## 2. 共通条件（全項目で固定）

| 項目 | 値 |
|---|---|
| 環境 | `XEPI_ROOT=/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow`（HDD は `udisksctl mount -b /dev/sdb` でマウント。2026-12-29 時点は未マウント・H3サーバー停止を確認） |
| ComfyUI | H3専用 0.47.0（`$XEPI_ROOT/ComfyUI`, port 8189）。起動 `scripts/start_h3.sh`、停止は `pkill -f 'main.py --listen 127.0.0.1 --port 8189'` |
| 設定 | `XF_MEM_MAX=56G` / `XF_SWAP_MAX=8G` / `XPU_INT8=1` / `XPU_INT8_FUSED=0` / `RMSROPE=0` / `COMFY_ARGS='--fast-disk'`（torch 2.15.0+xpu 固定） |
| 基準条件 | **864×480 / 124f（5.1667s） / 24fps / seed 42 / CFG 1.0**。音声は H3 生成（AAC 32kHz） |
| 経路 | ① **pi-H3 1.5 DWD 2step**（FL2VA専用・ウォーム約42秒） ② **標準経路**（Ref2VA Turbo4step または LightX2V 4step、`scripts/run_h3_standard.py`） ③ 各拡張がどちらで動くかを項目ごとに明記 |
| 条件付け | 既存 `cond/` `cond_r2v/` `cond_frame/` `cond_i2v/` を再利用（削除禁止）。新規プロンプトは encode（TEロード約200秒）→クリーン再起動 |
| 安定性 | 生成前後にクリーン再起動。pi-H3↔Ref2VA の切替前も再起動。GPUエラー後は待機して再起動 |
| 出力 | `$XEPI_ROOT/ComfyUI/output/pih3/tp_<id>_00001_.mp4` |
| 結果 | `$XEPI_ROOT/verify_thirdparty/results.jsonl`、評価シート `$XEPI_ROOT/verify_thirdparty/eval/` |
| 指標 | `scripts/qual.py REF TEST`（PSNR/mean/std）、`projects/3min_silent_film/scripts/grid_metric.py`（16px/32px blockiness＋シャープネス）、フレーム差分平均（既存 eval 方式）、サーバーログの Prompt executed / denoise 秒 |
| 目視 | Qwen3-VL-8B（`/home/kage/models/Qwen3-VL-8B-Instruct`、load 40s/ask 20s）。**H3サーバーを止めてから実行**、ブラインドA/B。最終確認のみ Qwen3-VL-32B SDNQ（1問9〜11分） |
| 判定 | VLM・指標・人手目視（コンタクトシート）の3点。不明時は人手を最終とする |
| 対照実験 | 各Vの前に **A/A 対照**（同一設定を2回、再起動なし/あり各1）で PSNR・denoise のばらつきを測る。合否の数値は A/A の分布から決める（本計画の数値は暫定） |
| ノード導入 | 1ノードずつ `custom_nodes/` に入れて起動確認→短尺スモーク→（残す/外す）。Phase 0 で `custom_nodes` 一覧と `pip freeze` をスナップショット |
| 盲検 | VLM に渡すファイルは匿名ID（A/B）にリネーム。対応表は別ファイル |

## 3. 検証項目（何で・何を・どう測るか）

### V1 時系列デスミア（Temporal Upscaler 4x V3）

| 項目 | 内容 |
|---|---|
| 使うもの | ノード `HyRo34/Minimax-H3-Temporal-Latent-Upscaler`（v3.0.0+）＋重み `minimax_h3_temporal_upscaler_4x_desmear_v3_bf16.safetensors`（0.69GB, `models/h3_temporal_models/`）。`Pass-2 Schedule` の Pass-1 プリセットは `piflow_4step` / `piflow_5step` / `turbo_5step` / `turbo_6step` / `turbo_8step` / `flashgen_5step` / `beta` / `dmad_6step`。デコードは同パックの `MiniMax H3 Temporal VAE Decode`（**DiT をアンロードしてから** Sol-H3-VAE または stock causal VAE を使用） |
| 何を | H3 の 3D VAE が時間方向を4倍圧縮するため出る **速い動きのスメア/ゴースト** を潜在空間で修復できるか。あわせて 16px 格子への影響 |
| 経路 | **第一候補: pi-H3 系**（Pass-1 `piflow_*` プリセット）。※pi-H3 DWD の独自デコードとパックの `Temporal VAE Decode`（Sol-H3-VAE/stock）の併用可否は Phase 0 で確認。不可なら標準経路（Ref2VA Turbo4step / LightX2V 4step）に切替 |
| 素材/ケース（3〜4） | 既存プロンプトを再利用：`s1_l_fight_flow`（格闘・diff 10.36）／`s1_l_camera_motion`（diff 13.62）／`s1_l_360_orbit`（360°回転・diff 19.3）。※これら既存数値は **pi-H3＋LoRA の値なので参考外**。比較は同じ条件で取り直したペアで行う。必要なら `s0_c7_shake` を追加 |
| 比較対象 | 同一 seed・同一 cond・同一スケジュールの「素」vs「＋De-Smear V3」。標準経路は代表1本のみ（比較用） |
| 評価 | ①wall/denoise 増分（ログ） ②`grid_metric.py` の 16px blockiness が悪化しない ③フレーム間差分の尖り（max diff） ④VLM 8B のブラインドA/B（匿名A/Bファイル名・破綻の少ない方・スメア所見） ⑤人手目視 ⑥A/A 対照でばらつき確認 |
| 合否（目安・暫定） | 3本中2本以上で目視/VLM が**A/A のばらつきを超えて**改善、格子指標は +10% 以内、追加時間 +50% 以内 |
| 備考 | パックは `models/latent_upscale_models/` に `minimax_h3_latent_upscaler_3d_fp16.safetensors` 等を要求。既存は `..._3d_conv_v1_bf16`（Stage 1 導入）で**ファイル名が異なる可能性** → Phase 0 で確認、必要なら追加DL |

### V2 CrispVAE（デコード差し替え）

| 項目 | 内容 |
|---|---|
| 使うもの | `minimax_h3_crispvae_enc_int8_convrot.safetensors`（2.23GiB, encoder+decoder）＋同梱ノード `ComfyUI-H3-CrispVAE`（**stock `Load VAE` ではなく専用ロードノード**を使う） |
| 何を | ① XPU でのデコード時間（stock int8 デコード比） ② 16px格子・シャープネス・色ずれの変化 |
| 経路 | 標準経路（VAE だけ差し替え）。**まず 22f / 73f の短文で単体デコードのスモーク**（XPU の VAE 経路でエンジンリセット実績があるため段階的に） |
| 素材/ケース | 既存の標準経路ケース 2本（864×480/124f）を同 seed で再生成。VAE のみ stock vs CrispVAE |
| 評価 | **デコード単体グラフ**（固定latent または短尺22f/73f）で DiT 非搭載時にデコード時間を計測（`Prompt executed` は使わない）、`qual.py`（stock decode 基準の PSNR＝色・形状のずれ）、`grid_metric.py` 16px/32px、Laplacian（同スクリプト）、VLM 8B、目視 |
| 合否（目安） | クラッシュなしで完走、デコード時間が短縮または同等、16px格子が改善または同等（+5%以内）、目視で破綻なし |
| 備考 | 作者検証は RTX5090 / torch2.13 のみ。XPU 未検証。重みは MiniMax H3 Community License、コードは GPL-3.0 |

### V3 Spectrum（学習不要の加速）

| 項目 | 内容 |
|---|---|
| 使うもの | `xmarre/ComfyUI-Spectrum-MiniMax-H3`（v0.2.x）。既定 `blend_weight=0.5 / degree=1 / warmup_steps=1 / tail_actual_steps=1 / window_size=2.0` |
| 何を | transformer 評価のスキップによる **denoise 短縮率** と品質劣化の許容度 |
| 経路 | **標準経路のみ**（対応サンプラ: Euler / ER-SDE / RES / SEEDS / SA-Solver。`res_multistep` は非対応のため SAMPLER を変更して実行） |
| 素材/ケース | `s0_a1_official`（公式プロンプト）＋ `s1_base_action`。まず 1本×(off/on) の予備、次にサンプラ2種で 4〜8 run |
| 比較対象 | 同一 seed・同一 cond・**同一 SAMPLER**（Euler 等）の Spectrum off vs on。既存 standard 実測値とはサンプラが違うため直接比較しない |
| 評価 | denoise 秒の短縮率、`qual.py` PSNR（off 対 on）、`grid_metric.py`、NaN/破綻の有無、VLM 8B |
| 合否（目安・暫定） | **予備1本で短縮率を実測してから目標値を決める**（目安として denoise −10% 以上）。破綻判定は VLM/目視、PSNR は A/A 対照の分布と比較。NaNなし |
| 備考 | pi-H3 の pi-Flow スケジューラ経路は非対応の見込み（対象外）。GPL-3.0 |

### V4 Motion-Context（クリップ連結）

| 項目 | 内容 |
|---|---|
| 使うもの | `NikoDemon80/ComfyUI-H3-Motion-Context`（v1.0.0, ComfyUI ≥0.34, GPL-3.0） |
| 何を | 連結の継ぎ目で **動き・音声が連続するか**（既存の「最終フレームI2V継続＋ffmpeg連結」との比較） |
| 経路 | まず標準経路（Ref2VA Turbo4step）で 5秒×2本＝10秒相当。pi-H3 経路での可否は任意追加 |
| 比較対象 | 既存 `long_concat_A_B_C_25s.mp4`（C-D 継ぎ目 PSNR 27.47）／`long_concat_A_B_C_D_30s.mp4` と**同じ cond・同じ素材**で Motion-Context 版を作り、同じ観点で計測 |
| 評価 | 継ぎ目前後フレームの PSNR、動き量（前後 diff）の連続性、音声 RMS・無音ギャップ・スペクトル連続性、VLM 8B、wall |
| 合否（目安） | 継ぎ目 PSNR が既存同等以上、音声の不連続が目視で減る、破綻なし |

### V5 Singularity V3 LoRA（t8star Enhance R32）

| 項目 | 内容 |
|---|---|
| 使うもの | `H3_Singularity_V3_Enhance_R32_BF16.safetensors`（310MB）を `models/loras/` に置き、ref2va に LoRA として挿入（`scripts/run_h3_standard.py` の `LORA` / `LORA_STRENGTH`）。※kentskooking のカードは **INT8 ConvRot では `LoraLoaderModelOnly` ではなく `H3ExperimentsBypassLoRA`（`Kentskooking/ComfyUI-MiniMaxH3-Experiment`）を推奨**（量子化解除→再量子化の損失回避） |
| 何を | Singularity V3 の売り（顔・動き・HDR）の一部が LoRA 経由で得られるか |
| 経路 | Ref2VA＋Turbo4step。cond は既存 `cond_r2v/`（identity / style）を再利用 |
| 素材/ケース（6〜8） | strength **0.0 / 0.5 / 1.0** × 2ケース、seed 42 固定。必要なら Ref2VA R32-256（1.35GB）を追加 |
| 評価 | LORA_MATRIX 方式の統計（輝度・彩度・エッジ・diff）＋ `qual.py` PSNR vs base ＋ VLM 8B ＋ 目視 |
| ローダー比較 | 0.5/1.0 の各1ケースで `LoraLoaderModelOnly` vs `H3ExperimentsBypassLoRA` を比較（int8_convrot での再量子化損失の有無。既存 Stage1 LoRA 24本の解釈にも波及） |
| 合否（目安） | 0.5/1.0 で「破綻を増やさずに」変化があること。過剰シャープ・色ずれ・人物不安定なら不採用として記録 |
| 備考 | 作者は「生成での画質検証は未実施」と明記 → 本検証が最初の実測。重みは MiniMax H3 Community License |

### V6（採用候補・条件付き）kentskooking Motion LoRAs ＋ ComfyUI-MiniMaxH3-Experiment

| 項目 | 内容 |
|---|---|
| 使うもの | ノード `Kentskooking/ComfyUI-MiniMaxH3-Experiment`（MIT, v0.5.0, 139★, 依存 numpy/scipy/Pillow）＋ LoRA 4本（`H3_Anim2D_Motion_V1_768` / `H3_StopMot_Motion_V1_768` / `H3_AnimateDiff_V2_768` / `H3_AnimateDiff_V2_Ref2VA_768`、各94.6MB, MIT） |
| 何を | モーション様式（2Dアニメ調のスメア・ストップモーション・AnimateDiff的モーフィング）が H3 で成立するか。**`H3ExperimentsBypassLoRA` が XPU / ComfyUI 0.47 で動くか**の確認も兼ねる |
| 経路 | pi-H3 2step（FL2VA）を第一候補。R2V 版は `H3_AnimateDiff_V2_Ref2VA_768` |
| 素材/ケース | 既存のアニメ系プロンプト（`s1_l_anime_motion_i2v` / `s1_l_anime2d` 系）＋ trigger（`Anim2D,` / `StopMot,` / `AnimateDiff,` / `admv2`）。まず4本 |
| 評価 | 既存 `s1_l_*` アニメ系ケースの統計＋VLM＋目視、`H3ExperimentsBypassLoRA` と `LoraLoaderModelOnly` の同一強度比較 |
| 合否（目安） | 破綻なく trigger の様式差が出ること、BypassLoRA が XPU で動作すること |

## 4. Phase と本数・所要

> **A0（§0）を最優先で実施**。下記 V1〜V6 は A0 完了後に着手する（A0 の結果次第で取捨）。

| Phase | 内容 | 追加DL | 本数（生成） | 目安 |
|---|---|---:|---:|---|
| 0 | HDDマウント・クローン・**静的チェック**（ライセンス/依存/CUDA直書き/ComfyUI要件）・`custom_nodes` 一覧と `pip freeze` のスナップショット・**1ノードずつ**追加→起動確認→短尺スモーク・`workflows/README.md` に `08_thirdparty_ext/` の予定を追記 | クローンのみ | 0 | 60〜90分 |
| 1 | **A/A 対照**（同一設定2回・再起動なし/あり）で PSNR・denoise のばらつき・決定性を確認 | 0 | 2〜4 | 15〜25分 |
| 2 | **V3 Spectrum**（標準経路、予備→本番） | 0 | 4〜8 | 30〜60分 |
| 3 | **V5 Singularity V3 LoRA**（＋`H3ExperimentsBypassLoRA` 比較） | 0.31GB | 6〜8 | 40〜70分 |
| 4 | **V1 Temporal De-Smear**（pi-H3 第一候補、標準経路は1本） | 0.69GB | 4〜6 | 45〜70分 |
| 5 | **V4 Motion-Context**（既存 A/B/C と同一 cond・素材） | 0 | 2〜4 | 40〜60分 |
| 6 | **V2 CrispVAE**（スモーク2 → 本番2。XPUリスク最大のため最後） | 2.23GiB | 4 | 30〜50分 |
| 7 | （任意）**V6 Motion LoRAs** | 0.38GB | 4 | 30〜50分 |
| 8 | 評価（VLM 8B＋指標＋人手）・WF化・結果記録 | — | — | 60〜90分 |
| — | 合計 | **約3.2〜3.6GB** | 26〜40 | 5〜8.5時間 |

- Phase 0 の静的チェックで「XPUで動かない」と判明した項目は**実行せず不採用として記録**（例: `triton` / `flash_attn` / `.cuda()` 直書き / comfy-kitchen 必須）。
- 各Phaseの終了ごとに「採用/不採用」を判定して次へ。全Phase完走を前提にしない。
- 追加DLは `wget`（`~/.local/bin/curl` は SIGFPE で落ちるため使わない）または `~/ComfyUI/.venv/bin/hf`。DL は生成バッチ間（サーバー停止中）に実行。
- **順序の考え方**: リスクが低く結果が早期に出るもの（V3, V5）→ 常用価値が高いもの（V1）→ 効果検証に時間がかかるもの（V4）→ XPU クラッシュリスクが最大のもの（V2）の順。
- **採用時の適用先（結果の還元先）**: V3 → 標準経路 4step/20step WF の denoise 短縮（`03_express_s1/standard` の置換候補）／V2 → 標準経路の全 WF のデコード短縮＋`../07_3min_silent_film/H3_VAE_GRID_NOTE_ja.md` 更新／V1 → 速い動きケース（fight/orbit/shake）の改善・標準経路 Pass-2 候補／V4 → `01_long_duration` の連結手順の置換／V5 → `04_express_s2/r2v_core` のベース設定見直し／V6 → アニメ演技の動き（`05_anime_acting`）

## 5. 取得・配置計画

クローンは `~/third_party/README.md` の手順（`PATH` と `GIT_EXEC_PATH` の指定）で行い、`git rev-parse HEAD` を台帳に記録する。

| 取得物 | 取得元 | サイズ | 置き場 |
|---|---|---:|---|
| ノード（V1） | `git clone https://github.com/HyRo34/Minimax-H3-Temporal-Latent-Upscaler.git` | 小 | `~/third_party/HyRo34/` → `$XEPI_ROOT/ComfyUI/custom_nodes/` に**シンボリックリンク** |
| 重み（V1） | `BobMcoy/MinimaxH3_Temporal_Upscaler4x` の `..._desmear_v3_bf16.safetensors` | 0.69GB | `$XEPI_ROOT/ComfyUI/models/h3_temporal_models/` |
| ノード＋重み（V2） | `indhic-ai/MiniMax-H3-CrispVAE`（コードは同梱 `ComfyUI-H3-CrispVAE/`、重みは `wget`） | 2.23GiB | ノード: `~/third_party/indhic-ai/`（コード）/ 重み: `models/vae/` |
| ノード（V3） | `git clone https://github.com/xmarre/ComfyUI-Spectrum-MiniMax-H3.git` | 小 | `~/third_party/xmarre/` |
| ノード（V4） | `git clone https://github.com/NikoDemon80/ComfyUI-H3-Motion-Context.git` | 小 | `~/third_party/NikoDemon80/` |
| 重み（V5） | `t8star/Minimax-h3_Singularity_V3_Loras` の `H3_Singularity_V3_Enhance_R32_BF16.safetensors` | 0.31GB | `$XEPI_ROOT/ComfyUI/models/loras/` |
| ノード（V5/V6 共通） | `git clone https://github.com/Kentskooking/ComfyUI-MiniMaxH3-Experiment.git`（MIT, v0.5.0 を pin） | 小 | `~/third_party/Kentskooking/` → `custom_nodes/` にシンボリックリンク |
| 重み（V6） | `kentskooking/MiniMax-H3-Motion-LoRAs` ×4 | 4×94.6MB | `$XEPI_ROOT/ComfyUI/models/loras/` |
| 重み（A0-1） | `DataifyResearch/Minimax-h3_Singularity_V3` の `Minimax-h3_Singularity_ref2va_v3_pruned_int8.safetensors` | 20.97GB | `$XEPI_ROOT/ComfyUI/models/diffusion_models/` |
| 重み（A0-2/3） | `Alissonerdx/Minimax-H3-ComfyUI` の Character Swap v1.1（80.7MB）/ LMS r64（1.24GB）/ LMS Repair fro99（106MB） | 1.43GB | `$XEPI_ROOT/ComfyUI/models/loras/` |
| 重み（A0-3 upscaler） | `Alissonerdx/.../latent_upscaler/h3_upscaler_lms_v0.1.safetensors` | 690.6MB | `$XEPI_ROOT/ComfyUI/models/latent_upscale_models/` |
| 付帯（A0-2） | `RunningHubAI/.../minimax_h3_dmd_ref2va_8step_turbo_pruned.safetensors`（任意・8step用） | 2.29GB | `$XEPI_ROOT/ComfyUI/models/loras/` |
| docs/workflows（A0-2/3） | 同リポの `docs/` `workflows/` README・LICENSE 等 | 1.7MB | `$XEPI_ROOT/verify_thirdparty/alissonerdx/` |

- 実環境への配置は **シンボリックリンク＋重みのみコピー**（第三者のコードをフォークに持ち込まない）。
- 追加DLが発生しうる項目: V1 の `minimax_h3_latent_upscaler_3d_fp16.safetensors`（未導入なら約0.7GB）、V5 の Ref2VA R32-256（1.35GB）、V10 を採用する場合 20.97GB。**A0（V9/V11）は上表のとおり選択DLのみ（総29.7GBは取得しない）**。
- **Civitai 認証**: Civitai から取得する必要が出た場合は `~/デスクトップ/Keys.md` の Civitai API キーを環境変数 `CIVITAI_TOKEN` に渡す（**キー値はドキュメント・ログ・コミットに書かない**）。今回の主対象（V1〜V6）は HF / GitHub のみで、通常 Civitai は不要。
- スナップショット: Phase 0 で `ls $XEPI_ROOT/ComfyUI/custom_nodes > $XEPI_ROOT/verify_thirdparty/custom_nodes_before.txt` と `pip freeze` を保存（事故時の復旧用）。

## 6. B65フォークリポジトリへの取り込み方針

**結論: 第三者のコード・重みは入れない（vendoring しない）。当方の成果物だけ入れる。**

| 対象 | 判断 | 置き場所 |
|---|---|---|
| 計画・結果ドキュメント（本ファイル、`THIRD_PARTY_EXT_RESULTS_ja.md`） | **入れる** | `~/xePiflowH3-B65/docs/verification/` |
| クローン台帳（owner/repo@commit・取得日・ライセンス・配置先・重みの HF リポとファイル） | **入れる** | 新規 `docs/verification/08_thirdparty_ext/THIRD_PARTY_REPOS_ja.md`（＋ `~/third_party/README.md` の記録表に追記） |
| 検証ランナー `scripts/verify_thirdparty.py`、WFビルダー `scripts/make_thirdparty_workflows.py`、配置スクリプト `scripts/setup_thirdparty_nodes.sh` | **入れる**（第三者のコードを含まない薄いスクリプトのみ） | `~/xePiflowH3-B65/scripts/` |
| プロンプト・manifest | **入れる** | `~/xePiflowH3-B65/prompts/thirdparty/` |
| 検証成功WF | **入れる**（正本はリポジトリ、`$XEPI_ROOT/.../user/default/workflows/` へ同階層ミラー、`MarkdownNote` に由来＝上流repo@commit を記載） | `~/xePiflowH3-B65/workflows/08_thirdparty_ext/{spectrum,lorav3,desmear,motion_context,crispvae,motion_lora}/` |
| `workflows/README.md` の本数・インベントリ更新 | **入れる** | 同上 |
| **第三者リポジトリのコード** | **入れない** | `~/third_party/<owner>/<repo>` に固定（上流を編集・コミットしない） |
| **第三者重み**（0.69GB＋2.23GiB＋0.31GB） | **入れない** | `$XEPI_ROOT/ComfyUI/models/...`（HDD） |
| 第三者の example workflow JSON | **入れない** | 各自のリポジトリを参照。当方のWFは自前で生成し、由来を `MarkdownNote` に書く |
| 生成 mp4・コンタクトシート・VLM ログ | **入れない** | `$XEPI_ROOT/verify_thirdparty/`、`$XEPI_ROOT/ComfyUI/output/pih3/` |

理由:
1. **ライセンス混在**: Motion-Context / Spectrum / CrispVAE（コード）= GPL-3.0、Temporal Upscaler（重み）= CC BY-NC 4.0、kentskooking（重み）= MIT、Singularity LoRA = MiniMax H3 Community License。フォークへ取り込むと再配布条件が濁る（現状フォークは private だが、公開時も安全側に倒す）。
2. **`~/third_party/README.md` の既存ルール**（上流を編集・コミットしない／当方のメモ・計測は自分側に置く）と一致。
3. **更新追随**: commit を台帳で固定すれば再現性は担保できる。上流の更新は再取得で追随。
4. **サイズ**: 重み約3.2GB＋コードをリポジトリに入れると肥大化する。
- 例外: `scripts/setup_thirdparty_nodes.sh` は「clone して `custom_nodes/` にシンボリックリンクするだけ」の薄い手順（コードを含まない）なのでフォークに入れる。
- 運用注意: 将来フォークを公開する場合も、GPL-3.0 ノードを **import しない**（ワークフロー JSON の `class_type` として参照するに留める）。
- 実行環境（`$XEPI_ROOT/ComfyUI/custom_nodes/`）への配置は**検証時のみ**。検証終了後も残すかは結果次第（残す場合は `$XEPI_ROOT` 側のメモに記録。フォークには書かない）。

## 7. ライセンス・注意

- コード: Motion-Context / Spectrum / CrispVAE = **GPL-3.0**、AIMixer Director = Apache-2.0、kentskooking LoRA = MIT。
- 重み: Temporal Upscaler V3 = **CC BY-NC 4.0（非商用）** → **同重みで処理した出力も商用利用しない**。CrispVAE 重み / Singularity LoRA = MiniMax H3 Community License。V6 = MIT。V9 `Alissonerdx` は `mixed-asset-licenses`（Character Swap / Motion Transfer に個別ライセンス、年商 $1M 超でクレジット表記、API/SaaS 提供不可）。V10 は元モデルのライセンスを継承。
- MiniMax H3 Community License は **EU / UK / 韓国 / 米国を除外**、年商2,000万ドル超で書面許諾、Acceptable Use Policy あり。生成物の利用条件に注意。
- 宣伝文句の数値（例: 「15秒デコード 6.02s」「+81%高速」）は他環境の実測。**必ず当機のサーバーログで再測**する。

## 8. 未決事項・リスク

- 2026-12-29 13:33 に **HDD をマウント**（`/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2`、空き 1.4TB）し、**A0 のDLを開始済み**（`$XEPI_ROOT/dl_thirdparty/logs/a0_dl.log`）。H3サーバーは停止中 → DL完了後に `scripts/start_h3.sh`。
- `~/.local/bin/curl` は SIGFPE で落ちる → 取得は `git` / `wget` / `hf` を使う。
- pi-H3 経路との相性: V3 は標準経路のみ（pi-Flow 非対応）。V1 は pi-H3 を第一候補として Phase 0 で併用可否を確認。
- ComfyUI 0.47.0 と各ノードの要求バージョン差（Motion-Context は ≥0.34 で OK 見込み。他は Phase 0 で確認）。
- CrispVAE / De-Smear は XPU で初実行。XPU の VAE/SDPA 経路でエンジンリセット実績があるため、**短尺（22f/73f）から段階的に**。クラッシュ時はクリーン再起動して記録。
- V6 の前提ノードは `Kentskooking/ComfyUI-MiniMaxH3-Experiment`（v0.5.0, MIT, 依存 numpy/scipy/Pillow）で解決済み。ただし `H3ExperimentsBypassLoRA` が XPU / ComfyUI 0.47 で動くかは Phase 0 で確認（動かなければ V5 の比較は `LoraLoaderModelOnly` のみで実施）。
- V1 の pi-H3 経路: パックの `Pass-2 Schedule` に `piflow_*` があり、`Temporal VAE Decode` は Sol-H3-VAE / stock を使う。pi-H3 DWD（独自デコード）との併用可否は Phase 0 で確認し、不可なら標準経路へ切替（時間は増える）。
- V9（Alissonerdx）は **A0-2/A0-3 で Character Swap v1.1・LMS・LMS upscaler を先行検証**。Motion Transfer v2 / TARA（`ComfyUI-BFSNodes` 依存）と Face Motion（`ComfyUI-MFM` 依存）は今回対象外。
- **A0-3 の upscaler**: `h3_upscaler_lms_v0.1.safetensors`（690,593,048 bytes）は既存 LBH `minimax_h3_latent_upscaler_3d_conv_v1_bf16.safetensors`（690,592,992 bytes）と同サイズ＝同型の見込み。既存 `MiniMaxH3LatentUpscaleWithModel` で読めなければ LBH カスタムノード（Comfyui_Minimax_h3_latent_Upscaler）を検討。
- **A0-2 の 8step**: Character Swap 設計は 8step＋DMD turbo LoRA（`minimax_h3_dmd_ref2va_8step_turbo_pruned.safetensors` 2.29GB、任意DL）。未使用時は当方 `ref2v_turbo_4step` の 4step で代替し注記。`Generate Text` ノードは使わずプロンプトテンプレートで代替。
- **A0-1 の注意**: Singularity V3 は Ref2VA＋FL2VA の一部マージ済みモデル。`ref2v_turbo_4step` との併用が原典で確認されていないため、初回は 4step 生成の破綻有無を確認し、必要なら 20step に切替。
- 評価の最終判定は人手目視（VLM は補助）。台詞の聴取確認は今回の対象外。

