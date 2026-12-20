# 3分無声動画 制作検証プロジェクト

## 目的

- これまで B65 環境で検証済みの MiniMax H3 / pi-H3 技術を組み合わせ、**3分前後（約180秒を目安）の1本の無声作品**を完成させられるかを確認する。
- **3分は Must ではなく、脚本の内容に応じて尺は多少前後してよい。** カット数・クリップ尺は脚本と場面設計から決める。
- これは個別技術の再検証ではなく、**脚本・場面設計・カット割り・生成・編集を一気通貫でまとめる制作検証**。
- 声は後処理で消去し、BGM・SE は別タスクで付与する前提。生成音声は無声化前の素材として保持する。

## 現在の状態（2026-12-21）

- **構想**: 完了（`screenplay/premise.md`）
- **設計**: 完了（`screenplay/design.md`）
- **草稿**: 完了（`screenplay/draft.md`）
- **全体見直し**: 完了（`screenplay/series-bible.md` / `qa/REVIEW.md`、5巡）
- **参照素材**: 水彩スタイルの参照素材9点（クジラ2点・水彩キャラクターシート3点・背景3点・小道具1点）＋既存 `style_ref_water` を `projects/3min_silent_film/assets/` に格納済み
- **次の工程**: `prompts/` の28カット分プロンプト・manifest、28カットの動画生成・編集

## 参照素材（生成済み）

- 置き場所（正本）: `projects/3min_silent_film/assets/`
  - ComfyUI からは `$XEPI_ROOT/ComfyUI/input/film` のシンボリックリンクで参照可能
- 既存流用: `style/style_ref_water.png`
- 水彩スタイルで生成:
  - `characters/c01_girl_watercolor.png` — 少女（検証水彩出力 `anime_p1_c01_girl__st_water` の2.5sフレーム）
  - `characters/c02_boy_watercolor.png` — 少年（検証水彩出力 `anime_p1_c02_boy__st_water` の2.5sフレーム）
  - `characters/c10_dragon_watercolor.png` — ドラゴン（ちびすぎないディフォルメ寄り水彩キャラクターシート）
  - `characters/whale_sheet.png` — クジラのキャラクターシート（1匹・横向き・淡い虹色・丸みのある大きな姿・静かで雄大）
  - `characters/whale_sky_ref.png` — 夏の空を泳ぐ虹色のクジラの参照
  - `backgrounds/bg1_waterside_puddle.png` — BG1: 現代ファンタジーの水辺の道と水たまり
  - `backgrounds/bg2_hilltop.png` — BG2: 現代ファンタジーの丘の上
  - `backgrounds/bg3_sky_cumulonimbus.png` — BG3: 現代ファンタジーの空と入道雲
  - `props/prop1_rainbow_drop.png` — PROP1: 透明感のある単体の虹色の水のしずく（滴りなし）
  - `contact_sheet.png` — 参照素材のコンタクトシート
- 統一ルール: 背景3点はフルブリード（枠なし）、キャラクター・小道具は水彩紙背景。`style/style_ref_water.png` は H3 の検証済み水彩スタイルアンカーであり、作品の世界観参照とは別枠。
- 生成定義・スクリプト: `prompts/assets.json`、`scripts/make_assets.py`
- 画像生成時の運用: 通常 ComfyUI（8188）は素材の追加・再生成が続く間は起動したままにする（毎回停止しない）。H3 ComfyUI（8189）とは同時起動しない。
- 実行結果: `results/assets_manifest.json`

## 基本仕様（既定）

| 項目 | 内容 |
|---|---|
| 目標尺 | 約180秒を目安（3分は Must ではなく、脚本内容に応じて前後可） |
| 作品の方向性 | 提案4「空を泳ぐクジラ」をベース。仮題「空飛ぶクジラ（仮）」、クジラは新規オリジナルキャラクター（淡い虹色・ゆったり・丸みのあるアニメ映えする大きさ） |
| 演出方針 | 動きと演出で魅せる。冒頭から目を惹く演出で入り、合間に「間」を置いて緩急をつける |
| 季節・空気 | 夏休みの昼間（夏休みを想起させる設定。夏休みは設定だけに使ってもよい） |
| 結末 | 見送ったあと、少女の手のひらに虹色の水のしずくがひとつ残る |
| 解像度 / fps | 864×480 / 24fps（本生成の確定サイズ。必要時は別工程でアップスケール） |
| 尺の構成 | 1カット＝1生成。10秒以内（124f/209f）を基本、15秒まで例外的に可。長いシーンは2〜3個のつなぎ目で分割可 |
| スタイル | `st_water`（水彩アニメ）を踏襲。演技・動き・場面設計は `st_sketch`（ラフアニメ）検証の実績を参照 |
| キャラクター | アニメ検証の10キャラ（`prompts/anime/characters.json`）をプールとして使用。全員登場は必須ではなく、脚本に応じて数名に絞る。主役級は少女 `c01_girl` と少年 `c02_boy` の両方（確定）。既存にない役どころは新規オリジナルキャラクターを追加可（本作はクジラ） |
| 音声 | 生成音声付き版＋`-an` 無声版を出力 |
| 出力先 | `$XEPI_ROOT/verify_film/` および `$XEPI_ROOT/ComfyUI/output/pih3/`（動画本体はリポジトリに入れない） |
| 世界観素材 | 背景・小道具は事前画像生成可。数は増やしすぎず、脚本・ショットに必要な最小限に絞る |

- 脚本には、**話の筋を作る資料（プロット・あらすじ・シーン構成）**と、**動きの設計（キャラの動き・視線・身振り・間・カメラ）**を必ず含める。

## ディレクトリ構成

```text
projects/3min_silent_film/
├── README.md
├── REQUIREMENTS.md  # 脚本・映像・制作要件の正本（確定 / 仮 / TBD）
├── assets/          # 参照素材の正本（style / characters / backgrounds / props / contact_sheet.png）
├── screenplay/      # 脚本（シーン、ト書き、無声前提の演技・間）
├── scene_design/    # 場面設計（キャラ配置・動き・感情・カメラ・トランジション）
├── storyboard/      # ショットリスト／絵コンテ（ID、尺、使用技術、参照素材）
├── prompts/         # H3用プロンプト、manifest
├── scripts/         # プロジェクト固有の生成・評価・編集スクリプト
├── qa/              # コンタクトシート、目視チェック、再生成記録
└── results/         # 最終動画のメタデータ、ログ、結果サマリー
```

- テーマ・あらすじ候補10案: [`screenplay/PROPOSALS_10_ja.md`](screenplay/PROPOSALS_10_ja.md)
- 脚本の入口: [`screenplay/premise.md`](screenplay/premise.md)（soul-voice-teller の premise 形式）
- 設計書: [`screenplay/design.md`](screenplay/design.md)（plot-design 形式、シーン表・人物・世界・緩急）
- 草稿: [`screenplay/draft.md`](screenplay/draft.md)（28カット・無声脚本、動き・カメラ・間）
- 場面設計: [`scene_design/SCENE_DESIGN.md`](scene_design/SCENE_DESIGN.md)（配置・動き・視線・カメラ・連続性）
- ショットリスト: [`storyboard/SHOT_LIST.md`](storyboard/SHOT_LIST.md)（28カットの尺・内容・方式・素材）
- 作品聖典: [`screenplay/series-bible.md`](screenplay/series-bible.md)（不変条件・キャラ・世界・モチーフ・伏線）
- レビュー記録: [`qa/REVIEW.md`](qa/REVIEW.md)（whole-work-review / revise-for-reader / entertainment）
- 脚本作成の参照技術（HOME 下にクローン済み）: `~/AI_Creative/soul-voice-teller`（小説執筆スキル 21種）、`~/AI_Creative/voice-vault`（声の台帳）
- 共通化できるスクリプトは、確定後にリポジトリ直下の `scripts/` へ移す。
- 検証結果は既存の `docs/verification/` の書式に合わせ、最終的に `docs/verification/` へ統合する。
- 本作の参照素材は `assets/` を正本とする（ComfyUI からは `$XEPI_ROOT/ComfyUI/input/film` のシンボリックリンクで参照）。既存検証の条件付けキャッシュ（`cond/`, `cond_frame/`, `cond_r2v/`, `cond_i2v/`）は HDD 側資産を利用する。

## 制作フロー

1. **脚本**（`screenplay/`）: 話の筋を作る資料（プロット・あらすじ・シーン構成）と、動きの設計（キャラの動き・視線・身振り・間・カメラ）をまとめる。
2. **場面設計**（`scene_design/`）: シーンごとのキャラの動き、視線、感情、カメラ、ライティング、カット間のつながり。
3. **ショットリスト**（`storyboard/`）: 1カット＝1生成クリップ。尺（124f / 209f を基本、必要なら例外的に294f/15秒）、方式、参照素材、備考を確定。
4. **プロンプト化**（`prompts/`）: H3 用プロンプトと manifest を作成。
5. **生成・検品**（`scripts/`, `qa/`）: 生成、コンタクトシート確認、必要カット再生成。
6. **編集・出力**（`results/`）: ffmpeg で連結、音声付き版と無声版を出力、ffprobe で尺・フレーム数を確認。
7. **結果記録**: 制作検証の結果を `docs/verification/` にまとめ、ワークフロー・リポジトリへ反映。

## 関連ドキュメント

- [`docs/verification/ANIME_ACTING_PLAN_ja.md`](../../docs/verification/ANIME_ACTING_PLAN_ja.md) / [`ANIME_ACTING_RESULTS_ja.md`](../../docs/verification/ANIME_ACTING_RESULTS_ja.md)
- [`docs/verification/MULTI_CHARACTER_PLAN_ja.md`](../../docs/verification/MULTI_CHARACTER_PLAN_ja.md) / [`MULTI_CHARACTER_RESULTS_ja.md`](../../docs/verification/MULTI_CHARACTER_RESULTS_ja.md)
- [`docs/verification/LONG_DURATION_PLAN_ja.md`](../../docs/verification/LONG_DURATION_PLAN_ja.md) / [`LONG_DURATION_RESULTS_ja.md`](../../docs/verification/LONG_DURATION_RESULTS_ja.md)
- [`docs/verification/EXPRESSIVENESS_RESULTS_ja.md`](../../docs/verification/EXPRESSIVENESS_RESULTS_ja.md)
- [`workflows/README.md`](../../workflows/README.md)
- [`/home/kage/ComfyUI/RUNBOOK.md`](/home/kage/ComfyUI/RUNBOOK.md)

## 状態

- 2026-12-21: プロジェクトディレクトリ作成。脚本・場面設計から開始。
