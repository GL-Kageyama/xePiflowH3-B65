# つながり検品（境界 PSNR）

- cuts 33 / boundaries 32 / mean **15.5 dB** / min 6.9 / max 33.9
- 20dB 以上 8 / 22dB 以上 8 / I2V 継続ペア合格: **True**

| # | 前 | 次 | PSNR dB |
|---:|---|---|---:|
| 1 | `sp32_city_establish` | `sp01_j1` | 11.3 |
| 2 | `sp01_j1` | `sp18_heart_glow` | 10.6 |
| 3 | `sp18_heart_glow` | `sp33_dr_pride` | 10.4 |
| 4 | `sp33_dr_pride` | `sp34_steal` | 10.7 |
| 5 | `sp34_steal` | `sp02_dr_angry` | 9.3 |
| 6 | `sp02_dr_angry` | `sp35_lyra_boot` | 8.7 |
| 7 | `sp35_lyra_boot` | `sp03_lyra_rise` | 9.5 |
| 8 | `sp03_lyra_rise` | `sp04_zeff_run` | 9.7 |
| 9 | `sp04_zeff_run` | `sp05_zeff_sprint` | 31.8 |
| 10 | `sp05_zeff_sprint` | `sp19_lyra_glide` | 33.9 |
| 11 | `sp19_lyra_glide` | `sp06_vault` | 8.9 |
| 12 | `sp06_vault` | `sp07_slide` | 11.1 |
| 13 | `sp07_slide` | `sp08_balance` | 10.6 |
| 14 | `sp08_balance` | `sp28_lyra_dive` | 10.3 |
| 15 | `sp28_lyra_dive` | `sp36_lyra_interest` | 6.9 |
| 16 | `sp36_lyra_interest` | `sp09_gapjump` | 11.1 |
| 17 | `sp09_gapjump` | `sp30_chase_2shot` | 10.0 |
| 18 | `sp30_chase_2shot` | `sp29_zeff_glance` | 9.8 |
| 19 | `sp29_zeff_glance` | `sp10_wallkick_foot` | 8.0 |
| 20 | `sp10_wallkick_foot` | `sp11_wallkick_leap` | 32.9 |
| 21 | `sp11_wallkick_leap` | `sp12_drop` | 9.2 |
| 22 | `sp12_drop` | `sp13_roll` | 32.9 |
| 23 | `sp13_roll` | `sp01_j1` | 33.4 |
| 24 | `sp01_j1` | `sp14_pose` | 9.6 |
| 25 | `sp14_pose` | `sp15_slip` | 12.1 |
| 26 | `sp15_slip` | `sp16_orb_roll` | 32.5 |
| 27 | `sp16_orb_roll` | `sp37_lyra_hand` | 8.3 |
| 28 | `sp37_lyra_hand` | `sp17_candela` | 11.5 |
| 29 | `sp17_candela` | `sp38_zeff_look` | 9.5 |
| 30 | `sp38_zeff_look` | `sp39_lyra_look` | 32.2 |
| 31 | `sp39_lyra_look` | `sp22_lyra_cat` | 32.3 |
| 32 | `sp22_lyra_cat` | `sp41_endcard` | 8.2 |

