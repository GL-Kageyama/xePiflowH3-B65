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
- **参照素材**: 水彩スタイルの参照素材（クジラ・水彩キャラクターシート・背景3点・小道具・カット別参照28＋追加15）を `projects/3min_silent_film/assets/` に格納済み。`style_ref_water.png` はキャラクター混入のため削除済み。
- **動画生成計画**: `VIDEO_GENERATION_PLAN.md` に基づき Stage 0（基盤）・Stage 1（全28カット22fアセット準拠プローブ）完了。**Stage 1は28/28 pass**（`qa/PROBE_REVIEW.md`）。
- **方針（2026-12-22〜23）**: 水彩をよりルーズ（白い紙の余白・にじみ許容）、**cut専用参照を強・共通 backgrounds/characters/props を弱（画像参照は原則不使用）**、全プロンプトにNo extra characters制約。**各カット数候補（Stage 1は3候補）を生成して最良を選び、ステージごとに人間の了承を経て進める**（`VIDEO_GENERATION_PLAN.md`）。
- **Stage 1（pi-H3水彩版・S6-C1 5解釈検証済み・人間の了承待ち）**: `anime_p1_c0*_st_water` と同方式の **pi-H3 1.5 DWD 2-step プロンプトのみ** に切替。さらに `anime_p2_e2_c02_boy__st_water` を参考に、背景を淡い白紙の水彩・人物の輪郭を溶かす・低彩度化を追加。S6-C1で4キャラ＋子どもの顔が見える5解釈を生成し、全5本が VLM 8観点＋`content_validity` 5で pass（詳細 `qa/S6C1_VARIANTS_REVIEW.md`）。S6-C1は第2ラウンドとして `anime_p2_e2_c02_boy__st_water` 参考のさらに白紙・低彩度・輪郭溶解版5解釈を生成。**採用は `S6-C1__v02_low_angle`（seed 18111）**（子どもの視線がクジラに向かう構図が話の筋に忠実。子どもの顔可視は検証上の参考条件であり、筋の忠実さを優先）。採用動画は `stages/variant_s6c1/adopted/`、記録は `results/variant_s6c1_adoption.json`。Stage 1全体の候補28カット2候補（56本）も検証済み（27 pass / 1 borderline、提案は `stages/01_probe/proposed/`）。**Stage 1全体の人間の了承後に確定・Stage 2へ**。**今後は別カットもこの水彩スタイルで別解釈5パターンずつ生成**し、話の筋への忠実さ（content_validity）を最優先で最良を選ぶ（顔可視は検証上の参考条件）。H3 ComfyUIは原則起動したまま（モデル種別切替やGPUエラー時のみ再起動、`VIDEO_GENERATION_PLAN.md`）。旧R2V候補は `superseded/probe_r2v_candidates/` に退避。
- **Stage 2 パイロット（参考・保留）**: 新方針で6/6 pass済み（`qa/PILOT_REVIEW.md`、承認版 `stages/02_pilot/approved/`）だが、**Stage 1の人間承認後に再開**する。Wave 1以降には進まない。

## 参照素材（生成済み）

- 置き場所（正本）: `projects/3min_silent_film/assets/`
  - ComfyUI からは `$XEPI_ROOT/ComfyUI/input/film` のシンボリックリンクで参照可能
- 既存流用: `style/style_ref_water.png`
- 水彩スタイルで生成:
  - `characters/c01_girl_watercolor.png` — 少女（検証水彩出力 `anime_p1_c01_girl__st_water` の2.5sフレーム）
  - `characters/c02_boy_watercolor.png` — 少年（検証水彩出力 `anime_p1_c02_boy__st_water` の2.5sフレーム）
  - `characters/c10_dragon_watercolor.png` — ドラゴン（元の青緑の水彩ドラゴン＋うっすら虹色・飛翔ポーズ）
  - `characters/whale_main.png` — クジラのメイン参照（夏の空を泳ぐ虹色のクジラ・雄大）
  - `backgrounds/bg1_waterside_puddle.png` — BG1: 現代ファンタジーの水辺の道と水たまり
  - `backgrounds/bg2_hilltop.png` — BG2: 現代ファンタジーの丘の上
  - `backgrounds/bg3_sky_cumulonimbus.png` — BG3: 現代ファンタジーの空と入道雲
  - `props/prop1_rainbow_drop.png` — PROP1: 虹色の単体しずく（`prop1_rainbow_drop_00003_.png` から柄を切り落として採用）
  - `contact_sheet.png` — 参照素材のコンタクトシート
- 統一ルール: 背景3点はフルブリード（枠なし）、キャラクター・小道具は水彩紙背景。`style/style_ref_water.png` は H3 の検証済み水彩スタイルアンカーであり、作品の世界観参照とは別枠。
- 生成定義・スクリプト: `prompts/assets.json`、`scripts/make_assets.py`
- 画像生成時の運用: 通常 ComfyUI（8188）は素材の追加・再生成が続く間は起動したままにする（毎回停止しない）。H3 ComfyUI（8189）とは同時起動しない。
- 実行結果: `results/assets_manifest.json`

## カット別参照アセット

- 28カット分: `assets/cuts/S1-C1/ref_01.png` 〜 `S12-C3/ref_01.png`
- 追加アセット: 必要な15カットに `ref_02.png`（S1-C2, S2-C1, S3-C1, S3-C2, S4-C1, S4-C2, S5-C2, S6-C1, S6-C2, S7-C2, S8-C2, S9-C3, S10-C1, S11-C1, S12-C1）。`results/cut_assets_manifest.json` の `extra_assets` に記録
- 生成スクリプト: `scripts/make_cut_assets.py`（キャラタグ・カット別プロンプト・カット別ネガティブ・`--extras` で追加アセット生成）
- 検品スクリプト: `scripts/audit_cut_assets.py`（Qwen3-VL-4B-Instruct のキャプション＋yes/no監査、`--extras` で追加アセット監査）
- VLM: `Qwen3-VL-4B-Instruct`（`/home/kage/models/Qwen3-VL-4B-Instruct`、約8.3GB、bf16/XPU）。旧SmolVLM-500M監査は `results/smolvlm500/` に退避。モデル取得: `scripts/download_vlm.py`
- 年齢チェック: `scripts/check_age.py` → `results/age_check_qwen3vl.json` / `results/age_class_qwen3vl.json`（全46枚: children 22・child 1・not applicable 23、teenagers/adults 0。年齢フラグ残存なし。S5-C1・S1-C2・S4-C2・S10-C1 を再生成/修正、S6-C3・S8-C1 の追加参照は削除）
- 共通素材監査: `scripts/audit_common_assets.py` → `results/common_assets_vlm_audit.json`
- カット別参照バンドル: `scripts/build_cut_ref_bundles.py` → `results/cut_ref_bundles.json`、`qa/CUT_REF_BUNDLES.md`（1カット複数参照の束・カバレッジ検証28/28 pass・SHA256記録）
- 過去生成画像の再評価: `scripts/evaluate_ref_candidates.py` → `scripts/rank_ref_candidates.py` → `qa/REF_CANDIDATE_RANKING.md`。94候補から5件を `scripts/adopt_history_selection.py` で再採用（`results/history_selection.json` / `qa/HISTORY_SELECTION.md`、PNG埋め込みメタデータからseed/promptを復元）
- 再現性検証: 同一 seed/プロンプトで再生成し画素差 MAE 0.82/255（知覚上同一、XPUはビット完全一致なし）を `results/reproducibility_check.json` に記録
- コンタクトシート生成: `scripts/make_cut_contacts.py` → `qa/cut_contacts/`
- カット全体像資料: `scripts/make_cut_sheets.py` → `assets/cut_contact_sheet.png`（全28カット一覧）、`qa/cut_sheets/<Cut>.jpg`（各カットの全参照ボード）、`qa/CUT_ASSET_BOOK.pdf`（29ページ）、`qa/CUT_ASSET_BOOK.md`（索引・詳細）
- マニフェスト確定: `scripts/finalize_cut_assets.py`、検品記録生成: `scripts/build_cut_review_md.py`
- マニフェスト: `results/cut_assets_manifest.json`（qc / vlm_caption / char_audit / supplement_refs / qc_note / provenance_note）
- VLMキャプション・監査: `results/cut_assets_vlm_captions.json`、`results/cut_assets_vlm_audit.json`
- 検品記録: `qa/CUT_ASSET_REVIEW.md`、キャラクター監査: `qa/CHARACTER_AUDIT.md`
- 検証ループ: キャラクター設定正本化後に7巡の検証→レビュー→再生成を実施（28/28採用）。さらに追加アセットを6巡回し15/15を採用、過去生成5件を再採用、年齢・キャラ設定修正5件を実施（詳細は `qa/CUT_ASSET_REVIEW.md` / `qa/CHARACTER_AUDIT.md`）
- 1カットの生成には複数枚参照を使用可: 主参照 `ref_01`＋追加 `ref_02`＋共通キャラ/背景/小物＋カット間参照（動作・集合・ドラゴン等）。各カットの補完参照はマニフェストの `supplement_refs`、最終的な参照束は `results/cut_ref_bundles.json` に記録
- **アセットの用途**: カット参照アセットは**雰囲気・キャラクター・構図の参照用**であり、動画の開始画像として固定するものではない。基本方式は `P2`（prompt-only）。画像条件付けが必要な場合も R2V / ControlNet 等の参照として扱い、I2V/FL2VA の開始・終了フレーム用途は **S1-C1 / S12-C1 のみ必要時検討**（要テスト）
- キャラクター設定正本: `assets/characters/CHARACTER_SETTINGS.md`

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
| 出力先 | `$XEPI_ROOT/verify_film/` および `$XEPI_ROOT/ComfyUI/output/pih3/`（作業用動画はHDD管理。最終動画はGit LFSで `final/` に格納） |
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

## Git LFS・最終動画

- 検証用画像（`qa/` 配下の jpg/png/webp 等）は `qa/.gitignore` で除外し、コミットしません。
- 最終動画（v2 R2V）は Git LFS で `final/` に格納しています。
  - `final/3min_silent_film_v2_r2v_with_audio.mp4`
  - `final/3min_silent_film_v2_r2v_silent.mp4`
- 取得: `git lfs install` → `git lfs pull`
- 既存の参照アセット（`assets/`）は通常Git管理のまま（方針C）。今後の画像・動画は `.gitattributes` によりLFS管理します。
- 詳細はリポジトリ直下 [`README.md`](../../README.md) の「Git LFS（画像・動画）」を参照してください。

## 関連ドキュメント

- [`VIDEO_GENERATION_PLAN.md`](VIDEO_GENERATION_PLAN.md) — 動画生成・検証計画（Stage 1: 0.5〜1秒アセット準拠プローブ、ウェーブ生成、自動検証）
- [`docs/verification/ANIME_ACTING_PLAN_ja.md`](../../docs/verification/ANIME_ACTING_PLAN_ja.md) / [`ANIME_ACTING_RESULTS_ja.md`](../../docs/verification/ANIME_ACTING_RESULTS_ja.md)
- [`docs/verification/MULTI_CHARACTER_PLAN_ja.md`](../../docs/verification/MULTI_CHARACTER_PLAN_ja.md) / [`MULTI_CHARACTER_RESULTS_ja.md`](../../docs/verification/MULTI_CHARACTER_RESULTS_ja.md)
- [`docs/verification/LONG_DURATION_PLAN_ja.md`](../../docs/verification/LONG_DURATION_PLAN_ja.md) / [`LONG_DURATION_RESULTS_ja.md`](../../docs/verification/LONG_DURATION_RESULTS_ja.md)
- [`docs/verification/EXPRESSIVENESS_RESULTS_ja.md`](../../docs/verification/EXPRESSIVENESS_RESULTS_ja.md)
- [`workflows/README.md`](../../workflows/README.md)
- [`/home/kage/ComfyUI/RUNBOOK.md`](/home/kage/ComfyUI/RUNBOOK.md)

## 状態

- 2026-12-21: プロジェクトディレクトリ作成。脚本・場面設計から開始。
