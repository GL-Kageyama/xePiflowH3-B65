# steampunk_parkour — 短編「STEAM HEART」（仮題）

スチームパンク・パルクール・アクションコメディ短編の制作プロジェクト。
**キャラ・世界観は本作の新規デザイン**（検証 09/10 の素材 `film_steam` は使わない — 決定: `docs/verification/10_shot_direction/SHOT_DIRECTION_RESULTS_ja.md` §14）。

| 項目 | 内容 |
|---|---|
| 尺 | **75 秒**（18 カット＋チェイス挿入 3 本）／77 秒（＋`sp29`）／66 秒（チェイス無し） |
| 形式 | 864×480 / 24fps / 音声付き（MiniMax H3 の 5.17 秒クリップ → 編集） |
| 状態 | **v1 75.04 秒／v2 108.5 秒／v3 123.1 秒（38 カット）／v4 カタログ 60 本／v5 36 本（打ち切り）生成済み。v6（音：効果音・音楽・セリフをこの PC で作り、完全新規で付け直せる形に）は計画段階** |

## ドキュメント

| 文書 | 内容 |
|---|---|
| [`PLAN_v6_ja.md`](PLAN_v6_ja.md) | **v6 計画書（音）** — **ローカル AI** で SFX/AMB（Stable Audio Open Small・TangoFlux）／BGM（ACE-Step 3.5B）／VO（VOICEVOX・Kokoro-82M）を生成。**音の AI 検品 A1–A5**（信号・CLAP 一致・audiobox-aesthetics 美学・Qwen2-Audio・whisper）で**生成→検品→採用ループ**。既存映像の音を剥がして新規音だけを当て、**カット別ステム＋manifest＋mux** で別 PC の並べ替えに耐える |
| [`PLAN_v5_ja.md`](PLAN_v5_ja.md) | **v5 計画書（AI動画でしか実現できない極端な演出）** — 14 シーン × 3 パターン＝42 本（8.7 秒基本・11.5 秒・12.25 秒）、X1〜X10 の演出語彙（煽り・急移動・緩急・繊細×大胆・大量エフェクト・歪み・多重残像・**板野サーカス**・多層・粒子化）。**36 本生成で打ち切り**（`output/pih3/v5_*.mp4`） |
| [`qa/catalog/index.md`](qa/catalog/index.md) | **v4 選別シート（人間が使えるカットを選ぶ）** — 60 本を 4 グループ（対決 24／別演出 18／長尺 10／新機軸 8）で、尺・内容・人物一致・破綻・にじみ・迫力・energy・判定（OK 55 / CHECK 4 / NG 1）付き。画像は `qa/catalog/{duel,p1,p2,p3}.png` |
| [`results/RESULTS_v4_ja.md`](results/RESULTS_v4_ja.md) | **v4 結果** — カタログ 60 本（60/60 生成成功）・破綻 0・人物一致 平均 4.75・迫力 平均 4.53・NG 率 1.7%・事故 2 件（GPU DEVICE_LOST／PC クラッシュ）と復旧 |
| [`PLAN_v4_ja.md`](PLAN_v4_ja.md) | **v4 計画書（完了）** — 複数パターンの大量生成→人間が選別→編集。長尺 8.7〜12.3 秒・新機軸 8 本・**対決 8 シーン×3 パターン**・人物ずれ対策（参照 2 枚固定＋一貫性検品） |
| [`results/RESULTS_v3_ja.md`](results/RESULTS_v3_ja.md) | **v3 結果（2027-01-01）** — 123.1 秒 / 38 カット、I2V 11 境界 32.6 dB、リズム 6/6・強度 37/37 PASS、構成 targets 19 PASS / 13 FAIL、8B/32B レビュー（3 / 5）、学び 5 点 |
| [`results/RESULTS_ja.md`](results/RESULTS_ja.md) | **v1 結果（2027-01-01）** — 完成本編・実測時間・採用 20 カット・再現手順・制限 |
| [`results/RESULTS_v2_ja.md`](results/RESULTS_v2_ja.md) | **v2 結果** — 108.5 秒 / 33 カット・I2V 8 境界・緩急（エネルギー比 3.15）・強度ティア 32/33 |
| [`qa/audit/summary.md`](qa/audit/summary.md) | **全体検品サマリ（v3）** — S1–S10／R1–R6 の PASS/FAIL 表 |
| [`results/NEEDS_REVIEW.md`](results/NEEDS_REVIEW.md) | **人間の確認待ち**（台詞 4 本の聴取・目視・任意改善） |
| [`qa/SP_QA.md`](qa/SP_QA.md) | **QA 表**（20 カット × S/A/B/appeal/指標・ASR 4 本・世界観チェック） |
| [`qa/motion/MOTION_QA.md`](qa/motion/MOTION_QA.md) ＋ [`CALIBRATION.md`](qa/motion/CALIBRATION.md) | **高速モーション検品**（激しい動き 12 本：PASS 9 / CHECK 3 / NG 0・再生成の記録） |
| [`../../docs/tools/MOTION_AUDIT_ja.md`](../../docs/tools/MOTION_AUDIT_ja.md) | **検品ツールの手順書（L1–L7・汎用）** |
| [`../../docs/tools/FILM_AUDIT_PLAN_ja.md`](../../docs/tools/FILM_AUDIT_PLAN_ja.md) | **全体検品（L1–L8）の汎用化計画** — `audit_config.json` 1 枚で他作品に載せる（`film_audit.py` 1 コマンド化・スキーマ・回帰・別作品試運転） |
| [`results/PROGRESS.md`](results/PROGRESS.md) | フェーズ進捗（P0〜P7 完了） |
| [`PLAN_v3_ja.md`](PLAN_v3_ja.md) ＋ [`qa/STRUCTURE_AUDIT_v2_ja.md`](qa/STRUCTURE_AUDIT_v2_ja.md) | **v3 計画書（構成の再構築）** — v2 の全体検品（VLM 8B/32B・ビートラベル・CLIP・構造集計）で特定した P1〜P10 を、**L8 構成検品**と生成ループで潰す計画（新規 9 カット・約 118 秒） |
| [`PLAN_v2_ja.md`](PLAN_v2_ja.md) | **v2 計画書** — v1 の「ぶつ切り・唐突・感情が乗らない」を実測（境界 PSNR 10.7dB・継続 0/20）で分解し、**I2V 継続・音の J/L カット・間・予兆と回収・感情設計**で約 105 秒へ拡張する計画（新規 11 カット・工程 5〜6 時間） |
| [`PLAN_ja.md`](PLAN_ja.md) | **実行計画書（v1）** — 環境・フェーズ P0〜P7・所要・判定基準（R1〜R6）と分岐・**§6 観測ループ（QA ループ：脚本整合／魅力・迫力／絵柄破綻の 3 軸で不合格なら生成を 1 段戻して再試行）**・コマンド集・リスク・中断再開・完成品仕様 |
| [`screenplay/README.md`](screenplay/README.md) | **台本 v4** — カット表（18カット・66秒）／セリフ5行／参照の割当／読み替え語彙／**§12 チェイス・レイヤー（75秒版）**／cond名 |
| [`storyboard/README.md`](storyboard/README.md) | **絵コンテ v1** — **「演出設計」章（09/10 検証の語彙 D1〜D6・カメラ6種・パルクール6技を 21 カットへ割当＝1カット複数演出）**／カット別の構図・光・参照・英語プロンプト要点・演出メモ／付録 D チェイス挿入／付録 B 生成後チェック |
| [`storyboard/sp_storyboard_v1.png`](storyboard/sp_storyboard_v1.png) | 絵コンテシート（4×6：表題＋#1–#18＋チェイス3＋凡例）＝世界観画像ベースのプレースホルダ |
| [`draft/スチームパンクパルクール/`](draft/スチームパンクパルクール/) | 元ネタ（キャラ5・世界観 v2・元台本 v3.1・KeyVisual 3・参照プロンプト）。**編集しない** |

## フォルダ

| フォルダ | 役割 | 状態 |
|---|---|---|
| `screenplay/` | 台本 | **済** |
| `storyboard/` | 絵コンテ＋シート | **済** |
| `scene_design/` | 世界観の正本＋`env_*` 命名表＋クロップ定義 | **済**（`ENV_MAP.md`） |
| `assets/` | 参照画像の実体（キャラ 9・環境 13・KV） | **済**（22 枚・VLM clean） |
| `prompts/` | `steampunk_parkour/*.txt`（25）＋`specs/*.json`（25）＋`sp_manifest.json` | **済** |
| `scripts/` | プロンプト生成・cond encode・生成・観測（eval/VLM/ASR/grade）・編集・シート | **済**（9 本） |
| `results/` | **`steamheart_75s_v1.mp4`**・`RESULTS_ja.md`・`PROGRESS.md`・`NEEDS_REVIEW.md`・metrics/vlm/asr/verdicts・edit/ | **済** |
| `qa/` | strips（20）・`SP_contact_sheet.png`・`SP_QA.md` | **済** |

## キャラ（5）と素材

| 名前 | 役割 | 参照ファイル（予定） |
|---|---|---|
| パフィントン博士 | 発明家（盗まれる） | `ref_dr_full.png` / `ref_dr_face.png` |
| ゼフ | 盗賊の少年（主人公） | `ref_zeff_full.png` / `ref_zeff_face.png` |
| リラ（LYRA-07） | 追う飛行アンドロイド | `ref_lyra_full.png` / `ref_lyra_face.png` |
| カンテラ | 最後に横取りする猫 | `ref_candela_full.png` / `ref_candela_face.png` |
| ステームハート | 盗まれるアイテム（球） | `ref_steamheart.png` |

環境参照は `env_city_panorama` / `env_course_panorama` / `env_night_sky` / `env_roof_lab` / `env_steam_sea_street` / `env_vapor_lamp` / `env_detail_{railing,steam_pipe,iron_beam,brick_wall,chimney,copper_roof}`、集合は `kv_steamheart.png`。

## 最初に見るもの

1. **`results/steamheart_75s_v1.mp4`**（完成本編 75.04 秒）
2. [`qa/SP_contact_sheet.png`](qa/SP_contact_sheet.png)（20 カットの 4 フレーム進行シート）
3. [`results/NEEDS_REVIEW.md`](results/NEEDS_REVIEW.md)（台詞 4 本の聴取・目視のお願い）
4. [`results/RESULTS_ja.md`](results/RESULTS_ja.md)（結果と再現手順）
