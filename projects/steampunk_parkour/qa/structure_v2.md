# 構成検品（L8）— 全体集計

- カット 33 / 合計 109.1 秒

## ACT 別

| ACT | カット | 秒 | 静/動 | 平均energy | 平均音量 | 平均切迫度 | 台詞カット | 登場キャラ |
|---|---:|---:|---|---:|---:|---:|---|---|
| 0-7 | 8 | 30.0 | 4/4 | 0.0229 | -38.9 | 2.4 | [3, 5, 7] | dr_puffington, lyra |
| 8-18 | 11 | 30.5 | 1/10 | 0.0516 | -20.6 | 3.1 | [8] | lyra, zeff |
| 19-28 | 10 | 30.0 | 3/7 | 0.0366 | -18.6 | 3.5 | [25] | zeff |
| 29-32 | 4 | 18.0 | 4/0 | 0.0096 | -62.5 | 1.2 | [31] | cat, dr_puffington, lyra |

## キャラ画面時間

| キャラ | 秒 | 占有率 |
|---|---:|---:|
| zeff | 17.5 | 16.0% |
| dr_puffington | 13.0 | 11.9% |
| lyra | 31.0 | 28.4% |
| candela | 0.0 | 0.0% |

- 台詞カット: [3, 5, 7, 8, 25, 31]
- orb 可視カット: [2, 3, 4, 5, 6, 7, 8, 10, 14, 15, 17, 24, 26, 27, 28, 30, 31, 32]
- 境界: I2V 8 本（平均 32.7 dB）／ハードカット 24 本（平均 9.8 dB）

## 自動検出した構造的問題

- calm_run=4（#29〜）静の連続が長い
- intense_run=8（#7〜）動の連続が長い/単調
- no_character_run=5（#19〜）人物が出ない区間
- orb_absent_run=6（#18〜）orb が画面にない区間
- dialogue_mid_gap=47.1s
- urgency_flat_run=10（緊張の起伏が乏しい区間）
- camera_repeat_ratio=0.38（同種カメラが続きやすい）

## タイムライン

| # | t | 秒 | 種別 | カット | キャラ | orb | カメラ | 切迫 | 感情 | energy | 台詞 |
|---:|---:|---:|---|---|---|---|---|---:|---|---:|---|
| 0 | 0.0 | 6.0 | C | `sp32_city_establish` | - | - | pan | 0 | neutral | 0.0232 | - |
| 1 | 6.0 | 2.5 | I | `sp01_j1` | - | - | static | 4 | determination | 0.027 | - |
| 2 | 8.5 | 4.5 | C | `sp18_heart_glow` | - | o | static | 1 | neutral | 0.0051 | - |
| 3 | 13.0 | 5.5 | C | `sp33_dr_pride` | dr_puffington | o | static | 3 | curiosity | 0.0162 | 見たかこれがわしの在新作ステームハートじゃ |
| 4 | 18.5 | 2.5 | I | `sp34_steal` | - | o | push-in | 2 | curiosity | 0.0224 | - |
| 5 | 21.0 | 3.0 | I | `sp02_dr_angry` | dr_puffington | o | push-in | 5 | anger | 0.0705 | 2号目! わしのココをかえせ! |
| 6 | 24.0 | 3.0 | C | `sp35_lyra_boot` | lyra | o | static | 1 | contentment | 0.0049 | - |
| 7 | 27.0 | 3.0 | I | `sp03_lyra_rise` | lyra | o | static | 3 | contentment | 0.0141 | 発見 相忍さん 追跡します |
| 8 | 30.0 | 3.0 | I | `sp04_zeff_run` | zeff | o | static | 3 | cocky | 0.0543 | 悪いな、ほかせ、カリルだけさ!カリルだけさ! |
| 9 | 33.0 | 2.5 | I | `sp05_zeff_sprint` | zeff | - | tracking | 4 | determination | 0.0531 | - |
| 10 | 35.5 | 2.5 | I | `sp19_lyra_glide` | lyra | o | push-in | 3 | determination | 0.074 | - |
| 11 | 38.0 | 2.5 | I | `sp06_vault` | lyra | - | tracking | 4 | determination | 0.0895 | - |
| 12 | 40.5 | 2.5 | I | `sp07_slide` | - | - | static | 3 | defeated_acceptance | 0.0202 | - |
| 13 | 43.0 | 2.5 | I | `sp08_balance` | - | - | tracking | 4 | determination | 0.0273 | - |
| 14 | 45.5 | 2.5 | I | `sp28_lyra_dive` | lyra | o | push-in | 3 | determination | 0.0569 | - |
| 15 | 48.0 | 4.5 | C | `sp36_lyra_interest` | lyra | o | static | 1 | curiosity | 0.0053 | - |
| 16 | 52.5 | 3.0 | I | `sp09_gapjump` | lyra | - | tracking | 4 | determination | 0.0382 | - |
| 17 | 55.5 | 2.5 | I | `sp30_chase_2shot` | zeff | o | static | 1 | curiosity | 0.0638 | - |
| 18 | 58.0 | 2.5 | I | `sp29_zeff_glance` | zeff | - | push-in | 4 | determination | 0.0849 | - |
| 19 | 60.5 | 2.0 | I | `sp10_wallkick_foot` | - | - | static | 4 | determination | 0.0212 | - |
| 20 | 62.5 | 2.0 | I | `sp11_wallkick_leap` | - | - | tracking | 4 | determination | 0.0823 | - |
| 21 | 64.5 | 2.5 | I | `sp12_drop` | - | - | static | 3 | panic | 0.0248 | - |
| 22 | 67.0 | 2.5 | I | `sp13_roll` | - | - | static | 4 | determination | 0.0258 | - |
| 23 | 69.5 | 2.5 | I | `sp01_j1` | - | - | static | 4 | determination | 0.027 | - |
| 24 | 72.6 | 4.5 | C | `sp14_pose` | zeff | o | push-in | 3 | determination | 0.0195 | - |
| 25 | 77.1 | 3.5 | I | `sp15_slip` | - | - | push-in | 4 | determination | 0.0339 | 見なかったことにしてくれ |
| 26 | 80.6 | 4.5 | C | `sp16_orb_roll` | - | o | push-in | 3 | curiosity | 0.0555 | - |
| 27 | 85.1 | 3.5 | C | `sp37_lyra_hand` | - | o | static | 2 | curiosity | 0.01 | - |
| 28 | 88.6 | 2.5 | I | `sp17_candela` | zeff | o | push-in | 4 | anger | 0.0661 | - |
| 29 | 91.1 | 3.5 | C | `sp38_zeff_look` | - | - | static | 1 | curiosity | 0.0126 | - |
| 30 | 94.6 | 4.5 | C | `sp39_lyra_look` | lyra, dr_puffington | o | static | 2 | puzzled | 0.0147 | - |
| 31 | 99.1 | 5.5 | C | `sp22_lyra_cat` | lyra, cat | o | static | 1 | curiosity | 0.0059 | のこです かわいい |
| 32 | 104.6 | 4.5 | C | `sp41_endcard` | - | o | static | 1 | neutral | 0.0051 | - |
