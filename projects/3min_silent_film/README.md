# 3分無声動画 制作検証プロジェクト

- **正式タイトル: 「クジラを追って」**（制作時の仮題: 「空飛ぶクジラ（仮）」）
- **公開: [YouTube — 「クジラを追って」](https://youtu.be/5eAICEwfy-0)（2026-12-26 公開済み）**
- 以降の脚本・設計・QA 文書に残る「空飛ぶクジラ（仮）」は制作時の仮題。

## 目的

- これまで B65 環境で検証済みの MiniMax H3 / pi-H3 技術を組み合わせ、**3分前後（約180秒を目安）の1本の無声作品**を完成させられるかを確認する。
- **3分は Must ではなく、脚本の内容に応じて尺は多少前後してよい。** カット数・クリップ尺は脚本と場面設計から決める。
- これは個別技術の再検証ではなく、**脚本・場面設計・カット割り・生成・編集を一気通貫でまとめる制作検証**。
- 声は後処理で消去し、BGM・SE は別タスクで付与する前提。生成音声は無声化前の素材として保持する。

## 現在の状態（2026-12-26 完成）

> **完成（2026-12-26）**: Stage 1〜8 完了。**最終版は手動カット割り版（20カット / 3160f / 131.67秒 @24fps）**を元クリップから再構成し、RealESRGAN_x4plus_anime_6B でアップスケールしたもの（`results/stage8_decision.json`）。
> - 元解像度版（864×480）: `$XEPI_ROOT/verify_film/stages/06_final/manual_edit/film_v2_manual_{with_audio,silent}.mp4`
> - **2x（1728×960、推奨）**: `.../manual_edit/upscaled/anime6b_2x/film_v2_manual_anime6b_2x_{with_audio,silent}.mp4`（225.7 / 223.5MB）
> - 4x（3456×1920、最大解像度版）: `.../manual_edit/upscaled/anime6b_4x/film_v2_manual_anime6b_4x_{with_audio,silent}.mp4`（650.5 / 648.4MB）
> - 手動カット割り: `クジラ2.mp4`（iMovie書き出し 1280×720/23.976fps）を解析して 20カット（28→20、削除8、順序変更、S2-C1 は `S2-C1__s2s02`）を特定。詳細 `qa/STAGE8_MANUAL_EDIT_ANALYSIS.md`・`qa/STAGE8_MANUAL_EDIT_REPORT.md`、EDL `results/stage8_manual_edit_manifest.json`。
> - 28カット版（v1）: `06_final/{with_audio,silent}/film_v1_*.mp4`、`06_final/upscaled/anime6b_{2x,4x}/film_v1_*`（`results/stage6_final_media.json`・`results/stage7_upscale_final_media.json`）。
> - メディアは Git LFS アップロード不可の公開フォークのため HDD に保管（パスと sha256 は上記 results JSON に記録）。

- **構想**: 完了（`screenplay/premise.md`）
- **設計**: 完了（`screenplay/design.md`）
- **草稿**: 完了（`screenplay/draft.md`）
- **全体見直し**: 完了（`screenplay/series-bible.md` / `qa/REVIEW.md`、5巡）
- **参照素材**: 水彩スタイルの参照素材（クジラ・水彩キャラクターシート・背景3点・小道具・カット別参照28＋追加15）を `projects/3min_silent_film/assets/` に格納済み。`style_ref_water.png` はキャラクター混入のため削除済み。
- **動画生成計画**: `VIDEO_GENERATION_PLAN.md` に基づき Stage 0（基盤）・Stage 1（全28カット22fアセット準拠プローブ）完了。**Stage 1は28/28 pass**（`qa/PROBE_REVIEW.md`）。
- **方針（2026-12-22〜23）**: 水彩をよりルーズ（白い紙の余白・にじみ許容）、**cut専用参照を強・共通 backgrounds/characters/props を弱（画像参照は原則不使用）**、全プロンプトにNo extra characters制約。**各カット数候補（Stage 1は3候補）を生成して最良を選び、ステージごとに人間の了承を経て進める**（`VIDEO_GENERATION_PLAN.md`）。
- **Stage 1（カット参照ベース・採用可否は保留）**: カット参照 `assets/cuts` の構図が活かされていない問題を確認し、**R2V（Ref2VA+Turbo4step）で ref_01/ref_02 を主構図・モチーフ参照**とする方式へ再切替。水彩の風合いはプロンプト（白紙余白・淡いにじみ・輪郭溶解・低彩度）で維持。全28カット×3シード（84本）を生成し、**Tier0 84/84 OK、VLM 84/84 pass、選好28/28 pass**（多くが全項目5、最低4）。S2-C2/S5-C1/S6-C3/S11-C2のwhale欠落はプロンプト修正→cond再エンコード→12候補再生成→再監査で解消（12/12 pass）。比較シート `stages/ref_variants/compare/`、提案 `stages/ref_variants/proposed/`、レビュー `qa/REF_VARIANTS_REVIEW.md`。**各カットの採用可否は保留**。S6-C1は `S6-C1__v02_low_angle` が有力候補だが保留。検品→修正→再生成ループを継続中。H3 ComfyUIは原則起動したまま（モデル種別切替やGPUエラー時のみ再起動、`VIDEO_GENERATION_PLAN.md`）。pi-H3プロンプトのみ候補は `stages/variant_all/` に参考保持、旧R2V候補は `superseded/probe_r2v_candidates/` に退避。
- **Stage 2 パイロット（参考・保留）**: 新方針で6/6 pass済み（`qa/PILOT_REVIEW.md`、承認版 `stages/02_pilot/approved/`）だが、**Stage 1の人間承認後に再開**する。Wave 1以降には進まない。
- **多層検品（13.2, 2026-12-23）**: カット別チェックリスト＋原寸フレーム1問1答VLM（4B）＋機械検証（CLIP/DINOv2・構図・人物領域衣装色・検出器）＋統合レポート＋人間ゲート6フレームシートを実装。`ref_variants` 86候補で mech 86/86（フラグ15）、4Bフレーム検品は選好28本すべてに何らかのフラグ（S12-C3の赤ワンピース・大人の手、S1-C1のクジラ色などを検出）。`Qwen3-VL-8B-Instruct` DL完了・XPUでスモーク検証済み。詳細 `docs/verification/07_3min_silent_film/MULTILAYER_INSPECTION_ja.md` / `docs/b65/VLM_MODEL_VERIFICATION.md`、統合 `qa/MULTILAYER_REVIEW.md`、人間ゲートシート `$XEPI_ROOT/verify_film/stages/ref_variants/human_review/`（28枚）。**採用可否は引き続き保留（人間ゲート待ち）**。
- **ArtiMuse-8B 検証（13.4, 2026-12-23）**: `Thunderbolt215215/ArtiMuse`（CVPR 2026、7.94B/bf16 15.9GB、Apache-2.0）を `/home/kage/models/ArtiMuse-8B` に取得。transformers 5向け互換シム付き `scripts/artimuse_eval.py` を実装し、XPUロード4.6〜5.0秒・美学スコア0.2秒/フレーム（選好28本×3フレーム84枚=24.9秒、min 33.09/median 49.77/max 61.95）・8属性講評 約5秒/属性を確認。`qa/MULTILAYER_REVIEW.md` と人間ゲートシートに「審美ArtiMuse」を表示（**attention外・自動合否には不使用**）。詳細 `docs/b65/VLM_MODEL_VERIFICATION.md`。
- **2層の検品層（13.5, 2026-12-23）**: ①**品物の検品**=`Qwen3-VL-8B-Instruct`（原寸1問1答＋機械検証。選好28本822問を2097.9秒、4B一致率85.9%。`hand_ownership`はS12-C1/S12-C3で全フレームno）②**美的感覚の検品**=`ArtiMuse-8B`（美学スコア0–100＋8属性講評）。4B（シート/フレーム）はスクリーニング専用。`qa/MULTILAYER_REVIEW.md` のattentionは8B品物検品＋機械検証ベース、ArtiMuseは参考列（自動合否に使わない）。人間ゲートシート `$XEPI_ROOT/verify_film/stages/ref_variants/human_review/`（28枚）を再生成済み。詳細 `docs/verification/07_3min_silent_film/MULTILAYER_INSPECTION_ja.md`。
- **検品方法の確立（13.7, 2026-12-24）**: L0脚本コンテキスト（`role_binding`/`duplicate_character`、チェックリストv2）→L1品物検品(8B)→L2機械検証→L3美的感覚(ArtiMuse)→L4仲裁(32B 4bit、矛盾時)→L5人間ゲート。S12-C3で「前景の手＝奥の同じ少女の手」の文脈質問を校正し、`role_binding=yes`/`hand_ownership=no`の矛盾を検知（`results/ref_variants_relation_check_S12-C3.json`）。**H3 R2Vにはネガティブプロンプト入力が無い**（positiveのみ・CFGなし）ため、関係性はポジティブな関係記述＋構図（over-the-shoulder等）／参照クロップ／I2V・インペイントで制御する。手順書 `docs/verification/07_3min_silent_film/INSPECTION_METHOD_ja.md`、計画 13.7。
- **Qwen3-VL-32B 4bit（SDNQ uint4）検証（13.6, 2026-12-24）**: `Disty0/Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32`（20.6GB）を `/home/kage/models/Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32` に取得し、`sdnq 0.3.1` を `/home/kage/models/sdnq_pkg` に隔離導入。XPUロード可（温18.6秒/冷55.6秒）、1問1答は **55.9〜132.5秒（中央値83.9秒）**＝eagerのため8Bの約25〜45倍遅い。3カット16問比較で8B一致12/16・4B一致13/16。**最終生成の演技確認向け限定運用**（1カット1〜3フレーム×3〜5問、全候補には使わない）。詳細 `docs/b65/VLM_MODEL_VERIFICATION.md`、比較 `results/qwen32b_sdnq_compare.json`、台帳 `docs/b65/OBSERVATION_MODELS_ja.md`。
- **Stage 1 修正・再生成ループ（2026-12-24、採用可否は保留）**: 検品→修正→再生成→再検品を4ループ実施。**Loop1=v2**（6カットにキャラ正本参照 c01/c02/c10/whale 追加＋衣装/手/クジラ色/脚本ビート明示）で同一シード8Bフラグ **33→12**（ref_composition除く29→6、改善5/6）。**Loop2=v3**（S12-C3/S6-C2/S1-C1/S6-C1を再調整）で **20→17**（ref除く12→9、S6-C1のドラゴン翼は解消、S6-C2 ArtiMuse 41.2→45.2）。**Loop3=v4**（STYLE固定文除去＋少女の頭部/手クロップ参照＋whale主参照化）は8Bフラグ **15→16**（改善0・同等5・退行1）で頭打ちだが、ArtiMuseはS6-C2 **45.2→48.1**・S1-C1 **39.2→40.5**に改善。**Loop4=v5**（S12-C3のみ、over-the-shoulder＋同一人物の黄色袖の腕接続＋小さな子どもの手）で **v5s01が hand_ownership/role_binding/duplicate/script/identity/outfit すべてpass（残りはref_compositionのみ）**、ArtiMuse **48.24→52.21**。残課題: S6-C2の少女の髪型（8B判定のみ、目視は改善）、S1-C1のクジラ（v1維持提案）。良好候補: `S12-C3__v5s01` / `S12-C1__v2s01` / `S1-C2__v2s01` / `S6-C1__v3s01`・`v3s02`、要人間確認 `S12-C3__v5s02`・`S6-C2__v4s02`。**自動ループは停止**。詳細 `qa/REF_VARIANTS_LOOP1_REVIEW.md`、集計 `results/ref_variants_stage1_loop_report.json`、比較シート `$XEPI_ROOT/verify_film/stages/ref_variants_loop/compare/<Cut>_v1_v2_v3(_v4).jpg` と `S12-C3_v1_v2_v3_v4_v5.jpg`。**採用確定・Stage 2移行は人間の了承後**。
- **Stage 1 修正ループ追補（Loop5=v6 不採用 / Loop6=v7、2026-12-24、採用可否は保留）**: **v6** は v5s01 の完成フレームを `arm_ref` として参照に追加したため、3シードすべてが同じ構図をコピーし自由構図が失われた → **無効撤回**（生成済みフレーム/複合画像は参照に使わない）。**v7** は**独立素材のみ**（`prop1_rainbow_drop` + `c01_girl` + `c02_boy` + `c10_dragon` + `girl_small_hands`）＋自由構図＋腕の連続性（肩→肘→手首→小さな手、枠外からの単独進入禁止、少女1人）をプロンプトで明示。3候補すべて `hand_ownership 3/3`・`arm_connection 3/3`・`role_binding 3/3`・`duplicate clean`・`script 3/3`・`outfit 3/3`、残りは `ref_composition`（参考）と部分クロップの `character_identity:girl`（2/3フレーム）。ArtiMuse **v7s01 49.30 / v7s02 50.76 / v7s03 54.49**（v5s01 52.21）。比較シート `S12-C3_v1_v2_v3_v4_v5_v6_v7.jpg` / `S12-C3_v7_candidates.jpg` / `S12-C3_v6_candidates_INVALID.jpg`、集計 `results/ref_variants_stage1_loop_report.json`（loop5/loop6）、詳細 `qa/REF_VARIANTS_LOOP1_REVIEW.md`。**S12-C3はv7候補群を第一候補、v5s01をバックアップとして人間ゲートへ。**
- **Stage 1 全カット検品・修正ループ（v8/v9/v10、2026-12-24、Stage 1 確定）**: 全28カット×3シード=84本を**独立素材のみ＋自由構図**で生成（v8、clean_nonref 22/84）。クリーン0の16カットを修正（否定色語を避けたポジティブ記述・脚本/関係の具体化・S12-C1に独立した手＋しずく素材参照）して48本再生成（v9、clean 3/48）。S12-C1はv2の独立手参照レシピをv3再検証＋追加3シード（v10）。**全カット上位3パターン（28×3=84本）を選定**（`results/ref_variants_stage1_final3_manifest.json` / `results/ref_variants_stage1_final3.json`）。推奨レビュー `qa/STAGE1_ALL_CUTS_LOOP_REVIEW.md`（クリーン/ほぼクリーン: S12-C3 `v8s01`〜`v8s03`、S12-C1 `v2s01`/`v10s01`、S6-C3 `v9s02`、S7-C2 `v9s03`、S12-C2 `v9s01` など。残課題: S1-C1クジラ色、S2反射、S3-C1停止/見上げ、遠景identity、S8-C2手、S11-C2など）。**Stage 1 確定（2026-12-24 人間承認済み）**: 24カットは3パターンすべて、残り4カット（S1-C1/S2-C1/S2-C2/S3-C1）は推奨1のみ承認（承認パターン76本、`results/ref_variants_stage1_approved_manifest.json`）。**Stage 2（2026-12-24 検品完了・人間承認済み）**: 推奨6候補を `$XEPI_ROOT/verify_film/stages/02_pilot/approved/` に確定保存（`S1-C1_8501_s2s02.mp4` / `S2-C1_7502_s2s01.mp4` / `S3-C2_7503_s2s01.mp4` / `S6-C1_8504_s2s02.mp4` / `S12-C1_8505_s2s02.mp4` / `S12-C3_7506_s2s01.mp4`、旧2026-12-23パイロットは `superseded/dec23_old_pilot/` へ退避）。`results/cut_status.json`・`results/stage2_pilot_stage_report.json` 記録。**格子状の乱れはVAE構造由来でワークフロー回避不可、低減は後処理**（`docs/verification/07_3min_silent_film/H3_VAE_GRID_NOTE_ja.md`、計画6.7）。Stage 3以降は未着手。検品の詳細（L1 8B 1問1答 6f×18本=3057秒、L3 ArtiMuse参考、L4 32B単一フレーム6問=594秒、方法の知見）は `qa/STAGE2_PILOT_INSPECTION.md`。
- **Stage 3 Wave 1（2026-12-25 検品・再生成ループ完了、人間承認済み）**: Loop1 15候補（S1-C2/S2-C2/S3-C1/S4-C1/S4-C2 ×3シード）→ 8B+32B仲裁で S3-C1/S4-C1/S4-C2 が要修正 → Loop2（プロンプト修正、`prompts/cuts_s3_v2/`、9候補）で32B再仲裁 4/4 yes（全NG解消）。**確定**: `03_wave1/approved/` に `S1-C2_7601_s3s01` / `S2-C2_7602_s3s01` / `S3-C1_8801_s3v2s02` / `S4-C1_8802_s3v2s02` / `S4-C2_8803_s3v2s02` を保存（`results/stage3_wave1_final_selection.json`・`results/cut_status.json`・`results/stage3_wave1_stage_report.json`）。詳細 `qa/STAGE3_WAVE1_INSPECTION.md`。※ 12/24 23:32 のマシン再起動で S3-C1 s03 が0バイト→削除・再生成で復旧。
- **Stage 4 Wave 2（2026-12-25 検品完了・人間承認済み）**: 8カット×3シード=24候補を生成（24/24 success）。Tier0 24/24 OK・mech 24/24・8B 6f×24本（4,338秒）・ArtiMuse参考・32B単一フレーム 9/9 yes。**人間ゲートで S5-C1 Loop1 がNG**（動画初期にキャラ設定シート c01 がそのまま出る）、他7カットOK → **参照画像の複製検品（ref_replica）を新設**（`prompts/shared/reference_policy.json`、`scripts/check_ref_replica.py`、`docs/verification/07_3min_silent_film/INSPECTION_METHOD_ja.md` 8章。no_replica=キャラ設定シート/頭部・手クロップ、anchor_ok=背景・クジラ・小物。ref_replica はリテイク必須）。S5-C1 Loop2（`stage4_wave2_v2`、後ろ姿で坂を歩く指示）で3候補再生成 → `S5-C1__s4v2s01` が複製ok(g=0.009)・32B yes/yes・Tier0/mech OK → 差し替え版も人間OK。**確定**: `04_wave2/approved/` に8本（`S5-C1_7901_s4v2s01` / `S5-C2_9902_s4s03` / `S6-C2_9903_s4s03` / `S6-C3_7904_s4s01` / `S7-C1_7905_s4s01` / `S7-C2_7906_s4s01` / `S8-C1_7907_s4s01` / `S8-C2_7908_s4s01`）、`results/stage4_wave2_final_selection.json`・`results/cut_status.json`・`results/stage4_wave2_stage_report.json` に記録。詳細 `qa/STAGE4_WAVE2_INSPECTION.md`。Stage 5以降は未着手。
- **Stage 5 Wave 3（2026-12-25 検品・再生成ループ完了、2026-12-26 人間承認済み）**: 9カット（S9-C1/S9-C2/S9-C3/S10-C1/S10-C2/S10-C3/S11-C1/S11-C2/S12-C2）×3シード=27候補（Loop1）を生成（27/27 success）。Tier0 27/27 OK・mech 27/27・ref_replica 0/27・8B 6f×27本（4,587.6秒）・ArtiMuse参考。32B単一フレーム仲裁 10問は **4/10 yes**、後半フレーム再確認で S9-C2/S12-C2 が yes → **Loop2（`stage5_wave3_v2`、4カット×3=12候補）**: S10-C2 は yes/yes（両手を振る・クジラ非表示）、S11-C2 は f4 yes（光の粒が落下）で採用。S9-C3/S11-C1 は未解決 → **Loop3（`stage5_wave3_v3`、2カット×3=6候補、`whale_main` 参照を外して `<Picture N>` 再採番＋「小さく遠いクジラ」明示）**: S9-C3 は yes/yes、S11-C1 は f4 yes で解決。**最終選好（Loop1 5 + Loop2 2 + Loop3 2）**: S9-C1 `s5s01` / S9-C2 `s5s03` / S9-C3 `s5v3s01` / S10-C1 `s5s02` / S10-C2 `s5v2s01` / S10-C3 `s5s01` / S11-C1 `s5v3s01`（人間ゲートで `s5v3s02`→`s5v3s01` に差し替え、32B f4 yes 追加確認）/ S11-C2 `s5v2s01` / S12-C2 `s5s01`（`results/stage5_wave3_final_selection.json`、承認済み）。詳細 `qa/STAGE5_WAVE3_INSPECTION.md`。※ 12/25 14:09・16:39 のカーネルクラッシュ（vmcore）でHDD未マウント・0バイトmp4が出たため、209fの S9-C3 は1候補ごとに H3 を再起動して生成。**確定（2026-12-26 人間承認済み、8カットOK・S11-C1は `s5v3s01` に差し替え）**: `05_wave3/approved/` に9本保存（`S9-C1_8001_s5s01` / `S9-C2_10002_s5s03` / `S9-C3_8003_s5v3s01` / `S10-C1_9004_s5s02` / `S10-C2_8005_s5v2s01` / `S10-C3_8006_s5s01` / `S11-C1_8007_s5v3s01` / `S11-C2_8008_s5v2s01` / `S12-C2_8009_s5s01`）、`results/cut_status.json`・`results/stage5_wave3_stage_report.json` に記録。**Stage 6（最終編集）は未着手。**
- **Stage 6 最終編集（2026-12-26 ベースライン完成・後処理は試作/人間確認待ち）**: 28カット承認版を ffmpeg concat のストリームコピーで連結し、**`film_v1_with_audio.mp4`（76.1MB, 180.133s, 生成音声保持）・`film_v1_silent.mp4`（73.3MB, 180.0837s, 音声なし）** を作成（4322f/28カット順を ffprobe 確認、`results/stage6_ffprobe_report.json`）。$XEPI_ROOT/verify_film/stages/06_final/{with_audio,silent,sheets,reports}/。**カット差し替え可能な編集表**を整備: EDL `results/stage6_edit_manifest.json`、**採用表 `results/stage6_cut_selection_table.md`（#/Cut/タイムコード/frames/採用ファイル/候補ID/seed/Loop/sha256）**、候補プール `results/stage6_swap_candidates.json`、`scripts/assemble_film.py`（`--make-edl` / `--build` / `--swap S9-C3=path` でカット単位の差し替え・再連結、約0.3秒）。**格子・アップスケール試作**（`qa/STAGE6_FINAL_EDIT_REPORT.md` / `qa/STAGE6_POSTPROCESS_TRIALS.md` / `results/stage6_postprocess_trials.json` / `results/stage6_grid_metric_film_trials.json`）: フル尺 p16 y はベースライン 1.119 → `up2down`（2x lanczos→ダウン）1.104（sharp 340→311）・`up2_blur05_down` 1.099（sharp 268）で低減は限定的。`gblur04`/`hqdn3d_light` は逆効果気味、2x 単独（1728×960）は格子増幅（p32 1.30/1.28）。試作フィルム `06_final/trials/film_v1_silent_up2down_trial.mp4` / `film_v1_silent_up2_blur05_down_trial.mp4` / `film_v1_up2x_trial_{silent,with_audio}.mp4`。境界8箇所のスポットチェック `06_final/sheets/stage6_boundaries.png`（問題なし）。**iMovie 用手編集素材一式**: `06_final/imovie_assets/`（本編28本を `01_S1-C1_8501_s2s02.mp4` … `28_…` の連番で格納、`cut_list.csv`、`CUT_SELECTION_TABLE.md`、`alternatives/<Cut>/` に非採用86本、`_reference/` にベースライン無声版と境界シート。生成 `scripts/export_imovie_assets.py`）。**残り: 後処理版の採否（人間確認）と、LFS が使えないためメディアは HDD 保管（sha256 は `results/stage6_final_media.json`）**。詳細 `qa/STAGE6_FINAL_EDIT_REPORT.md`。
- **Stage 7 アップスケール＋格子低減（2026-12-26）**: Real-ESRGAN 系を spandrel+XPU（`scripts/upscale_video.py`、fp16・batch 4）で比較 → **`RealESRGAN_x4plus_anime_6B` が最良**（`x4plus`/`4x-UltraSharp` は sharp 316〜327 vs 601、格子は同等）。3カット試作 `results/stage7_upscale_trials.json`・`qa/STAGE7_UPSCALE_TRIALS.md`、後処理 `results/stage7_upscale_post_tests.json`、FFTノッチ `results/stage7_grid_notch_test.json`。**フル尺を 2x（1728×960、0.26秒/f）と 4x（3456×1920）で出力**: `06_final/upscaled/anime6b_{2x,4x}/film_v1_anime6b_{2x,4x}_{with_audio,silent}.mp4`（2x: silent 285MB / with_audio 288MB、4x: 830/833MB、各 4322f・24fps）。フル尺の格子 p16 x/y: 基準 1.096/1.119 → **2x 1.096/1.086（y −3%）** / 4x 1.184/1.128（4xは微細周期が増える）。**後処理は改善なし〜悪化**（gblur 0.6〜1.2・4x→2x ダウンスケール・FFTコムノッチ）。**確定（2026-12-26 人間承認・クローズ）: アップスケールと格子の除去は今回はこの結果でOK。推奨 2x（1728×960）、4x は最大解像度版、格子の追加対策なし**（`results/stage7_decision.json`）。詳細 `qa/STAGE7_UPSCALE_REPORT.md`・`results/stage7_upscale_final_media.json`。※ フル尺実行時は H3 停止（VRAM）、batch 8 は XPU でハング→batch 4 固定。iMovie 用の 2x 個別クリップ `06_final/imovie_assets_2x/`（`scripts/upscale_assets.py`）。
- **Stage 8 手動カット割り（2026-12-26）**: Mac(iMovie)書き出し `~/デスクトップ/手動カット割り/クジラ2.mp4`（1280×720/23.976fps/3160f/131.798s、黒帯なし）を元クリップ29本（承認28＋`S2-C1__s2s02`）へフレーム照合して解析（`scripts/analyze_manual_edit.py` → `qa/STAGE8_MANUAL_EDIT_ANALYSIS.md`・`results/stage8_manual_edit_analysis.json`、境界シート `06_final/sheets/manual_edit_boundaries.png`）→ **20カット構成**（28→20、**削除8**: S2-C2/S5-C2/S9-C2/S9-C3/S10-C3/S11-C1/S11-C2/S12-C3、**順序変更**、全カット全長でトリムなし、**S2-C1のみ承認外候補 `S2-C1__s2s02`**（seed 8502、desktopとsha一致））。Mac版は再エンコードでスケール/fpsが変わるため使わず、**元クリップから 864×480/24fps で再連結**（EDL `results/stage8_manual_edit_manifest.json` → `06_final/manual_edit/film_v2_manual_{with_audio,silent}.mp4`、3160f/131.667s、56.6/54.6MB）。同ベースラインを **anime_6B で 2x/4x 再アップスケール**（`scripts/upscale_manual_film.sh`）: `06_final/manual_edit/upscaled/anime6b_2x/film_v2_manual_anime6b_2x_{with_audio,silent}.mp4`（1728×960, 225.7/223.5MB）・`.../anime6b_4x/film_v2_manual_anime6b_4x_{with_audio,silent}.mp4`（3456×1920, 650.5/648.4MB）。詳細 `qa/STAGE8_MANUAL_EDIT_REPORT.md`。※ `assemble_film.py` に `--edl` オプション追加（別EDLの連結）。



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
- [`docs/b65/OBSERVATION_MODELS_ja.md`](../../docs/b65/OBSERVATION_MODELS_ja.md) — 観測モデル台帳（VLM・検出器・32B 4bit候補）
- [`docs/b65/VLM_MODEL_VERIFICATION.md`](../../docs/b65/VLM_MODEL_VERIFICATION.md) — VLM検証（Qwen3-VL 4B/8B/32B、ArtiMuse-8B、2層の検品層）
- [`docs/verification/07_3min_silent_film/MULTILAYER_INSPECTION_ja.md`](../../docs/verification/07_3min_silent_film/MULTILAYER_INSPECTION_ja.md) — 多層検品（13.2〜13.5）
- [`docs/verification/05_anime_acting/ANIME_ACTING_PLAN_ja.md`](../../docs/verification/05_anime_acting/ANIME_ACTING_PLAN_ja.md) / [`ANIME_ACTING_RESULTS_ja.md`](../../docs/verification/05_anime_acting/ANIME_ACTING_RESULTS_ja.md)
- [`docs/verification/06_multi_character/MULTI_CHARACTER_PLAN_ja.md`](../../docs/verification/06_multi_character/MULTI_CHARACTER_PLAN_ja.md) / [`MULTI_CHARACTER_RESULTS_ja.md`](../../docs/verification/06_multi_character/MULTI_CHARACTER_RESULTS_ja.md)
- [`docs/verification/01_long_duration/LONG_DURATION_PLAN_ja.md`](../../docs/verification/01_long_duration/LONG_DURATION_PLAN_ja.md) / [`LONG_DURATION_RESULTS_ja.md`](../../docs/verification/01_long_duration/LONG_DURATION_RESULTS_ja.md)
- [`docs/verification/02_expressiveness/EXPRESSIVENESS_RESULTS_ja.md`](../../docs/verification/02_expressiveness/EXPRESSIVENESS_RESULTS_ja.md)
- [`workflows/README.md`](../../workflows/README.md)
- [`/home/kage/ComfyUI/RUNBOOK.md`](/home/kage/ComfyUI/RUNBOOK.md)

## 状態

- 2026-12-21: プロジェクトディレクトリ作成。脚本・場面設計から開始。
