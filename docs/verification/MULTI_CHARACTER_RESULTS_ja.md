# 複数人シーン検証（st_sketch）結果（2026-12-18〜）

計画: `MULTI_CHARACTER_PLAN_ja.md` / ワークフロー: `workflows/06_multi_character/` / 評価データ: `$XEPI_ROOT/verify_multi_character/`

## 進捗サマリー

| Phase | 内容 | 本数 | 状態 | ワークフロー |
|---|---|---:|---|---|
| 0 | 方式互換性・基盤テスト（M0〜M4、2/3/5人、AddGuide/CN/FL2VA） | 12 | **12/12成功** | 12本生成・ミラー済み |
| 1 | 2人会話・関係性（12ペアM0＋8ペアM1b＋カメラ4） | 24 | **24/24成功** | 24本生成・ミラー済み |
| 2 | 2人アクション・相互作用（M0 8＋M1b 4＋カメラ2） | 14 | **14/14成功** | 14本生成・ミラー済み |
| 3 | 3人拡張（6グループ×M0/M1b） | 12 | **12/12成功** | 12本生成・ミラー済み |
| 4 | 5人最大（2グループ×M0/M1b＋隊形2） | 6 | **6/6成功** | 6本生成・ミラー済み |
| 5 | 拡張ノード・カメラ（AddGuide2/CN4/FL2VA2/Camera2） | 10 | **10/10成功** | 10本生成・ミラー済み |

## Phase 0: 準備・方式互換性テスト（12/12成功）

### 事前生成した素材
- `input/multichar/cn_pose_2p_864.mp4` / `cn_canny_2p_864.mp4` / `cn_depth_2p_864.mp4`（既存の1人制御動画を左右分割＋反転合成した2人用制御動画、864×480/124f）
- `input/multichar/fl2_2p_first.png` / `fl2_2p_last.png`（Animagine XL 4.0で生成した2人用FL2VA端点画像、1024×1024）
- `prompts/multi_character/styles/st_sketch_multi_r2v.txt`（マルチリファレンス用R2Vテンプレート）
- 生成スクリプト: `scripts/make_multichar_prompts.py`、`scripts/make_multichar_workflows.py`、`scripts/verify_multichar.py`（`scripts/verify_anime.py` を共用し、`--style`/ControlNet/frame対応を追加）
- 条件付け: テキスト1、R2V 7（M1a/b/c、3人、5人、AddGuide、CN用）、Frame 1（`mc_fl2_2p`）

### 結果一覧
| ID | 方式/内容 | wall | denoise | diff | size | WF |
|---|---|---:|---:|---:|---:|---|
| mc_p0_m0_2p | M0 prompt-only 2人（P01 少女＋少年）2step | 253.3s | 45.56s | 2.20 | 974,944 | `piH3_1_5_DWD_B65_multichar_mc_p0_m0_2p.json` |
| mc_p0_m0_2p_4step | 同 4step | 232.9s | 74.32s | 2.35 | 910,315 | `piH3_1_5_DWD_B65_multichar_mc_p0_m0_2p_4step.json` |
| mc_p0_m1a_2p | M1a R2V＋style参照＋キャラ2枚（LoRAなし） | 347.5s | 92.11s | 4.77 | 1,738,120 | `h3_multichar_mc_p0_m1a_2p.json` |
| mc_p0_m1b_2p | M1b R2V＋sketch LoRA＋Turbo4step＋キャラ2枚 | 201.6s | 82.03s | 4.49 | 1,398,219 | `h3_multichar_mc_p0_m1b_2p.json` |
| mc_p0_m1c_2p | M1c R2V＋style参照＋sketch LoRA＋キャラ2枚 | 205.9s | 87.79s | 4.81 | 1,452,178 | `h3_multichar_mc_p0_m1c_2p.json` |
| mc_p0_m1b_3p | M1b 3人（G01 少女＋少年＋猫） | 129.3s | 87.24s | 4.28 | 1,569,010 | `h3_multichar_mc_p0_m1b_3p.json` |
| mc_p0_m1b_5p | M1b 5人（T01 人間5人） | 206.5s | 101.45s | 4.42 | 2,371,081 | `h3_multichar_mc_p0_m1b_5p.json` |
| mc_p0_m2_addguide_2p | M2 AddGuide（frame0/60）2人 | 156.2s | 93.60s | 14.63 | 2,295,607 | `h3_multichar_mc_p0_m2_addguide_2p.json` |
| mc_p0_m3_canny_2p | M3 ControlNet Canny 2人（**v2再実行**: `fl2_2p_last.png`→edgedetect静的制御） | 433.2s | 169.34s | 0.61 | 924,283 | `h3_multichar_mc_p0_m3_canny_2p.json` |
| mc_p0_m3_depth_2p | M3 ControlNet Depth 2人（**v2再実行**: `fl2_2p_last.png`→Depth-Anything静的制御） | 190.3s | 146.97s | 2.21 | 1,660,816 | `h3_multichar_mc_p0_m3_depth_2p.json` |
| mc_p0_m3_pose_2p | M3 ControlNet Pose 2人（合成制御動画） | 187.2s | 144.71s | 1.10 | 1,197,816 | `h3_multichar_mc_p0_m3_pose_2p.json` |
| mc_p0_m4_fl2va_2p | M4 FL2VA first/last 2人＋sketch LoRA | 269.4s | 52.17s | 4.04 | 1,180,001 | `piH3_1_5_DWD_B65_multichar_mc_p0_m4_fl2va_2p.json` |

- 全件 `status=success`、864×480 / 124f / 24fps、音声あり。wallは初回モデルロードを含む（例: M1初回347.5s→以降129〜206s、4step初回232.9s）。
- 全12本のコンタクトシート: `$XEPI_ROOT/verify_multi_character/eval/contact_p0_all12.png`（小サイズ確認用 `.jpg` も作成）

### 目視・方式比較の所見（初期確認）
- **M0 prompt-only（2step/4step）**: 2人（少女＋少年）が同じ画面に描画され、ハイタッチの動作も成立。4stepは音声平均 -23.3dB と2step(-29.1dB)より強め。
- **M1a/M1b/M1c（multi-ref R2V）**: すべて2人を維持し、キャラクターシートの服色（黄ワンピース／青Tシャツ）が反映。sketch LoRA と Ref2VA の併用（M1b/M1c）もロード・生成成功。M1の3案は初期確認ではスタイル・人数とも大きな差はなく、速度はM1b/M1cがやや有利（初回ロードを除く）。Phase1以降の主軸は **M1b（sketch LoRA＋キャラ参照）** を基本とし、必要に応じM1cを併用する。
- **3人・5人（M1b）**: 3人（少女＋少年＋猫）は3者とも確認。5人（T01）も5人全員が画面内に登場し、人数維持の初期成立を確認（顔・服の細部は今後の詳細評価対象）。
- **M2 AddGuide**: 2人＋フレーム指定ガイドで成功。diff 14.63と動きが大きめで、配置/登場制御の効果を確認（詳細な位置一致は要評価）。
- **M3 ControlNet**: Canny/Depth/Poseすべて生成成功。Poseは2人のハイタッチ構図が明瞭（diff 1.10と安定）。**検品で初期のCanny/Depthは左右合成制御動画由来の破綻・重複が疑われたため、v2として再実行**（下記）。v2は静的制御のため動きは小さい（Canny diff0.61 / Depth2.21）が、2人参照画像ベースの制御として成立。Phase1以降の本採用は用途別に判断。
- **M4 FL2VA**: 2人のfirst/last（離れて立つ→ハイタッチ）で生成成功。スタイル・端点一致の詳細は要評価。
- **運用**: Pi-H3系→R2V→ControlNet→FL2VAの切替ごとにクリーン再起動を実施し、全12本がGPUエラーなしで成功。R2Vは参照画像2〜5枚でも安定。5人参照はdenoise101s・size2.37MBで処理可能だった。

### ワークフロー化（随時実施）
- 成功12本すべてを `workflows/06_multi_character/methods/` に生成し、実環境 `$XEPI_ROOT/ComfyUI/user/default/workflows/06_multi_character/methods/` へ同階層ミラー済み。
  - pi-H3系（M0/FL2VA）: `piH3_1_5_DWD_B65_multichar_mc_p0_*.json`
  - R2V/ControlNet系: `h3_multichar_mc_p0_*.json`
- `workflows/README.md` を更新（総数213、06_multi_character階層・生成コマンド・予定Phaseを追記）。
- 生成コマンド: `python3 scripts/make_multichar_workflows.py --phase p0 --skip-existing`

## 検品・再実行の記録（Phase 0）

- 検品方法: 全12本を 0.4s / 2.0s / 4.6s の時系列フレームと2.0sコンタクトシートで確認（`verify_multi_character/eval/inspect_p0_*.jpg`, `case_mc_p0_*.jpg`, `contact_p0_all12.png`）。
- 検品結果:
  - M0 2step/4step、M1a/M1b/M1c、M1b 3人・5人、M2 AddGuide、M3 Pose、M4 FL2VA: 人数・スタイル・主要動作に明らかな破綻なし（M4の端点はMAE first 10.61 / last 17.14で、厳密一致ではなく構図誘導として許容）。
  - **M3 Canny / Depth（初回）**: 既存1人制御動画を左右分割・反転合成した制御動画を使用したため、破綻・重複・ゴーストが疑われた → **明らかにおかしいため再実行**。
- 再実行内容（v2）:
  - 2人参照画像 `multichar/fl2_2p_last.png`（少女＋少年ハイタッチ）から制御を再生成。
  - Canny: `ffmpeg edgedetect` → `cn_canny_2p_v2_864.mp4`（864×480/124f、静的制御）。
  - Depth: Depth-Anything-small（HFキャッシュ、通常ComfyUI環境/CPU）→ `cn_depth_2p_v2.png` → `cn_depth_2p_v2_864.mp4`（864×480/124f、静的制御）。
  - 同一IDで再実行し、最新結果を `results.jsonl` に追記。**NGだった旧v1 MP4は削除済み**（結果履歴は `results.jsonl` に保持）。
  - 再実行結果: Canny wall433.2s/denoise169.34s/diff0.61、Depth wall190.3s/denoise146.97s/diff2.21（静的制御のため動きは小さい）。
  - ワークフローは最新結果から再生成し、`control_file` もv2に更新済み。
- 再発防止: `scripts/verify_anime.py` に再実行時の旧出力自動退避（`_prev_<timestamp>.mp4`）と `control_file` の結果記録を追加。再実行は `--skip-existing` を使わず対象IDを指定し、`results.jsonl` に履歴を残す（計画の「検品・再実行ポリシー」に明記）。

## Phase 1: 2人会話・関係性（24/24成功）

- 内訳: P1A 12ペア×M0 prompt-only（pi-H3 2step＋sketch LoRA）、P1B 代表8ペア×M1b multi-ref R2V（sketch LoRA＋Turbo4step＋キャラ参照2枚）、P1C カメラ4種×M1b（push-in / pan / arc / OTS）。
- 全24本 `status=success`、864×480 / 124f / 音声あり。R2Vはクリーン再起動後に全12本成功（初回ロード込み354.4s、以降122〜125s）。
- 検品用シート: `verify_multi_character/eval/inspect_p1_A.jpg`（M0 12本）、`inspect_p1_B.jpg`（M1b 8本＋カメラ4本）、小サイズ `*_small.jpg`。
- 所見（数値・シート確認）:
  - 12ペアすべてで2人が画面内に存在し、会話・身振り・接触（手を引く、手を差し出す、猫/犬に近づく等）の動作が生成された。M0のdiffは1.34〜3.55と落ち着いた動き。
  - M1bは全8ペアで2人を維持し、参照シートの服装・種族属性が反映。diff 3.62〜8.22とM0より動きがやや大きい。
  - カメラ4種（push-in/pan/arc/OTS）はすべて成功。panはdiff15.79、arcは10.53とカメラ移動に伴う変化が確認できる。
  - 明らかな人数欠落・融合・ゴーストは数値・シート上では確認されず、追加再実行は不要と判断（詳細な主観評価は継続課題）。
- ワークフロー化: 24本すべて `workflows/06_multi_character/conversation/` に生成・実環境ミラー済み
  - pi-H3系（P1A）: `piH3_1_5_DWD_B65_multichar_mc_p1_m0_pXX.json`
  - R2V系（P1B/P1C）: `h3_multichar_mc_p1_m1_pXX.json` / `h3_multichar_mc_p1_cam_*.json`
- 全ワークフロー **237 JSON**（既存213＋Phase1 24）。

### Phase 1 全24本の実測テーブル


- Phase 1: 2人会話・関係性（24本）— 12ペア M0＋代表8ペア M1b＋カメラ4
- Phase 2: 2人アクション・相互作用（14本）
- Phase 3: 3人拡張（12本）
- Phase 4: 5人最大（6本）
- Phase 5: 拡張ノード・カメラ（10本）
- M1b主軸で進め、Canny/Depthの本採用可否とAddGuide/FL2VAの詳細評価をPhase1の前に確認する。
| ID | group | chars | wall | denoise | diff | audio mean | size | workflow |
|---|---|---|---:|---:|---:|---:|---:|---|
| mc_p1_cam_arc | P1C | c03_woman,c04_man | 354.4s | 86.32s | 10.53 | -32.4 | 2121270 | `h3_multichar_mc_p1_cam_arc.json` |
| mc_p1_cam_ots | P1C | c03_woman,c04_man | 122.2s | 81.37s | 3.83 | -33.9 | 1315089 | `h3_multichar_mc_p1_cam_ots.json` |
| mc_p1_cam_pan | P1C | c05_oldwoman,c06_oldman | 123.3s | 82.43s | 15.79 | -24.5 | 1394461 | `h3_multichar_mc_p1_cam_pan.json` |
| mc_p1_cam_pushin | P1C | c01_girl,c02_boy | 123.2s | 81.55s | 5.77 | -34.5 | 1311381 | `h3_multichar_mc_p1_cam_pushin.json` |
| mc_p1_m0_p01 | P1A | c01_girl,c02_boy | 247.8s | 45.48s | 1.6 | -23.6 | 888551 | `piH3_1_5_DWD_B65_multichar_mc_p1_m0_p01.json` |
| mc_p1_m0_p02 | P1A | c03_woman,c04_man | 42.2s | 38.62s | 1.43 | -26.2 | 758674 | `piH3_1_5_DWD_B65_multichar_mc_p1_m0_p02.json` |
| mc_p1_m0_p03 | P1A | c05_oldwoman,c06_oldman | 44.1s | 38.95s | 2.46 | -36.3 | 1100579 | `piH3_1_5_DWD_B65_multichar_mc_p1_m0_p03.json` |
| mc_p1_m0_p04 | P1A | c01_girl,c05_oldwoman | 42.1s | 38.82s | 2.01 | -29.4 | 965273 | `piH3_1_5_DWD_B65_multichar_mc_p1_m0_p04.json` |
| mc_p1_m0_p05 | P1A | c02_boy,c06_oldman | 42.1s | 38.64s | 1.59 | -28.9 | 921221 | `piH3_1_5_DWD_B65_multichar_mc_p1_m0_p05.json` |
| mc_p1_m0_p06 | P1A | c03_woman,c07_cat | 42.1s | 38.71s | 2.24 | -28.0 | 960861 | `piH3_1_5_DWD_B65_multichar_mc_p1_m0_p06.json` |
| mc_p1_m0_p07 | P1A | c04_man,c08_dog | 42.1s | 38.74s | 2.52 | -27.7 | 980039 | `piH3_1_5_DWD_B65_multichar_mc_p1_m0_p07.json` |
| mc_p1_m0_p08 | P1A | c02_boy,c09_robot | 42.1s | 38.63s | 1.81 | -25.9 | 897609 | `piH3_1_5_DWD_B65_multichar_mc_p1_m0_p08.json` |
| mc_p1_m0_p09 | P1A | c01_girl,c10_dragon | 42.1s | 38.63s | 2.23 | -28.0 | 1053990 | `piH3_1_5_DWD_B65_multichar_mc_p1_m0_p09.json` |
| mc_p1_m0_p10 | P1A | c07_cat,c08_dog | 42.1s | 38.78s | 2.52 | -28.6 | 1011524 | `piH3_1_5_DWD_B65_multichar_mc_p1_m0_p10.json` |
| mc_p1_m0_p11 | P1A | c09_robot,c10_dragon | 42.1s | 38.83s | 3.55 | -23.1 | 1268525 | `piH3_1_5_DWD_B65_multichar_mc_p1_m0_p11.json` |
| mc_p1_m0_p12 | P1A | c06_oldman,c08_dog | 42.1s | 38.78s | 1.34 | -31.1 | 789372 | `piH3_1_5_DWD_B65_multichar_mc_p1_m0_p12.json` |
| mc_p1_m1_p01 | P1B | c01_girl,c02_boy | 122.2s | 81.28s | 6.15 | -22.4 | 1474730 | `h3_multichar_mc_p1_m1_p01.json` |
| mc_p1_m1_p02 | P1B | c03_woman,c04_man | 122.2s | 81.42s | 4.66 | -24.5 | 1436372 | `h3_multichar_mc_p1_m1_p02.json` |
| mc_p1_m1_p03 | P1B | c05_oldwoman,c06_oldman | 123.1s | 81.87s | 6.07 | -45.4 | 1493408 | `h3_multichar_mc_p1_m1_p03.json` |
| mc_p1_m1_p04 | P1B | c01_girl,c05_oldwoman | 123.2s | 81.73s | 5.45 | -49.7 | 1493788 | `h3_multichar_mc_p1_m1_p04.json` |
| mc_p1_m1_p06 | P1B | c03_woman,c07_cat | 122.3s | 81.59s | 4.25 | -45.1 | 1280996 | `h3_multichar_mc_p1_m1_p06.json` |
| mc_p1_m1_p07 | P1B | c04_man,c08_dog | 122.2s | 81.47s | 3.62 | -30.0 | 1269909 | `h3_multichar_mc_p1_m1_p07.json` |
| mc_p1_m1_p08 | P1B | c02_boy,c09_robot | 125.2s | 81.57s | 6.07 | -26.4 | 1658123 | `h3_multichar_mc_p1_m1_p08.json` |
| mc_p1_m1_p11 | P1B | c09_robot,c10_dragon | 123.2s | 82.33s | 8.22 | -39.5 | 1797823 | `h3_multichar_mc_p1_m1_p11.json` |
- P1A: n=12, wall_avg=59.4s, diff_avg=2.11
- P1B: n=8, wall_avg=123.0s, diff_avg=5.56
- P1C: n=4, wall_avg=180.8s, diff_avg=8.98

## Phase 2: 2人アクション・相互作用（14/14成功）

- 内訳: P2A 8アクション×M0 prompt-only（a1ハイタッチ、a2並んで歩く、a3支え合い歩行、a4手をつなぐ/荷物、a5ボール投げと犬、a6空手パンチ/ブロック、a7ドラゴンの翼で庇う、a8猫と犬の追いかけ）；P2B 代表4アクション×M1b（a1,a5,a6,a8）；P2C カメラ2種×M1b（chase追従パン、arc回り込み）。
- 全14本 `status=success`、864×480 / 124f / 音声あり。R2Vはクリーン再起動後に6本すべて成功（初回346.6s、以降122〜125s）。
- 検品用シート: `verify_multi_character/eval/inspect_p2_A.jpg`（M0 8本）、`inspect_p2_B.jpg`（M1b 4＋カメラ2）。
- 所見（数値・シート確認）:
  - 8アクションすべて生成。a2並んで歩く(diff6.68)、a8猫犬の追いかけ(diff8.09)、a6パンチ/ブロック(diff4.03)、a7庇う動作(diff4.40)など動作量に応じた差。a5ボール投げはdiff2.12と控えめ。
  - M1b 4アクションはすべて2人（または人＋動物）を維持。a6 diff11.98、a8 diff12.60、a5 diff2.88。
  - カメラ: chase追従パン diff17.65、arc回り込み diff9.99でカメラ移動の効果を確認。明らかな人数欠落・融合・ゴーストは数値・シート上では確認されず、追加再実行は不要と判断（詳細な主観評価は継続課題）。
- ワークフロー化: 14本すべて `workflows/06_multi_character/action/` に生成・実環境ミラー済み
  - pi-H3系（P2A）: `piH3_1_5_DWD_B65_multichar_mc_p2_m0_a*.json`
  - R2V系（P2B/P2C）: `h3_multichar_mc_p2_m1_a*.json` / `h3_multichar_mc_p2_cam_*.json`
- 全ワークフロー **251 JSON**（既存237＋Phase2 14）。

### Phase 2 全14本の実測テーブル
| ID | group | chars | wall | denoise | diff | audio mean | size | workflow |
|---|---|---|---:|---:|---:|---:|---:|---|
| mc_p2_cam_arc | P2C | c02_boy,c09_robot | 346.6s | 86.14s | 9.99 | -37.0 | 2239610 | `h3_multichar_mc_p2_cam_arc.json` |
| mc_p2_cam_chase | P2C | c01_girl,c02_boy | 124.3s | 81.49s | 17.65 | -31.0 | 2731918 | `h3_multichar_mc_p2_cam_chase.json` |
| mc_p2_m0_a1 | P2A | c01_girl,c02_boy | 260.0s | 45.63s | 1.82 | -26.8 | 920682 | `piH3_1_5_DWD_B65_multichar_mc_p2_m0_a1.json` |
| mc_p2_m0_a2 | P2A | c03_woman,c04_man | 43.1s | 38.66s | 6.68 | -25.5 | 1599305 | `piH3_1_5_DWD_B65_multichar_mc_p2_m0_a2.json` |
| mc_p2_m0_a3 | P2A | c05_oldwoman,c06_oldman | 42.1s | 38.71s | 5.05 | -34.2 | 1579488 | `piH3_1_5_DWD_B65_multichar_mc_p2_m0_a3.json` |
| mc_p2_m0_a4 | P2A | c01_girl,c05_oldwoman | 43.1s | 39.13s | 3.73 | -31.6 | 1497539 | `piH3_1_5_DWD_B65_multichar_mc_p2_m0_a4.json` |
| mc_p2_m0_a5 | P2A | c04_man,c08_dog | 42.1s | 38.63s | 2.12 | -28.0 | 841442 | `piH3_1_5_DWD_B65_multichar_mc_p2_m0_a5.json` |
| mc_p2_m0_a6 | P2A | c02_boy,c09_robot | 42.1s | 38.73s | 4.03 | -26.1 | 1218664 | `piH3_1_5_DWD_B65_multichar_mc_p2_m0_a6.json` |
| mc_p2_m0_a7 | P2A | c01_girl,c10_dragon | 42.1s | 38.58s | 4.4 | -25.5 | 1488781 | `piH3_1_5_DWD_B65_multichar_mc_p2_m0_a7.json` |
| mc_p2_m0_a8 | P2A | c07_cat,c08_dog | 43.1s | 38.58s | 8.09 | -26.3 | 1740625 | `piH3_1_5_DWD_B65_multichar_mc_p2_m0_a8.json` |
| mc_p2_m1_a1 | P2B | c01_girl,c02_boy | 123.2s | 82.09s | 6.1 | -31.0 | 1566229 | `h3_multichar_mc_p2_m1_a1.json` |
| mc_p2_m1_a5 | P2B | c04_man,c08_dog | 122.3s | 81.47s | 2.88 | -38.1 | 1169766 | `h3_multichar_mc_p2_m1_a5.json` |
| mc_p2_m1_a6 | P2B | c02_boy,c09_robot | 123.2s | 81.99s | 11.98 | -40.0 | 2390993 | `h3_multichar_mc_p2_m1_a6.json` |
| mc_p2_m1_a8 | P2B | c07_cat,c08_dog | 122.3s | 81.21s | 12.6 | -33.5 | 1880921 | `h3_multichar_mc_p2_m1_a8.json` |
- P2A: n=8, wall_avg=69.7s, diff_avg=4.49
- P2B: n=4, wall_avg=122.8s, diff_avg=8.39
- P2C: n=2, wall_avg=235.5s, diff_avg=13.82

## Phase 3: 3人拡張（12/12成功）

- 内訳: 6グループ（G01〜G06）× M0 prompt-only（6本）＋ M1b multi-ref R2V（6本、キャラ参照3枚）。
  - G01 girl+boy+cat / G02 woman+man+robot / G03 oldwoman+oldman+dog / G04 girl+robot+dragon / G05 boy+cat+dog / G06 woman+oldwoman+dragon
- 全12本 `status=success`、864×480 / 124f / 音声あり。R2Vはクリーン再起動後に6本すべて成功（初回368.1s、以降128〜130s）。
- 検品用シート: `verify_multi_character/eval/inspect_p3.jpg`（12本、小サイズ `_small.jpg`）。
- 所見（数値・シート確認）:
  - M0 6グループすべて生成。g04（少女＋ロボ＋ドラゴン）はdiff5.30、g05（少年＋猫＋犬）2.60、g01 2.06。g02/g03は1前後と静かめ。
  - M1b 6グループすべて3人参照で生成成功。g04 diff11.19、g06 3.92、g01 3.58、g05 3.46、g02 3.18、g03 0.90。3人シーンでも人数維持・参照属性の反映を確認。
  - 明らかな人数欠落・融合が多数を占めるケースは確認されず、追加再実行は不要と判断（詳細な主観評価は継続課題）。
- ワークフロー化: 12本すべて `workflows/06_multi_character/three_person/` に生成・実環境ミラー済み
  - `piH3_1_5_DWD_B65_multichar_mc_p3_m0_g0*.json`（M0）
  - `h3_multichar_mc_p3_m1_g0*.json`（M1b）
- 全ワークフロー **263 JSON**（既存251＋Phase3 12）。

### Phase 3 全12本の実測テーブル
| ID | group | chars | wall | denoise | diff | audio mean | size | workflow |
|---|---|---|---:|---:|---:|---:|---:|---|
| mc_p3_m0_g01 | P3A | c01_girl,c02_boy,c07_cat | 261.8s | 45.5s | 2.06 | -26.4 | 1067133 | `piH3_1_5_DWD_B65_multichar_mc_p3_m0_g01.json` |
| mc_p3_m0_g02 | P3A | c03_woman,c04_man,c09_robot | 42.2s | 38.64s | 1.05 | -27.5 | 795738 | `piH3_1_5_DWD_B65_multichar_mc_p3_m0_g02.json` |
| mc_p3_m0_g03 | P3A | c05_oldwoman,c06_oldman,c08_dog | 42.1s | 38.79s | 0.94 | -32.3 | 819306 | `piH3_1_5_DWD_B65_multichar_mc_p3_m0_g03.json` |
| mc_p3_m0_g04 | P3A | c01_girl,c09_robot,c10_dragon | 42.1s | 38.55s | 5.3 | -26.6 | 1690500 | `piH3_1_5_DWD_B65_multichar_mc_p3_m0_g04.json` |
| mc_p3_m0_g05 | P3A | c02_boy,c07_cat,c08_dog | 42.1s | 38.59s | 2.6 | -28.1 | 1154772 | `piH3_1_5_DWD_B65_multichar_mc_p3_m0_g05.json` |
| mc_p3_m0_g06 | P3A | c03_woman,c05_oldwoman,c10_dragon | 42.1s | 38.55s | 1.64 | -27.9 | 1033518 | `piH3_1_5_DWD_B65_multichar_mc_p3_m0_g06.json` |
| mc_p3_m1_g01 | P3B | c01_girl,c02_boy,c07_cat | 368.1s | 94.86s | 3.58 | -30.7 | 1486718 | `h3_multichar_mc_p3_m1_g01.json` |
| mc_p3_m1_g02 | P3B | c03_woman,c04_man,c09_robot | 129.2s | 87.75s | 3.18 | -32.1 | 1425548 | `h3_multichar_mc_p3_m1_g02.json` |
| mc_p3_m1_g03 | P3B | c05_oldwoman,c06_oldman,c08_dog | 128.2s | 87.51s | 0.9 | -45.6 | 842241 | `h3_multichar_mc_p3_m1_g03.json` |
| mc_p3_m1_g04 | P3B | c01_girl,c09_robot,c10_dragon | 129.2s | 87.8s | 11.19 | -43.5 | 2598897 | `h3_multichar_mc_p3_m1_g04.json` |
| mc_p3_m1_g05 | P3B | c02_boy,c07_cat,c08_dog | 128.3s | 87.47s | 3.46 | -37.6 | 1355601 | `h3_multichar_mc_p3_m1_g05.json` |
| mc_p3_m1_g06 | P3B | c03_woman,c05_oldwoman,c10_dragon | 129.2s | 87.43s | 3.92 | -31.6 | 1299533 | `h3_multichar_mc_p3_m1_g06.json` |
- P3A: n=6, wall_avg=78.7s, diff_avg=2.27
- P3B: n=6, wall_avg=168.7s, diff_avg=4.37

## Phase 4: 5人最大（6/6成功）

- 内訳: T01（人間5人: girl,boy,woman,man,oldwoman）×M0/M1b、T02（混合5人: oldman,cat,dog,robot,dragon）×M0/M1b、隊形2（T01半円＋パン、T02一列＋引き）。
- 全6本 `status=success`、864×480 / 124f / 音声あり。R2Vはクリーン再起動後に4本すべて成功（初回370.8s、以降141〜142s）。
- 検品用シート: `verify_multi_character/eval/inspect_p4.jpg`（6本、`_small.jpg` も生成）。
- 所見（数値・シート確認）:
  - T01 M0 diff2.64 / T01 M1b diff7.05、T02 M0 diff2.79 / T02 M1b diff9.85。5人参照のR2Vでも処理可能（size2.16〜2.50MB、denoise99〜101s）。
  - 隊形: T01 formation diff19.99（パン）、T02 formation diff8.42（引き）。カメラ移動を含む5人シーンとして成立。
  - 明らかな人数欠落・融合が大多数を占めるケースは確認されず、追加再実行なし（詳細な主観評価は継続課題）。
- ワークフロー化: 6本すべて `workflows/06_multi_character/five_person/` に生成・実環境ミラー済み
  - `piH3_1_5_DWD_B65_multichar_mc_p4_t0*_m0.json`
  - `h3_multichar_mc_p4_t0*.json`
- 全ワークフロー **269 JSON**（既存263＋Phase4 6）。

### Phase 4 全6本の実測テーブル
| ID | group | chars | wall | denoise | diff | audio mean | size | workflow |
|---|---|---|---:|---:|---:|---:|---:|---|
| mc_p4_t01_formation | P4B | c01_girl,c02_boy,c03_woman,c04_man,c05_oldwoman | 370.8s | 104.59s | 19.99 | -42.1 | 2950499 | `h3_multichar_mc_p4_t01_formation.json` |
| mc_p4_t01_m0 | P4A | c01_girl,c02_boy,c03_woman,c04_man,c05_oldwoman | 250.6s | 46.0s | 2.64 | -27.4 | 1437131 | `piH3_1_5_DWD_B65_multichar_mc_p4_t01_m0.json` |
| mc_p4_t01_m1 | P4A | c01_girl,c02_boy,c03_woman,c04_man,c05_oldwoman | 141.3s | 99.74s | 7.05 | -42.5 | 2500337 | `h3_multichar_mc_p4_t01_m1.json` |
| mc_p4_t02_formation | P4B | c06_oldman,c07_cat,c08_dog,c09_robot,c10_dragon | 141.2s | 99.64s | 8.42 | -38.9 | 1989549 | `h3_multichar_mc_p4_t02_formation.json` |
| mc_p4_t02_m0 | P4A | c06_oldman,c07_cat,c08_dog,c09_robot,c10_dragon | 46.0s | 39.07s | 2.79 | -29.1 | 1437256 | `piH3_1_5_DWD_B65_multichar_mc_p4_t02_m0.json` |
| mc_p4_t02_m1 | P4A | c06_oldman,c07_cat,c08_dog,c09_robot,c10_dragon | 142.3s | 101.19s | 9.85 | -39.7 | 2161489 | `h3_multichar_mc_p4_t02_m1.json` |
- P4A: n=4, wall_avg=145.1s, diff_avg=5.58
- P4B: n=2, wall_avg=256.0s, diff_avg=14.20

## Phase 5: 拡張ノード・カメラ（10/10成功）

- 内訳: P5A AddGuide 2（P01/P02でframe0/60ガイド）、P5B ControlNet 4（Pose/Canny v2/Depth v2/Inpaint）、P5C FL2VA first/last 2（近づいてハイタッチ/離れる逆方向）、P5D Camera Motion LoRA 2（arc/pan、camera_motion 0.8＋Turbo4step＋style参照）。
- 全10本 `status=success`、864×480 / 124f / 音声あり。
- 検品用シート: `verify_multi_character/eval/inspect_p5.jpg`（10本、`_small.jpg` も生成）。
- 所見（数値・シート確認）:
  - AddGuide: p01 diff15.48、p02 diff15.53。フレーム指定ガイドで動き・配置制御が成立。
  - ControlNet: Pose wall443.7s/diff1.25、Canny wall338.2s/diff0.60、Depth wall189.3s/diff2.56。静的制御のため動きは小さいが2人制御として成立。
  - **Inpaint**: 初回・2回目は参照画像3枚＋source/mask/control動画＋Turbo LoRAの同時使用で `DEVICE_LOST` が再現したため、**Inpaint用condをスタイル参照1枚のみに軽量化**して再実行し成功（wall498.1s、denoise197.59s、diff4.19、1.52MB）。失敗時はMP4未生成のため削除対象なし。
  - FL2VA: close wall273.6s/diff4.35、part wall47.3s/diff3.70。端点の向き・逆行補間とも成功。
  - Camera LoRA: arc wall367.8s/diff12.77、pan wall129.3s/diff12.03。プロンプトのみのカメラよりLoRA併用でも意図した移動を確認。
- ワークフロー化: 10本すべて `workflows/06_multi_character/control_camera/` に生成・実環境ミラー済み
  - pi-H3系（FL2VA）: `piH3_1_5_DWD_B65_multichar_mc_p5_fl2va_*.json`
  - R2V/ControlNet系: `h3_multichar_mc_p5_*.json`
- 全ワークフロー **279 JSON**（既存269＋Phase5 10）。複数人検証WFは合計 **78本**（Phase0 12＋1 24＋2 14＋3 12＋4 6＋5 10）。

### Phase 5 全10本の実測テーブル
| ID | group | chars | wall | denoise | diff | audio mean | size | workflow |
|---|---|---|---:|---:|---:|---:|---:|---|
| mc_p5_cam_lora_arc | P5D | c03_woman,c04_man | 367.8s | 92.31s | 12.77 | -20.3 | 2045193 | `h3_multichar_mc_p5_cam_lora_arc.json` |
| mc_p5_cam_lora_pan | P5D | c05_oldwoman,c06_oldman | 129.3s | 87.44s | 12.03 | -20.8 | 1858830 | `h3_multichar_mc_p5_cam_lora_pan.json` |
| mc_p5_cn_canny | P5B | c01_girl,c02_boy | 338.2s | 165.29s | 0.6 | -30.8 | 886666 | `h3_multichar_mc_p5_cn_canny.json` |
| mc_p5_cn_depth | P5B | c01_girl,c02_boy | 189.3s | 146.04s | 2.56 | -34.2 | 1627979 | `h3_multichar_mc_p5_cn_depth.json` |
| mc_p5_cn_inpaint | P5B | c01_girl,c09_robot | 498.1s | 197.59s | 4.19 | -36.6 | 1522185 | `h3_multichar_mc_p5_cn_inpaint.json` |
| mc_p5_cn_pose | P5B | c01_girl,c02_boy | 443.7s | 169.35s | 1.25 | -31.4 | 1392383 | `h3_multichar_mc_p5_cn_pose.json` |
| mc_p5_fl2va_close | P5C | c01_girl,c02_boy | 273.6s | 50.82s | 4.35 | -24.6 | 1202001 | `piH3_1_5_DWD_B65_multichar_mc_p5_fl2va_close.json` |
| mc_p5_fl2va_part | P5C | c01_girl,c02_boy | 47.3s | 43.56s | 3.7 | -27.4 | 1244668 | `piH3_1_5_DWD_B65_multichar_mc_p5_fl2va_part.json` |
| mc_p5_guide_p01 | P5A | c01_girl,c02_boy | 227.7s | 92.88s | 15.48 | -37.7 | 2496455 | `h3_multichar_mc_p5_guide_p01.json` |
| mc_p5_guide_p02 | P5A | c03_woman,c04_man | 135.3s | 92.77s | 15.53 | -27.4 | 2578815 | `h3_multichar_mc_p5_guide_p02.json` |
- P5A: n=2, wall_avg=181.5s, diff_avg=15.50
- P5B: n=4, wall_avg=367.3s, diff_avg=2.15
- P5C: n=2, wall_avg=160.5s, diff_avg=4.03
- P5D: n=2, wall_avg=248.6s, diff_avg=12.40
