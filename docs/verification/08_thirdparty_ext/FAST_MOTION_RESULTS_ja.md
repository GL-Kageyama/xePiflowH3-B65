# A2 高速モーション検証 結果（Singularity V3 / 45 シナリオ）— 2026-12-30

計画: [`FAST_MOTION_PLAN_ja.md`](FAST_MOTION_PLAN_ja.md)（rev6）。評価物: `$XEPI_ROOT/verify_thirdparty/eval/a2_*`（metrics / vlm / judgment / strips）／出力: `$XEPI_ROOT/ComfyUI/output/pih3/a2_*.mp4`（48本）。

## 1. 結論サマリ

- **45/45 生成成功（fail 0）、rubric 判定は pass 36 / conditional 9 / fail 0**（VLM 8B 単体採点、A2 rubric: 動作成立・速度感・構造破綻・スメア・時間一貫性・被写体保持・スタイル適合）。
- **Singularity V3 は高速モーション全般に強い**。スタイル別では **anime2D 5/5・sketch 3/3・watercolor 4/5・3D 4/5**、実写 20/27（条件付き 7）。被写体は **動物 4/4（mc 平均 5.0）・水/飛ぶ 2/2（5.0）・格闘 2/2（4.5）** が良好。
- **条件付き 9 件の傾向**:
  - **機械（ロボット）0/3** — 高速回転＋パンチで **スメア=3** が全件（smear のみ理由）。
  - **跳ぶ/回る（宙返り）1/3** — sb=2/sg=3 の 2 件（p3_forest_flip, m2_gym_flip）。3D の x12 は pass（mc5）。
  - **ダッシュ系でスメア強** — m1_neon_dash（sg=4, sp=5）、m8_arcade_turn_dash（sg=3）、m10_station_whip（カメラ、sg=3）、m3_park_dance_spin（実写、sg=3）。
- **WF 化**: 合格分類の代表 8 本を `workflows/08_thirdparty_ext/singularity/h3_tp_singularity_v3_a2_*.json` に生成（+ミラー）。
- **F3（8step+DMD）**: 3 ケースとも 4step と同等（改善なし、wall 1.6〜1.8 倍）→ **4step turbo 維持**。
- **AI 画像確認の制約**: 本セッションでは AI の画像表示が使えず、判定は **VLM 採点＋ストリップ画像（eval/a2_strip_*.png）** に基づく（人間最終確認用に strips を保存）。細部は人間確認推奨。

## 2. 実行・条件

| 項目 | 値 |
|---|---|
| 条件 | 864×480 / 124f / seed42 / CFG1 / 4step + `ref2v_turbo_4step` / **Singularity V3** `Minimax-h3_Singularity_ref2va_v3_pruned_int8.safetensors` |
| cond | `cond_r2v/a2_*.pt` 45本（新規。**消さない**）。ref は `anime/characters/c02–c10`、他はプロンプト文 |
| P0 encode | 45/45 OK（TE ロード込み、`a2_encode.log`） |
| P1/P2 生成 | **45/45 success**、wall mean **123.0s**（min 117.1 / max 325.8=初回ロード込み、合計 5534.8s ≒ 92分） |
| P3 F3（8step+DMD, 3本） | 3/3 success、wall 215.9 / 194.2 / 194.2（mean 201.4s） |
| 失敗・事故 | **fail 0・GPU エラー 0**（45+3 本すべて完走） |
| ベースライン F00 | 既存 `tp_a4_sing_wushu` を同 rubric で採点: mc4 sp4 sb0 sg1 tc4（**pass**） |

## 3. 判定マップ（rubric、`eval/a2_judgment.json`）

**ブロック別**（P=pass / C=conditional / F=fail）

| block | n | P/C/F | 平均 motion_complete | 平均 structural_break | 平均 smear_ghost | 平均 speed_power |
|---|---:|---:|---:|---:|---:|---:|
| subject | 8 | 7/1/0 | 3.62 | 0.25 | 1.75 | 4.12 |
| place | 5 | 4/1/0 | 4.0 | 0.4 | 1.6 | 4.0 |
| motion | 10 | **5/5/0** | 3.7 | 0.4 | 2.1 | 4.2 |
| style | 4 | 4/0/0 | 3.0 | 0.25 | 1.25 | 4.0 |
| cross | 18 | **16/2/0** | 4.33 | 0.17 | 1.39 | 4.11 |

**スタイル別**

| style | n | P/C/F | mc | sb | sg | sp |
|---|---:|---:|---:|---:|---:|---:|
| live | 27 | 20/7/0 | 3.81 | 0.3 | 1.81 | 4.15 |
| anime2d | 5 | 5/0/0 | 4.0 | 0.0 | 1.0 | 4.0 |
| watercolor | 5 | 4/1/0 | 4.2 | 0.2 | 1.2 | 4.2 |
| 3d | 5 | 4/1/0 | 4.2 | 0.2 | 1.6 | 4.0 |
| sketch | 3 | 3/0/0 | 3.67 | 0.67 | 1.67 | 4.0 |

**動き分類別（抜粋）**

| class | n | P/C/F | 所見 |
|---|---:|---:|---|
| 動物（犬/猫） | 4 | 4/0/0 | mc 5.0（全件 5） |
| 水/飛ぶ（飛び込み） | 2 | 2/0/0 | mc 5.0 |
| 投げる | 1 | 1/0/0 | mc 5.0 |
| 布/物理（マント・髪） | 1 | 1/0/0 | mc 5.0 |
| 布+棒術 | 1 | 1/0/0 | mc 4.0 |
| 格闘（パンチ） | 2 | 2/0/0 | mc 4.5 |
| 走る/跳ぶ | 2 | 2/0/0 | mc 4.0 |
| 回る/踊る（スピン/舞踏） | 7 | 6/1/0 | 実写 park のみ sg=3 で条件付き |
| 武術/道具（棒術） | 3 | 3/0/0 | mc 3.33 |
| 複数人/走る（追走） | 3 | 3/0/0 | mc 3.33 |
| 幻想/飛行（ドラゴン） | 3 | 3/0/0 | mc 4.0 |
| 落ちる（飛び降り着地） | 2 | 2/0/0 | mc 3.5 |
| 乗る（スケート） | 1 | 1/0/0 | mc 4.0 |
| 走る/水（波） | 2 | 2/0/0 | mc 4.5 |
| 跳ぶ（縄跳び） | 1 | 1/0/0 | mc 3.0 |
| 踊る（高速ダンス） | 1 | 1/0/0 | mc 3.0 |
| **機械（ロボット）** | 3 | **0/3/0** | **sg=3 が全件（スメア）** |
| **跳ぶ/回る（宙返り）** | 3 | **1/2/0** | 実写2件 sb=2/sg=3、3D は pass（mc=5） |
| **走る（ダッシュ）** | 1 | **0/1/0** | sg=4（sp=5） |
| **走る/切り返し** | 1 | **0/1/0** | sg=3 |
| **カメラ（whip pan）** | 1 | **0/1/0** | sg=3 |

**場所別（抜粋）**

| place | n | P/C/F | mc | sg |
|---|---:|---:|---:|---:|
| beach | 4 | 4/0/0 | 4.75 | 1.0 |
| pool | 2 | 2/0/0 | 5.0 | 1.0 |
| gym | 2 | 2/0/0 | 4.5 | 1.0 |
| mountain | 4 | 4/0/0 | 4.25 | 1.5 |
| park | 9 | 8/1/0 | 3.78 | 1.44 |
| neon | 4 | 3/1/0 | 4.0 | 2.5 |
| warehouse | 3 | **1/2/0** | 4.0 | 2.33 |
| arcade / forest / station / rooftop / gym_court | 各3 | 2/1/0 | 3.0–3.7 | 1.7–2.0 |
| forest_path / pier | 1 | 1/0/0 | 5.0 | 0–1 |

## 4. 全 45 ケース判定表（mc/sb/sg/sp = motion_complete/structural_break/smear_ghost/speed_power）

| ID | style | place | motion | verdict | mc | sb | sg | sp |
|---|---|---|---|---|---|---:|---:|---:|---:|
| s1_man_gym_punch | live | gym | man_punch | pass | 4 | 0 | 1 | 4 |
| s2_boy_park_dash_jump | live | park | boy_dash_jump | pass | 3 | 1 | 2 | 4 |
| s3_oldwoman_arcade_spin | live | arcade | oldwoman_spin | pass | 3 | 1 | 2 | 4 |
| s4_oldman_forest_staff | live | forest | oldman_staff | pass | 3 | 0 | 2 | 4 |
| s5_two_station_chase | live | station | two_chase | pass | 3 | 0 | 1 | 4 |
| s6_dog_beach_run | live | beach | dog_run_leap | pass | 5 | 0 | 1 | 5 |
| s7_robot_warehouse_spin_punch | live | warehouse | robot_spin_punch | **conditional** | 4 | 0 | 3 | 4 |
| s8_dragon_mountain_dive | live | mountain | dragon_dive | pass | 4 | 0 | 2 | 4 |
| p1_neon_skate | live | neon | skate_slalom | pass | 4 | 0 | 2 | 4 |
| p2_beach_wave_splash | live | beach | beach_wave | pass | 5 | 0 | 1 | 4 |
| p3_forest_flip | live | forest | forest_flip | **conditional** | 3 | 2 | 3 | 4 |
| p4_rooftop_drop | live | rooftop | rooftop_drop | pass | 3 | 0 | 1 | 4 |
| p5_pool_dive | live | pool | pool_dive | pass | 5 | 0 | 1 | 4 |
| m1_neon_dash | live | neon | dash | **conditional** | 4 | 1 | 4 | 5 |
| m2_gym_flip | live | gym_court | flip | **conditional** | 3 | 2 | 3 | 4 |
| m3_park_dance_spin | live | park | dance_spin | **conditional** | 4 | 0 | 3 | 4 |
| m4_rooftop_dance | live | rooftop | dance_fast | pass | 3 | 0 | 1 | 4 |
| m5_pier_throw | live | pier | throw | pass | 5 | 0 | 1 | 4 |
| m6_warehouse_jumpdown | live | warehouse | jumpdown | pass | 4 | 0 | 1 | 4 |
| m7_gym_rope | live | gym_court | rope | pass | 3 | 0 | 1 | 4 |
| m8_arcade_turn_dash | live | arcade | turn_dash | **conditional** | 3 | 1 | 3 | 4 |
| m9_mountain_cloth | live | mountain | cloth_turn | pass | 5 | 0 | 1 | 5 |
| m10_station_whip | live | station | whip_pan | **conditional** | 3 | 0 | 3 | 4 |
| t1_park_spin_anime | anime2d | park | dance_spin | pass | 3 | 0 | 1 | 4 |
| t2_park_spin_watercolor | watercolor | park | dance_spin | pass | 3 | 0 | 1 | 4 |
| t3_park_spin_3d | 3d | park | dance_spin | pass | 3 | 0 | 1 | 4 |
| t4_park_spin_sketch | sketch | park | dance_spin | pass | 3 | 1 | 2 | 4 |
| x1_anime_man_gym_punch | anime2d | gym | man_punch | pass | 5 | 0 | 1 | 4 |
| x2_watercolor_boy_forest_dash | watercolor | forest_path | boy_dash_jump | pass | 5 | 0 | 0 | 5 |
| x3_two_neon_chase | live | neon | two_chase | pass | 4 | 0 | 2 | 4 |
| x4_3d_robot_warehouse_spin_punch | 3d | warehouse | robot_spin_punch | **conditional** | 4 | 0 | 3 | 4 |
| x5_dog_beach_splash | live | beach | dog_run_leap | pass | 5 | 0 | 1 | 5 |
| x6_watercolor_oldwoman_park_spin | watercolor | park | oldwoman_spin | pass | 5 | 0 | 1 | 4 |
| x7_anime_oldman_forest_staff | anime2d | forest | oldman_staff | pass | 4 | 0 | 1 | 4 |
| x8_3d_dragon_mountain_dive | 3d | mountain | dragon_dive | pass | 4 | 1 | 2 | 4 |
| x9_sketch_dog_park_leap | sketch | park | dog_run_leap | pass | 5 | 0 | 1 | 4 |
| x10_anime_two_arcade_chase | anime2d | arcade | two_chase | pass | 3 | 0 | 1 | 4 |
| x11_watercolor_robot_rooftop_spin | watercolor | rooftop | robot_spin_punch | **conditional** | 4 | 1 | 3 | 4 |
| x12_3d_boy_gym_flip | 3d | gym_court | flip | pass | 5 | 0 | 1 | 4 |
| x13_oldwoman_beach_wave | live | beach | beach_wave | pass | 4 | 0 | 1 | 4 |
| x14_anime_cat_park_leap | anime2d | park | cat_leap | pass | 5 | 0 | 1 | 4 |
| x15_sketch_oldman_station_staff | sketch | station | oldman_staff | pass | 3 | 1 | 2 | 4 |
| x16_3d_robot_pool_dive | 3d | pool | pool_dive | pass | 5 | 0 | 1 | 4 |
| x17_watercolor_oldman_mountain_cloth_staff | watercolor | mountain | cloth_staff | pass | 4 | 0 | 1 | 4 |
| x18_dragon_neon_dive | live | neon | dragon_dive | pass | 4 | 0 | 2 | 4 |

- 参考: ベースライン F00（`tp_a4_sing_wushu`, live/道場/wushu, 4step）を同 rubric で採点 → mc4 sp4 sb0 sg1 tc4 = **pass**（A0-4 の 4step 出力がそのまま合格）。

## 5. 条件付き 9 件の所見（備考は a2_vlm.json の notes 要約）

- **機械（ロボット）**: `s7`/`x4`/`x11` の 3 件すべて **smear=3・sb≤1**（回転＋パンチで残像）。動作成立（mc4）・破綻は少ない。→ ロボットの高速パンチは**残像は出やすいが破綻は少ない**。Whipや回転系の宿命。
- **宙返り（flip）**: `p3`（森）`m2`（体育館）は **sb=2・sg=3**。`x12`（3D・子ども）は mc5 の pass → **実写の宙返りは肢の歪みが出やすい**が 3D スタイルは良好。
- **ダッシュ**: `m1`（ネオン街）は **sg=4** ながら sp=5（速度感最大）。`m8`（急ターン→ダッシュ）sg=3（sb=1）。→ ダッシュは「速いが残像」。
- **実写スピン**: `m3`（公園・舞踏スピン）sg=3。同じスピンでも 4 スタイル（t1–t4）は pass（sg=1–2）→ **スタイル化（アニメ/水彩/3D/スケッチ）では残像が軽減**。
- **カメラ**: `m10`（駅ホーム whip pan）mc=3·sg=3 → **カメラワーク主体は動きの成立が読み取りにくい**（被写体の動きが小さい）。

## 6. F3（8step + DMD LoRA、3ケース任意検証）— `eval/a2_f3.json`

| ケース | wall(s) | mc | sp | sb | sg | tc | 比較（4step 同条件） |
|---|---:|---:|---:|---:|---:|---:|---|
| a2_f3_wushu | 215.9 | 4 | 4 | 0 | 1 | 5 | ref 4step（tp_a4_sing_wushu）: mc4 sp4 sb0 sg1 tc4 → **同等** |
| a2_f3_dash | 194.2 | 3 | 4 | 1 | 4 | 3 | m1（4step）: mc4 sp5 sb1 sg4 → 同等〜やや劣る |
| a2_f3_anime_spin | 194.2 | 3 | 4 | 0 | 1 | 5 | t1（4step）: mc3 sp4 sb0 sg1 → **同等** |

→ **8step+DMD は本 rubric で改善なし（wall 1.6〜1.8倍）→ 4step turbo を維持**（WF 化しない）。

## 7. 記述指標と評価の注意

- 記述指標（diff_mean / diff_p95 / lap_p95 / block16 等）は `eval/a2_metrics.json` に全件保存したが、**合否には用いていない**（A0-4 §9.6 の教訓: 数値は破綻/ノイズも増やすため）。参考として output の block16 は概ね 0.9–1.15 の範囲。
- **AI 画像確認の制約**: 本セッションでは AI の画像表示が制限され、AI 自身によるストリップ目視は未実施。判定は **VLM 8B 単体採点（45+4 件）＋ストリップ**（`eval/a2_strip_*.png`, 2段: overview 4枚 + peak近傍 8枚）に基づく。**人間はストリップを見て最終確認**できる（全 49 枚保存）。
- VLM 採点は 1 件 1 回（単体評価のためペア比較は不使用、右列バイアス回避）。揺れは残るため「条件付き」は保守的に記録。

## 8. ワークフロー化（合格分類の代表 8 本）

`python3 scripts/grade_a2.py --set-wf` → `python3 scripts/make_thirdparty_workflows.py --phase a2 --manifest prompts/fast_motion/a2_manifest.json`

- 生成（正本 `workflows/08_thirdparty_ext/singularity/` ＋ `$XEPI_ROOT/ComfyUI/user/default/workflows/08_thirdparty_ext/singularity/` ミラー）:
  - `h3_tp_singularity_v3_a2_m5_pier_throw.json`（投げる・live・pier）
  - `h3_tp_singularity_v3_a2_m9_mountain_cloth.json`（布/物理・live・mountain）
  - `h3_tp_singularity_v3_a2_p2_beach_wave_splash.json`（走る/水・live・beach）
  - `h3_tp_singularity_v3_a2_p5_pool_dive.json`（水/飛ぶ・live・pool）
  - `h3_tp_singularity_v3_a2_s6_dog_beach_run.json`（動物・live・beach）
  - `h3_tp_singularity_v3_a2_x1_anime_man_gym_punch.json`（格闘・anime2d・gym）
  - `h3_tp_singularity_v3_a2_x2_watercolor_boy_forest_dash.json`（走る/跳ぶ・watercolor）
  - `h3_tp_singularity_v3_a2_x6_watercolor_oldwoman_park_spin.json`（回る/踊る・watercolor）
- 選定ルール: 合格（pass）ケースから**動き分類ごとの代表 1 本**（mc 最大 → sb+sg 最小 → sp 最大、最大 8 本）。manifest に `wf: true / wf_name / rec / note` を記録（`prompts/fast_motion/a2_manifest.json`）。
- 条件付き 9 件・F3 は WF 化せず（cond と `run_h3_standard.py` で再現可能）。
- WF の MarkdownNote に条件（Singularity V3 / 864×480 124f seed42 / 4step+turbo4step）と rubric 点数を記載。`workflows/README.md` に 8 本を追記。

## 9. 成果物・再現・未実施

- スクリプト: `scripts/make_a2_prompts.py`（45 プロンプト/spec/manifest 生成）／`scripts/eval_a2.py`（記述指標＋strips）／`scripts/vlm_a2.py`（rubric）／`scripts/grade_a2.py`（判定・集計・WF 選定）／`scripts/make_thirdparty_workflows.py --phase a2`
- プロンプト/spec/manifest: `prompts/fast_motion/`（45 txt＋45 spec＋`a2_manifest.json`）
- cond: `cond_r2v/a2_*.pt` 45 本（**消さない**）／出力: `output/pih3/a2_*.mp4`（45＋F3 3）
- 評価物（`$XEPI_ROOT/verify_thirdparty/eval/`）: `a2_metrics.json` / `a2_vlm.json` / `a2_judgment.json`（+`a2_judgment_summary.txt`）/ `a2_f3.json` / `a2_wall_stats.json` / `a2_strip_*.png`（49 枚）
- 実行ログ: `$XEPI_ROOT/dl_thirdparty/logs/a2_{encode,run,start,final}.log`、`$XEPI_ROOT/verify_thirdparty/a2_{results,runs}.*`
- 再現: `python3 scripts/make_a2_prompts.py` → encode（`scripts/encode_r2v_cond.py a2_<id> prompts/fast_motion/a2_specs/a2_<id>.json`）→ `UNET=Minimax-h3_Singularity_ref2va_v3_pruned_int8.safetensors LORA=minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors STEPS=4 COND_TYPE=r2v COND_NAME=a2_<id> python3 scripts/run_h3_standard.py a2_<id> 864 480 124 42` → `eval_a2.py` → `vlm_a2.py` → `grade_a2.py [--set-wf]`
- 未実施/次回: 実写宙返りの手足破綻（sb=2）の詳細観察、ロボット/ダッシュのスメア低減（step/LoRA ではなく他手法）、複数人 3 人以上、実写以外のダッシュ、F3 以外の step/LoRA 検討、人間によるストリップ目視評価（本結果の最終確認）。
- 状態: **完了（2026-12-30 03:30 自走）**。人間確認: 本ドキュメント＋`eval/a2_strip_*.png`＋`a2_judgment.json` を見て採用/保留を確認可能。


