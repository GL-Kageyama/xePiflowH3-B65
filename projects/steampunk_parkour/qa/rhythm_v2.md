# リズム検品（緩急）

- カット数 33 / 平均エネルギー 0.035

| # | 素材 | 種別 | 秒 | 速度 | エネルギー | 音量 dB |
|---:|---|---|---:|---:|---:|---:|
| 0 | `sp32_city_establish` | calm | 6.0 | 0.6 | 0.0232 | -180.0 |
| 1 | `sp01_j1` | intense | 2.5 | 1.0 | 0.027 | -17.1 |
| 2 | `sp18_heart_glow` | calm | 4.5 | 0.6 | 0.0051 | -19.3 |
| 3 | `sp33_dr_pride` | calm | 5.5 | 0.6 | 0.0162 | -22.1 |
| 4 | `sp34_steal` | intense | 2.5 | 1.0 | 0.0224 | -17.4 |
| 5 | `sp02_dr_angry` | intense | 3.0 | 1.0 | 0.0705 | -14.5 |
| 6 | `sp35_lyra_boot` | calm | 3.0 | 0.6 | 0.0049 | -26.1 |
| 7 | `sp03_lyra_rise` | intense | 3.0 | 1.0 | 0.0141 | -14.4 |
| 8 | `sp04_zeff_run` | intense | 3.0 | 1.0 | 0.0543 | -20.6 |
| 9 | `sp05_zeff_sprint` | intense | 2.5 | 1.3 | 0.0531 | -21.4 |
| 10 | `sp19_lyra_glide` | intense | 2.5 | 1.3 | 0.074 | -29.3 |
| 11 | `sp06_vault` | intense | 2.5 | 1.3 | 0.0895 | -17.8 |
| 12 | `sp07_slide` | intense | 2.5 | 1.3 | 0.0202 | -17.7 |
| 13 | `sp08_balance` | intense | 2.5 | 1.3 | 0.0273 | -27.2 |
| 14 | `sp28_lyra_dive` | intense | 2.5 | 1.3 | 0.0569 | -13.8 |
| 15 | `sp36_lyra_interest` | calm | 4.5 | 0.6 | 0.0053 | -18.9 |
| 16 | `sp09_gapjump` | intense | 3.0 | 1.0 | 0.0382 | -10.2 |
| 17 | `sp30_chase_2shot` | intense | 2.5 | 1.3 | 0.0638 | -23.8 |
| 18 | `sp29_zeff_glance` | intense | 2.5 | 1.0 | 0.0849 | -25.8 |
| 19 | `sp10_wallkick_foot` | intense | 2.0 | 1.5 | 0.0212 | -9.1 |
| 20 | `sp11_wallkick_leap` | intense | 2.0 | 1.5 | 0.0823 | -12.1 |
| 21 | `sp12_drop` | intense | 2.5 | 1.0 | 0.0248 | -16.2 |
| 22 | `sp13_roll` | intense | 2.5 | 1.3 | 0.0258 | -28.1 |
| 23 | `sp01_j1` | intense | 2.5 | 1.0 | 0.027 | -15.4 |
| 24 | `sp14_pose` | calm | 4.5 | 0.6 | 0.0195 | -30.3 |
| 25 | `sp15_slip` | intense | 3.5 | 1.0 | 0.0339 | -12.7 |
| 26 | `sp16_orb_roll` | calm | 4.5 | 0.6 | 0.0555 | -15.4 |
| 27 | `sp37_lyra_hand` | calm | 3.5 | 0.6 | 0.01 | -23.0 |
| 28 | `sp17_candela` | intense | 2.5 | 1.0 | 0.0661 | -24.2 |
| 29 | `sp38_zeff_look` | calm | 3.5 | 0.6 | 0.0126 | -34.8 |
| 30 | `sp39_lyra_look` | calm | 4.5 | 0.6 | 0.0147 | -19.6 |
| 31 | `sp22_lyra_cat` | calm | 5.5 | 0.6 | 0.0059 | -15.8 |
| 32 | `sp41_endcard` | calm | 4.5 | 0.6 | 0.0051 | -180.0 |

## 設計との比較

```json
{
 "energy_ratio": 3.14,
 "loudness_gap_db": 30.3,
 "length_ratio": 0.58,
 "silence_count": 2,
 "max_calm_run": 4,
 "max_intense_run": 8,
 "alternations": 12
}
```

## チェック

```json
{"energy_ratio": true, "loudness_gap_db": true, "length_ratio": true, "silence_count": true, "max_calm_run": true, "alternations": true}
```

**PASS: True**

