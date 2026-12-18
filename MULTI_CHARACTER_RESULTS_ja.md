# 複数人シーン検証（st_sketch）結果（2026-12-18〜）

計画: `MULTI_CHARACTER_PLAN_ja.md` / ワークフロー: `workflows/06_multi_character/` / 評価データ: `$XEPI_ROOT/verify_multi_character/`

## 進捗サマリー

| Phase | 内容 | 本数 | 状態 | ワークフロー |
|---|---|---:|---|---|
| 0 | 方式互換性・基盤テスト（M0〜M4、2/3/5人、AddGuide/CN/FL2VA） | 12 | **12/12成功** | 12本生成・ミラー済み |
| 1 | 2人会話・関係性 | 24 | 未実施 | — |
| 2 | 2人アクション・相互作用 | 14 | 未実施 | — |
| 3 | 3人拡張 | 12 | 未実施 | — |
| 4 | 5人最大 | 6 | 未実施 | — |
| 5 | 拡張ノード・カメラ | 10 | 未実施 | — |

## Phase 0: 準備・方式互換性テスト（12/12成功）

### 事前生成した素材
- `input/multichar/cn_pose_2p_864.mp4` / `cn_canny_2p_864.mp4` / `cn_depth_2p_864.mp4`（既存の1人制御動画を左右分割＋反転合成した2人用制御動画、864×480/124f）
- `input/multichar/fl2_2p_first.png` / `fl2_2p_last.png`（Animagine XL 4.0で生成した2人用FL2VA端点画像、1024×1024）
- `prompts/multi_character/styles/st_sketch_multi_r2v.txt`（マルチリファレンス用R2Vテンプレート）
- 生成スクリプト: `make_multichar_prompts.py`、`make_multichar_workflows.py`、`verify_multichar.py`（`verify_anime.py` を共用し、`--style`/ControlNet/frame対応を追加）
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
| mc_p0_m3_canny_2p | M3 ControlNet Canny 2人（合成制御動画） | 412.5s | 171.65s | 5.11 | 2,000,600 | `h3_multichar_mc_p0_m3_canny_2p.json` |
| mc_p0_m3_depth_2p | M3 ControlNet Depth 2人（合成制御動画） | 189.3s | 145.83s | 7.96 | 3,763,747 | `h3_multichar_mc_p0_m3_depth_2p.json` |
| mc_p0_m3_pose_2p | M3 ControlNet Pose 2人（合成制御動画） | 187.2s | 144.71s | 1.10 | 1,197,816 | `h3_multichar_mc_p0_m3_pose_2p.json` |
| mc_p0_m4_fl2va_2p | M4 FL2VA first/last 2人＋sketch LoRA | 269.4s | 52.17s | 4.04 | 1,180,001 | `piH3_1_5_DWD_B65_multichar_mc_p0_m4_fl2va_2p.json` |

- 全件 `status=success`、864×480 / 124f / 24fps、音声あり。wallは初回モデルロードを含む（例: M1初回347.5s→以降129〜206s、4step初回232.9s）。
- 全12本のコンタクトシート: `$XEPI_ROOT/verify_multi_character/eval/contact_p0_all12.png`（小サイズ確認用 `.jpg` も作成）

### 目視・方式比較の所見（初期確認）
- **M0 prompt-only（2step/4step）**: 2人（少女＋少年）が同じ画面に描画され、ハイタッチの動作も成立。4stepは音声平均 -23.3dB と2step(-29.1dB)より強め。
- **M1a/M1b/M1c（multi-ref R2V）**: すべて2人を維持し、キャラクターシートの服色（黄ワンピース／青Tシャツ）が反映。sketch LoRA と Ref2VA の併用（M1b/M1c）もロード・生成成功。M1の3案は初期確認ではスタイル・人数とも大きな差はなく、速度はM1b/M1cがやや有利（初回ロードを除く）。Phase1以降の主軸は **M1b（sketch LoRA＋キャラ参照）** を基本とし、必要に応じM1cを併用する。
- **3人・5人（M1b）**: 3人（少女＋少年＋猫）は3者とも確認。5人（T01）も5人全員が画面内に登場し、人数維持の初期成立を確認（顔・服の細部は今後の詳細評価対象）。
- **M2 AddGuide**: 2人＋フレーム指定ガイドで成功。diff 14.63と動きが大きめで、配置/登場制御の効果を確認（詳細な位置一致は要評価）。
- **M3 ControlNet**: Canny/Depth/Poseすべて生成成功。Poseは2人のハイタッチ構図が明瞭（diff 1.10と安定）。Canny/Depthは合成制御動画の影響で破綻・重複気味の可能性があり、Phase1以降の本採用は詳細評価後に判断。
- **M4 FL2VA**: 2人のfirst/last（離れて立つ→ハイタッチ）で生成成功。スタイル・端点一致の詳細は要評価。
- **運用**: Pi-H3系→R2V→ControlNet→FL2VAの切替ごとにクリーン再起動を実施し、全12本がGPUエラーなしで成功。R2Vは参照画像2〜5枚でも安定。5人参照はdenoise101s・size2.37MBで処理可能だった。

### ワークフロー化（随時実施）
- 成功12本すべてを `workflows/06_multi_character/methods/` に生成し、実環境 `$XEPI_ROOT/ComfyUI/user/default/workflows/06_multi_character/methods/` へ同階層ミラー済み。
  - pi-H3系（M0/FL2VA）: `piH3_1_5_DWD_B65_multichar_mc_p0_*.json`
  - R2V/ControlNet系: `h3_multichar_mc_p0_*.json`
- `workflows/README.md` を更新（総数213、06_multi_character階層・生成コマンド・予定Phaseを追記）。
- 生成コマンド: `python3 make_multichar_workflows.py --phase p0 --skip-existing`

## 次のステップ
- Phase 1: 2人会話・関係性（24本）— 12ペア M0＋代表8ペア M1b＋カメラ4
- Phase 2: 2人アクション・相互作用（14本）
- Phase 3: 3人拡張（12本）
- Phase 4: 5人最大（6本）
- Phase 5: 拡張ノード・カメラ（10本）
- M1b主軸で進め、Canny/Depthの本採用可否とAddGuide/FL2VAの詳細評価をPhase1の前に確認する。
