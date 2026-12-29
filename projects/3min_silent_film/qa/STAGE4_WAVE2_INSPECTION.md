# Stage 4 Wave 2 検品サマリー（2026-12-25）

対象: Wave 2 = S5-C1, S5-C2, S6-C2, S6-C3, S7-C1 (209f), S7-C2, S8-C1, S8-C2 の8カット（124f×7＋209f×1）
**確定（2026-12-25 人間承認済み）**: 下記8候補を `$XEPI_ROOT/verify_film/stages/04_wave2/approved/` に保存
（`S5-C1_7901_s4v2s01.mp4` / `S5-C2_9902_s4s03.mp4` / `S6-C2_9903_s4s03.mp4` / `S6-C3_7904_s4s01.mp4` /
`S7-C1_7905_s4s01.mp4` / `S7-C2_7906_s4s01.mp4` / `S8-C1_7907_s4s01.mp4` / `S8-C2_7908_s4s01.mp4`）。
`results/stage4_wave2_final_selection.json` に承認記録、`results/cut_status.json` に `stage4_wave2` セクション追加、
レポート `results/stage4_wave2_stage_report.json` / `verify_film/stages/04_wave2/stage_report.json`。シートは `04_wave2/sheets/`。

## 0. 人間ゲート結果とリテイク（2026-12-25）

- 人間ゲートで **S5-C1 Loop1（`S5-C1__s4s01`）がNG**: 動画の初期フレームに**キャラクター設定シート c01 の姿（正面立ち・手を胸の前で組む・白紙背景）がそのまま出ていた**。他7カット（S5-C2/S6-C2/S6-C3/S7-C1/S7-C2/S8-C1/S8-C2）はOK。
- **参照画像の複製検品（ref_replica）を新設**（`prompts/shared/reference_policy.json` / `scripts/check_ref_replica.py` / `docs/verification/07_3min_silent_film/INSPECTION_METHOD_ja.md` 8章）:
  - no_replica（そのままはNG）: キャラ設定シート c01/c02/c10、girl_head_bob、girl_small_hands
  - anchor_ok（ほぼそのままOK）: whale_main、bg1/bg2/bg3、prop1
  - `ref_replica:*` が付いた候補は他項目が合格でも**不合格（リテイク必須）**。`select_stage2_candidates.py` が自動で読込。
  - Loop1 24候補へ適用: 検出は S5-C1 の3候補のみ（g=0.54/0.90/0.71 vs c01）。他21候補・Stage 2/3 は検出0。
- **S5-C1 Loop2（`stage4_wave2_v2`、`prompts/cuts_s4_v2/`、cond `s4w2v2_S5-C1`）**: 「子どもは後ろ姿で坂を歩く／設定シートの正面立ち・手組み・白紙背景を描かない」を明示して3候補再生成。
  - Tier0 3/3 OK、mech 3/3 フラグなし、ArtiMuse 参考
  - 複製チェック: `s4v2s01` ok (g=0.009) / `s4v2s03` ok (g=0.123) / `s4v2s02` **FLAG** (g=0.513 vs c01)
  - 8B 6f×3本（484秒）: s4v2s01 は script 3/6・girl identity 1/6（後ろ姿で白襟/靴/髪型が見えないフレーム起因）
  - **32B単一フレーム 2問: yes / yes**（後ろ姿で坂を登る2人＋淡い虹色のクジラ／設定シート複製なし）
  - 採用候補: **`S5-C1__s4v2s01`**（`results/stage4_wave2_v2_arbitration_32b_frames.json`）
生成: R2V（Ref2VA + Turbo4step + 独立素材参照）、Stage-1 承認 rank-1 プロンプト + 本生成ビート（`prompts/cuts_s4/`）

## 1. Loop 1（8カット×3シード = 24候補、stage4_wave2）

- 生成: 24/24 success（124f ≒140〜158s、209f ≒272s）。`results/stage4_wave2_generate_results.jsonl`
- Tier0: **24/24 OK** / mech: **24/24（フラグなし）**
- L1 8B 1問1答 6f×24本: 24/24、**4,338秒（72分）** `results/stage4_wave2_frame_vlm_8b.json`
- L3 ArtiMuse（参考）: 144枚 `results/stage4_wave2_artimuse.json`
- ランキング: `results/stage4_wave2_selection.json`、`qa/STAGE4_WAVE2_CANDIDATES.md`
- 比較シート `stages/stage4_wave2/compare/`（8枚）、人間ゲートシート `stages/stage4_wave2/human_review/`（8枚）
- **L4 32B 単一原寸フレーム仲裁（9問・997秒）: 9/9 yes** `results/stage4_wave2_arbitration_32b_frames.json`
  - S5-C1 s4s01: hill_climb_whale yes（丘を登る2人＋淡い虹色のクジラ）
  - S5-C2 s4s03: breath_pause yes（立ち止まり息を整え、少年が顔を上げる＋雲間のクジラ）
  - S6-C2 s4s03: dragon_beside_whale yes（ドラゴンがクジラの隣を飛び、下に2人）
  - S6-C3 s4s01: dragon_joins_pair yes（ドラゴンが2人の横へ、少女微笑み・少年うなずき＋上空のクジラ）
  - S7-C1 s4s01: cloud_push yes（ドラゴンが鼻と翼で雲を押し、クジラは淡い虹色水彩）
  - S7-C2 s4s01: light_gap yes（雲の切れ目と光、クジラが光へ、ドラゴン翼広げ）
  - S8-C1 s4s01: hilltop_wide yes（3人の後ろ姿＋風＋クジラの弧）
  - S8-C2 s4s01: hand_reach_stop yes / hand_ownership yes（少女の小さな手・黄色袖・空中で停止・同一人物）

## 2. Wave 2 最終選好（人間承認待ち）

| Cut | 候補 | seed | 32B | ArtiMuse |
|---|---|---:|---|---:|
| S5-C1 | `S5-C1__s4v2s01`（Loop2、Loop1 `s4s01` は ref_replica でNG） | 7901 | yes/yes | 43.9 |
| S5-C2 | `S5-C2__s4s03` | 9902 | yes | 50.18 |
| S6-C2 | `S6-C2__s4s03` | 9903 | yes | 44.85 |
| S6-C3 | `S6-C3__s4s01` | 7904 | yes | 51.35 |
| S7-C1 | `S7-C1__s4s01` | 7905 | yes | 44.57 |
| S7-C2 | `S7-C2__s4s01` | 7906 | yes | 45.87 |
| S8-C1 | `S8-C1__s4s01` | 7907 | yes | 54.28 |
| S8-C2 | `S8-C2__s4s01` | 7908 | yes | 51.64 |

- 集約: `results/stage4_wave2_final_selection.json`、`results/stage4_wave2_stage_report_draft.json`
- 人間ゲートシート: `$XEPI_ROOT/verify_film/stages/stage4_wave2_final/human_review/<Cut>.jpg`（8枚）
- 比較シート: `.../stage4_wave2_final/compare/<Cut>_candidates.jpg`
- **再生成ループ（Loop2）は不要**: 32B仲裁 9/9 yes、Tier0/mech 全OK。

## 3. 既知の注意

- 8Bの `script_fidelity` は1フレーム設問のためフル尺では低く出やすい（Stage 2/3 と同じ）。S7-C1/S7-C2/S8-C2 は 8B script 0/6 だが、32B単一フレームでは yes（S7-C1は「ドラゴンが雲を押す」、S7-C2は「雲の切れ目と光」、S8-C2は「手が空中で止まる」を確認）。
- S8-C2 は8Bで `character_identity:girl` 0/6・hand/role/arm に一部フラグ（顔が小さい/後ろ姿のフレーム起因）。32Bの hand_reach_stop / hand_ownership は yes。人間ゲートで手と人物の同一性を確認する。
- S7-C1/S7-C2 は「少年・少女が下で小さい」ため8Bの identity フラグが多い（フレーム欠落起因）。32Bで動作ビートを確認済み。
