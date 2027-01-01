# 構成検品（L8）

- カット 38 / 合計 123.1 秒

## 目標チェック

| ID | 指標 | 条件 | 実測 | 判定 |
|---|---|---|---:|---|
| S1a | `prop_absent_run_max` | <= 2 | 6 | **FAIL** |
| S1b | `n_cuts_with_character` (character=candela,before_act=ACT3) | >= 2 | 1 | **FAIL** |
| S2 | `n_cuts_with_character` (character=zeff,before_act=ACT2) | >= 1 | 1 | **PASS** |
| S3 | `first_appearance_pct` (character=candela) | <= 0.45 | 0.243 | **PASS** |
| S4a | `dialogue_max_gap_s` | <= 20 | 30.0 | **FAIL** |
| S4b | `dialogue_head_gap_s` | <= 20 | 15.5 | **PASS** |
| S4c | `acts_missing_dialogue` | == 0 | 0 | **PASS** |
| S5a | `urgency_range` | >= 3 | 5 | **PASS** |
| S5b | `urgency_flat_run_max` | <= 4 | 10 | **FAIL** |
| S5c | `intense_run_max` | <= 6 | 6 | **PASS** |
| S5d | `calm_run_max` | <= 4 | 5 | **FAIL** |
| S6a | `character_arc_steps` (character=zeff) | >= 2 | 5 | **PASS** |
| S6b | `character_arc_steps` (character=lyra) | >= 2 | 4 | **PASS** |
| S6c | `character_arc_steps` (character=dr_puffington) | >= 2 | 3 | **PASS** |
| S6d | `character_arc_steps` (character=candela) | >= 2 | 3 | **PASS** |
| S7a | `screen_share` (character=zeff) | >= 0.25 | 0.187 | **FAIL** |
| S7b | `screen_share` (character=lyra) | >= 0.15 | 0.207 | **PASS** |
| S7c | `screen_share` (character=lyra) | <= 0.25 | 0.207 | **PASS** |
| S7d | `screen_share` (character=dr_puffington) | >= 0.1 | 0.146 | **PASS** |
| S7e | `screen_share` (character=candela) | >= 0.06 | 0.073 | **PASS** |
| S8a | `act_seconds_min` | >= 25 | 26.0 | **PASS** |
| S8b | `act_seconds_max` | <= 35 | 35.0 | **PASS** |
| S8c | `camera_repeat_run_max` | <= 2 | 5 | **FAIL** |
| S8d | `avg_shot_len` | >= 3.0 | 3.24 | **PASS** |
| S9 | `dialogue_keyword_present` (keyword=世界にたった) | >= 1 | 1 | **PASS** |
| S10 | `last_cut_has_prop` | == True | True | **PASS** |

## ACT 別

| ACT | カット | 秒 | 静/動 | 平均energy | 平均音量 | 平均切迫度 | 台詞カット | 登場キャラ |
|---|---:|---:|---|---:|---:|---:|---|---|
| ACT1 | 10 | 33.5 | 7/3 | 0.0261 | -37.0 | 1.8 | [4, 6, 8, 9] | candela, dr_puffington, lyra, zeff |
| ACT2 | 14 | 35.0 | 2/12 | 0.0473 | -19.8 | 3.3 | [10, 16] | dr_puffington, lyra, zeff |
| ACT3 | 7 | 26.0 | 4/3 | 0.0325 | -42.9 | 3.4 | [26] | zeff |
| ACT4 | 7 | 28.0 | 6/1 | 0.0174 | -26.6 | 1.2 | [34] | candela, dr_puffington, lyra, zeff |

## 指標（抜粋）

```json
{
 "n_cuts": 38,
 "total_seconds": 123.1,
 "prop_absent_run_max": 6,
 "prop_visible_cuts": 19,
 "last_cut_has_prop": true,
 "first_appearance_pct::zeff": 0.243,
 "screen_share::zeff": 0.187,
 "screen_seconds::zeff": 23.0,
 "first_appearance_pct::dr_puffington": 0.108,
 "screen_share::dr_puffington": 0.146,
 "screen_seconds::dr_puffington": 18.0,
 "first_appearance_pct::lyra": 0.189,
 "screen_share::lyra": 0.207,
 "screen_seconds::lyra": 25.5,
 "first_appearance_pct::candela": 0.243,
 "screen_share::candela": 0.073,
 "screen_seconds::candela": 9.0,
 "dialogue_cuts": [
  4,
  6,
  8,
  9,
  10,
  16,
  26,
  34
 ],
 "dialogue_count": 8,
 "dialogue_head_gap_s": 15.5,
 "dialogue_tail_gap_s": 16.0,
 "dialogue_max_gap_s": 30.0,
 "urgency_range": 5,
 "urgency_flat_run_max": 10,
 "character_arc_steps::zeff": 5,
 "character_arc_steps::dr_puffington": 3,
 "character_arc_steps::lyra": 4,
 "character_arc_steps::candela": 3,
 "calm_run_max": 5,
 "intense_run_max": 6,
 "camera_repeat_ratio": 0.459,
 "boundary_i2v_n": 11,
 "boundary_i2v_mean": 32.6,
 "boundary_hard_mean": 10.0,
 "boundary_mean": 16.7,
 "character_label_mismatch_cuts": [
  1,
  2,
  5,
  11,
  13,
  14,
  15,
  17,
  18,
  20,
  21,
  22,
  23,
  24,
  26,
  28,
  29,
  30,
  31,
  33,
  35,
  37
 ],
 "act_seconds_min": 26.0,
 "act_seconds_max": 35.0,
 "acts_missing_dialogue": 0,
 "avg_shot_len": 3.24,
 "camera_repeat_run_max": 5
}
```

## タイムライン

| # | t | 秒 | 種別 | カット | キャラ | 小物 | カメラ | 切迫 | 感情 | 台詞 |
|---:|---:|---:|---|---|---|---|---|---:|---|---|
| 0 | 0.0 | 5.0 | C | `sp32_city_establish` | - | - | pan | 0 | neutral | - |
| 1 | 5.0 | 4.0 | C | `sp43_zeff_sneak` | - | - | static | 2 | determination | - |
| 2 | 9.0 | 3.0 | C | `sp44_cat_watch` | - | - | static | 0 | curiosity | - |
| 3 | 12.0 | 3.5 | C | `sp18_heart_glow` | - | o | static | 1 | neutral | - |
| 4 | 15.5 | 4.5 | C | `sp33_dr_pride` | dr_puffington | o | static | 3 | curiosity | 見たか!これが世界にたった一つの財申作、ステームハートじゃ! |
| 5 | 20.0 | 2.0 | I | `sp34_steal` | - | o | push-in | 2 | curiosity | - |
| 6 | 22.0 | 2.5 | I | `sp02_dr_angry` | dr_puffington | o | push-in | 5 | anger | 2号目! わしのココをかえせ! |
| 7 | 24.5 | 2.5 | C | `sp35_lyra_boot` | lyra | o | static | 1 | contentment | - |
| 8 | 27.0 | 2.5 | I | `sp03_lyra_rise` | lyra | o | static | 3 | contentment | 発見 相忍さん 追跡します |
| 9 | 29.5 | 4.0 | C | `sp21_zeff_feed` | zeff, candela | - | static | 1 | contentment | ほら、食えよ。誰にも言うなよ。 |
| 10 | 33.5 | 2.5 | I | `sp04_zeff_run` | zeff | o | static | 3 | cocky | 悪いな、ほかせ、カリルだけさ!カリルだけさ! |
| 11 | 36.0 | 2.5 | I | `sp01_j1` | - | - | static | 4 | determination | - |
| 12 | 38.5 | 2.5 | I | `sp19_lyra_glide` | lyra | o | push-in | 3 | determination | - |
| 13 | 41.0 | 2.5 | I | `sp06_vault` | lyra | - | tracking | 4 | determination | - |
| 14 | 43.5 | 2.5 | I | `sp07_slide` | - | - | static | 3 | defeated_acceptance | - |
| 15 | 46.0 | 2.5 | I | `sp50_lyra_close` | dr_puffington | - | tracking | 3 | contentment | - |
| 16 | 48.5 | 3.5 | C | `sp51_lyra_line` | lyra | o | static | 2 | puzzled | 強い |
| 17 | 52.0 | 2.5 | I | `sp09_gapjump` | lyra | - | tracking | 4 | determination | - |
| 18 | 54.5 | 2.5 | I | `sp30_chase_2shot` | zeff | o | static | 1 | curiosity | - |
| 19 | 57.0 | 2.5 | C | `sp29_zeff_glance` | zeff | - | push-in | 4 | determination | - |
| 20 | 59.5 | 2.0 | I | `sp10_wallkick_foot` | - | - | static | 4 | determination | - |
| 21 | 61.5 | 2.0 | I | `sp11_wallkick_leap` | - | - | tracking | 4 | determination | - |
| 22 | 63.5 | 2.5 | I | `sp12_drop` | - | - | static | 3 | panic | - |
| 23 | 66.0 | 2.5 | I | `sp13_roll` | - | - | static | 4 | determination | - |
| 24 | 68.5 | 3.0 | I | `sp01_j1` | - | - | static | 4 | determination | - |
| 25 | 72.1 | 5.0 | C | `sp14_pose` | zeff | o | push-in | 3 | determination | - |
| 26 | 77.1 | 3.5 | I | `sp15_slip` | - | - | push-in | 4 | determination | 見なかったことにしてくれ |
| 27 | 80.6 | 4.5 | C | `sp16_orb_roll` | - | o | push-in | 3 | curiosity | - |
| 28 | 85.1 | 4.0 | C | `sp45_cat_snatch` | - | o | static | 4 | anger | - |
| 29 | 89.1 | 3.5 | C | `sp37_lyra_hand` | - | o | static | 2 | curiosity | - |
| 30 | 92.6 | 2.5 | I | `sp17_candela` | zeff | o | push-in | 4 | anger | - |
| 31 | 95.1 | 3.5 | C | `sp38_zeff_look` | - | - | static | 1 | curiosity | - |
| 32 | 98.6 | 4.0 | C | `sp47_zeff_shrug` | zeff | - | static | 1 | contentment | - |
| 33 | 102.6 | 4.5 | C | `sp39_lyra_look` | lyra, dr_puffington | o | static | 2 | puzzled | - |
| 34 | 107.1 | 5.0 | C | `sp22_lyra_cat` | lyra, candela | o | static | 1 | curiosity | のこです かわいい |
| 35 | 112.1 | 2.0 | I | `sp20_candela_away` | - | - | - | None | curiosity | - |
| 36 | 114.1 | 4.0 | C | `sp46_dr_relief` | dr_puffington | o | static | 2 | curiosity | - |
| 37 | 118.1 | 5.0 | C | `sp48_endcard_cat` | - | o | static | 0 | contentment | - |
