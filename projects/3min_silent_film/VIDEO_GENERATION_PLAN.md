# 3分無声水彩アニメ 動画生成・検証計画

最終更新: 2026-12-22  
対象: `projects/3min_silent_film`

## 1. 目的と基本原則

- 28カットを一度に生成せず、**小さく生成 → 検証 → 必要な分だけ修正 → 次へ進む**ステップ方式で完成を目指す。
- **いちカットごとに「数パターン出力して、その中で一番いいものを選ぶ」**（Stage 1プローブは**別解釈5パターン/カット**を基本）。候補ごとのスコア・シート・採用理由を記録し、最良を採用する。S6-C1は第2ラウンド5パターンのうち **v02_low_angle を採用**（子どもの視線がクジラに向かう筋の忠実さを優先。顔可視は検証上の参考条件）。
- **ステージごとに人間の了承を経て進める。** 自動検証・VLM監査・候補比較シートを提示し、人間が承認するまで次ステージへ進まない。
- 長い動画をVLMに丸ごと見せない。**6フレーム程度のカットシート＋専用参照シート**で検品し、VLM検証を短時間・低コストにする。
- **最初の生成段階（Stage 1）で、全28カットを0.5〜1秒の短尺プローブとして生成し、各カットの専用アセットに準拠しているか検品する。** 全カット合格後に本生成（124f/209f）へ進む。
- 各カットの生成時は、そのカット専用の参照画像（`cuts/<Cut>/ref_01.png`、必要に応じて `ref_02.png`）を**緩めの参照ヒント**としてR2Vで使用する。参照画像をそのまま再現せず、構図・ポーズ・描画はプロンプト/脚本を優先してルーズな水彩で再解釈する（2026-12-23改訂: 参照がやや強すぎたため）。共通の `backgrounds/`・`characters/`・`props/` は他カットの場面・人物が混入するため**弱い補助扱い**とし、原則として画像参照に使わない（しずく小物のみ低優先度で使用）。
- 成功したカットのプロンプト表現は共通部品へ昇格し、以降のカットで再利用する。やみくもに毎回書き直さない。
- 検証用画像は `qa/.gitignore` で除外し、**コミットしない**。最終動画は Git LFS で別コミット管理する。
- カットごとに、プロンプト・参照spec・condキャッシュ・GUI/APIワークフロー・seed・検証結果を保存し、再現可能にする。

## 2. 現状と前提

- **ComfyUI運用（2026-12-23追記）: H3 ComfyUI（:8189）は原則起動したままにする。** 毎回停止しない。再起動はモデル切替（TE↔DiT）やGPUエラー等の必要な時だけ行う。VLM監査もH3を落とさず実行を試み、VRAM不足時のみ停止する。
- **水彩スタイル参考（2026-12-23追記）: `anime_p1_c01_girl__st_water` / `c02_boy__st_water` に加え、`anime_p2_e2_c02_boy__st_water_00001_.mp4` も参考にする。** 背景はほぼ白紙に淡い色だまり、人物の縁も柔らかく溶かし、さらにボカした水彩を目指す。

- 脚本・場面設計・ショットリスト: 完了（`screenplay/`、`scene_design/`、`storyboard/SHOT_LIST.md`、28カット / 4322f / 180.083s）
- 参照アセット: `assets/` に以下を格納済み
  - `assets/cuts/<Cut>/ref_01.png`（28カット）
  - 追加参照 `ref_02.png`（15カット）
  - `assets/characters/`（少女・少年・ドラゴン・クジラ、設定正本）
  - `assets/backgrounds/`（BG1〜BG3）、`assets/props/`（PROP1）。`assets/style/style_ref_water.png` は赤コートの女性が混入したため削除済み
  - 監査・参照バンドル: `results/cut_assets_manifest.json`、`results/cut_ref_bundles.json`、`qa/CUT_ASSET_REVIEW.md`、`qa/CHARACTER_AUDIT.md`
- 動画生成用のスクリプト・プロンプト・ワークフローは、ロールバック後の現在は未整備。**Stage 0で再構築する。**
- 既存の旧v2最終動画は比較用のベースラインとして扱い、新計画の出力は別ディレクトリ・別バージョンで管理する。
- Git LFS: `.gitattributes` と `qa/.gitignore` を設定済み。既存参照画像は通常Git、今後の画像・動画はLFS。公開フォーク制限で動画LFSプッシュは別途整理が必要。

## 3. 全体ステップとゲート

**各Stageは自動検証・VLM監査・候補比較シートを揃えたうえで人間の了承を得てから次Stageへ進む。** 生成・検証は自動で進めてよいが、Stage間の移行は人間承認を必須とする。

| Stage | 内容 | 生成 | 主な成果物 | 次へ進む条件（ゲート） |
|---|---|---|---|---|
| **Stage 0** | 計画・共通プロンプト・参照シート・検証ツール・カット別ワークフロー基盤の構築 | なし | 共通プロンプト部品、検証スクリプト、カット別参照シート、R2Vワークフローひな形、`cut_status.json` | 静的検証OK、参照不足0、検証プロンプト確定、22fプローブ実行可否の確認 |
| **Stage 1** | **全28カットのカット参照準拠プローブ**（0.5〜1秒、各カット数パターン→最良を選択、採用可否保留） | 22f（0.917秒）を第一候補 × 3シード | `film_probe_cand/` の候補、候補比較シート、選択レポート、`film_probe/` の採用28本、VLMプローブ監査、プローブ用ワークフロー | 28/28がアセット準拠ゲート通過＋**人間の了承**。システム的な不整合がある場合はStage 0へ戻る |
| **Stage 2** | 本生成パイロット（代表6カット、各カット数候補→最良を選択） | 124f/209f | パイロット動画、6フレームシート＋参照シート、VLM厳格監査、本生成用プロンプト/参照ルール確定 | 6/6が本生成ゲート通過＋**人間の了承**、VLM閾値・生成時間・プロンプト共通部品を確定 |
| **Stage 3** | Wave 1（Scene 1–4の残り5カット） | 124f/209f | Wave 1動画・監査・採用版 | 5/5合格、パイロットとの境界・キャラ連続性OK |
| **Stage 4** | Wave 2（Scene 5–8の8カット） | 124f/209f | Wave 2動画・監査・採用版 | 8/8合格、ドラゴン/クジラの連続性OK |
| **Stage 5** | Wave 3（Scene 9–12の残り9カット） | 124f/209f | Wave 3動画・監査・採用版 | 9/9合格、S12-C1/C3との連続性OK |
| **Stage 6** | 最終編集・最終検証 | 連結のみ | 音声付き・無声の最終動画、ffprobeレポート、LFSメディア | 全28カット合格、4322f / 約180秒、最終スポットチェックOK |

> 進捗メモ（2026-12-23）: **Stage 1に戻って再実施中（採用可否は保留）**。カット参照画像の構図が活かされていない問題を確認し、**R2V（Ref2VA+Turbo4step）で `assets/cuts` の ref_01/ref_02 を主構図参照**とする方式へ再切替。水彩の風合いはプロンプト（白紙余白・淡いにじみ・輪郭溶解・低彩度）で維持。全28カット×3シード（84本）を生成し、Tier0 84/84 OK、VLM監査84/84 pass、選好28/28 pass。**修正ループ: S2-C2/S5-C1/S6-C3/S11-C2のwhale欠落をプロンプト修正→cond再エンコード→12候補再生成→再監査し、12本すべてpass**（比較シート `stages/ref_variants/compare/`、提案 `stages/ref_variants/proposed/`、レビュー `qa/REF_VARIANTS_REVIEW.md`）。S6-C1は `S6-C1__v02_low_angle` が有力候補だが保留。**人間の了承後に確定・Stage 2へ**。H3 ComfyUIは原則起動したまま（再起動はTE↔DiT切替・GPUエラー時のみ）。
> 進捗メモ（2026-12-24）: **Stage 1の範囲内で「検品→修正→再生成→再検品」を2ループ実施（採用可否は保留継続）**。Loop1=v2（6カットにキャラ正本参照追加）で同一シード8Bフラグ33→12（ref除く29→6）、Loop2=v3（4カット再調整）で20→17（ref除く12→9）。良好候補 S12-C1__v2s01 / S1-C2__v2s01 / S6-C1__v3s01・v3s02、残課題 S12-C3の手・S6-C2の髪型・S1-C1のクジラ色。詳細 `qa/REF_VARIANTS_LOOP1_REVIEW.md`、集計 `results/ref_variants_stage1_loop_report.json`。
> 進捗メモ（2026-12-24 Loop3=v4）: 残課題3カットにクロップ参照追加・STYLE矛盾修正・whale主参照化を実施。同一シード8Bフラグは15→16（改善0）で**頭打ち**。ArtiMuseはS6-C2 45.2→48.1、S1-C1 39.2→40.5に改善。S12-C3の手は未解消、S1-C1はv1維持提案。**自動ループは停止し、人間確認へ**。
> 進捗メモ（2026-12-24 Loop4=v5、S12-C3）: over-the-shoulder構図＋同一人物の腕接続＋小さな子どもの手を明示。同一シード8Bフラグ5→3、**v5s01はhand_ownership/role_binding/duplicate/script/identity/outfitすべてpass（残りref_compositionのみ）**、ArtiMuse 48.24→52.21。文脈問題解消を確認。
> 進捗メモ（2026-12-24 Loop5=v6 不採用 / Loop6=v7）: v6はv5s01完成フレームを `arm_ref` に追加したが、**複合フレーム参照のため3シードすべてが同じ構図をコピー**し自由構図が失われた → **無効撤回**（生成済みフレーム/複合画像を参照に使わない原則を再確認）。v7は**独立素材のみ**（prop1 + c01/c02/c10 + girl_small_hands）＋自由構図＋腕の連続性をプロンプトで幾何学的に明示。3/3生成、全候補で `hand_ownership 3/3`・`arm_connection 3/3`・`role_binding 3/3`・`duplicate clean`・`script 3/3`・`outfit 3/3`、残りは `ref_composition`（参考）と部分クロップの `character_identity:girl`（2/3フレーム）。ArtiMuse **v7s01 49.30 / v7s02 50.76 / v7s03 54.49**（v5s01 52.21）。比較シート `S12-C3_v1_v2_v3_v4_v5_v6_v7.jpg` / `S12-C3_v7_candidates.jpg`、無効v6 `S12-C3_v6_candidates_INVALID.jpg`。**採用可否は保留（v7候補群＋v5s01を人間ゲートへ）**。
> 進捗メモ（2026-12-24 Loop7=v8 / Loop8=v9 / Loop9=v10 全カット3パターン）: **v8**=全28カット×3シード=84本を独立素材のみ＋自由構図で生成・検品（8B v3＋mech＋ArtiMuse、clean_nonref 22/84）。**v9**=クリーン0の16カットを修正（否定色語廃止、脚本/関係/構図の具体化、S12-C1に独立手＋しずく参照）→48本（clean 3/48: S6-C3 v9s02、S7-C2 v9s03、S12-C2 v9s01）。**v10**=S12-C1をv2独立手参照レシピでv3再検証＋追加3シード（v2s01 clean、v10s01は少女identityのみ・ArtiMuse 59.0）。**全カット上位3パターン84本を選定**（`results/ref_variants_stage1_final3_manifest.json`）。レビュー `qa/STAGE1_ALL_CUTS_LOOP_REVIEW.md`、集計 `results/ref_variants_stage1_loop_report.json`（loop7〜9）。残課題: S1-C1クジラ色/跳躍、S2-C1/C2反射解釈、S3-C1停止見上げ、S4-C2/S9-C3/S10-C3遠景identity、S8-C2手、S11-C2遠景クジラ＋粒。**Stage 1 確定（2026-12-24 人間承認済み）**: 24カットは3パターンすべて、残り4カット（S1-C1/S2-C1/S2-C2/S3-C1）は推奨1のみ承認（承認パターン76本、`results/ref_variants_stage1_approved_manifest.json`）。**Stage 2は未着手**。
> 進捗メモ（2026-12-24 Stage 2 生成・検品）: **Stage 2 パイロット6カット×3シード=18本の生成完了**（全success、124f≒142〜156s/209f≒244〜461s、`results/stage2_pilot_generate_results.jsonl`）。検品は Tier0 18/18 OK・L2 mech 18/18（`composition_low` 3件のみ）・L1 Qwen3-VL-8B 1問1答 6フレーム×18本（3057秒）・L3 ArtiMuse（参考）・ランキング/比較シート6枚・人間ゲートシート6枚・L4 32B（モンタージュ→**単一フレームに修正して再実行**、6問594秒）まで完了。推奨候補: S1-C1 `s2s02` / S2-C1 `s2s01` / S3-C2 `s2s01` / S6-C1 `s2s02` / S12-C1 `s2s02` / S12-C3 `s2s01`（`results/stage2_pilot_selection.json`、承認前）。**方法の知見**: 8Bフレーム1問1答は「そのフレームに写っていない」ことによる欠落アーティファクトが多く（S3-C2は23フラグ中19）、`script_fidelity` は1フレームでは判定不能のためカット単位にすべき。32B は 6フレームモンタージュだとタイル#1のみ見る傾向があるため**原寸単一フレーム×少数問**に限定（`results/stage2_pilot_arbitration_32b_frames.json`）。S12-C1 はしずく生成のタイミングが遅い（f1で手のひらが空）・手のサイズは8B=大人/32B=子どもで不一致（要目視）。詳細 `qa/STAGE2_PILOT_INSPECTION.md`。**Stage 2 確定（2026-12-24 人間承認済み）**: 推奨6候補を `$XEPI_ROOT/verify_film/stages/02_pilot/approved/` に保存（旧2026-12-23パイロットは `02_pilot/superseded/dec23_old_pilot/` へ退避）、`results/cut_status.json` と `results/stage2_pilot_stage_report.json` に記録。**Stage 3以降は未着手**。格子状アーティファクトの調査は `docs/verification/07_3min_silent_film/H3_VAE_GRID_NOTE_ja.md`（VAE構造由来、**ワークフロー回避不可・後処理で低減**、下記 6.7）。
> 進捗メモ（2026-12-25 Stage 3 Wave 1）: **Wave 1（S1-C2/S2-C2/S3-C1/S4-C1/S4-C2）の本生成→検品→再生成ループ完了、2026-12-25 人間承認済み**。Loop1（15候補）は Tier0 15/15・mech 15/15・8B 6f×15本（1763秒）・ArtiMuse・32B単一フレーム10問（924秒）。32Bで S3-C1（空を見上げない）/S4-C1（クジラが頭上に無い・円盤状）/S4-C2（子どもが水に立つ）の3カットがNG → Loop2でプロンプト修正（`scripts/build_stage3_wave1_v2.py`、cond `s3w1v2_*`）し9候補再生成 → Tier0/mech全OK、8B 6f×9本、32B再仲裁 **4/4 yes**（全NG解消）。最終選好: S1-C2 `s3s01` / S2-C2 `s3s01` / S3-C1 `s3v2s02` / S4-C1 `s3v2s02` / S4-C2 `s3v2s02`（`results/stage3_wave1_final_selection.json`）。詳細 `qa/STAGE3_WAVE1_INSPECTION.md`。人間ゲート: `$XEPI_ROOT/verify_film/stages/stage3_wave1_final/human_review/`（5枚）。**Stage 3 Wave 1 確定（2026-12-25 人間承認済み）**: `03_wave1/approved/` に保存（`S1-C2_7601_s3s01` / `S2-C2_7602_s3s01` / `S3-C1_8801_s3v2s02` / `S4-C1_8802_s3v2s02` / `S4-C2_8803_s3v2s02`）、`results/cut_status.json`・`results/stage3_wave1_stage_report.json` に記録。※ 2026-12-24 23:32 にマシン再起動があり S3-C1 s03 を0バイト削除→再生成で復旧。
> 進捗メモ（2026-12-25 Stage 4 Wave 2）: **Wave 2（S5-C1/S5-C2/S6-C2/S6-C3/S7-C1/S7-C2/S8-C1/S8-C2）の生成・検品完了（人間承認待ち）**。Loop1 24候補（124f×7＋209f×1×3シード）: 生成24/24、Tier0 24/24 OK、mech 24/24 フラグなし、8B 6f×24本（4,338秒）、ArtiMuse参考、32B単一フレーム仲裁 **9/9 yes**（再生成ループ不要）。最終選好 `results/stage4_wave2_final_selection.json`（S5-C1 `s4s01` / S5-C2 `s4s03` / S6-C2 `s4s03` / S6-C3 `s4s01` / S7-C1 `s4s01` / S7-C2 `s4s01` / S8-C1 `s4s01` / S8-C2 `s4s01`）。詳細 `qa/STAGE4_WAVE2_INSPECTION.md`。人間ゲート: `$XEPI_ROOT/verify_film/stages/stage4_wave2_final/human_review/`（8枚）。承認後に `04_wave2/approved/` へ。
> 進捗メモ（2026-12-25 Stage 4 S5-C1リテイク）: 人間ゲートで **S5-C1 Loop1 がNG（動画初期にキャラ設定シート c01 の姿＝正面立ち・手を胸の前で組む・白紙背景がそのまま出る）**、他7カットはOK。**参照画像の複製検品（ref_replica）を新設**: `prompts/shared/reference_policy.json`（no_replica=キャラ設定シート/頭部・手クロップ、anchor_ok=背景・クジラ・小物）、検出 `scripts/check_ref_replica.py`（結果 `results/<stage>_ref_replica.json`、`select_stage2_candidates.py` がハードフラグとして読込）、**ref_replica は他項目合格でも不合格（リテイク必須）**。手順は `docs/verification/07_3min_silent_film/INSPECTION_METHOD_ja.md` 8章。Stage 4 Wave 2 の24候補では S5-C1 の3候補のみ検出（g=0.54/0.90/0.71）、他21候補・Stage 2/3 は検出0。**S5-C1 Loop2（`stage4_wave2_v2`、`prompts/cuts_s4_v2/`、後ろ姿で坂を歩く・設定シート複製禁止）3候補**: Tier0/mech 全OK、複製チェック s4v2s01=ok(g=0.009)/s4v2s03=ok/s4v2s02=FLAG(g=0.51)、8B 6f×3、ArtiMuse 参考、**32B単一フレーム 2問 yes/yes**。最終選好を `S5-C1__s4v2s01` に差し替え（`results/stage4_wave2_final_selection.json`）。**Stage 4 Wave 2 確定（2026-12-25 人間承認済み、S5-C1差し替え版OK）**: `04_wave2/approved/` に8本を保存（`S5-C1_7901_s4v2s01` / `S5-C2_9902_s4s03` / `S6-C2_9903_s4s03` / `S6-C3_7904_s4s01` / `S7-C1_7905_s4s01` / `S7-C2_7906_s4s01` / `S8-C1_7907_s4s01` / `S8-C2_7908_s4s01`）、`results/cut_status.json`・`results/stage4_wave2_stage_report.json` に記録。**Stage 5以降は未着手**。
> 進捗メモ（2026-12-25 Stage 5 Wave 3、2026-12-26 承認）: **Wave 3（S9-C1/S9-C2/S9-C3/S10-C1/S10-C2/S10-C3/S11-C1/S11-C2/S12-C2）の生成・検品・再生成ループ完了、2026-12-26 人間承認済み**（8カットOK、S11-C1 のみ `s5v3s02`→`s5v3s01` に差し替え）。Loop1 27候補: 生成27/27、Tier0 27/27 OK、mech 27/27 フラグなし、ref_replica 0/27、8B 6f×27本（4,587.6秒）、ArtiMuse参考、32B単一フレーム仲裁10問は4/10 yes＋後半再確認で S9-C2/S12-C2 yes。**Loop2（`stage5_wave3_v2`、S9-C3/S10-C2/S11-C1/S11-C2 ×3=12候補）**: S10-C2 `s5v2s01` yes/yes（両手を振る＋クジラなし）、S11-C2 `s5v2s01` f4 yes（光の粒）→ 採用。**Loop3（`stage5_wave3_v3`、S9-C3/S11-C1 ×3=6候補、`whale_main` 参照を外して `<Picture N>` 再採番＋TINY遠景クジラ・ポーズ明示）**: S9-C3 `s5v3s01` yes/yes、S11-C1 `s5v3s02` f4 yes → 採用。**最終選好（Loop1 5 + Loop2 2 + Loop3 2）**: S9-C1 `s5s01` / S9-C2 `s5s03` / S9-C3 `s5v3s01` / S10-C1 `s5s02` / S10-C2 `s5v2s01` / S10-C3 `s5s01` / S11-C1 `s5v3s01`（人間ゲート差し替え、32B f4 yes 追加確認 `results/stage5_wave3_v3_arbitration_32b_frames_s11c1s01.json`）/ S11-C2 `s5v2s01` / S12-C2 `s5s01`（`results/stage5_wave3_final_selection.json`）。人間ゲート: `$XEPI_ROOT/verify_film/stages/stage5_wave3_final/human_review/`（9枚）、比較 `.../compare/`（9枚）。詳細 `qa/STAGE5_WAVE3_INSPECTION.md`。※ 12/25 14:09・16:39 のカーネルクラッシュ（`/var/crash/202612251408`, `202612251638`）でHDD未マウント・0バイトmp4が発生→削除・再生成。209fの S9-C3 は1候補ごとに H3 再起動で3/3完走。**確定（2026-12-26 人間承認済み）**: `05_wave3/approved/` に9本保存（`scripts/approve_stage5_wave3.py` 実行済み。`S9-C1_8001_s5s01` / `S9-C2_10002_s5s03` / `S9-C3_8003_s5v3s01` / `S10-C1_9004_s5s02` / `S10-C2_8005_s5v2s01` / `S10-C3_8006_s5s01` / `S11-C1_8007_s5v3s01` / `S11-C2_8008_s5v2s01` / `S12-C2_8009_s5s01`）、`results/cut_status.json`・`results/stage5_wave3_stage_report.json` 記録。**Stage 6（最終編集）は未着手**。
> 進捗メモ（2026-12-26 Stage 6 最終編集）: **28カット承認版を連結してベースライン完成（4322f / 180.0833s / 864×480 / 24fps）**。`$XEPI_ROOT/verify_film/stages/06_final/with_audio/film_v1_with_audio.mp4`（生成音声保持, 180.133s, 76.1MB）と `silent/film_v1_silent.mp4`（音声なし, 180.0837s, 73.3MB）を ffmpeg concat ストリームコピーで作成（`scripts/assemble_film.py`、`results/stage6_ffprobe_report.json`）。**差し替え可能な編集表**: EDL `results/stage6_edit_manifest.json`、採用表 `results/stage6_cut_selection_table.md`（#/Cut/シーン/タイムコード/frames/採用approvedファイル/候補ID/seed/Loop/ステージ/sha256）、候補プール `results/stage6_swap_candidates.json`。カット差し替えは `python3 scripts/assemble_film.py --swap <Cut>=<mp4絶対パス> --make-edl` → `--build`。**後処理トライアル**: `scripts/grid_metric.py`（16px格子の境界超過率, ストリーミング計測）と `scripts/postprocess_trials.py`（S12-C3/S9-C3/S1-C1 で orig/gblur04/hqdn3d_light/up2down/up2down_gblur02/up2_blur05_down/up2_blur08_down/up2 を比較）。フル尺 p16 x/y med: baseline 1.096/1.119 → up2down 1.102/1.104（sharp 340→311）・up2_blur05_down 1.096/1.099（sharp 340→268）で**低減は限定的**。`gblur04`/`hqdn3d_light` は p16 が微増、2x 単独（1728×960）は格子増幅（p32 1.30/1.28）で sharp 42。試作フィルム `06_final/trials/film_v1_silent_up2down_trial.mp4` / `film_v1_silent_up2_blur05_down_trial.mp4` / `film_v1_up2x_trial_{silent,with_audio}.mp4`、クロップ比較 `06_final/sheets/trial_<Cut>_crops.png`、境界スポットチェック `06_final/sheets/stage6_boundaries.png`（8境界, 問題なし）。詳細 `qa/STAGE6_FINAL_EDIT_REPORT.md`・`qa/STAGE6_POSTPROCESS_TRIALS.md`、メディア一覧 `results/stage6_final_media.json`。**残り: 後処理版の採否（人間確認）**。メディアは LFS 不可のため HDD 保管（sha256 で参照）。**iMovie用素材一式**: `06_final/imovie_assets/`（本編28本を連番 `01_S1-C1_8501_s2s02.mp4`…`28_…`、`cut_list.csv`、`CUT_SELECTION_TABLE.md`、`alternatives/<Cut>/` 非採用86本、`_reference/` ベースライン＆境界シート。`scripts/export_imovie_assets.py`）。※ 12/26 05:39 の再起動は格子指標の全フレーム一括ロード（1728×960×4322f≒29GB）による OOM が原因と推定 → フレームストリーミングに修正して再計測済み。
> 進捗メモ（2026-12-26 Stage 7 アップスケール＋格子低減）: **Real-ESRGAN anime_6B（spandrel + XPU, fp16, batch 4）でフル尺 2x/4x を出力**。モデル比較（S12-C3/S9-C3/S1-C1、`scripts/upscale_video.py` / `upscale_trials.py` → `results/stage7_upscale_trials.json`・`qa/STAGE7_UPSCALE_TRIALS.md`）: **anime_6B が最良**（2x sharp 601/558/899 vs x4plus 316/–/–、UltraSharp 327/282/704、格子は同等）。後処理テスト（`stage7_upscale_post_tests.json`）: gblur 0.6〜1.2・4x→2x ダウン・4xブラーはいずれも p16/p32 改善なし（sharp 減のみ）。FFTコムノッチ（`stage7_grid_notch_test.json`）は p16 1.10→1.27/p32 1.14→1.38 に悪化（リンギング）で不採用。**フル尺出力** `06_final/upscaled/anime6b_2x/film_v1_anime6b_2x_{with_audio,silent}.mp4`（1728×960, 288/285MB, 4322f）と `.../anime6b_4x/..._4x_{with_audio,silent}.mp4`（3456×1920, 833/830MB, 4322f）; フル尺格子 p16 x/y は基準 1.096/1.119 → 2x **1.096/1.086**（y −3%）/ 4x 1.184/1.128（4x は微細周期増）。推奨 2x・4x は最大解像度版。詳細 `qa/STAGE7_UPSCALE_REPORT.md`・`results/stage7_upscale_final_media.json`。**iMovie用 2x 個別クリップ** `06_final/imovie_assets_2x/`（`scripts/upscale_assets.py`）。※ フル尺実行時は H3 停止（VRAM）、batch 8 は XPU ハング→batch 4 固定、fp16 で 0.85→0.35 秒/f。**確定（2026-12-26 人間承認・クローズ）: アップスケールと格子の除去は今回はこの結果でOK**（採用: 2x 推奨・4x は最大解像度版・格子の追加対策なし。`results/stage7_decision.json`）。**次の入力待ち**: Mac(iMovie) のカット割り変更 → EDL 更新 → `assemble_film.py --build` → 必要に応じ `upscale_full_film.sh` / `upscale_assets.py` で再アップスケール。
> 進捗メモ（2026-12-26 Stage 8 手動カット割り）: Mac(iMovie)書き出し `~/デスクトップ/手動カット割り/クジラ2.mp4`（1280×720/23.976fps/3160f/131.798s）を解析（`scripts/analyze_manual_edit.py` → `qa/STAGE8_MANUAL_EDIT_ANALYSIS.md`）。**20カット（28→20、削除8: S2-C2/S5-C2/S9-C2/S9-C3/S10-C3/S11-C1/S11-C2/S12-C3、順序変更、全長、S2-C1は承認外候補 `S2-C1__s2s02`）**。Mac版は再エンコードでスケール/fpsが変わるため、**元クリップから再構成**: EDL `results/stage8_manual_edit_manifest.json` → `06_final/manual_edit/film_v2_manual_{with_audio,silent}.mp4`（864×480/24fps, 3160f, 131.667s, 56.6/54.6MB）→ anime_6B で 2x/4x 再アップスケール `06_final/manual_edit/upscaled/anime6b_{2x,4x}/film_v2_manual_anime6b_{2x,4x}_{with_audio,silent}.mp4`（2x 1728×960 225.7/223.5MB、4x 3456×1920 650.5/648.4MB、`scripts/upscale_manual_film.sh`）。詳細 `qa/STAGE8_MANUAL_EDIT_REPORT.md`。※ `assemble_film.py` に `--edl` 追加。**これにて完成（2026-12-26 人間承認、`results/stage8_decision.json`）**。**正式タイトルは「クジラを追って」、2026-12-26 に YouTube へ公開済み**（https://youtu.be/5eAICEwfy-0 、制作時の仮題は「空飛ぶクジラ（仮）」）。



## 4. Stage 0: 生成前の基盤固定

動画を1本も生成する前に、以下の「ものさし」と「共通部品」を確定する。

### 4.1 共通プロンプトライブラリ

- `prompts/shared/` に共通部品を置く（予定）:
  - `style_water.txt`: 水彩の紙目・白い紙の余白・にじみ・淡い色調・禁止表現（実写/3D/セル着色）。2026-12-22に「ルーズな水彩・白背景の breathing room・ウェットな色だまり」を許容する方向へ改訂
  - `characters.json`: 少女・少年・ドラゴン・クジラの正本設定
  - `sound.txt`: 夏の環境音、台詞なし
  - `motion_secondary.txt`: 風・髪・リボン・衣服・呼吸・まばたき・波紋・雲の副次運動
  - `camera.txt`: 固定 / パン / ティルト / プッシュイン / 追走 の定型句
- カット本文は「アクション＋カメラ＋情感＋カット固有の注釈」だけを持ち、共通部品を合成してプロンプトを作る。
- 成功カットから得られた有効な表現は、共通部品またはアクション類型テンプレートへ昇格する。
- すべてのプロンプトに `prompt_version` / `template_id` を付与し、監査キャッシュのキーに含める。

### 4.2 カット別参照セット

各カットについて、以下の役割で参照を選定し、`prompts/cuts/<Cut>.spec.json` に固定する。

1. `cuts/<Cut>/ref_01.png`: **緩めの参照（light/loose）**。キャラクター・淡い夏のパレット・設定・水彩の雰囲気のヒント。構図・ポーズ・描画はコピーしない
2. `cuts/<Cut>/ref_02.png`: **緩めの補助参照（light）**（存在する場合）。ポーズ・ジェスチャー・アクションのヒントのみ
3. 小物（PROP1）: **弱い補助**（しずく系カットのみ、低優先度の形状・屈折ヒント）

- 共通の `backgrounds/`・`characters/`・`props/` は、別カットの場面・人物が紛れ込むため原則として画像参照に使わない（使う場合もプロンプトで weak と明示）。キャラクターはテキスト定義＋カット専用参照で統一する。
- 1カットあたり最大3〜4枚に絞り、プロンプト内で `<Picture N>` の強弱（loose cut hint / loose secondary hint / weak prop hint）を明示する。**参照画像を再現対象にしない**（参照に寄りすぎて同じ絵になるのを避ける）。
- 参照画像の実ファイルを `$XEPI_ROOT/ComfyUI/input/film_r2v/` へ同期する（シンボリックリンクは LoadImage に拒否されるため実ファイルコピー）。
- 参照ボードは cut main/extra（＋必要な小物のみ）で生成し、生成前に「参照と脚本の意図が矛盾していないか」を確認する。
- 注: 旧Stage 1プローブ28本（style anchor＋共通キャラ/背景込み）は `verify_film/superseded/probe_v1_oldstyle/` と `results/oldstyle_probe/` に退避済み。現行Stage 1は本改訂方針で再プローブする。

### 4.3 自動検証ツール（Stage 0で実装）

- `scripts/build_video_prompts.py`: 共通部品＋カット本文＋プローブ用プロンプト生成
- `scripts/make_r2v_workflows.py`: カット別GUI/API R2Vワークフロー生成＋H3ミラー
- `scripts/encode_r2v_cond.py`: カット別条件付けキャッシュ生成（プローブ用・本生成用）
- `scripts/generate_cuts.py`: Stage/ウェーブ単位の生成（`--only`, `--force`, 既存SKIP）
- `scripts/extract_audit_sheets.py`: 3/6フレームシート＋参照シート生成
- `scripts/verify_metrics.py`: ffprobe・フレーム差分・静止率・スタイル統計
- `scripts/vlm_audit.py`: Qwen3-VL-4B-Instruct 厳格JSON監査＋キャッシュ
- `scripts/report_cut_status.py`: `results/cut_status.json` 更新・ゲート判定
- `scripts/assemble_film.py`: 最終連結（音声付き・無声）

### 4.4 検証キャッシュ

- 監査結果は `results/audit_cache/<video_sha256>__<rubric_version>.json` に保存し、同じ動画・同じ基準ならVLMを再実行しない。
- プロンプト・参照・cond・seedのいずれかが変わったカットだけ再検証する。
- VLMモデルは監査セッションごとに1回ロードし、複数カットを連続処理する。

### 4.5 Stage 0 ゲート

- 参照バンドル28/28が解決可能、参照不足0
- 検証スクリプトのドライラン成功
- 22fプローブの技術確認（次節）が完了
- 共通プロンプト部品と検証rubricが文書化されている

## 5. Stage 1: 全28カットの0.5〜1秒アセット準拠プローブ

**目的: 本生成の前に、各カットの専用参照アセットが動画内で正しく再現されるかを最小コストで確認する。**
Stage 1は「演技・動き・脚本全体の検証」ではなく、**スタイル・キャラクター・背景・小物・構図のアセット準拠検品**を主目的とする。

### 5.1 フレーム数と実行方式

- H3のフレームグリッドは **17k+5 @24fps**。
- 第一候補: **22 frames = 0.917秒**（0.5〜1秒の要件に合致）
- Stage 0で **1カットだけ22fのR2V生成を事前テスト**し、次を確認する:
  - 生成成功、864×480、22f、H3の出力として破綻がない
  - R2Vの条件付けキャッシュ（22f用）が作成・読込できる
  - 1本あたりの生成時間が実用範囲（目安: 数十秒〜1分程度）
- 22fが技術的に不安定/非対応の場合:
  - 第一フォールバック: **39f = 1.625秒**（17k+5グリッド、1秒超の例外）
  - それでも不安定な場合はStage 1を止め、方式を再検討する（黙って124f本生成へ進まない）
- プローブでは音声は検品対象外。生成音声は素材として保持し、無声版を最終使用する。

### 5.2 プローブ用プロンプトと参照

- **2026-12-23再切替: Stage 1は R2V（Ref2VA + Turbo4step）で `assets/cuts/<Cut>/ref_01.png`（＋`ref_02.png`）を主構図・モチーフ参照として使用する。** pi-H3 プロンプトのみは水彩の風合いは良かったが、カット参照画像の構図が活かされない問題があったため、R2V参照ベースに戻した。水彩の風合いはプロンプト（白紙余白・淡いにじみ・輪郭溶解・低彩度）で維持する。S1-C1テストで参照の斜め跳躍・町並み・虹・水たまりの構図が再現されることを確認済み。
- カット参照は `prompts/ref_variants/<Cut>.spec.json` に固定し、condは `$XEPI_ROOT/cond_r2v/refvar_<Cut>.pt`（28本）。
- Stage 1のプロンプトは脚本のアクション＋カメラ（`scripts/cut_scene_specs.py`）＋水彩スタイルで構成する。
- pi-H3プロンプトのみの候補は `verify_film/stages/variant_all/` に参考として保持（採用候補はR2V版）。旧R2V緩め参照候補は `verify_film/superseded/probe_r2v_candidates/` に退避済み。
- プローブ用プロンプトは、共通部品（スタイル・キャラ・サウンド・副次運動）＋そのカットの代表的なアセット配置（誰が・どこに・何を持って見えるか）で構成する。
  - 例: S1-C1なら「水たまり・空・虹色のクジラ」が0.9秒内に読めること
  - S6-C1なら「少女・少年・ドラゴン・クジラ＋岩場」が読めること
  - S12-C1なら「少女の手のひら・虹色のしずく・少年・ドラゴン」が読めること
- 本生成の長いアクションを0.9秒に押し込む必要はない。**アセットの見え方の確認用に、カットの代表的な一瞬を切り出す**。
- プローブ用のcondキャッシュとGUI/APIワークフローもカットごとに保存する:
  - 正本GUI: `workflows/07_3min_silent_film/probe/cuts/<Cut>.json`
  - 正本API: `workflows/07_3min_silent_film/probe/api/<Cut>.json`
  - H3 GUIミラー: `$XEPI_ROOT/ComfyUI/user/default/workflows/07_3min_silent_film/probe/cuts/<Cut>.json`（同一相対パス）
  - 合格・失敗・再試行の状態はJSONのMarkdownNoteと `results/cut_status.json` に記録

### 5.3 プローブ検証（軽量VLM）

- 22f（または39f）から **3〜4フレーム**（先頭・中間・末尾、必要なら1/4点）を抽出し、専用参照シートと並べた1枚のコンタクトシートを作る。
- Qwen3-VL-4B-Instruct に「動画フレーム＋参照シート」を入力し、以下のJSONを返させる:
  - `style_match`: 水彩スタイルアンカーとの一致
  - `asset_vibe_match`: カット専用参照との雰囲気・色調・構図の一致
  - `watercolor_consistency`: 水彩の紙目・にじみが保たれているか
  - `character_consistency`: 登場キャラの造形・衣装・色が参照と一致するか
  - `character_presence`: そのプローブに登場させるべきキャラが全員見えるか
  - `composition_match`: 参照の構図・背景・小物の配置が近いか
  - `artifact_check`: 余分な人物、文字、破綻、欠落がないか
  - `issues`: 具体的な問題点
  - `verdict`: pass / borderline / fail
- 1カットあたり **3フレーム＋参照シート**なので、VLM検証は約15〜25秒/カットを目標にする。
- 客観指標も併用:
  - ffprobe（22f/39f、864×480、24fps、出力欠損なし）
  - スタイル統計（輝度・彩度・エッジ・スタイルアンカー距離）を参照シートと比較
  - 参照アセットの既存監査結果（`results/cut_assets_manifest.json`）と矛盾しないか

### 5.3.1 本生成時の検品観点をStage 1でも先取りして適用（2026-12-23追加）

**Stage 1のプローブ検品でも、6.4「本生成時の検品観点（適切な粒度）」の8観点を22fプローブ向けに軽量化して先取りして行う。** Stage 2以降で初めて見るのではなく、Stage 1の候補選択・修正ループの段階で同じ観点を確認する。

| 観点 | Stage 1での適用 |
|---|---|
| 1. 技術仕様・ファイル健全性 | ffprobe＋Tier 0で 864×480 / 24fps / 22f / 尺 / 黒画面・欠損を全候補チェック |
| 2. アセット準拠・雰囲気 | VLM `asset_vibe_match` ＋参照比較（参照は緩めのヒント。コピーではなく雰囲気・キャラ・設定の一致） |
| 3. 水彩スタイルの一貫性 | VLM `watercolor_consistency` / `style_match` ＋スタイル統計（白紙余白・にじみ・クジラの水彩表現） |
| 4. キャラクター一貫性 | VLM `character_consistency` / `character_presence` ＋余分な人物・欠落チェック |
| 5. 脚本・アクション整合 | VLM `script_alignment`。22f内でカットの代表ビート（誰が・どこで・何を）が読めるか |
| 6. 動きの魅力・運動品質 | Tier 0の `diff_mean` / `static_ratio` ＋ VLM `motion_appeal`。22fでも単なる静止画にせず動き・風・呼吸・波紋があるか |
| 7. 破綻・ノイズ | VLM `artifact_check`。顔・手・体の破綻、融合、文字・透かし、参照外の物体、余分な人物 |
| 8. 連続性・編集接続 | VLM `within_shot_consistency`（3フレーム間でキャラ・衣装・色・背景・水彩が保たれるか）。カット間の境界連続性はStage 2/ウェーブ境界で改めて確認する |
| 9. 絵柄の妥当性（内容検証） | VLM `content_validity` + `interpretation_summary`。カットテーマ・話の筋への忠実さを最優先で判定（期待キャラの役割、行動・視線、小物・設定、矛盾/余分な人物の有無）。子どもの顔が見えるかは検証上の参考条件であり、筋を損なう場合は顔より仕草・視線・テーマを優先する。2026-12-23追加 |

- 音声はStage 1でも検品対象外（生成音声は素材として保持）。
- Stage 1の候補選択・合格判定は、上記8観点のスコア・メトリクス・目視を合わせて行う。
- Stage 1の候補比較シート・選択レポートには、この8観点の結果を明記する。

### 5.4 複数候補の生成と採用（2026-12-23追加）

- **2026-12-23: Stage 1はカット参照ベースで各カット3シード（数パターン、合計84本）を生成。** 22f / 864×480 / 24fps。カット参照 `ref_01`（＋`ref_02`）を主構図・モチーフ参照、プロンプトは脚本のアクション＋カメラ＋水彩スタイル。
  - プロンプト: `prompts/ref_variants/<Cut>.txt`、spec: `prompts/ref_variants/<Cut>.spec.json`
  - マニフェスト: `results/ref_variants_manifest.json`（84候補）、cond: `results/ref_variants_base_manifest.json`（28本）
  - 候補はシード違い（s01/s02/s03）。参照の構図を保ちつつ、動き・表情・細部の揺らぎを比較する。
  - **各カットの採用可否は保留**。全カットの検品・修正・再生成ループ後に判断する。
  - コンテンツ検証は `content_validity`（話の筋・テーマ・期待キャラの役割・行動/視線・小物/設定）を最優先し、顔可視は参考条件とする。
- 候補ごとに 3フレームシート、Tier 0メトリクス、VLM監査を実行する。
- 自動ランキング（pass > borderline > fail、スコア合計、issue数、シード優先）で候補を並べ、
  各カットの比較シート（3候補を横並び）を作成する。
- **最良候補を人間が確認して承認する**（自動選好は提案。人間の了承を経てStage 1採用を確定）。
- 採用版を `verify_film/stages/01_probe/approved/<Cut>_<seed>_v1.mp4` に保存し、
  候補スコア・採用理由・比較シートのパスを `results/probe_candidate_selection.json` に記録する。
- 失敗候補は `verify_film/stages/01_probe/rejected/` に退避する。
- VLMがクジラを「見える」と判定しない誤検出を避けるため、クジラの体・尾・ひれ・目の一部でも
  見える場合は `visible_characters` に `whale` を含めるよう監査プロンプトで明示する。

### 5.5 Stage 1 合格基準

- **ハードNG**
  - 想定キャラの欠落、明確な衣装・色違い、余分な人物
  - 水彩以外の明確なスタイル崩れ（実写/3D/セル着色）
  - 参照アセットと明確に異なる背景・小物・構図
  - 重大な顔・手・体の破綻、文字・透かし
- **スコア（本生成と同じ8観点を先取り: 5.3.1）**
  - 上記の主要項目（style / asset / watercolor / character / presence / composition / script / motion / within-shot consistency）がすべて **4以上**
  - `verdict` は pass。軽微な指摘のみの borderline は、修正すべき具体的issueがある場合のみ再プローブ
- **システム判定**
  - 全28カットが Stage 1 ゲートを通過するまで Stage 2 へ進まない
  - 候補比較シート・選択レポートを人間に提示し、**Stage 1の了承**を得てからStage 2へ進む
  - 不合格が全体の20%を超える、または同じ失敗パターンが複数カットに出る場合は、Stage 0の共通プロンプト・参照選定・style anchorの見直しへ戻る

### 5.6 Stage 1 の修正ループ

1. 失敗カットを分類する:
   - キャラ欠落 / 衣装違い / 背景違い / 水彩スタイル崩れ / 彩度過多 / 構図違い / 破綻
2. もっとも小さい修正を行う:
   - 共通プロンプトの修正（全カットへ影響する場合は全体を再プローブ）
   - カット固有プロンプトの修正
   - 参照セットの見直し（不要な参照を外す、不足参照を追加）
3. そのカットだけ cond を再エンコードし、22f/39fを再生成する
4. 再検証する。最大2回まで。改善しない場合は参照アセット自体の見直しを検討する
5. 合格版を採用し、失敗版はアーカイブする

### 5.7 Stage 1 の成果物

- `$XEPI_ROOT/ComfyUI/output/pih3/film_probe_cand/`（各カット追加候補）
- `$XEPI_ROOT/verify_film/stages/01_probe/candidates/<Cut>_compare.jpg`（3候補比較シート）
- `results/probe_candidate_selection.json`（候補スコア・採用理由）
- `$XEPI_ROOT/ComfyUI/output/pih3/film_probe/<Cut>_00001_.mp4`（採用28本）
- `results/film_probe_report.json`（28/28の技術・VLM・採用判定）
- `results/cut_status.json` の `probe` セクション
- `qa/` 配下のプローブ用コンタクトシート（**Gitコミット対象外**）
- プローブ用のプロンプト・spec・cond・GUI/APIワークフロー

### 5.8 Stage 1 修正・再生成ループ実績（2026-12-24、採用可否は保留）

- **Loop 1（v2）**: 6カット（S12-C1/S12-C3/S6-C2/S6-C1/S1-C1/S1-C2）にキャラ正本参照（c01/c02/c10/whale）を追加し、衣装・手・クジラ色・脚本ビートを明示。cond `refvar2_*` → 2シード再生成（12本）→ 8B品物検品＋機械検証＋ArtiMuseで再検品。
  - 同一シード6カットの8Bフラグ: **33 → 12**（ref_compositionを除くと **29 → 6**）。改善5/6、退行1（S1-C1）。
  - 主な改善: S12-C1（7→1、手・少女・衣装・脚本pass）、S12-C3（8→2、衣装/identity/script pass、手は残）、S6-C2（8→2、衣装/script/クジラpass、少女の髪型残）、S6-C1（5→2）、S1-C2（4→1、whale pass）。
- **Loop 2（v3）**: 残課題4カット（S12-C3/S6-C2/S1-C1/S6-C1）に限定しプロンプト・参照を再調整（S12-C3はカット参照を外し小さな手＋黄色袖、S6-C2は短いボブ明記、S1-C1は白い入道雲＋淡い虹色水彩、S6-C1は大きな淡い青緑の翼）。cond `refvar3_*` → 2シード再生成（8本）→ 再検品。
  - v2→v3 同一シード8組: **20 → 17**（ref_composition除く **12 → 9**）。改善4・同等3・退行1。
  - S6-C1は outfit:dragon 解消（ref_compositionのみ）。S12-C3の手（大人サイズ/黄色袖不明瞭）、S6-C2の少女の髪型（肩丈・ウェーブ）、S1-C1のクジラ色・雲は未解消。v3でS6-C2のArtiMuseは41.17→45.22に改善、S1-C1は43.54→39.19に低下（**S1-C1はv1候補維持を提案**）。
- **Loop 3（v4）**: 残課題3カット（S12-C3/S6-C2/S1-C1）に、STYLE固定文「Picture 1 = PRIMARY composition」の除去、正本c01からの頭部/手クロップ参照追加、S1-C1はwhale_mainを主参照化。cond `refvar4_*` → 2シード再生成（6本）→ 再検品。
  - v3→v4 同一シード6組: **15 → 16**（ref_composition除く9→10、改善0・同等5・退行1）。8Bフラグは頭打ち。
  - 一方 **ArtiMuseは改善**: S6-C2 **45.22→48.07**、S1-C1 **39.19→40.46**（S12-C3 48.82→48.24）。目視でも白い入道雲・淡いパステル虹色のクジラ・短いボブ＋黄色リボンが改善。
  - S12-C3の手は全ループでno、S6-C2の少女髪型は8B判定のみ残る（人間目視で判断可）、S1-C1は8B判定が残るためv1維持を提案。→ **自動ループはここで停止**（3ループ目で改善なし）。人間確認または別方式（I2V/FL2VA/インペイント）へ。
- **Loop 4（v5、S12-C3のみ）**: 構図を **over-the-shoulder** に変更し、「少女自身の右腕が黄色い袖の肩から連続して手前に伸び、小さな子どもの手のひらにしずく」「画面内の少女は1人だけ（奥に別の少女を描かない）」「少年とドラゴンは水辺の向こう」を明示。参照は prop1＋c01/c02/c10＋`girl_small_hands`。cond `refvar5_S12-C3` → 2シード再生成（2本）→ 8B（role_binding/duplicate_character込み）＋機械検証＋ArtiMuse。
  - v4→v5 同一シード2組: **5 → 3**（ref_composition除く **3 → 1**、改善2・同等0・退行0）。**v5s01**: script 3/3、identity 3/3、outfit 3/3、hand_ownership 3/3、role_binding 3/3、duplicate_character 0/3 clean、extra clean、残りはref_compositionのみ。v5s02はhand_ownershipのみno。
  - ArtiMuse: **48.24 → 52.21**（過去最高）。目視でも少女の背中〜黄色袖の腕〜小さな手が連続し、奥に別の少女は写らない。
  - 検品メソッドの検証: 8Bの `role_binding=yes` / `hand_ownership=yes` / `duplicate_character=no` が一貫し矛盾なし。**構図変更＋関係記述で文脈問題が解消**。
- **Loop 5（v6、S12-C3のみ）・不採用撤回**: `arm_connection` 質問を追加したが8Bはv5s02の不連続手でも誤yes。そこでv5s01の完成フレームを `arm_ref` に追加したところ、**3シードすべてがv5s01の同じ構図をコピー**（8Bは hand/arm/role/duplicate pass、`script_fidelity 2/3`、ArtiMuse 49.55/52.14/47.75）。**複合フレーム参照は独立素材原則に反するため無効**（`film_ref_variants_v6/` と loop5ワークフローは無効記録、再利用禁止）。
- **Loop 6（v7、S12-C3のみ）**: 参照は**独立素材のみ**（prop1 + c01/c02/c10 + girl_small_hands）。各参照を「standalone design sheet・構図は自由」とし、腕の連続性（肩→見える肘→前腕→手首→小さな手、枠外からの単独進入禁止、少女1人）をプロンプトで明示。cond `refvar7_S12-C3` → 3シード（7128/8128/9128）→ 3本生成（259.7/38.1/36.0秒）→ 再検品。
  - **v7全3候補**: script 3/3、hand_ownership 3/3、arm_connection 3/3、role_binding 3/3、duplicate clean、outfit 3/3、extra clean。残フラグは ref_composition（参考）と character_identity:girl（フレーム単位1/3 yes、部分クロップの2フレームのみno）。
  - ArtiMuse: **v7s01 49.30 / v7s02 50.76 / v7s03 54.49**（v5s01 52.21）。v5/v6とは異なる構図（少女は左端、池の中央）で独立素材から自由に構成。v7シード間の差は小さい（OTSプロンプト由来）。
  - 比較シート: `S12-C3_v1_v2_v3_v4_v5_v6_v7.jpg`、`S12-C3_v7_candidates.jpg`、`S12-C3_v6_candidates_INVALID.jpg`。
- **候補（提案・採用は保留）**: 良好 `S12-C3__v5s01`（全pass・残りref_compositionのみ・ArtiMuse 52.21）および **`S12-C3__v7s01〜v7s03`**（独立素材・自由構図、hand/arm/role/duplicate/script/outfit pass、ArtiMuse 49.30/50.76/54.49）。`S12-C1__v2s01` / `S1-C2__v2s01` / `S6-C1__v3s01`・`v3s02`（残フラグはref_compositionのみ）。要人間確認 `S12-C3__v5s02`（hand_ownershipのみno）、`S6-C2__v4s02`（ArtiMuse 48.07、8Bは少女髪型のみ）。`S1-C1`はv1維持を提案。その他22カットはv1のまま保持。**S12-C3はv7候補群を第一候補、v5s01をバックアップとして人間ゲートへ**。
- **ref_composition**: v2/v3は脚本＋キャラ正本を優先して参照を再構成するため、カット参照との構図一致は参考指標（全候補no）。これ単独では再生成しない。
- 記録: レビュー `qa/REF_VARIANTS_LOOP1_REVIEW.md`、集計 `results/ref_variants_stage1_loop_report.json`、比較シート `$XEPI_ROOT/verify_film/stages/ref_variants_loop/compare/<Cut>_v1_v2_v3.jpg`（6枚）・`S12-C3_v1_v2_v3_v4_v5_v6_v7.jpg`、スクリプト `scripts/build_ref_variants_v2.py`〜`v7.py`、`scripts/make_ref_variants_compare.py`。**参照は独立素材のみ（生成済みフレーム/複合画像を参照に使わない）**。**Stage 1の採用確定・Stage 2移行は人間の了承後**。

## 6. Stage 2〜5: 本生成（124f/209f）のパイロットとウェーブ

### 6.1 カットのグループ

**Stage 2 パイロット（6カット）**  
難易度と要素を分散させ、共通プロンプト・参照ルール・VLM閾値を確定する。

| Cut | 内容 | 狙い |
|---|---|---|
| S1-C1 (209f) | 水たまりからクジラ跳躍 | 水彩・クジラ・カメラティルト |
| S2-C1 (209f) | 少女が手を伸ばして止める | 少女＋クジラ、静かな間、手の演技 |
| S3-C2 (124f) | 少年が指さし、二人で走る | 少女＋少年＋クジラ、パン、アクション |
| S6-C1 (209f) | ドラゴン登場、三人へ | ドラゴン＋少女＋少年＋クジラ |
| S12-C1 (209f) | 手のひら＋しずく | 手・小物・クローズアップ |
| S12-C3 (124f) | 最終カット・静止 | 静寂、プルバック、光の反射 |

**Stage 3 Wave 1（5カット）**  
S1-C2, S2-C2, S3-C1, S4-C1, S4-C2（Scene 1–4の残り）

**Stage 4 Wave 2（8カット）**  
S5-C1, S5-C2, S6-C2, S6-C3, S7-C1, S7-C2, S8-C1, S8-C2（Scene 5–8）

**Stage 5 Wave 3（9カット）**  
S9-C1, S9-C2, S9-C3, S10-C1, S10-C2, S10-C3, S11-C1, S11-C2, S12-C2（Scene 9–12の残り）

### 6.2 本生成の方式とワークフロー

- 基本は **R2V（Ref2VA + Turbo4step + カット専用参照）**。プローブで確定した参照セット・プロンプト共通部品をそのまま使う。
- 本生成・ウェーブでも**1カットにつき数候補（基本3候補）を生成し、Tier 0＋VLM＋目視で最良を選ぶ**。候補スコアと比較シートを残し、採用版を次工程へ渡す。
- カットごとに以下を保存する:
  - 本生成用プロンプト: `prompts/cuts/<Cut>.txt`
  - 参照spec: `prompts/cuts/<Cut>.spec.json`
  - 条件付け: `$XEPI_ROOT/cond_r2v/film_<Cut>.pt`
  - GUIワークフロー: `workflows/07_3min_silent_film/full/cuts/<Cut>.json`
  - APIワークフロー: `workflows/07_3min_silent_film/full/api/<Cut>.json`
  - H3 GUIミラー: `$XEPI_ROOT/ComfyUI/user/default/workflows/07_3min_silent_film/full/cuts/<Cut>.json`（同一相対パス）
  - 出力（作業用）: `$XEPI_ROOT/ComfyUI/output/pih3/film/<Cut>_00001_.mp4`
  - 合格成果物: `$XEPI_ROOT/verify_film/stages/<stage>/approved/<Cut>_00001_.mp4`（Stageごとに保存）
- 複雑なアクション/カメラ（例: S1-C1, S3-C2, S7-C1, S12-C1）に限り、安価なP2プレビューで構図・動作方向を確認してもよい。**最終出力・検証対象は必ずR2V**とする。
- 1カットの生成後は、必ず `cut_status.json` にバージョン・スコア・採用判定を記録する。

### 6.3 ウェーブごとの実行順序

1. ウェーブ対象カットのプロンプト・参照specを凍結
2. R2V condキャッシュを一括生成（TEロードは1回に集約）
3. H3を清浄再起動してTEをVRAMから解放
4. カットを4〜5本ずつ小分けにし、**各カット数候補（基本3候補）を本生成**（失敗の早期検出）
5. Tier 0（ffprobe・motion・style統計）を全候補に実行
6. Tier 1 VLM監査をウェーブ単位で実行（6フレームシート、キャッシュ利用）
7. fail/borderlineのみ修正→cond再エンコード→再生成→再監査（最大2回）
8. 候補をランキングし、各カットの比較シートと採用案を作成・提示。**人間の了承**を得てベストを採用
9. Waveの採用版をロックし、次ウェーブとの境界フレーム・キャラ連続性を確認
10. 次ウェーブの結果を提示し、人間の了承後に次ウェーブへ

### 6.4 本生成時の検品観点（適切な粒度）

> Stage 1でも、この8観点を22fプローブ向けに軽量化して先取りして検品する（5.3.1参照）。

本生成では、全カットを同じ深さで検品しない。**全カット必須の軽量検品**と、
**失敗カット・重要カットだけの深掘り検品**の2層で判定する。

#### 検品観点

| 観点 | 何を見るか | 方法 | 粒度・頻度 |
|---|---|---|---|
| **1. 技術仕様・ファイル健全性** | 864×480 / 24fps / 指定フレーム数（124 or 209） / 尺、黒画面・フリーズ・欠損がないこと | ffprobe＋Tier 0機械判定 | **全カット必須**。全フレームを機械判定（VLMなし） |
| **2. アセット準拠・雰囲気** | カット専用参照（style / ref_01 / ref_02 / キャラ同定 / 背景・小物）の色調・構図・造形・配置、style anchorとの一致 | Tier 1 VLM（6フレーム＋参照シート）＋スタイル統計 | **全カット必須**。6フレーム代表抽出＋参照シート1枚 |
| **3. 水彩スタイルの一貫性** | 紙目・にじみ・淡い色調・柔らかい線が6フレーム間で保たれているか。実写/3D/セル着色への逸脱がないか | Tier 1 VLM＋style統計（luma/contrast/saturation/edge） | **全カット必須**。6フレームで判定。疑わしい場合のみ12フレーム |
| **4. キャラクター一貫性** | 少女・少年・ドラゴン・クジラの造形・衣装・色・年齢感・人数。余分な人物・欠落・融合がないか | Tier 1 VLMのChecklist＋参照比較 | **全カット必須**。6フレーム＋参照シート（登場キャラのみ） |
| **5. 脚本・アクション整合** | ショットリストの主アクション、カメラ意図、感情の流れ、期待キャラの登場が読めるか | Tier 1 VLM（`script_alignment`）＋プロンプト/ショットリストと照合 | **全カット必須**。6フレームで開始→展開→終了の主要ビートを確認。重要カットのみ12フレーム |
| **6. 動きの魅力・運動品質** | 姿勢・視線・身振り・カメラの変化。静止しすぎ・ポーズ重複・カオスすぎがないか。風・呼吸・波紋などの副次運動 | Tier 0の`diff_mean`/`diff_last10_mean`/`static_ratio`＋Tier 1 `motion_appeal` | **全カット必須**。機械指標＋6フレーム。低motion/高motionの異常のみTier 2 |
| **7. 破綻・ノイズ** | 顔・手・体の破綻、融合、文字・透かし、参照外の物体、カメラの破綻 | Tier 1 Checklist。必要時Tier 2で追加フレーム・目視 | **全カット必須**（6フレームでスクリーニング）。疑いのみ12フレーム/目視 |
| **8. 連続性・編集接続** | 前後カットとの色調・キャラ衣装・クジラの大きさと虹色・ドラゴンの翼・背景の季節/時間・動きの方向 | 境界ペアシート（前カット末尾＋次カット先頭）＋VLM/目視 | **ウェーブ境界ごと＋最終隣接カット**。全カットの全フレーム比較はしない |

- **音声は検品対象外**。音声ストリームの有無・尺・声質・BGM/SE・発話内容はチェックしない。生成音声は素材として保持し、最終的には無声版を使用する。

#### 検品の粒度ルール

- **標準粒度は1カット6フレーム**（開始・20%・38%・55%・75%・終了）＋専用参照シート1枚。
  - 全フレームをVLMで見ない。フレーム単位の細部はTier 2に回す。
- **Tier 1 VLMは全カットに実行**するが、1カット25〜35秒、モデルはウェーブごとに1回ロード。
  - 出力JSONの6スコア（style/asset/watercolor/motion/character/script）とChecklist、欠落キャラ、issues、verdictを使う。
- **Tier 2深掘りは限定**:
  - Tier 1でfail、または修正すべき具体的issueがあるborderline
  - 重要カット（S1-C1の跳躍、S6-C1のドラゴン初登場、S12-C1/C3のしずく、最終カット等）
  - ウェーブ境界で連続性の違和感があるカット
  - 機械指標で極端な低motion/高motion/彩度外れが出たカット
- **完成180秒動画全体をVLMに通さない**。最終確認はカットシート＋場面コンタクトシート＋境界フレーム＋ffprobe。
- **監査キャッシュ**を利用し、動画SHA256＋rubricバージョンが同じカットは再検証しない。変更カットだけ再監査する。
- **追わないもの**: 全フレームの微細な揺れ、軽微な彩度差、音声全般（有無・尺・声質・BGM/SE・内容）、完成動画全体のVLM鑑賞。これらは本生成のゲート判定に使わない。

#### 判定と再生成の粒度

- **pass**: 6スコアすべて4以上、かつ重大な破綻・欠落なし。
- **borderline（採用可）**: 6スコアすべて4以上だが軽微なissueあり。または1項目3でも、衣装・スタイル・脚本の重大な欠落がない。
  - 軽微なissue（例: 波紋が少し弱い、細部がわずかに柔らかい）は、原則として再生成せず採用して次へ進む。
  - 「キャラ欠落」「衣装違い」「スタイル崩れ」など修正可能な具体issueがある場合のみ、そのカットを再生成する。
- **fail（要修正）**: いずれかのスコアが2以下、またはハードNG（必須キャラ欠落、明確な衣装/色違い、余分な人物、非水彩スタイル、重大な顔/手/体の破綻、文字・透かし、主アクション完全欠落）。
  - そのカットだけプロンプト・参照・condを修正して再生成する（最大2回）。
  - 同じ失敗が複数カットに出る場合は、個別再生成を止めて共通プロンプト・参照・style anchorを見直す。

### 6.5 本生成の合格基準

- **技術**: 28/28が指定の映像仕様（864×480 / 24fps / 指定フレーム数 / 尺）を満たす。**音声は検品しない**。
- **VLM**:
  - いずれかのスコアが **2以下 → fail**
  - いずれかが **3以下、または重大なissueあり → borderline**
  - 全6項目が **4以上、重大issueなし → pass**
- **アセット準拠**: `asset_vibe_match` 4以上、キャラ・背景・小物が専用参照と大きく矛盾しない
- **キャラクター**: 少女（茶髪ボブ・黄色リボン・黄色ワンピース）、少年（黒髪・青Tシャツ・ベージュ短パン）、ドラゴン（小型青緑・淡い翼）、クジラ（丸い淡い虹色）を維持
- **水彩**: 全フレームで紙目・にじみ・淡い色調を維持。実写/3D/セル着色への逸脱なし
- **動き**: アクションカットで極端な静止・ポーズ重複がない。静かなカットも副次運動（風・呼吸・波紋等）がある
- **脚本**: 各カットの主アクションとカメラ意図が読める。期待キャラの欠落なし

### 6.6 ウェーブ境界・連続性チェック

- 前ウェーブの最終カットと次ウェーブの最初のカットについて、境界フレームを並べたコンタクトシートを作る
- 確認項目: キャラ衣装・髪型・色、クジラの大きさと虹色、ドラゴンの色・翼、背景の季節/時間、水彩調、動きの方向
- 境界の違和感が大きい場合、前後どちらかのカットを再検討する

### 6.7 既知の画質特性：VAE 格子（2026-12-24 調査）

- H3 出力には 16px 周期（および倍数 32px）の格子状アーティファクトが乗る（境界差分 +9〜15%）。
  **動画 VAE の構造由来**（16×空間圧縮＋ViT3D decoder patch=16、17フレーム時間チャンク）で、
  int8 / fp16 VAE・Sol-H3-VAE のいずれでも同じ。H.264 は主因ではない（`docs/verification/07_3min_silent_film/H3_VAE_GRID_NOTE_ja.md`）。
- **ワークフローでの回避は不可。低減するなら後処理**: 軽い平滑化（`gblur≈0.4` / `hqdn3d` 弱め）、
  2倍アップスケール→ダウンスケール、高ビットレート書き出し。
- Stage 6 の最終編集で、必要に応じて上記の後処理を適用し、適用前後を比較して採用する。検証は `scripts/test_vae_grid.py` 系の周期指標を再利用する。

## 7. 成功プロンプトの流用・共通使用

- 共通部品は `prompts/shared/` に置き、カット本文は差分だけにする。
- パイロットで成功した表現は「成功テンプレート」として登録する:
  - 静かな間テンプレート（手を伸ばして止める、見上げる、首を傾げる）
  - 移動テンプレート（走る、並走、階段/坂を登る）
  - カメラテンプレート（固定、パン、ティルト、追走、プッシュイン）
  - クジラ/ドラゴンの動作テンプレート（滑空、上昇、雲を押す、着地）
- カット生成時は、同じ共通部品＋成功テンプレートを優先使用し、カット固有の差分だけを追加する。
- プロンプト変更は必ずバージョン管理し、監査キャッシュを無効化した範囲を記録する。

## 8. アセットと雰囲気の整合検品

- Stage 1のプローブ前に、各カットの専用参照シートを確認し、参照と脚本の意図が矛盾しないか確認する。
- 生成後のTier 1 VLMで `asset_vibe_match` / `watercolor_consistency` を必ず評価する。
- 参照アセットの既存監査（`qa/CUT_ASSET_REVIEW.md`、`qa/CHARACTER_AUDIT.md`）と齟齬が出た場合は、動画側のプロンプトだけでなく参照アセットの選定・再生成も検討する。
- 参照アセットの置き場所は `projects/3min_silent_film/assets/` を正本とする。

## 9. ディレクトリ・成果物（予定）

```text
projects/3min_silent_film/
├── VIDEO_GENERATION_PLAN.md       # 本文書
├── assets/                        # 参照アセット正本（既存）
├── prompts/
│   ├── shared/                    # 共通プロンプト部品（予定）
│   ├── probe/                     # 22f/39fプローブ用プロンプト・spec（予定）
│   └── cuts/                      # 本生成用プロンプト・spec（予定）
├── scripts/                       # 生成・検証・編集スクリプト（Stage 0で再構築）
├── results/
│   ├── cut_status.json            # 全カットの状態・スコア・採用版（予定）
│   ├── audit_cache/               # VLM監査キャッシュ（予定）
│   ├── film_probe_report.json     # Stage 1結果（予定）
│   └── film_output_report.json    # 本生成結果（予定）
├── qa/                            # 検証画像は .gitignore で除外
└── final/                         # 最終動画（Git LFS。旧v2は参照用）

リポジトリ直下（ワークフロー正本）
workflows/
├── README.md                      # 07_3min_silent_film を追記
└── 07_3min_silent_film/
    ├── probe/
    │   ├── cuts/<Cut>.json        # プローブ用GUI（28本）
    │   └── api/<Cut>.json         # プローブ用API（28本）
    └── full/
        ├── cuts/<Cut>.json        # 本生成用GUI（28本）
        └── api/<Cut>.json         # 本生成用API（28本）

HDD内の段階保存（$XEPI_ROOT/verify_film/stages/）
stages/
├── 01_probe/{approved,rejected,sheets}/
├── 02_pilot/{approved,rejected,sheets}/
├── 03_wave1/{approved,rejected,sheets}/
├── 04_wave2/{approved,rejected,sheets}/
├── 05_wave3/{approved,rejected,sheets}/
└── 06_final/{with_audio,silent,sheets,reports}/
```

- 検証画像（`qa/` 配下の画像）はコミットしない。`qa/.gitignore` を維持する。
- 最終動画は Git LFS で別コミット・プッシュする。既存参照画像は通常Git（方針C）を維持する。
- LFSの公開フォーク制限などリモート運用に未解決事項がある場合は、Stage 6前に整理する。

## 10. リスク・中止条件

| リスク | 対応 |
|---|---|
| 22fプローブがH3で不安定/非対応 | 1カット事前テスト→39f（1.625s）へフォールバック。それでも不可なら方式を再検討して停止 |
| VLMが甘く全部4以上になる | フレームごとの所見・Yes/Noチェックリスト・欠落キャラ検査を必須にし、客観統計と併用 |
| VLM検証が長引く | 3/6フレームシート＋キャッシュ＋変更カットのみ再検証。完成動画全体はVLMに通さない |
| 同じ失敗が多数カットで発生 | 個別再生成を繰り返さずStage 0の共通プロンプト・参照・style anchorを見直す |
| R2V生成が遅い | ウェーブを4〜5カットに分割、プローブで参照・プロンプトを先に固定、必要ならP2プレビューを限定使用 |
| キャラ・衣装の揺れ | キャラ同定参照を固定、共通キャラ定義を必ず使用、境界チェックとVLMチェックリストで検出 |
| 水彩スタイルの彩度過多 | 共通スタイル文に淡い色調・彩度抑制を明記し、スタイル統計とVLMで監視 |
| 検証画像のGit混入 | `qa/.gitignore` を維持し、`qa/` の画像はローカルのみ |
| LFSプッシュ不可（公開フォーク） | 動画LFSコミットは別途整理。非フォーク化・新規リポジトリ化などを検討 |
| XPU Engine reset / Device lost（Stage 2で発生） | 直後に再実行しない。生成プロセスとH3を停止して10分以上待つか、清浄再起動（必要時 `XF_IGNORE_RECENT=1`）してから再開。209fの連続生成を避け、必要なら1カットごとにH3を再起動する |
| 格子状の画質劣化（VAE格子） | **ワークフローでの回避は不可**（VAE構造由来・fp16/Sol-VAEでも同じ）。**低減するなら後処理**: 軽い平滑化（`gblur≈0.4` / `hqdn3d` 弱め）、2倍アップスケール→ダウンスケール、高ビットレート書き出し。詳細 `docs/verification/07_3min_silent_film/H3_VAE_GRID_NOTE_ja.md`（6.7） |

## 11. 次のアクション

1. 本計画の承認
2. Stage 0: 共通プロンプト・検証スクリプト・カット別参照シート・プローブ/本生成ワークフロー生成基盤を実装
3. 1カットで22fプローブの技術確認
4. Stage 1: 全28カットの0.5〜1秒アセット準拠プローブを実行・検品
5. Stage 1合格後、Stage 2パイロット6カットへ進む

## 12. ワークフロー保存とHDD段階保存（追記）

### 12.1 カット別ワークフローの保存（進行中から保存）

`/home/kage/xePiflowH3-B65/workflows/` の既存ポリシー（リポジトリが正本、`$XEPI_ROOT/ComfyUI/user/default/workflows/` へ同一相対パスでミラー）に従い、**カットごとのワークフロー本体を生成前・修正のたびに保存する**。プローブ段階から保存し、中断してもワークフローとcondから再開できるようにする。

- 新規フォルダ: `workflows/07_3min_silent_film/`
  - `probe/cuts/<Cut>.json` — プローブ用GUI（22f/39f）
  - `probe/api/<Cut>.json` — プローブ用API
  - `full/cuts/<Cut>.json` — 本生成用GUI（124f/209f）
  - `full/api/<Cut>.json` — 本生成用API
- ミラー先: `$XEPI_ROOT/ComfyUI/user/default/workflows/07_3min_silent_film/{probe,full}/{cuts,api}/<Cut>.json`
  - 実環境側を直接編集せず、生成スクリプトが正本とミラーを同時更新する。
- 保存タイミング:
  1. プローブ/本生成の**生成前**に、その時点のプロンプト・参照・cond・seedでGUI/APIワークフローを保存
  2. プロンプト・参照・condを修正したら、同じカットのワークフローを更新してから再生成
  3. 失敗・旧バージョンは削除せず `workflows/99_archive/07_3min_silent_film/` へ日付・理由付きで退避（既存のアーカイブポリシーに準拠）
  4. 合格版は `full/cuts` / `full/api` に残し、採用版として `results/cut_status.json` に記録
- 各ワークフローのMarkdownNoteに以下を必ず記録:
  - カットID、Stage（probe / full / wave）、プロンプトファイルとバージョン
  - 使用参照（Picture 1〜Nの役割とパス）
  - cond名・condキャッシュパス、seed、解像度、フレーム数
  - 出力prefix、検証状態（pass/borderline/fail）、VLMスコア、試行回数
  - 失敗時の理由（キャラ欠落、衣装違い、彩度過多など）
- 保存時に静的検証を行う:
  - ノードのリンク整合、UNET/LoRA/cond/参照の存在、H3R2VCondLoadのカット値、出力prefix
  - GUIワークフローとAPIワークフローの設定一致
  - 検証レポート: `results/workflow_report.json`
- `workflows/README.md` のディレクトリ構成・本数に `07_3min_silent_film/` を追記する。

### 12.2 HDD内の段階別OK成果物保存

作業用のComfyUI出力は従来どおり `$XEPI_ROOT/ComfyUI/output/pih3/` に置き、検品で合格した成果物を**HDD内の段階別ディレクトリへコピーして保存**する。どの段階の成果物か一目で分かるように番号付きで固定する。

```text
$XEPI_ROOT/verify_film/stages/
├── 01_probe/
│   ├── approved/              # Stage 1: 22f/39fプローブ合格版（28本）
│   ├── rejected/              # 不合格版（attempt番号・理由をファイル名/JSONに記録）
│   ├── sheets/                # 3フレーム＋参照シート（検証画像、Git対象外）
│   └── stage_report.json      # 28/28の判定・採用版・SHA256
├── 02_pilot/
│   ├── approved/              # Stage 2: パイロット6カット合格版
│   ├── rejected/
│   ├── sheets/                # 6フレーム＋参照シート
│   └── stage_report.json
├── 03_wave1/                  # Stage 3: Wave 1合格版
├── 04_wave2/                  # Stage 4: Wave 2合格版
├── 05_wave3/                  # Stage 5: Wave 3合格版
└── 06_final/
    ├── with_audio/            # 最終音声付き動画
    ├── silent/                # 最終無声動画
    ├── sheets/                # 場面シート・境界シート
    └── final_report.json
```

- 合格判定前の動画は `approved/` に入れない。`approved/` には**そのStageのゲートを通過した採用版だけ**を置く。
- ファイル名は元のComfyUI出力名（例: `<Cut>_00001_.mp4`）を基本とし、`stage_report.json` にSHA256・プロンプト/cond/ワークフローのバージョン・VLMスコア・採用理由を記録する。
- 再試行した失敗版は `rejected/<Cut>_attemptNN_<sha8>.mp4`、旧採用版を差し替えた場合は `rejected/<Cut>_prev_<timestamp>.mp4` に退避する。
- `results/cut_status.json` にはStage名・採用ファイルのHDDパス・SHA256・スコアを記録し、リポジトリからも採用版を特定できるようにする。
- 各Stageの最後に `stage_report.json` の「合格数 / 不合格数 / 次Stageへ進めるか」を確認する。次Stageは全カット合格のときだけ開始する。
- 既存の `projects/3min_silent_film/final/`（旧v2）は比較用のレガシーとして残し、新計画の最終動画は `06_final/` に出力後、必要に応じてGit LFSへ別コミットで格納する。



## 13. 検品能力の改善とVLMモデル検証（2026-12-23改訂）

### 13.1 参照セットを役割分担する
- **カット参照（`cuts/<Cut>/ref_01`、`ref_02`）**: 構図・ポーズ・モチーフ・画風の参照。
- **キャラクター正本（`characters/c01_girl_watercolor.png`, `c02_boy_watercolor.png`, `c10_dragon_watercolor.png`, `whale_main.png`）**: 造形・衣装・色の同定参照。ドラゴン回・少女/少年回は必ず該当キャラの正本をR2V参照に追加する。
- **小物/背景**: 必要なカットのみ（`prop1_rainbow_drop.png`, BG1〜BG3）。他カットの場面・人物が混ざらないよう、カットに必要なものだけを使う。
- **脚本優先**: カット参照と脚本（`SHOT_LIST.md`）が矛盾する場合は**脚本を優先**する。参照はポーズ・デザイン・雰囲気の参考に留める。
  - 例: S6-C2は脚本では「ドラゴン＋クジラ＋下に少女・少年」だが、cut ref_01/ref_02はドラゴン単体。ドラゴンはref_01＋`c10_dragon_watercolor.png`、クジラは`whale_main.png`、少女・少年は`c01`/`c02`を追加し、脚本の配置をプロンプトで指定する。
  - 例: S12-C3はcut refが「両手＋球体」で少女の手と分からない。`c01_girl_watercolor.png`を追加し、「少女の小さな手、黄色い袖、大人の手ではない、背後に少女・少年・ドラゴン」を明示する。
- 参照を追加したらR2V condを再エンコードし、候補ごとに参照の寄与を確認する。

### 13.2 検品を多層化する（VLM 4B単体に依存しない）
- **原寸フレーム単位のVLMチェック**: 縮小3フレームシートの一括判定をやめ、原寸フレームを1枚ずつ渡して**1質問1項目**でyes/no確認する。
- **検品項目を分離**:
  - `script_fidelity`（脚本のアクション・カメラ・配置）
  - `ref_composition_match`（cut refとの構図一致）
  - `character_identity_match`（c01/c02/c10/whale正本との一致）
  - `outfit_color_match`（少女=黄色ワンピース/黄色リボン、少年=青Tシャツ/ベージュ短パン）
  - `hand_ownership`（手が誰のものか、子どもの手か、余分な手・人物がないか）
  - `extra_character_check`（許可4キャラ以外・重複・別デザイン）
- **機械検証の併用**:
  - キャラクター正本との画像類似度（CLIP/DINO等の埋め込み）
  - 人物領域の衣装色（HSV/RGBヒストグラム）で黄色/青色を判定
  - 参照構図との類似度（構図ガイド・エッジ/色分布）
  - 顔・人物・手の検出器による人数カウント
  - カットごとの脚本チェックリストJSONによるルール判定
- **VLMの役割**: 4Bはスクリーニング（候補絞り込み）のみ。最終検品はより強いVLM（7B/8Bクラス以上）＋複数モデル合議＋人間の目視で行う。4Bのpassを最終承認に使わない。
- **人間ゲート**: 6フレーム＋参照シートを並べたコンタクトシートで、手・服・ドラゴン・余分人物・脚本整合を人間が最終確認する。
- **実装済み（2026-12-23）**: `scripts/build_script_checklists.py`（カット別チェックリストJSON）／`vlm_frame_checks.py`（原寸1問1答VLM、4B/8B切替・キャッシュ）／`mech_checks.py`（CLIP+DINOv2・構図・人物領域衣装色・検出器）／`multi_layer_report.py`（4層統合）／`make_human_review_sheets.py`（6フレーム＋参照＋フラグの人間ゲートシート）。`ref_variants` 86候補で実測: mech 86/86・フラグ15候補、フレームVLM 4Bは選好28本822問を2227秒（S12-C3の赤ワンピース・大人の手等を検出）。詳細 `docs/verification/07_3min_silent_film/MULTILAYER_INSPECTION_ja.md`、統合 `qa/MULTILAYER_REVIEW.md`、人間ゲートシート `$XEPI_ROOT/verify_film/stages/ref_variants/human_review/`（28枚）。

### 13.3 VLM 7B/8B・32B の実機検証
- この機体: Intel Arc Pro B65（XPU VRAM 34.2GB）、システムRAM 30GB、SSD空き150GB、HDD空き1.5TB。
- 現在のローカルVLMは `Qwen3-VL-4B-Instruct` のみ。`Qwen3-VL-8B-Instruct`（7Bクラス、bf16 約17.5GB）、`Qwen3-VL-32B-Instruct`（32B、bf16 約66.7GB）を検証対象とする。Qwen2.5-VL-7B/32Bも同サイズクラス。
- 検証結果は `docs/b65/VLM_MODEL_VERIFICATION.md` に記録する（ロード可否・VRAM/RAM使用量・1枚あたり推論時間・実用可否）。
- **実測（2026-12-23）**: `Qwen3-VL-8B-Instruct`（17.5GB）は並列DLで取得完了、XPUロード可（H3停止、bf16、RAM RSS約4GB）。フレーム1問1答は1.8〜3.6秒/問（`S12-C3__s02` 30問=125.1秒）。4Bは1問約2.7秒。32B bf16（66.7GB）はVRAM/RAM非搭載のため量子化版の検証待ち。詳細 `docs/b65/VLM_MODEL_VERIFICATION.md`。

### 13.4 ArtiMuse-8B による審美・絵画品質の検証（2026-12-23追加）
- **対象**: `Thunderbolt215215/ArtiMuse`（CVPR 2026、Apache-2.0、OpenGVLab/InternVL3-8Bベース、7.94B params / bf16 15.9GB・4シャード）。
- **目的**: 多層検品の第5層として**美学スコア（0–100）**と**8属性講評**（Composition & Design / Visual Elements & Structure / Technical Execution / Originality & Creativity / Theme & Communication / Emotion & Viewer Response / Overall Gestalt / Comprehensive Evaluation）を追加し、人間ゲートの参考指標にする。キャラ同一性・衣装・手・脚本忠実度は引き続きQwen3-VL側（4B/8B）と機械検証が担当し、ArtiMuseはその代替にしない。
- **方式**: 重みは `/home/kage/models/ArtiMuse-8B` に並列DL（`scripts/download_vlm.py`）。HFリポジトリのカスタムコード（`chat`/`batch_chat`）を `trust_remote_code=True` で使用し、美学スコアはGitHub master `modeling_artimuse.py` と同じ**101美学トークン（`aa`〜`ey`）のlogits softmax期待値（0–100）**を自前ラッパで算出する。flash-attn未導入のため eager attention。実行時は H3 ComfyUI を停止（VRAM 34.2GB / RAM 30GB）。
- **検証項目**: ロード可否・時間、RAM RSS/VRAM、1フレームのスコア推論時間、8属性講評の生成時間（`max_new_tokens` を絞る）、選好28本の代表フレームでのスコア分布・相対比較の妥当性。不成立時は専用venv（Python 3.12 + `transformers==4.37.2` + torch 2.15.0+xpu）でGitHub版 `modeling_artimuse.py` の `score()`/`chat()` を試す。
- **記録**: `docs/b65/VLM_MODEL_VERIFICATION.md`（ArtiMuse節）、`results/ref_variants_artimuse.json`、スクリプト `scripts/artimuse_eval.py`。
- **注意**: スコア0–100は学習データ基準の絶対値であり、本作（水彩アニメ）での意味は限定的。**候補間・カット間の相対比較と傾向監視**に使い、自動合否ゲートには使わない（人間ゲートの補助情報）。
- **実測（2026-12-23）**: 重み取得完了（15.9GB、約56分）。HF版カスタムコードは transformers 5.27.1 で `all_tied_weights_keys` 非互換だったが、`scripts/artimuse_eval.py` のクラス限定互換シムで解決（旧venv不要、eager attention）。XPUロード **4.6〜5.0秒**、美学スコアは定常 **0.2秒/フレーム**（選好28本×3フレーム84枚=24.9秒）、8属性講評は **約5秒/属性**（max_new_tokens=200）。84枚のスコアは **min 33.09 / median 49.77 / max 61.95**（低: S4-C1 37.8・S1-C1 38.2、高: S6-C1 59.8・S12-C1 59.4）。`multi_layer_report.py` と人間ゲートシートに「審美ArtiMuse」を追加（attention外・自動合否に使わない）。詳細 `docs/b65/VLM_MODEL_VERIFICATION.md`。

### 13.5 2層の検品層（2026-12-23確定）
検品は **2層のVLM検品層**＋機械検証＋人間ゲートで構成する。

| 層 | モデル | 検品内容 | 出力 |
|---|---|---|---|
| **① 品物の検品** | `Qwen3-VL-8B-Instruct`（＋機械検証） | 何が写っているか・正しいか: キャラ同一性、衣装/色、手の持ち主、参照構図、余分な人物、脚本のビート | 原寸1問1答のyes/no（`script_fidelity` / `ref_composition` / `character_identity` / `outfit` / `hand_ownership` / `extra_character`）＋CLIP/DINOv2・構図・人物領域衣装色・検出器 |
| **② 美的感覚の検品** | `ArtiMuse-8B` | 絵として美しいか: 美学スコアと専門講評 | 美学スコア0–100＋8属性講評（Composition & Design / Visual Elements & Structure / Technical Execution / Originality & Creativity / Theme & Communication / Emotion & Viewer Response / Overall Gestalt / Comprehensive Evaluation） |
| 補助（スクリーニング） | `Qwen3-VL-4B-Instruct` | 候補の絞り込み | シートVLM（`probe_v6`）＋フレーム1問1答（**合否に使わない**） |

- **最終判断は人間ゲート**: 6フレーム＋参照＋両層の結果を並べたコンタクトシートで確認する（`results/<stage>_multilayer.json`、`qa/MULTILAYER_REVIEW.md`、`human_review/<candidate>.jpg`）。
- **実行順**: 両8BはVRAM 34.2GBに同時搭載しない（H3 ComfyUI停止、順次実行）。ArtiMuse-8Bは約5秒ロード・0.2秒/フレーム、Qwen3-VL-8Bは約60〜80秒ロード・1.8〜3.6秒/問。
- **attention**: 品物検品（Qwen3-VL-8Bのフレーム1問1答＋機械検証）＋シート/Tier0の信号。4Bフレーム検品は `screen` として併記し、attentionには入れない。美的感覚スコアは相対比較の参考値でattention外。
- **実測（2026-12-23）**: Qwen3-VL-8Bで選好28本×3フレーム・**822問を実行（2097.9秒、平均74.9秒/本、1問1.8〜3.6秒）**。フラグ候補数: `ref_composition` 22、`script_fidelity` 21、`character_identity:girl` 21、`character_identity:boy` 16、`outfit:girl` 15、`outfit:boy` 13、`character_identity:whale` 12、`outfit:whale` 11、`outfit:dragon` 6、`character_identity:dragon` 4、`hand_ownership` 2（S12-C1/S12-C3）、`extra_character` 0。4Bフレーム検品との一致率 **85.9%（706/822問）**。統合 `qa/MULTILAYER_REVIEW.md` は8Bを品物検品層としてattentionを算出（attention 36/86候補、選好28本は全件何らかの信号あり）。出力 `results/ref_variants_frame_vlm_8b.json`、`results/ref_variants_multilayer.json`。

### 13.6 Qwen3-VL-32B 4bit検証（2026-12-24 検証済み）
- **目的**: 8Bより検出の幅が広い 32B を、**最終生成（Stage 2以降の本生成）における演技確認**に使えるか検証する。日常の候補スクリーニングは 4B/8B のまま。
- **制約**: bf16 32B（約65GB）は VRAM 34.2GB / RAM 30GB に搭載不可。**4bit量子化（約18〜21GB）のみ現実的**。H3 ComfyUI 停止状態で実行し、8B/ArtiMuse とは同時搭載しない。
- **候補**:
  1. **SDNQ uint4-svd-r32**（`Disty0/Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32`、20.59GB）: `pip install sdnq` ＋ transformers `Qwen3VLForConditionalGeneration`。SDNQはPyTorch実装で **XPU対応を明記**（Triton/Inductor不可時はeager fallback）。現行 `vlm_frame_checks.py` に組み込みやすい。**最有力**。`sdnq` は GPL-3.0（個人・研究利用、再配布しない）。
  2. **GGUF Q4_K_M**（`unsloth/Qwen3-VL-32B-Instruct-GGUF`、19.76GB）＋ `mmproj-F16.gguf`（1.20GB）: llama.cpp系ランタイムが必要（**未導入・コンパイラ無し**）。プリビルド（Vulkan/SYCL/CPU）の入手可否を確認。CPU実行は可能だが遅い。代替候補に Q3_K_M 15.97GB / IQ4_XS 17.71GB / UD-Q4_K_XL 20.06GB。
  3. **unsloth bnb-4bit**（約20GB、bitsandbytes）: XPU対応が限定的なため優先度低。
- **検証項目**: XPUロード可否・ロード時間、RAM RSS/VRAM、1問あたり推論時間、4bit化による品質劣化（同一フレームで8BとA/B比較）、演技確認向け質問（`script_fidelity` / 視線・姿勢・手・余分人物）での検出幅、既存8B結果との一致率。
- **使いどころ**: 選好・採用候補の最終演技確認（カットごとに代表3〜6フレーム、または8Bで0/3・要確認のカットに限定）。全候補・全フレームには使わない。合否は最終的に人間ゲート。
- **記録**: `docs/b65/OBSERVATION_MODELS_ja.md`（候補欄）、`docs/b65/VLM_MODEL_VERIFICATION.md`（検証結果を追記）。モデル導入時は台帳を更新する。

### 13.7 検品方法の確立（2026-12-24、S12-C3の文脈問題を受けて）

- **標準手順を文書化**: `docs/verification/07_3min_silent_film/INSPECTION_METHOD_ja.md`。層は **L0 脚本コンテキスト → L1 品物検品（Qwen3-VL-8B）→ L2 機械検証 → L3 美的感覚（ArtiMuse-8B）→ L4 仲裁（32B 4bit、矛盾・重要カットのみ）→ L5 人間ゲート**。
- **Script Context（新設、チェックリスト v2）**: カットごとに「部分描写の所有者・同一人物関係・重複禁止」を定義（`RELATION_CUTS`）。質問 `role_binding`（前景の手/腕が画面内の同じキャラ本人のものか）と `duplicate_character`（同じキャラが2個体に分裂していないか）を追加。対象: S12-C3 / S12-C1 / S8-C2 / S2-C1 / S3-C2 / S10-C2。
- **矛盾ルール**: 同一候補で質問間が矛盾したら自動passにしない（例: `role_binding=yes` かつ `hand_ownership=no`）。`multi_layer_report.py` に `vlm_consistency` を追加し attention に表示。矛盾・`role_binding=no`・`duplicate_character=yes`・部分一致は L4（32B）＋人間確認へ。
- **S12-C3の校正結果（2026-12-24）**: v1は `role_binding=no`（赤ドレス）、v2/v3/v4は `role_binding=yes`・`duplicate_character=no` だが `hand_ownership=no`（大人の手）で**質問間矛盾**。8Bは「同じ少女の黄色袖」と認めつつ「大人サイズ」とも判定し、ユーザー指摘の「奥にもうひとり女の子が写っている（同じ人物に見えない）」は `duplicate_character=no` では拾えない**構図・映像文法の問題**。→ 人間ゲートに「同じ人物に見えるか」を必須化し、生成側は over-the-shoulder／腕の接続を明示する構図へ変更する（次ループまたは I2V/インペイント）。
- **ネガティブプロンプト**: 現行の H3 Ref2VA（R2V）4step Turbo 経路には**ネガティブプロンプト入力が無い**（`MiniMaxH3ReferenceToVideo` は positive のみ、`BasicGuider` で CFGなし、`H3R2VCondLoad` も positive のみ）。関係性・同一人物性の制御はネガティブでは解決しないため、**ポジティブな関係記述＋構図指定（同一人物の腕がつながって見える）／参照クロップ／I2V・FL2VA・インペイント**を優先する。CFG対応の標準経路でネガティブを試す場合は別途検証（未実施・非推奨）。
- 校正データ: `results/ref_variants_relation_check_S12-C3.json`。
- **実測（2026-12-24, SDNQ uint4）**: 取得20.59GB → `/home/kage/models/Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32`、`sdnq 0.3.1` を `/home/kage/models/sdnq_pkg` に隔離導入（`vlm_audit.load_vlm()` が自動import）。XPUロード **18.6秒（温）/55.6秒（冷）**、H3停止でVRAM内・システムRAM約7GB。1問1答は **55.9〜132.5秒/問（中央値83.9秒・平均88.7秒）**＝コンパイラ無しでeagerフォールバックのため8Bの約25〜45倍遅い。3カット16問の比較で **8B一致12/16（75%）・4B一致13/16（81%）**（S12-C3 script 32B=yes/8B=no、S6-C2 script 32B=yes/8B=no、S6-C2 whale identity 32B=no/8B=yes、S1-C1 script 32B=yes/8B=no）。32Bは脚本ビートと属性を分けて判定する傾向。4bit化の明白な破綻は16問では見られず。
- **結論・運用**: 最終生成の演技確認用として**限定運用で実用可**。1カット代表1〜3フレーム×3〜5問（`script_fidelity` 中心＋`hand_ownership`/`character_identity`/`extra_character`）を、8Bで0/3・要確認のカットや重要カット（S1-C1/S6-C2/S8-C2/S12-C1/S12-C3等）に限定する（3〜5問で約4〜8分/フレーム）。**全候補・全フレームには使わない**。比較データ `results/qwen32b_sdnq_compare.json`、スクリプト `scripts/qwen32b_sdnq_compare.py`、詳細 `docs/b65/VLM_MODEL_VERIFICATION.md`。高速化はコンパイラ導入（torch.compile/Triton）や画像リサイズの余地あり（未検証）。

