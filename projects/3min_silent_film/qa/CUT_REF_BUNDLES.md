# カット別参照バンドル（複数参照）

- 最終更新: 2026-12-21
- 対象: 28カット / pass 28・review 0
- 方針: 1カットに複数枚の参照画像を使用可。`ref_01`（カット主参照）＋`ref_02`（追加）＋共通キャラ/背景/小物＋カット間参照（動作・集合・ドラゴン等）を束ねる。
- **用途**: **雰囲気・キャラクター・構図の参照用**。動画の開始画像として固定しない。基本は `P2`（prompt-only）、画像条件付け時も R2V / ControlNet 等の参照。I2V/FL2VA の開始・終了フレーム用途は S1-C1 / S12-C1 のみ必要時検討（要テスト）。
- 定義: `scripts/build_cut_ref_bundles.py`、要件は `storyboard/SHOT_LIST.md` 由来
- 出力: `results/cut_ref_bundles.json`（SHA256・seed・ロール・不足検査を含む）
- 再現性: 各カット参照の seed / prompt / negative は `results/cut_assets_manifest.json`、共通素材は `prompts/assets.json`、生成スクリプトは `scripts/make_cut_assets.py` / `scripts/make_assets.py`。
- 再現性検証（2026-12-21）: S8-C2/ref_02 を seed=44013・同一プロンプトで再生成。SHA256は一致しないが画素差分は MAE 0.82/255（RMS 1.7/255）で知覚上同一（`results/reproducibility_check.json`）。XPU推論はビット完全一致を保証しないため、SHA256は同一性確認、再現は seed/prompt/スクリプトで担保する。
- 年齢チェック（2026-12-21）: Qwen3-VLで全48枚を確認。children 25・child 1・not applicable 22、teenagers/adults 0。S10-C1/ref_01 は boy 14-16 推定のため ref_02（boy 6-8）を併用（`results/age_check_qwen3vl.json` / `results/age_class_qwen3vl.json`）。
- 過去生成の再評価（2026-12-21）: `/tmp/cuts_before_*` を含む94候補をQwen3-VLで評価し、5件を再採用（S2-C1主参照、S3-C1追加、S4-C1追加、S9-C2主参照、S12-C1追加）。詳細 `qa/REF_CANDIDATE_RANKING.md` / `qa/HISTORY_SELECTION.md`。

## カバレッジ一覧

| Cut | Refs | 判定 | 必須キャラ | 必須背景 | 必須小物 | 必須アクション | 不足 |
|---|---:|---|---|---|---|---|---|
| S1-C1 | 4 | pass | whale | bg1, bg3 | — | — | — |
| S1-C2 | 5 | pass | girl, whale | bg1 | — | eye_closeup | — |
| S2-C1 | 5 | pass | girl, whale | bg1 | — | reaching_water | — |
| S2-C2 | 6 | pass | girl, whale | bg1 | — | puddle_reflection, whale_tail_visible | — |
| S3-C1 | 4 | pass | girl, boy | bg1 | — | boy_running | — |
| S3-C2 | 7 | pass | girl, boy, whale | bg1, bg3 | — | boy_pointing | — |
| S4-C1 | 7 | pass | girl, boy, whale | bg1 | — | children_running | — |
| S4-C2 | 6 | pass | girl, boy, whale | bg3 | — | — | — |
| S5-C1 | 5 | pass | girl, boy | bg2 | — | — | — |
| S5-C2 | 7 | pass | girl, boy | bg2, bg3 | — | looking_up | — |
| S6-C1 | 6 | pass | girl, boy, dragon | bg2 | — | dragon_peeking | — |
| S6-C2 | 7 | pass | girl, boy, dragon, whale | bg3 | — | — | — |
| S6-C3 | 6 | pass | girl, boy, dragon, whale | bg2, bg3 | — | — | — |
| S7-C1 | 6 | pass | girl, boy, dragon | bg3 | — | boy_pointing | — |
| S7-C2 | 8 | pass | girl, boy, dragon, whale | bg3 | — | — | — |
| S8-C1 | 7 | pass | girl, boy, dragon, whale | bg2, bg3 | — | — | — |
| S8-C2 | 9 | pass | girl, boy, dragon, whale | bg2, bg3 | — | hand_reaching, girl_hand_forward | — |
| S9-C1 | 7 | pass | girl, boy, dragon, whale | bg3 | — | — | — |
| S9-C2 | 8 | pass | girl, boy, dragon, whale | bg3 | — | — | — |
| S9-C3 | 8 | pass | girl, boy, dragon, whale | bg2, bg3 | — | dragon_on_ground | — |
| S10-C1 | 8 | pass | girl, boy, dragon, whale | bg2, bg3 | — | — | — |
| S10-C2 | 5 | pass | girl, boy, dragon | bg2, bg3 | — | — | — |
| S10-C3 | 6 | pass | whale | bg3 | — | — | — |
| S11-C1 | 7 | pass | girl, boy, dragon, whale | bg2, bg3 | — | — | — |
| S11-C2 | 7 | pass | girl, boy, dragon | bg3 | prop1 | — | — |
| S12-C1 | 8 | pass | girl, boy, dragon | bg2 | prop1 | single_drop, hand_child, drop_rainbow | — |
| S12-C2 | 7 | pass | girl, boy, dragon | bg2, bg3 | prop1 | — | — |
| S12-C3 | 9 | pass | girl, boy, dragon | bg1, bg2 | prop1 | single_drop, hand_child, drop_rainbow | — |

## 共通素材監査（Qwen3-VL-4B-Instruct）

- `assets/characters/whale_main.png`: whale=Yes, rainbow_body=Yes, whale_tail_visible=Yes, multiple_whales=No
- `assets/characters/c01_girl_watercolor.png`: girl=Yes, girl_long_hair=No, girl_wings=No
- `assets/characters/c02_boy_watercolor.png`: boy=Yes, boy_shorts=Yes, boy_adult=No
- `assets/characters/c10_dragon_watercolor.png`: dragon=Yes, dragon_young=Yes, dragon_teal=Yes, dragon_single=Yes, dragon_fullbody=Yes
- `assets/props/prop1_rainbow_drop.png`: single_drop=Yes, drop_rainbow=Yes

## カット別参照リスト

### S1-C1（pass・4枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S1-C1/ref_01.png` — cut_main seed=14001 (sha256:6ad7ff434ada…)
- `assets/backgrounds/bg1_waterside_puddle.png` — background:bg1 seed=2803 (sha256:bc591b28aa7e…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)

### S1-C2（pass・5枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S1-C2/ref_01.png` — cut_main seed=68002 (sha256:7b7a65ecb21c…)
- `assets/cuts/S1-C2/ref_02.png` — cut_extra seed=56002 (sha256:9a8ce78643da…)
- `assets/characters/whale_main.png` — character:whale seed=2807 (sha256:c3d8194cd92a…)
- `assets/backgrounds/bg1_waterside_puddle.png` — background:bg1 seed=2803 (sha256:bc591b28aa7e…)

### S2-C1（pass・5枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S2-C1/ref_01.png` — cut_main seed=33001 (sha256:22f4747caf7d…)
- `assets/cuts/S2-C1/ref_02.png` — cut_extra seed=35001 (sha256:fea5cea85504…)
- `assets/characters/whale_main.png` — character:whale seed=2807 (sha256:c3d8194cd92a…)
- `assets/backgrounds/bg1_waterside_puddle.png` — background:bg1 seed=2803 (sha256:bc591b28aa7e…)

### S2-C2（pass・6枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S2-C2/ref_01.png` — cut_main seed=13004 (sha256:55fd9280b6bb…)
- `assets/characters/c01_girl_watercolor.png` — character:girl (sha256:7ae97162da8b…)
- `assets/characters/whale_main.png` — character:whale seed=2807 (sha256:c3d8194cd92a…)
- `assets/backgrounds/bg1_waterside_puddle.png` — background:bg1 seed=2803 (sha256:bc591b28aa7e…)
- `assets/cuts/S1-C1/ref_01.png` — cross_ref seed=14001 (sha256:6ad7ff434ada…)

### S3-C1（pass・4枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S3-C1/ref_01.png` — cut_main seed=6005 (sha256:e34d55b6a04c…)
- `assets/cuts/S3-C1/ref_02.png` — cut_extra seed=33003 (sha256:43597cf18e5c…)
- `assets/backgrounds/bg1_waterside_puddle.png` — background:bg1 seed=2803 (sha256:bc591b28aa7e…)

### S3-C2（pass・7枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S3-C2/ref_01.png` — cut_main seed=29002 (sha256:fca2e8e16522…)
- `assets/cuts/S3-C2/ref_02.png` — cut_extra seed=58006 (sha256:51cca6b24704…)
- `assets/characters/c01_girl_watercolor.png` — character:girl (sha256:7ae97162da8b…)
- `assets/characters/whale_main.png` — character:whale seed=2807 (sha256:c3d8194cd92a…)
- `assets/backgrounds/bg1_waterside_puddle.png` — background:bg1 seed=2803 (sha256:bc591b28aa7e…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)

### S4-C1（pass・7枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S4-C1/ref_01.png` — cut_main seed=12007 (sha256:3ce71650664e…)
- `assets/cuts/S4-C1/ref_02.png` — cut_extra seed=33005 (sha256:f6627549bd07…)
- `assets/characters/whale_main.png` — character:whale seed=2807 (sha256:c3d8194cd92a…)
- `assets/backgrounds/bg1_waterside_puddle.png` — background:bg1 seed=2803 (sha256:bc591b28aa7e…)
- `assets/cuts/S3-C1/ref_02.png` — cross_ref seed=33003 (sha256:43597cf18e5c…)
- `assets/cuts/S5-C1/ref_01.png` — cross_ref seed=62009 (sha256:dca69c4758b5…)

### S4-C2（pass・6枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S4-C2/ref_01.png` — cut_main seed=9008 (sha256:16042c3586e0…)
- `assets/cuts/S4-C2/ref_02.png` — cut_extra seed=66008 (sha256:b2f30c39cd21…)
- `assets/characters/c01_girl_watercolor.png` — character:girl (sha256:7ae97162da8b…)
- `assets/characters/c02_boy_watercolor.png` — character:boy (sha256:3a43b6657a43…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)

### S5-C1（pass・5枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S5-C1/ref_01.png` — cut_main seed=62009 (sha256:dca69c4758b5…)
- `assets/characters/c01_girl_watercolor.png` — character:girl (sha256:7ae97162da8b…)
- `assets/characters/c02_boy_watercolor.png` — character:boy (sha256:3a43b6657a43…)
- `assets/backgrounds/bg2_hilltop.png` — background:bg2 seed=2804 (sha256:e66ae1153583…)

### S5-C2（pass・7枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S5-C2/ref_01.png` — cut_main seed=11010 (sha256:6bbded176f4a…)
- `assets/cuts/S5-C2/ref_02.png` — cut_extra seed=33007 (sha256:04b254ca11f2…)
- `assets/characters/c01_girl_watercolor.png` — character:girl (sha256:7ae97162da8b…)
- `assets/characters/c02_boy_watercolor.png` — character:boy (sha256:3a43b6657a43…)
- `assets/backgrounds/bg2_hilltop.png` — background:bg2 seed=2804 (sha256:e66ae1153583…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)

### S6-C1（pass・6枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S6-C1/ref_01.png` — cut_main seed=15011 (sha256:51759a22a7cc…)
- `assets/cuts/S6-C1/ref_02.png` — cut_extra seed=56010 (sha256:5d08899de095…)
- `assets/characters/c10_dragon_watercolor.png` — character:dragon seed=3101 (sha256:14edbd49441b…)
- `assets/backgrounds/bg2_hilltop.png` — background:bg2 seed=2804 (sha256:e66ae1153583…)
- `assets/cuts/S7-C2/ref_02.png` — cross_ref seed=23006 (sha256:c19ce5deb844…)

### S6-C2（pass・7枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S6-C2/ref_01.png` — cut_main seed=16012 (sha256:dd498bde5884…)
- `assets/cuts/S6-C2/ref_02.png` — cut_extra seed=23004 (sha256:73845ce99130…)
- `assets/characters/c01_girl_watercolor.png` — character:girl (sha256:7ae97162da8b…)
- `assets/characters/c02_boy_watercolor.png` — character:boy (sha256:3a43b6657a43…)
- `assets/characters/whale_main.png` — character:whale seed=2807 (sha256:c3d8194cd92a…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)

### S6-C3（pass・6枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S6-C3/ref_01.png` — cut_main seed=16013 (sha256:17699f1389c6…)
- `assets/characters/c10_dragon_watercolor.png` — character:dragon seed=3101 (sha256:14edbd49441b…)
- `assets/characters/whale_main.png` — character:whale seed=2807 (sha256:c3d8194cd92a…)
- `assets/backgrounds/bg2_hilltop.png` — background:bg2 seed=2804 (sha256:e66ae1153583…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)

### S7-C1（pass・6枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S7-C1/ref_01.png` — cut_main seed=17014 (sha256:2b4bd39e4dcf…)
- `assets/characters/c01_girl_watercolor.png` — character:girl (sha256:7ae97162da8b…)
- `assets/characters/c02_boy_watercolor.png` — character:boy (sha256:3a43b6657a43…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)
- `assets/cuts/S3-C2/ref_02.png` — cross_ref seed=58006 (sha256:51cca6b24704…)

### S7-C2（pass・8枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S7-C2/ref_01.png` — cut_main seed=16015 (sha256:f651b3514f29…)
- `assets/cuts/S7-C2/ref_02.png` — cut_extra seed=23006 (sha256:c19ce5deb844…)
- `assets/characters/c01_girl_watercolor.png` — character:girl (sha256:7ae97162da8b…)
- `assets/characters/c02_boy_watercolor.png` — character:boy (sha256:3a43b6657a43…)
- `assets/characters/c10_dragon_watercolor.png` — character:dragon seed=3101 (sha256:14edbd49441b…)
- `assets/characters/whale_main.png` — character:whale seed=2807 (sha256:c3d8194cd92a…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)

### S8-C1（pass・7枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S8-C1/ref_01.png` — cut_main seed=14016 (sha256:725152f60a66…)
- `assets/characters/c01_girl_watercolor.png` — character:girl (sha256:7ae97162da8b…)
- `assets/characters/c02_boy_watercolor.png` — character:boy (sha256:3a43b6657a43…)
- `assets/characters/c10_dragon_watercolor.png` — character:dragon seed=3101 (sha256:14edbd49441b…)
- `assets/backgrounds/bg2_hilltop.png` — background:bg2 seed=2804 (sha256:e66ae1153583…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)

### S8-C2（pass・9枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S8-C2/ref_01.png` — cut_main seed=6017 (sha256:e79cb1001b49…)
- `assets/cuts/S8-C2/ref_02.png` — cut_extra seed=44013 (sha256:ce4f43593edd…)
- `assets/characters/c01_girl_watercolor.png` — character:girl (sha256:7ae97162da8b…)
- `assets/characters/c02_boy_watercolor.png` — character:boy (sha256:3a43b6657a43…)
- `assets/characters/c10_dragon_watercolor.png` — character:dragon seed=3101 (sha256:14edbd49441b…)
- `assets/characters/whale_main.png` — character:whale seed=2807 (sha256:c3d8194cd92a…)
- `assets/backgrounds/bg2_hilltop.png` — background:bg2 seed=2804 (sha256:e66ae1153583…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)

### S9-C1（pass・7枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S9-C1/ref_01.png` — cut_main seed=6018 (sha256:6101a07ec38d…)
- `assets/characters/c01_girl_watercolor.png` — character:girl (sha256:7ae97162da8b…)
- `assets/characters/c02_boy_watercolor.png` — character:boy (sha256:3a43b6657a43…)
- `assets/characters/c10_dragon_watercolor.png` — character:dragon seed=3101 (sha256:14edbd49441b…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)
- `assets/cuts/S6-C2/ref_02.png` — cross_ref seed=23004 (sha256:73845ce99130…)

### S9-C2（pass・8枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S9-C2/ref_01.png` — cut_main seed=9219 (sha256:cb3537c2dfc0…)
- `assets/characters/c01_girl_watercolor.png` — character:girl (sha256:7ae97162da8b…)
- `assets/characters/c02_boy_watercolor.png` — character:boy (sha256:3a43b6657a43…)
- `assets/characters/c10_dragon_watercolor.png` — character:dragon seed=3101 (sha256:14edbd49441b…)
- `assets/characters/whale_main.png` — character:whale seed=2807 (sha256:c3d8194cd92a…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)
- `assets/cuts/S6-C2/ref_02.png` — cross_ref seed=23004 (sha256:73845ce99130…)

### S9-C3（pass・8枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S9-C3/ref_01.png` — cut_main seed=11020 (sha256:913f76b88323…)
- `assets/cuts/S9-C3/ref_02.png` — cut_extra seed=54017 (sha256:68950f066dd6…)
- `assets/characters/c01_girl_watercolor.png` — character:girl (sha256:7ae97162da8b…)
- `assets/characters/c02_boy_watercolor.png` — character:boy (sha256:3a43b6657a43…)
- `assets/characters/c10_dragon_watercolor.png` — character:dragon seed=3101 (sha256:14edbd49441b…)
- `assets/backgrounds/bg2_hilltop.png` — background:bg2 seed=2804 (sha256:e66ae1153583…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)

### S10-C1（pass・8枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S10-C1/ref_01.png` — cut_main seed=69021 (sha256:73bd3737dd3b…)
- `assets/cuts/S10-C1/ref_02.png` — cut_extra seed=21008 (sha256:546416966fd4…)
- `assets/characters/c01_girl_watercolor.png` — character:girl (sha256:7ae97162da8b…)
- `assets/characters/c02_boy_watercolor.png` — character:boy (sha256:3a43b6657a43…)
- `assets/characters/c10_dragon_watercolor.png` — character:dragon seed=3101 (sha256:14edbd49441b…)
- `assets/backgrounds/bg2_hilltop.png` — background:bg2 seed=2804 (sha256:e66ae1153583…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)

### S10-C2（pass・5枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S10-C2/ref_01.png` — cut_main seed=12022 (sha256:0b73519c5970…)
- `assets/characters/c10_dragon_watercolor.png` — character:dragon seed=3101 (sha256:14edbd49441b…)
- `assets/backgrounds/bg2_hilltop.png` — background:bg2 seed=2804 (sha256:e66ae1153583…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)

### S10-C3（pass・6枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S10-C3/ref_01.png` — cut_main seed=7023 (sha256:5d898aeba73f…)
- `assets/characters/c01_girl_watercolor.png` — character:girl (sha256:7ae97162da8b…)
- `assets/characters/c02_boy_watercolor.png` — character:boy (sha256:3a43b6657a43…)
- `assets/characters/c10_dragon_watercolor.png` — character:dragon seed=3101 (sha256:14edbd49441b…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)

### S11-C1（pass・7枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S11-C1/ref_01.png` — cut_main seed=16024 (sha256:26b8f364f210…)
- `assets/cuts/S11-C1/ref_02.png` — cut_extra seed=25009 (sha256:bbae1665a7ab…)
- `assets/characters/c10_dragon_watercolor.png` — character:dragon seed=3101 (sha256:14edbd49441b…)
- `assets/characters/whale_main.png` — character:whale seed=2807 (sha256:c3d8194cd92a…)
- `assets/backgrounds/bg2_hilltop.png` — background:bg2 seed=2804 (sha256:e66ae1153583…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)

### S11-C2（pass・7枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S11-C2/ref_01.png` — cut_main seed=11025 (sha256:a0a9848fc39b…)
- `assets/characters/c01_girl_watercolor.png` — character:girl (sha256:7ae97162da8b…)
- `assets/characters/c02_boy_watercolor.png` — character:boy (sha256:3a43b6657a43…)
- `assets/characters/c10_dragon_watercolor.png` — character:dragon seed=3101 (sha256:14edbd49441b…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)
- `assets/props/prop1_rainbow_drop.png` — prop:prop1 seed=2301 (sha256:55e6115187e5…)

### S12-C1（pass・8枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S12-C1/ref_01.png` — cut_main seed=11026 (sha256:bac4fcd37d11…)
- `assets/cuts/S12-C1/ref_02.png` — cut_extra seed=21010 (sha256:b00d9c56662c…)
- `assets/characters/c01_girl_watercolor.png` — character:girl (sha256:7ae97162da8b…)
- `assets/characters/c02_boy_watercolor.png` — character:boy (sha256:3a43b6657a43…)
- `assets/characters/c10_dragon_watercolor.png` — character:dragon seed=3101 (sha256:14edbd49441b…)
- `assets/backgrounds/bg2_hilltop.png` — background:bg2 seed=2804 (sha256:e66ae1153583…)
- `assets/props/prop1_rainbow_drop.png` — prop:prop1 seed=2301 (sha256:55e6115187e5…)

### S12-C2（pass・7枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S12-C2/ref_01.png` — cut_main seed=11027 (sha256:2c4af17d2d4d…)
- `assets/characters/c10_dragon_watercolor.png` — character:dragon seed=3101 (sha256:14edbd49441b…)
- `assets/backgrounds/bg2_hilltop.png` — background:bg2 seed=2804 (sha256:e66ae1153583…)
- `assets/backgrounds/bg3_sky_cumulonimbus.png` — background:bg3 seed=2805 (sha256:b7e652ab4821…)
- `assets/props/prop1_rainbow_drop.png` — prop:prop1 seed=2301 (sha256:55e6115187e5…)
- `assets/cuts/S12-C1/ref_02.png` — cross_ref seed=21010 (sha256:b00d9c56662c…)

### S12-C3（pass・9枚）

- `assets/style/style_ref_water.png` — style (sha256:c05a9317ba2c…)
- `assets/cuts/S12-C3/ref_01.png` — cut_main seed=11028 (sha256:94e0252652ee…)
- `assets/characters/c01_girl_watercolor.png` — character:girl (sha256:7ae97162da8b…)
- `assets/characters/c02_boy_watercolor.png` — character:boy (sha256:3a43b6657a43…)
- `assets/characters/c10_dragon_watercolor.png` — character:dragon seed=3101 (sha256:14edbd49441b…)
- `assets/backgrounds/bg1_waterside_puddle.png` — background:bg1 seed=2803 (sha256:bc591b28aa7e…)
- `assets/backgrounds/bg2_hilltop.png` — background:bg2 seed=2804 (sha256:e66ae1153583…)
- `assets/props/prop1_rainbow_drop.png` — prop:prop1 seed=2301 (sha256:55e6115187e5…)
- `assets/cuts/S12-C1/ref_02.png` — cross_ref seed=21010 (sha256:b00d9c56662c…)

