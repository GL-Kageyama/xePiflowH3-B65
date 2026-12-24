# Stage 3 Wave 1 検品サマリー（2026-12-25）

対象: Wave 1 = S1-C2 (124f), S2-C2 (124f), S3-C1 (124f), S4-C1 (209f), S4-C2 (124f)
**確定（2026-12-25 人間承認済み）**: 下記5候補を `$XEPI_ROOT/verify_film/stages/03_wave1/approved/` に保存
（`S1-C2_7601_s3s01.mp4` / `S2-C2_7602_s3s01.mp4` / `S3-C1_8801_s3v2s02.mp4` / `S4-C1_8802_s3v2s02.mp4` /
`S4-C2_8803_s3v2s02.mp4`）。`results/stage3_wave1_final_selection.json` に承認記録、
`results/cut_status.json` に `stage3_wave1` セクション追加、レポート `results/stage3_wave1_stage_report.json` /
`verify_film/stages/03_wave1/stage_report.json`。シートは `03_wave1/sheets/`。
生成: R2V（Ref2VA + Turbo4step + 独立素材参照）、Stage-1 承認 rank-1 プロンプト + 本生成ビート

## 1. Loop 1（5カット×3シード = 15候補、stage3_wave1）

- 生成: 15/15 success（124f ≒130〜136s、209f ≒254〜260s）。
  ※ 2026-12-24 23:32 にマシン再起動があり S3-C1 s03 が0バイトで中断 → 0バイト削除し、H3再起動後に残り7本を再生成（`GENERATE_DONE ok=7 fail=0 skip=8`）。
- Tier0: 15/15 OK / mech: 15/15（`composition_low` 1件: S1-C2 s03）
- L1 8B 1問1答 6f×15本（1,763秒）、L3 ArtiMuse 参考（90枚）。
- ランキング提案: `results/stage3_wave1_selection.json`、`qa/STAGE3_WAVE1_CANDIDATES.md`、
  比較シート `stages/stage3_wave1/compare/`、人間ゲートシート `stages/stage3_wave1/human_review/`。
- L4 32B 単一原寸フレーム 10問（924秒）: `results/stage3_wave1_arbitration_32b_frames.json`
  - **S1-C2 s3s01**: whale_and_profile **yes** → 採用可
  - **S2-C2 s3s01**: reflection_beat **yes**, girl_looks_up **yes** → 採用可（8Bのscript_fidelity 0/6は1フレーム設問の影響）
  - **S3-C1 s3s02**: two_shot_look_up **no**（2人が空を見上げず、向き合う/横を向く）、girl_design yes → **要修正**
  - **S4-C1 s3s03**: running_side_by_side **no**（クジラが頭上に無く「UFO/傘のような青い円盤」に見えるフレームあり）、whale_color/ girl_design yes → **要修正**
  - **S4-C2 s3s02**: low_angle_beat yes、children_running **no**（子どもが水に立っている）→ **要修正**

## 2. Loop 2（3カット×3シード = 9候補、stage3_wave1_v2）

修正内容（`scripts/build_stage3_wave1_v2.py`、`prompts/cuts_s3_v2/`、cond `s3w1v2_*`）:
- **S3-C1**: 少女は最初から空を見上げて待つ／少年は走り込んで隣で止まり、少女の視線を追って顔を上げる／中盤〜最後は2人並んで顔を上げたまま（互いを見ない）と明記。
- **S4-C1**: クジラは全ショットで街の屋根の上を**真横（side view）で**滑空し続ける、真下からの円盤状にしない／淡い虹色の水彩を明記／少女は短いボブ＋黄色リボン。
- **S4-C2**: 背景は**入道雲の柱**が空を覆う／クジラは雲の前を真横で横切る／画面下は**乾いた草の道**を走る小さな2人（脚の動きあり）。

結果:
- 生成 9/9 success（`GENERATE_DONE ok=9 fail=0`）、Tier0 9/9 OK、mech 9/9 フラグなし。
- L1 8B 6f×9本（1,156秒）、ArtiMuse 54枚。ランキング `results/stage3_wave1_v2_selection.json` / `qa/STAGE3_WAVE1_V2_CANDIDATES.md`。
- L4 32B 単一原寸フレーム 4問（442秒）: **4/4 yes**
  - S3-C1 s3v2s02: two_shot_look_up **yes**（v1の no が解消）
  - S4-C1 s3v2s02: running_side_by_side **yes**（クジラ頭上に明瞭、ArtiMuse 53.75 で最高）
  - S4-C2 s3v2s02: low_angle_beat **yes**, children_running **yes**

## 3. Wave 1 最終選好（人間承認待ち）

| Cut | 採用候補 | loop | seed | 32B仲裁 | ArtiMuse |
|---|---|---|---:|---|---:|
| S1-C2 | `S1-C2__s3s01` | loop1 | 7601 | yes | 41.47 |
| S2-C2 | `S2-C2__s3s01` | loop1 | 7602 | yes / yes | 47.55 |
| S3-C1 | `S3-C1__s3v2s02` | loop2 | 8801 | yes | 41.39 |
| S4-C1 | `S4-C1__s3v2s02` | loop2 | 8802 | yes | 53.75 |
| S4-C2 | `S4-C2__s3v2s02` | loop2 | 8803 | yes / yes | 40.39 |

- 集約: `results/stage3_wave1_final_selection.json`、`results/stage3_wave1_stage_report_draft.json`
- 人間ゲートシート: `$XEPI_ROOT/verify_film/stages/stage3_wave1_final/human_review/<Cut>.jpg`（5枚）
- 比較シート: `.../stage3_wave1_final/compare/<Cut>_candidates.jpg`
- 承認後に `$XEPI_ROOT/verify_film/stages/03_wave1/approved/` へ保存する（未実施）。

## 4. 既知の注意

- 8B の `script_fidelity` は1フレーム設問のためフル尺アクションでは構造的に 0/6 になりやすい（Stage 2 と同じ）。採否は 32B 単一フレーム仲裁と人間ゲートで判断。
- S4-C2 は子どもが画面下の小さな姿のため、8B の `character_identity:girl` は0/6（髪型の細部が読めない）。`outfit:girl` 6/6・whale 6/6・32B yes を根拠に採用候補とする。
- S4-C1 v2 は f0/f1 でクジラが未出現/不明瞭（8B whale 4/6）だが、f2〜f5 は良好で 32B も yes。気になる場合は人間ゲートで判断。
