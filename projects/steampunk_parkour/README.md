# steampunk_parkour — 短編「STEAM HEART」（仮題）

スチームパンク・パルクール・アクションコメディ短編の制作プロジェクト。
**キャラ・世界観は本作の新規デザイン**（検証 09/10 の素材 `film_steam` は使わない — 決定: `docs/verification/10_shot_direction/SHOT_DIRECTION_RESULTS_ja.md` §14）。

| 項目 | 内容 |
|---|---|
| 尺 | **75 秒**（18 カット＋チェイス挿入 3 本）／77 秒（＋`sp29`）／66 秒（チェイス無し） |
| 形式 | 864×480 / 24fps / 音声付き（MiniMax H3 の 5.17 秒クリップ → 編集） |
| 状態 | **準備完了（台本 v4・絵コンテ v1・実行計画）／生成は未着手** |

## ドキュメント

| 文書 | 内容 |
|---|---|
| [`PLAN_ja.md`](PLAN_ja.md) | **実行計画書** — 環境・フェーズ P0〜P7・所要・判定基準（R1〜R6）と分岐・**§6 観測ループ（QA ループ：脚本整合／魅力・迫力／絵柄破綻の 3 軸で不合格なら生成を 1 段戻して再試行）**・コマンド集・リスク・中断再開・完成品仕様 |
| [`screenplay/README.md`](screenplay/README.md) | **台本 v4** — カット表（18カット・66秒）／セリフ5行／参照の割当／読み替え語彙／**§12 チェイス・レイヤー（75秒版）**／cond名 |
| [`storyboard/README.md`](storyboard/README.md) | **絵コンテ v1** — **「演出設計」章（09/10 検証の語彙 D1〜D6・カメラ6種・パルクール6技を 21 カットへ割当＝1カット複数演出）**／カット別の構図・光・参照・英語プロンプト要点・演出メモ／付録 D チェイス挿入／付録 B 生成後チェック |
| [`storyboard/sp_storyboard_v1.png`](storyboard/sp_storyboard_v1.png) | 絵コンテシート（4×6：表題＋#1–#18＋チェイス3＋凡例）＝世界観画像ベースのプレースホルダ |
| [`draft/スチームパンクパルクール/`](draft/スチームパンクパルクール/) | 元ネタ（キャラ5・世界観 v2・元台本 v3.1・KeyVisual 3・参照プロンプト）。**編集しない** |

## フォルダ

| フォルダ | 役割 | 状態 |
|---|---|---|
| `screenplay/` | 台本 | **済** |
| `storyboard/` | 絵コンテ＋シート | **済** |
| `scene_design/` | 世界観の正本＋`env_*` 命名表＋クロップ定義 | 未 |
| `assets/` | 参照画像の実体（キャラ／環境／KV） | 未（P0） |
| `prompts/` | `steampunk_parkour/*.txt` と `specs/*.json` | 未（P1） |
| `scripts/` | 生成・評価・編集のスクリプト | `build_sp_storyboard.py` のみ |
| `results/` | 生成ログ・本編 mp4・`PROGRESS.md` | 未（P4〜P6） |
| `qa/` | strips・VLM 判定・聴取メモ | 未（P5） |

## キャラ（5）と素材

| 名前 | 役割 | 参照ファイル（予定） |
|---|---|---|
| パフィントン博士 | 発明家（盗まれる） | `ref_dr_full.png` / `ref_dr_face.png` |
| ゼフ | 盗賊の少年（主人公） | `ref_zeff_full.png` / `ref_zeff_face.png` |
| リラ（LYRA-07） | 追う飛行アンドロイド | `ref_lyra_full.png` / `ref_lyra_face.png` |
| カンテラ | 最後に横取りする猫 | `ref_candela_full.png` / `ref_candela_face.png` |
| ステームハート | 盗まれるアイテム（球） | `ref_steamheart.png` |

環境参照は `env_city_panorama` / `env_course_panorama` / `env_night_sky` / `env_roof_lab` / `env_steam_sea_street` / `env_vapor_lamp` / `env_detail_{railing,steam_pipe,iron_beam,brick_wall,chimney,copper_roof}`、集合は `kv_steamheart.png`。

## 最初の一歩

`PLAN_ja.md` の **P0（参照画像の準備）** から。P3（パイロット 5〜6 本）で R1〜R6 を判定してから残りを生成する。
