# workflows/ 管理ポリシー（MiniMax H3 / xePiflowH3-B65）

最終更新: 2026-12-30 / 総数: 279 JSON（既存検証）+ 07_3min_silent_film 68 JSON（probe 56: GUI 28 + API 28、full 12: GUI 6 + API 6）+ 08_thirdparty_ext 16 JSON（A0/A0-4: alissonerdx 4 + singularity 1、A1 EverWorld-Omni: everworld 3、A2 fast-motion: singularity 8。詳細 `../docs/verification/08_thirdparty_ext/THIRD_PARTY_EXT_RESULTS_ja.md` / `FAST_MOTION_RESULTS_ja.md`）

このディレクトリは、検証済み ComfyUI ワークフローJSONの**正本（single source of truth）**です。
実行環境である `$XEPI_ROOT/ComfyUI/user/default/workflows/` には、**同じ相対パス・同じ階層**でミラー配置します。

## ディレクトリ構成

```text
workflows/
├── README.md
├── 00_base/                              # 3本: 基礎テンプレート
├── 01_long_duration/                     # 5本: 尺の検証（〜15秒、I2V継続）
├── 02_express_s0_prompt_matrix/          # 38本: Stage 0 プロンプト表現マトリクス
├── 03_express_s1/
│   ├── embeddings/                       # 10本: Embeddings
│   ├── loras/                            # 27本: LoRA 24本 + カテゴリbase 3本
│   └── standard/                         # 4本: 標準経路 Turbo（LightX2V/larry/rzgar）
├── 04_express_s2/
│   ├── r2v_core/                         # 6本: R2Vコア（identity/style/video/audio/AddGuide）
│   ├── r2v_loras/                        # 6本: R2V LoRA 5本 + 20step比較
│   └── controlnet/                       # 4本: ControlNet Union 2.0 / Inpaint
├── 05_anime_acting/
│   ├── character_style/                  # 40本: アニメ検証 Phase 1（10キャラ×4スタイル）
│   ├── expression/                       # 58本: アニメ検証 Phase 2（表現・感情・遷移・微表情）
│   # 予定: acting/ (Phase 3), movement/ (Phase 4), integration/ (Phase 5)
├── 06_multi_character/
│   ├── methods/                          # 12本: 複数人検証 Phase 0（M0〜M4方式互換性テスト）
│   ├── conversation/                     # 24本: 複数人検証 Phase 1（2人会話・関係性・カメラ）
│   ├── action/                           # 14本: 複数人検証 Phase 2（2人アクション・相互作用・カメラ）
│   ├── three_person/                     # 12本: 複数人検証 Phase 3（3人グループ×M0/M1b）
│   ├── five_person/                      # 6本: 複数人検証 Phase 4（5人最大・T01/T02・隊形）
│   └── control_camera/                   # 10本: 複数人検証 Phase 5（AddGuide/ControlNet/FL2VA/Camera LoRA）
├── 07_3min_silent_film/
│   ├── probe/cuts/                       # 28本: Stage 1 22f R2Vアセット準拠プローブ（GUI）
│   ├── probe/api/                        # 28本: 同APIプロンプトグラフ
│   ├── full/cuts/                        # 6本: Stage 2 本生成パイロット（GUI）
│   └── full/api/                         # 6本: 同APIプロンプトグラフ
├── 08_thirdparty_ext/                    # 16本: 第三者拡張（A0/A0-4/A1/A2 検証済み。合格分のみ）
│   ├── singularity/                      # 9本: Singularity V3（style 1 + A2 fast-motion 代表 8）
│   ├── alissonerdx/                      # 4本: Character Swap v1.1（8step / 4step）、LMS r64、LMS repair
│   └── everworld/                        # 3本: EverWorld-Omni-1.0（t2va / ref2va 合格、compose2va 条件付き参考）
├── 09_fast_motion_short/                 # 12本: 高速モーション短編の検証素材（背景実写×人物アニメ・急寄り/パルクール/SB代表）
└── 10_shot_direction/                    # 6本: 演出深度の高いカット（参照級 3 + 参照-1 3）
```

| フォルダ | 本数 | 内容・代表例 |
|---|---:|---|
| `00_base/` | 3 | `piH3_1_5_DWD_B65_cached.json` / `_full.json` / `piH3_encode_cond_B65.json`。全pi-H3系ワークフローの複製元・builderの参照元 |
| `01_long_duration/` | 5 | `piH3_1_5_DWD_B65_cached_209f_8.7s.json` 〜 `_362f_15.1s_768x448.json`、`piH3_1_5_DWD_B65_i2v_continuation_cached.json` |
| `02_express_s0_prompt_matrix/` | 38 | Stage 0（S0-A〜S0-I: プロンプト形式、カット、カメラ、台詞・音声、画面文字、スタイル、FL2VA/L2VA、アスペクト、2/4step） |
| `03_express_s1/embeddings/` | 10 | Stage 1 Embeddings `e01`〜`e10` |
| `03_express_s1/loras/` | 27 | Stage 1 LoRA 24本（`s1_l_*`）＋カテゴリbase（`s1_base_*` 3本） |
| `03_express_s1/standard/` | 4 | 標準経路 Turbo 4本（`h3_express_s1_std_*`） |
| `04_express_s2/r2v_core/` | 6 | R2Vコア6ケース（identity / style_base / style_lora / video / audio / addguide） |
| `04_express_s2/r2v_loras/` | 6 | R2V LoRA 5本（charswap / crossview / anime2real / wushu / motion8）＋ `identity_20step` |
| `04_express_s2/controlnet/` | 4 | ControlNet Union 2.0（Canny / Depth / Pose / Inpaint） |
| `05_anime_acting/character_style/` | 40 | アニメ演技検証 Phase 1: 10キャラ（老若男女・動物・人外）×4スタイル（cel/water/sketch/R2V） |
| `05_anime_acting/expression/` | 58 | アニメ演技検証 Phase 2: 8感情×4スタイル(32)＋キャラ別表現(10)＋感情遷移(8)＋微表情(8) |
| `05_anime_acting/{acting,movement,integration}/` | 予定 | Phase 3〜5の成功ケースを検証直後に配置（`../docs/verification/05_anime_acting/ANIME_ACTING_PLAN_ja.md` 参照） |
| `06_multi_character/methods/` | 12 | 複数人検証 Phase 0: M0 prompt-only / M1a-c multi-ref R2V / 3人・5人 / AddGuide / ControlNet / FL2VA |
| `06_multi_character/conversation/` | 24 | 複数人検証 Phase 1: 12ペア会話・関係性(M0)＋代表8ペア(M1b)＋カメラ4 |
| `06_multi_character/action/` | 14 | 複数人検証 Phase 2: 2人アクション(M0 8＋M1b 4)＋カメラ2 |
| `06_multi_character/three_person/` | 12 | 複数人検証 Phase 3: 6グループ×M0/M1b（3人シーン） |
| `06_multi_character/five_person/` | 6 | 複数人検証 Phase 4: 5人最大（T01/T02×M0/M1b＋隊形2） |
| `06_multi_character/control_camera/` | 10 | 複数人検証 Phase 5: AddGuide2・ControlNet4・FL2VA2・Camera LoRA2 |
| `07_3min_silent_film/probe/` | 56 | 3分無声水彩アニメ Stage 1: 22fアセット準拠プローブ（GUI `cuts/` 28 + API `api/` 28）。詳細は `07_3min_silent_film/README.md` |
| `07_3min_silent_film/full/` | 12 | 3分無声水彩アニメ Stage 2: 本生成パイロット6カット（GUI `cuts/` 6 + API `api/` 6）。詳細は `07_3min_silent_film/README.md` |
| `08_thirdparty_ext/alissonerdx/` | 4 | A0/A0-4 第三者拡張（Alissonerdx）: `h3_tp_charswap_v11.json`（8step+DMD）/ `h3_tp_charswap_v11_4step.json`（4step+turbo, 高速・格子少）/ `h3_tp_lms_v1.json`（LMS r64 1.0, 4step）/ `h3_tp_lms_repair.json`（repair fro99 第二パス, 4step） |
| `08_thirdparty_ext/singularity/` | 9 | A0-4: `h3_tp_singularity_v3_style.json`（Singularity V3 本体。style 系・速い動き（wushu）とも**人間目視で高評価**＝RESULTS §9.6 で判定修正）。**A2 fast-motion 代表 8本**（`h3_tp_singularity_v3_a2_{m5_pier_throw,m9_mountain_cloth,p2_beach_wave_splash,p5_pool_dive,s6_dog_beach_run,x1_anime_man_gym_punch,x2_watercolor_boy_forest_dash,x6_watercolor_oldwoman_park_spin}.json`、864×480/124f/seed42/4step+turbo4step）。詳細 `../docs/verification/08_thirdparty_ext/FAST_MOTION_RESULTS_ja.md` |
| `08_thirdparty_ext/everworld/` | 3 | A1 EverWorld-Omni-1.0（single-file, 6step lcm, 768×448/124f）: `h3_tp_omni_t2va.json` / `h3_tp_omni_ref2va.json`（合格）/ `h3_tp_omni_compose2va.json`（**条件付き参考**・PSNR 20dB 弱アンカー）。外部 turbo LoRA 禁止・H3 LoRA は adaln 非互換（§10） |
| `09_fast_motion_short/` | 12 | 高速モーション短編の検証素材（カタログ型・作品は固めない。**完了 2026-12-30**）: StyleMix 既定方式(a) 2本 `h3_pk_sm_a_{wa,wb}.json`、**急寄り** `h3_pk_cam_{pushin,snapzoom}.json` ＋ `cam_whip`、パルクール `h3_pk_mv_{vault,leap,wallrun}.json`、起承転結 3型の起 `h3_pk_sb{1,2,3}_c1.json`、キャラ×世界 `h3_pk_cw_ch1.json`。条件: 背景実写×人物アニメ、Singularity V3 / `ref2v_turbo_4step` / 4step / 864×480・124f・seed42、R2V cond `cond_r2v/pk_*.pt`。結果: `../docs/verification/09_fast_motion_short/FAST_MOTION_SHORT_RESULTS_ja.md` |
| `10_shot_direction/` | 6 | 演出深度の高いカット（2段カメラ＋出現/反応/insert/前景レイヤー。**完了 2026-12-30**）: **参照級** `h3_rd_r1_pursuer_night.json` / `h3_rd_r5_steam_reveal.json` / `h3_rd_r6_shadow_wall.json`（depth 6）、参照−1 `h3_rd_i2_key_grab.json` / `h3_rd_f1_pipe_through.json` / `h3_rd_f4_steam_emerge.json`（depth 5）。条件: 背景実写×人物アニメ、Singularity V3 / `ref2v_turbo_4step` / 4step / 864×480・124f・seed42、R2V cond `cond_r2v/rd_*.pt`。結果: `../docs/verification/10_shot_direction/SHOT_DIRECTION_RESULTS_ja.md` |

> **09 / 10 の WF は検証素材**（キャラ ch1–ch6・世界観 W-A/B/C は検証用デザイン）。**本編はキャラ・舞台を完全にゼロベースで刷新する**（2026-12-30 決定）ため、本編では新デザインで **cond を再エンコード**して使う。作り方（R2V refs・4step Singularity V3・I2V 継続・演出指針）だけを継承。詳細 `../docs/verification/10_shot_direction/SHOT_DIRECTION_RESULTS_ja.md` §14。

## 配置・命名ポリシー

1. **ルート直下にJSONを置かない**  
   `workflows/` 直下は `README.md` と番号付きフォルダのみ。新しいワークフローは必ず該当フェーズ／カテゴリのフォルダへ入れる。
2. **分類は検証フェーズとケース種別で決める**  
   - 基礎・共通テンプレート → `00_base/`
   - 尺・継続の検証 → `01_long_duration/`
   - 表現検証 Stage 0/1/2 → `02_` / `03_` / `04_` 配下。Stage 2 は `r2v_core` / `r2v_loras` / `controlnet` に分ける。
   - 迷った場合は近いカテゴリへ仮置きせず、このREADMEの分類表を更新してからフォルダを追加する。
3. **ファイル名は既存の接頭辞・ケースIDを維持する**  
   - pi-H3 1.5 DWD（FL2VA）系: `piH3_1_5_DWD_B65_*.json`、表現系は `piH3_1_5_DWD_B65_express_<phase>_<key>.json`
   - 標準経路 / R2V / ControlNet 系: `h3_express_<phase>_<key>.json`
   - 既存ファイルの見た目だけのリネームは禁止（結果ドキュメント・コミット履歴・GUIの参照が切れるため）。仕様変更時は新しいケース名を付けるか、`_v2` を付けて旧版を `99_archive/` に退避する。
4. **正本はリポジトリ、実行環境はミラー**  
   - 正本: `~/xePiflowH3-B65/workflows/`
   - ミラー: `$XEPI_ROOT/ComfyUI/user/default/workflows/`（同一相対パス）
   - 生成スクリプトは両方へ同時に書き込む。**実環境側を直接編集しない**。手作業で追加・修正した場合は、必ず同じ相対パスへ両方コピーする。
5. **検証済み（合格）のみ配置する**  
   - `status=success`、映像・音声・尺などを確認し、合格判定したものだけを配置する。
   - 不合格・実験中・一時ファイルはリポジトリに置かない（`$XEPI_ROOT/verify_express/` や `/tmp` を使用）。
   - 各JSONの `MarkdownNote`（B65 Notes）に、検証日 / status / wall / denoise秒 / 出力 / 入力素材 / cond名またはsha1 / LoRA名・強度 / steps / 既知の注意を記載する。
6. **追加時の更新セット**  
   ワークフロー追加・変更時は次を同じコミットに含める:
   - ワークフローJSON（リポジトリ＋実環境ミラー）
   - 対応する結果ドキュメント（`../docs/verification/02_expressiveness/EXPRESSIVENESS_RESULTS_ja.md`、`../docs/verification/02_expressiveness/LORA_MATRIX_ja.md`、`../docs/verification/01_long_duration/LONG_DURATION_RESULTS_ja.md` など）
   - このREADMEの本数・インベントリ（増減があった場合）
   - 必要なら生成スクリプト・プロンプト・マニフェスト
7. **アーカイブ**  
   廃止・置換したワークフローは削除せず、必要になった時点で `99_archive/` を作成して理由・日付が分かる名前で退避する。検証済み履歴は消さない。
8. **GUIでの見え方**  
   ComfyUI 左サイドバーの Workflows はこの階層をそのまま表示する（F5で再読込）。サブフォルダを開いて利用する。

## 生成スクリプトとの対応

| スクリプト | 出力先 |
|---|---|
| `python3 scripts/make_b65_workflows.py` | `00_base/` |
| `python3 scripts/make_long_workflows.py` | `01_long_duration/` |
| `python3 scripts/make_expressiveness_workflows.py --phase s0` | `02_express_s0_prompt_matrix/` |
| `python3 scripts/make_expressiveness_workflows.py --phase s1` | `03_express_s1/{embeddings,loras,standard}/`（ケースIDで自動振り分け） |
| `python3 scripts/make_expressiveness_workflows.py --phase s2` | `04_express_s2/{r2v_core,r2v_loras,controlnet}/`（manifestのgroup `R2V`/`RL`/`CN`で自動振り分け） |
| `python3 scripts/make_anime_workflows.py --phase p1\|p2\|p3\|p4\|p5` | `05_anime_acting/{character_style,expression,acting,movement,integration}/`（成功結果から即時生成、名前は `piH3_1_5_DWD_B65_anime_<id>.json` / `h3_anime_<id>.json`） |
| `python3 scripts/make_multichar_workflows.py --phase p0\|p1\|p2\|p3\|p4\|p5` | `06_multi_character/{methods,conversation,action,three_person,five_person,control_camera}/`（名前は `piH3_1_5_DWD_B65_multichar_<id>.json` / `h3_multichar_<id>.json`） |
| `python3 scripts/make_thirdparty_workflows.py --phase a0` | `08_thirdparty_ext/{singularity,alissonerdx}/`（合格分のみ。名前は `h3_tp_<key>.json`） |
| `python3 scripts/make_thirdparty_workflows.py --phase a2 --manifest prompts/fast_motion/a2_manifest.json` | `08_thirdparty_ext/singularity/h3_tp_singularity_v3_a2_<id>.json`（A2 合格分のみ。`wf: true` のケースを生成） |
| `python3 scripts/make_pk_workflows.py --manifest prompts/film_steam/pk_manifest.json` | `09_fast_motion_short/h3_pk_<id>.json`（09 合格分のみ。`wf: true` を都度生成・ミラー） |
| `python3 scripts/make_rd_workflows.py --manifest prompts/shot_direction/rd_manifest.json` | `10_shot_direction/h3_rd_<id>.json`（10 合格分のみ。R2V のみ／I2V 継続は対象外） |
| `python3 scripts/make_omni_workflows.py` | `08_thirdparty_ext/everworld/`（EverWorld-Omni: `h3_tp_omni_{t2va,ref2va,compose2va}.json`） |

- すべての builder は `$XEPI_ROOT/ComfyUI/user/default/workflows/` の同じ相対パスへも自動配置する。
- 基礎テンプレートの参照元は `00_base/piH3_1_5_DWD_B65_cached.json` / `_full.json`。移動・改名すると builder が壊れるため特に注意。

## 未作成・今後の配置予定

- `05_anime_acting/acting/`（Phase 3 演技）、`movement/`（Phase 4 動き）、`integration/`（Phase 5 統合）— 各ケース成功直後に `scripts/make_anime_workflows.py --phase pX` で生成・ミラー
- 複数人検証 `06_multi_character/` は Phase 0〜5 完了（methods 12 / conversation 24 / action 14 / three_person 12 / five_person 6 / control_camera 10＝計78本）
- `03_express_s1/` 配下: Latent Upscaler 検証WF（`h3_express_s1_latent_upscale*.json` を予定）
- `01_long_duration/` 配下: Anti-Burn 継続WF（`piH3_1_5_DWD_B65_i2v_continuation_cached_antiburn.json` を予定）
- `04_express_s2/r2v_loras/` 等: 追加のR2V応用・目視評価後の派生WF
- `08_thirdparty_ext/`: A0（2026-12-29）＋追試 A0-4＋A1 EverWorld-Omni（同日深夜）＋A2 fast-motion（12-30 未明）完了。採用 16本: `alissonerdx/h3_tp_charswap_v11.json`（8step+DMD）、`h3_tp_charswap_v11_4step.json`（4step 高速版）、`h3_tp_lms_v1.json`、`h3_tp_lms_repair.json`、`singularity/h3_tp_singularity_v3_style.json`、`everworld/h3_tp_omni_t2va.json` / `h3_tp_omni_ref2va.json`（合格）、`h3_tp_omni_compose2va.json`（条件付き参考）、**A2 `singularity/h3_tp_singularity_v3_a2_*.json` 8本**（動き分類代表）。LMS latent upscaler は 1296×720 で成功したが GUI WF は未作成（記録のみ）。詳細: `../docs/verification/08_thirdparty_ext/THIRD_PARTY_EXT_RESULTS_ja.md` §9・§10、`FAST_MOTION_RESULTS_ja.md`。第三者の example WF JSON 自体は取り込まない

関連ドキュメント: `../docs/verification/02_expressiveness/EXPRESSIVENESS_PLAN_ja.md`、`../docs/verification/02_expressiveness/EXPRESSIVENESS_RESULTS_ja.md`、`../docs/verification/02_expressiveness/LORA_MATRIX_ja.md`、`../docs/verification/01_long_duration/LONG_DURATION_RESULTS_ja.md`、`/home/kage/ComfyUI/RUNBOOK.md`
