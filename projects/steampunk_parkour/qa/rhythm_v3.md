# リズム検品（緩急）

- カット数 38 / 平均エネルギー 0.0335

| # | 素材 | 種別 | 秒 | 速度 | エネルギー | 音量 dB |
|---:|---|---|---:|---:|---:|---:|
| 0 | `sp32_city_establish` | calm | 5.0 | 0.6 | 0.0369 | -180.0 |
| 1 | `sp43_zeff_sneak` | calm | 4.0 | 0.6 | 0.0127 | -23.8 |
| 2 | `sp44_cat_watch` | calm | 3.0 | 0.6 | 0.0093 | -21.0 |
| 3 | `sp18_heart_glow` | calm | 3.5 | 0.6 | 0.0085 | -18.2 |
| 4 | `sp33_dr_pride` | calm | 4.5 | 0.6 | 0.0315 | -23.0 |
| 5 | `sp34_steal` | intense | 2.0 | 1.0 | 0.0421 | -22.1 |
| 6 | `sp02_dr_angry` | intense | 2.5 | 1.0 | 0.065 | -13.9 |
| 7 | `sp35_lyra_boot` | calm | 2.5 | 0.6 | 0.01 | -31.5 |
| 8 | `sp03_lyra_rise` | intense | 2.5 | 1.0 | 0.0332 | -13.8 |
| 9 | `sp21_zeff_feed` | calm | 4.0 | 0.6 | 0.0123 | -22.5 |
| 10 | `sp04_zeff_run` | intense | 2.5 | 1.0 | 0.055 | -21.1 |
| 11 | `sp01_j1` | intense | 2.5 | 1.0 | 0.0512 | -17.1 |
| 12 | `sp19_lyra_glide` | intense | 2.5 | 1.3 | 0.0624 | -24.5 |
| 13 | `sp06_vault` | intense | 2.5 | 1.3 | 0.0891 | -15.5 |
| 14 | `sp07_slide` | intense | 2.5 | 1.5 | 0.0164 | -21.3 |
| 15 | `sp50_lyra_close` | intense | 2.5 | 1.3 | 0.076 | -15.0 |
| 16 | `sp51_lyra_line` | calm | 3.5 | 0.6 | 0.0175 | -34.7 |
| 17 | `sp09_gapjump` | intense | 2.5 | 1.0 | 0.0471 | -9.9 |
| 18 | `sp30_chase_2shot` | intense | 2.5 | 1.3 | 0.0548 | -23.4 |
| 19 | `sp29_zeff_glance` | calm | 2.5 | 0.6 | 0.0778 | -29.7 |
| 20 | `sp10_wallkick_foot` | intense | 2.0 | 1.5 | 0.0193 | -9.1 |
| 21 | `sp11_wallkick_leap` | intense | 2.0 | 1.5 | 0.0434 | -12.1 |
| 22 | `sp12_drop` | intense | 2.5 | 1.0 | 0.0217 | -16.2 |
| 23 | `sp13_roll` | intense | 2.5 | 1.3 | 0.0305 | -28.1 |
| 24 | `sp01_j1` | intense | 3.0 | 1.0 | 0.0512 | -15.2 |
| 25 | `sp14_pose` | calm | 5.0 | 0.6 | 0.033 | -180.0 |
| 26 | `sp15_slip` | intense | 3.5 | 1.0 | 0.0252 | -12.6 |
| 27 | `sp16_orb_roll` | calm | 4.5 | 0.6 | 0.0283 | -15.5 |
| 28 | `sp45_cat_snatch` | calm | 4.0 | 0.6 | 0.0198 | -25.8 |
| 29 | `sp37_lyra_hand` | calm | 3.5 | 0.6 | 0.0122 | -26.8 |
| 30 | `sp17_candela` | intense | 2.5 | 1.0 | 0.0579 | -24.6 |
| 31 | `sp38_zeff_look` | calm | 3.5 | 0.6 | 0.0163 | -32.6 |
| 32 | `sp47_zeff_shrug` | calm | 4.0 | 0.6 | 0.0154 | -31.1 |
| 33 | `sp39_lyra_look` | calm | 4.5 | 0.6 | 0.0181 | -19.6 |
| 34 | `sp22_lyra_cat` | calm | 5.0 | 0.6 | 0.0157 | -15.4 |
| 35 | `sp20_candela_away` | intense | 2.0 | 1.3 | 0.0233 | -33.3 |
| 36 | `sp46_dr_relief` | calm | 4.0 | 0.6 | 0.017 | -29.4 |
| 37 | `sp48_endcard_cat` | calm | 5.0 | 0.6 | 0.0163 | -24.9 |

## 設計との比較

```json
{
 "energy_ratio": 2.12,
 "loudness_gap_db": 23.0,
 "length_ratio": 0.62,
 "silence_count": 2,
 "max_calm_run": 5,
 "max_intense_run": 6,
 "alternations": 16
}
```

## チェック

```json
{"energy_ratio": true, "loudness_gap_db": true, "length_ratio": true, "silence_count": true, "max_calm_run": true, "alternations": true}
```

**PASS: True**

