# xePiflowH3-B65 — MiniMax H3 / pi-H3 on Intel Arc Pro B65

このリポジトリは **`shi3z/xePiflowH3` の B65 作業フォーク**（`GL-Kageyama/xePiflowH3-B65`）です。

上流 `shi3z/xePiflowH3` は **Intel Arc Pro B60 (24GB)** 向けの pi-H3 1.5 移植・高速化プロジェクトです。本フォークは上流の後継版ではなく、**Intel Arc Pro B65 (32GB VRAM)** 上で MiniMax H3 / pi-H3 を動かし、そのための実行環境・条件付けキャッシュ・GUIワークフロー・検証スクリプト・実測結果を蓄積することを目的としています。

- 上流 `shi3z/xePiflowH3` は読み取り専用として扱い、直接編集・コミットしない。
- B65 向けの変更・成果・ドキュメントは、このフォーク `GL-Kageyama/xePiflowH3-B65` 側に置く。
- B65 の主な成果: 独立 ComfyUI 0.47 環境、条件付けキャッシュ（テキスト/frame/I2V/R2V）、**279本のGUIワークフロー**、検証ドキュメント13本、長尺・表現の幅・アニメ演技・複数人シーンの検証結果、**3分無声作品プロジェクト（`projects/3min_silent_film`、Stage 1–8 完成 2026-12-26）**。

## リポジトリの役割（上流 B60 と B65 フォーク）

| | 上流 `shi3z/xePiflowH3` | このフォーク `GL-Kageyama/xePiflowH3-B65` |
|---|---|---|
| 対象 GPU | Intel Arc Pro B60 (24GB) | Intel Arc Pro B65 (32GB、VRAM 32,656MB) |
| 実行ホスト | B60 環境（i7-8700 / RAM 60GB クラス） | 1 GPU / RAM 30GB + swap 8GB / Ubuntu 26.04 |
| 主な役割 | B60 への移植・高速化（native int8、融合カーネル、sparse attention 実験） | B65 での安定動作、独立 ComfyUI 環境、条件付けキャッシュ、GUIワークフロー、検証結果 |
| ランタイム | ComfyUI 0.47 + ComfyUI-piFlow | 独立 ComfyUI 0.47.0（`237920dcc`）を `$XEPI_ROOT/ComfyUI` に配置。pi-H3 1.5 DWD、PyTorch 2.15.0+xpu、triton 3.9.1、port 8189、モデルは HDD。`--fast-disk` / `XF_MEM_MAX=26G` / `XF_SWAP_MAX=8G` / `XPU_INT8=1` / `XPU_INT8_FUSED=0` / `RMSROPE=0`（Cコンパイラ無し） |
| 実測値 | B60 の数値は `docs/upstream_b60/UPSTREAM_B60.md` に保存 | B65 の数値はこの README と `docs/verification/` に記載 |
| 主な成果物 | B60 最適化記録、サンプル、`bench/`・`xfa/`・カスタムノード | 279本のワークフロー、17本の検証ドキュメント（実証フェーズ別）、条件付けキャッシュ、検証スクリプト、B65 用起動ラッパー |

> **数値を混同しないこと:** 上流 B60 の数値（初期 38.0 s、後期 20.60 s @864×480 card0 など）は **B60 で測定されたもの**です。B65 は別環境であり、実測値も異なります（例: B65 の 5秒 @864×480 ウォームは約 42.1 s）。上流 B60 の詳細は [`docs/upstream_b60/UPSTREAM_B60.md`](docs/upstream_b60/UPSTREAM_B60.md) を参照してください。

## B65 実測結果（2026-12-17〜18）

環境: Arc Pro B65（VRAM 32GB）/ RAM 30GB + swap 8GB / `--fast-disk` / `XF_MEM_MAX=26G` / `XF_SWAP_MAX=8G` / `XPU_INT8=1` / `XPU_INT8_FUSED=0` / `RMSROPE=0` / ComfyUI 0.47.0（port 8189）/ pi-H3 1.5 DWD 2step・4step。

| 検証 | 結果 | 詳細 |
|---|---|---|
| 基本生成（pi-H3 2step、条件付けキャッシュ） | 5秒 @864×480: ウォーム **42.1 s**（denoise 38.5 s） / 1344×768: **149.2 s**（denoise 143.9 s） | [`docs/verification/00_base/PLAN_ja.md`](docs/verification/00_base/PLAN_ja.md) |
| 16ケース検証マトリクス | 4モチーフ×4スタイル = **16/16 success**、ウォーム平均 **44.4 s/本** | [`docs/verification/00_base/VERIFY_MATRIX_ja.md`](docs/verification/00_base/VERIFY_MATRIX_ja.md) |
| 長尺（17k+5 フレームグリッド） | **15.08 s @768×448 成功**（ウォーム 156.3 s、4モチーフ 4/4）。864×480 は 294f（12.25 s）が実用上限候補 | [`docs/verification/01_long_duration/LONG_DURATION_RESULTS_ja.md`](docs/verification/01_long_duration/LONG_DURATION_RESULTS_ja.md) |
| 15秒超（I2V 継続 + 条件付けキャッシュ） | **25.42 s**（A 15.08 + B 5.17 + C 5.17）および **30.5 s**（A+B+C+D）を連結生成。高フレーム単発は不安定 | [`docs/verification/01_long_duration/LONG_DURATION_RESULTS_ja.md`](docs/verification/01_long_duration/LONG_DURATION_RESULTS_ja.md) |
| 表現の幅 Stage 0–2 | Stage 0 **38/38**、Stage 1 **41/41**、Stage 2 **16/16**、合計 **95/95 success**（Embeddings / LoRA / R2V / ControlNet / Inpaint 等） | [`docs/verification/02_expressiveness/EXPRESSIVENESS_RESULTS_ja.md`](docs/verification/02_expressiveness/EXPRESSIVENESS_RESULTS_ja.md)、[`LORA_MATRIX_ja.md`](docs/verification/02_expressiveness/LORA_MATRIX_ja.md) |
| アニメ演技 | Phase 0–2 **98/98 success**（Phase 1 40本 + Phase 2 58本、WF 98本）。Phase 3–5 は保留 | [`docs/verification/05_anime_acting/ANIME_ACTING_RESULTS_ja.md`](docs/verification/05_anime_acting/ANIME_ACTING_RESULTS_ja.md) |
| 複数人シーン（st_sketch） | Phase 0–5 **78/78 success**。M0 prompt-only と M1b multi-ref R2V（最大5人参照）、ControlNet / AddGuide / FL2VA / Camera LoRA 等 | [`docs/verification/06_multi_character/MULTI_CHARACTER_RESULTS_ja.md`](docs/verification/06_multi_character/MULTI_CHARACTER_RESULTS_ja.md) |
| 検証済みワークフロー | **279 JSON**（リポジトリ正本 + `$XEPI_ROOT/ComfyUI/user/default/workflows/` ミラー） | [`workflows/README.md`](workflows/README.md) |

### B65 向けに追加・蓄積したもの

- 独立 ComfyUI 0.47.0 環境（HDD 上の `$XEPI_ROOT`、port 8189）と起動・停止・マウント用ラッパー（`scripts/open_h3_comfyui.sh`、`start_h3.sh`、`restart_local.sh` など）。
- 条件付けキャッシュ: テキスト `cond/`、フレーム `cond_frame/`、I2V `cond_i2v/`、R2V `cond_r2v/`（`custom_nodes/h3_*_cond_cache.py`、`scripts/encode_*.py`）。**条件付け保存後は TE が VRAM に残るため、サーバーをクリーン再起動してから生成する。**
- 279本の GUI ワークフロー（基礎、長尺、表現 Stage 0–2、アニメ演技、複数人）と再生成ビルダー（`scripts/make_*_workflows.py`）。
- 検証ランナーと評価データ: `scripts/verify_batch.py`、`scripts/verify_long.py`、`scripts/verify_expressiveness.py`、`scripts/verify_anime.py`、`scripts/verify_multichar.py`、`scripts/eval_s0_extra.py`。
- 実測・検証ドキュメント17本（`docs/verification/`、実証フェーズ別フォルダ。索引: [`docs/verification/README.md`](docs/verification/README.md)）。

## 3分無声作品プロジェクト（`projects/3min_silent_film`）— 完成（2026-12-26）

MiniMax H3 で 3分無声作品 **「クジラを追って」**（制作時の仮題「空飛ぶクジラ（仮）」）を一気通貫で制作した検証（全8ステージ）。**2026-12-26 に YouTube へ公開済み**（[https://youtu.be/5eAICEwfy-0](https://youtu.be/5eAICEwfy-0)）。詳細・進捗は [`projects/3min_silent_film/README.md`](projects/3min_silent_film/README.md) と [`VIDEO_GENERATION_PLAN.md`](projects/3min_silent_film/VIDEO_GENERATION_PLAN.md)。

- **Stage 1**: 全28カットの水彩参照プローブ・パターン選定（v2–v10 のループ、人間承認 76パターン）
- **Stage 2–5**: ウェーブ別に本生成（R2V Ref2VA + Turbo4step、3候補/カット）→ 多層検品（Tier0 / mech / ref_replica / 8B 1問1答 / ArtiMuse / 32B単一フレーム仲裁、差し替えループ）→ 人間承認（pilot 6 / Wave1 5 / Wave2 8 / Wave3 9 = 28カット）
- **Stage 6**: 28カット連結（`film_v1` with_audio/silent、4322f/180.083s）、差し替え可能な EDL・採用表（`results/stage6_edit_manifest.json`・`results/stage6_cut_selection_table.md`）、後処理試作（格子・アップスケール）
- **Stage 7**: RealESRGAN_x4plus_anime_6B（spandrel/XPU, fp16）で **2x 1728×960（推奨）/ 4x 3456×1920（最大解像度）** を出力。格子低減は後処理では限定的（FFTコムは逆効果）と確認し、追加対策なしで確定（`results/stage7_decision.json`）
- **Stage 8（最終版）**: Mac(iMovie) 手動編集書き出し `クジラ2.mp4`（1280×720/23.976fps）を元クリップへフレーム照合して解析 → **20カット構成**（28→20、削除8、順序変更、S2-C1 のみ承認外候補 `S2-C1__s2s02`、全カット全長）→ **元クリップから 864×480/24fps で再連結**（Mac版の再エンコードによるスケール/fps変化を回避）→ anime_6B で 2x/4x 再アップスケール（`results/stage8_decision.json`）

最終成果物（HDD `$XEPI_ROOT/verify_film/stages/06_final/manual_edit/`）:

| 版 | ファイル | 解像度 | 尺 | サイズ |
|---|---|---|---:|---:|
| 元解像度 | `film_v2_manual_{with_audio,silent}.mp4` | 864×480 | 131.667s | 56.6 / 54.6MB |
| **2x（推奨）** | `upscaled/anime6b_2x/film_v2_manual_anime6b_2x_{with_audio,silent}.mp4` | 1728×960 | 131.67s | 225.7 / 223.5MB |
| 4x（最大） | `upscaled/anime6b_4x/film_v2_manual_anime6b_4x_{with_audio,silent}.mp4` | 3456×1920 | 131.67s | 650.5 / 648.4MB |

- 28カット版（v1）も保持: `06_final/{with_audio,silent}/film_v1_*.mp4`、`06_final/upscaled/anime6b_{2x,4x}/film_v1_*`
- 検証ドキュメント: `projects/3min_silent_film/qa/STAGE{2..8}_*.md`（例: `STAGE8_MANUAL_EDIT_ANALYSIS.md` / `STAGE8_MANUAL_EDIT_REPORT.md` / `STAGE7_UPSCALE_REPORT.md` / `STAGE6_FINAL_EDIT_REPORT.md`）
- メディアはこの公開フォークでは Git LFS アップロードが使えないため **HDD に保管**し、パスと sha256 を `results/stage8_manual_final_media.json`・`stage6_final_media.json`・`stage7_upscale_final_media.json` に記録しています（リポジトリには EDL・採用表・スクリプト・レポートのみ）。

### B65 での注意点

- RAM 30GB のため、`--fast-disk` + swap 8GB + `XF_MEM_MAX=26G` が必須。H3 の DiT/TE ロード時に CPU メモリが急増するため。
- C コンパイラ未導入のため、Triton 融合カーネルは無効（`RMSROPE=0`、`XPU_INT8_FUSED=0`）。導入後に `RMSROPE=1` / `XPU_INT8_FUSED=1` を検討可能。
- 864×480 で 311f 以上（12.96 s〜）や高フレーム I2V は XPU Engine reset / Device lost / OS カーネルクラッシュを起こすため、**294f 以下**または 15秒は 768×448 を使い、311f 以上の連続実行を避ける。実行間はクリーン再起動する。
- SDPose 前処理は XPU の VAE エンコードで Engine reset を起こすため、この環境では実行不可（ControlNet Pose 自体は事前抽出済み制御動画で検証済み）。
- 既存の通常 ComfyUI（`~/ComfyUI`、port 8188）とは同時起動しない。

## リポジトリ構成

- [`scripts/`](scripts/) — 全 Python / shell スクリプト（一覧: [`scripts/README.md`](scripts/README.md)）
- [`docs/`](docs/) — ドキュメント（索引: [`docs/README.md`](docs/README.md)）
  - [`docs/verification/`](docs/verification/) — B65 の検証計画・結果・マトリクス（**実証フェーズ別**。索引: [`docs/verification/README.md`](docs/verification/README.md)）
  - [`docs/b65/`](docs/b65/) — B65 独自ドキュメント（観測モデル台帳 `OBSERVATION_MODELS_ja.md`、VLM 検証 `VLM_MODEL_VERIFICATION.md`）
  - [`docs/upstream_b60/`](docs/upstream_b60/) — 上流 B60 の参考資料（[`UPSTREAM_B60.md`](docs/upstream_b60/UPSTREAM_B60.md) ＋最適化・調査メモ 15本／計測出力 27ファイル。来歴保存用）
  - [`docs/assets/`](docs/assets/) — ドキュメント用画像
- [`workflows/`](workflows/) — GUI ワークフロー JSON の正本（279本）。`$XEPI_ROOT/ComfyUI/user/default/workflows/` へ同階層でミラー
- [`projects/3min_silent_film/`](projects/3min_silent_film/) — 3分無声作品の制作検証（脚本・場面設計・ショットリスト・プロンプト・QA。**Stage 1–8 完成 2026-12-26**、最終版は HDD `06_final/manual_edit/`）
- `prompts/` — プロンプト・マニフェスト・スペック（verify / express / anime / multi_character 等）
- `custom_nodes/` — 条件付けキャッシュ等のカスタムノードと上流由来の最適化コード
- `bench/`、`tools/`、`xfa/`、`samples/` — 上流 B60 由来のベンチ・調査資産、サンプル動画
- マシン全体の運用手順: `/home/kage/ComfyUI/RUNBOOK.md`

## Git LFS（画像・動画）

このリポジトリは Git LFS を利用して、今後の画像・動画メディアを管理します。

- `.gitattributes` で画像・動画拡張子（`.png` / `.jpg` / `.jpeg` / `.webp` / `.gif` / `.bmp` / `.tif` / `.tiff` / `.avif` / `.heic` / `.mp4` / `.mov` / `.webm` / `.mkv` / `.avi`）を LFS 対象に設定しています。
- **既存の参照アセット**（`projects/3min_silent_film/assets/` など、LFS設定以前にコミット済みの画像）は通常のGitオブジェクトのまま維持しています（方針C）。履歴書き換え（`git lfs migrate import`）は行っていません。
- 今後の画像・動画は LFS に保存し、**設定コミットとは別のコミット**で追加・プッシュします。
- 検証用画像（`projects/3min_silent_film/qa/` 配下）は `qa/.gitignore` で除外し、コミットしません。
- 3分無声作品プロジェクトの最終動画は、この公開フォークでは **LFS アップロードが使えないため HDD に保管**しています（リポジトリには動画を入れず、パスと sha256 を `results/*_final_media.json` に記録）。
  - 置き場所: `$XEPI_ROOT/verify_film/stages/06_final/`（`manual_edit/` が最終版、`with_audio/`・`silent/`・`upscaled/` は 28カット版 v1）
  - 詳細: 上の「3分無声作品プロジェクト — 完成」節、[`projects/3min_silent_film/README.md`](projects/3min_silent_film/README.md)

### セットアップ・取得

このマシンでは `~/.local/bin/git-lfs` に導入済みです。別環境では Git LFS をインストールしてください。

```bash
# 初回のみ（Git LFS の導入）
# 例: sudo apt install git-lfs  または公式バイナリを ~/.local/bin に配置
git lfs install

# リポジトリ取得
git clone https://github.com/GL-Kageyama/xePiflowH3-B65.git
cd xePiflowH3-B65
git lfs pull
```

### 画像・動画の追加

```bash
# LFS対象の確認（filter: lfs と表示される）
git check-attr filter -- path/to/media.mp4

# メディアは設定コミットと分けてコミット・プッシュする
git add path/to/media.mp4
git commit -m "Add media via Git LFS"
git lfs push origin main        # pre-push hook でも自動アップロードされる
git push origin main

# 確認
git lfs ls-files
git lfs status
```

- GitHub の Git LFS にはアカウントごとにストレージ・帯域の上限があります。大きな動画を追加する前に残量を確認してください。
- 既存の参照画像を将来的にLFSへ移したい場合は、履歴書き換え（`git lfs migrate import`）または別途移行コミットが必要です。実施時はバックアップと関係者への周知を行ってください。

## クイックスタート（B65）

```bash
# HDD をマウント（未マウントの場合）
udisksctl mount -b /dev/sdb

# 起動 + ブラウザ（デスクトップ: ~/デスクトップ/ComfyUI-H3.desktop）
~/xePiflowH3-B65/scripts/open_h3_comfyui.sh

# サーバー単体（port 8189、ready まで約25〜35秒）
~/xePiflowH3-B65/scripts/start_h3.sh

# CLI 生成（条件付けキャッシュ済みプロンプト、5秒）
~/xePiflowH3-B65/scripts/gen_h3.sh NAME 864 480 124 42

# 15秒クリップ（768×448 推奨）
~/xePiflowH3-B65/scripts/gen_h3.sh long15 768 448 362 42

# 停止
pkill -f 'main.py --listen 127.0.0.1 --port 8189'
```

- 検証済み起動設定（`scripts/start_h3.sh`）: `--fast-disk`、`XF_MEM_MAX=26G`、`XF_SWAP_MAX=8G`、`ONEAPI_DEVICE_SELECTOR=level_zero:0`、`XPU_INT8=1`、`XPU_INT8_FUSED=0`、`RMSROPE=0`。
- **torch 2.15.0+xpu を維持**（2.16 では ComfyUI-piFlow が `torch.jit.script` エラーで失敗）:
  `uv pip install --python $XEPI_ROOT/.venv/bin/python --index-url https://download.pytorch.org/whl/xpu 'torch==2.15.0+xpu'`
- 新しいプロンプト: GUI は `piH3_encode_cond_B65.json` → Queue → サーバー再起動 → `piH3_1_5_DWD_B65_cached.json` に同じ文面で Queue。CLI は `scripts/encode_cond.py` → サーバー再起動 → `scripts/gen_h3.sh`。
- 既存の通常 ComfyUI（`~/ComfyUI`、port 8188）とは同時起動しない。

## GUI ワークフロー（279本）

`workflows/` が正本で、`$XEPI_ROOT/ComfyUI/user/default/workflows/` へ同じ相対パスでミラーしています。分類・命名・追加手順は [`workflows/README.md`](workflows/README.md) を参照してください。

| フォルダ | 本数 | 内容 |
|---|---:|---|
| `00_base/` | 3 | `piH3_1_5_DWD_B65_cached.json` / `_full.json` / `piH3_encode_cond_B65.json` |
| `01_long_duration/` | 5 | 209f / 277f / 294f / 362f（768×448）と I2V 継続 |
| `02_express_s0_prompt_matrix/` | 38 | 表現検証 Stage 0（プロンプト・カット・カメラ・音声・画面文字・アスペクト等） |
| `03_express_s1/` | 41 | Embeddings 10 / LoRA 27（24＋base 3）/ 標準経路 4 |
| `04_express_s2/` | 16 | R2V コア 6 / R2V LoRA 6 / ControlNet 4 |
| `05_anime_acting/` | 98 | アニメ演技 Phase 1（40）+ Phase 2（58） |
| `06_multi_character/` | 78 | 複数人検証 Phase 0–5（methods / conversation / action / three_person / five_person / control_camera） |

## ドキュメント案内

B65 の検証結果（日本語）:

- [`docs/verification/00_base/PLAN_ja.md`](docs/verification/00_base/PLAN_ja.md) — セットアップ計画・環境・実測・GUI 手順
- [`docs/verification/00_base/VERIFY_MATRIX_ja.md`](docs/verification/00_base/VERIFY_MATRIX_ja.md) — 16ケース検証マトリクス
- [`docs/verification/01_long_duration/DURATION_RESEARCH_ja.md`](docs/verification/01_long_duration/DURATION_RESEARCH_ja.md) — 15秒上限の調査・フレームグリッド
- [`docs/verification/01_long_duration/LONG_DURATION_PLAN_ja.md`](docs/verification/01_long_duration/LONG_DURATION_PLAN_ja.md) / [`LONG_DURATION_RESULTS_ja.md`](docs/verification/01_long_duration/LONG_DURATION_RESULTS_ja.md) — 長尺・I2V 継続
- [`docs/verification/02_expressiveness/EXPRESSIVENESS_PLAN_ja.md`](docs/verification/02_expressiveness/EXPRESSIVENESS_PLAN_ja.md) / [`EXPRESSIVENESS_RESEARCH_ja.md`](docs/verification/02_expressiveness/EXPRESSIVENESS_RESEARCH_ja.md) / [`EXPRESSIVENESS_RESULTS_ja.md`](docs/verification/02_expressiveness/EXPRESSIVENESS_RESULTS_ja.md) — 表現の幅 Stage 0–2
- [`docs/verification/02_expressiveness/LORA_MATRIX_ja.md`](docs/verification/02_expressiveness/LORA_MATRIX_ja.md) — LoRA 別検証マトリクス
- [`docs/verification/05_anime_acting/ANIME_ACTING_PLAN_ja.md`](docs/verification/05_anime_acting/ANIME_ACTING_PLAN_ja.md) / [`ANIME_ACTING_RESULTS_ja.md`](docs/verification/05_anime_acting/ANIME_ACTING_RESULTS_ja.md) — アニメ演技（Phase 0–2 完了、Phase 3–5 保留）
- [`docs/verification/06_multi_character/MULTI_CHARACTER_PLAN_ja.md`](docs/verification/06_multi_character/MULTI_CHARACTER_PLAN_ja.md) / [`MULTI_CHARACTER_RESULTS_ja.md`](docs/verification/06_multi_character/MULTI_CHARACTER_RESULTS_ja.md) — 複数人シーン（Phase 0–5 完了）
- [`docs/verification/07_3min_silent_film/H3_VAE_GRID_NOTE_ja.md`](docs/verification/07_3min_silent_film/H3_VAE_GRID_NOTE_ja.md) — 16px 格子アーティファクトの知見（VAE 構造由来・回避不可）
- [`docs/verification/07_3min_silent_film/INSPECTION_METHOD_ja.md`](docs/verification/07_3min_silent_film/INSPECTION_METHOD_ja.md) — 検品方法の標準手順（L0〜L5）
- [`docs/verification/07_3min_silent_film/MULTILAYER_INSPECTION_ja.md`](docs/verification/07_3min_silent_film/MULTILAYER_INSPECTION_ja.md) — 多層検品（13.2〜13.5）
- [`docs/verification/08_thirdparty_ext/`](docs/verification/08_thirdparty_ext/) — 第三者拡張（X等で話題）の検証: `THIRD_PARTY_EXT_PLAN_ja.md`（計画）、`THIRD_PARTY_EXT_RESULTS_ja.md`（A0 結果 2026-12-29）、`FAST_MOTION_PLAN_ja.md` / `FAST_MOTION_RESULTS_ja.md`（A2 高速モーション 2026-12-30）
- [`docs/verification/09_fast_motion_short/FAST_MOTION_SHORT_PLAN_ja.md`](docs/verification/09_fast_motion_short/FAST_MOTION_SHORT_PLAN_ja.md) — 高速モーション短編の検証素材計画（カタログ型: 世界観3・キャラ6・混在3方式・動き6・カメラ6・起承転結3型、作品は固めない）
- [`docs/verification/09_fast_motion_short/FAST_MOTION_SHORT_RESULTS_ja.md`](docs/verification/09_fast_motion_short/FAST_MOTION_SHORT_RESULTS_ja.md) — 同 結果（2026-12-30 完了・自走: 39/39 success、rubric 36/36 pass、急寄り2種・パルクール6・SB3型すべて成立、I2V継続 28–29dB、WF 12本）
- [`docs/verification/10_shot_direction/SHOT_DIRECTION_PLAN_ja.md`](docs/verification/10_shot_direction/SHOT_DIRECTION_PLAN_ja.md) — 演出深度の高いカットのバリエーション計画（2段カメラ＋出現/反応/insert/前景レイヤー、R6・I6・F6・C3×2＝24カット、depth 0–10＋参照アンカー評価）
- [`docs/verification/10_shot_direction/SHOT_DIRECTION_RESULTS_ja.md`](docs/verification/10_shot_direction/SHOT_DIRECTION_RESULTS_ja.md) — 同 結果（2026-12-30 完了・自走: 24/24 success、参照級 3 本＋参照−1 3 本、連続性 28.7–31.2dB、WF 6 本。VLM ペア比較は位置バイアスで不可の知見。**§14 本編への引き継ぎ: 本編はキャラ・舞台デザインを完全にゼロベースで刷新**）

索引: [`docs/verification/README.md`](docs/verification/README.md)（フォルダ構成・対応 workflows・追加ルール）

その他: [`docs/README.md`](docs/README.md)、[`docs/upstream_b60/UPSTREAM_B60.md`](docs/upstream_b60/UPSTREAM_B60.md)、[`scripts/README.md`](scripts/README.md)、[`workflows/README.md`](workflows/README.md)、`/home/kage/ComfyUI/RUNBOOK.md`。

## 上流 B60 について（来歴保存）

このフォークには、上流 `shi3z/xePiflowH3`（Arc Pro B60 向け）のコード・最適化研究・サンプルが引き継がれています。**B60 の性能値・最適化の詳細は B65 の成果ではない**ため、README から分離して [`docs/upstream_b60/UPSTREAM_B60.md`](docs/upstream_b60/UPSTREAM_B60.md) にまとめています。B60 の実測（初期 38.0 s、後期 20.60 s など）、プロファイル、うまくいかなかった実験、B60 再現手順は同文書を参照してください。

- `samples/` の比較動画・品質サンプルは上流 B60 のものです。
- `bench/`、`xfa/`、`custom_nodes/` の最適化コード、`docs/` 直下の `PARETO_1214.md` 等は上流 B60 由来の調査資産です。
- 上流リポジトリ `shi3z/xePiflowH3` は読み取り専用（直接編集・コミットしない）。

## ライセンス

Weights are **not** included. MiniMax H3 is under the MiniMax H3 Community License; the pi-H3 adapters are derivatives of it
(see [Lakonik/pi-H3](https://huggingface.co/Lakonik/pi-H3)). Sample videos were generated with those weights and are subject to the same terms.
ComfyUI (GPL-3.0) and ComfyUI-piFlow keep their own licenses. No license has been chosen yet for the code in this repository.
