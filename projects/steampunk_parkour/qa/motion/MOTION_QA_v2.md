# 高速モーション検品 — MOTION_QA

指標: `scripts/motion_audit.py`（全フレーム解析）／VLM: `scripts/motion_vlm.py`（12 コマ密シート）／判定: `scripts/motion_grade.py`（`qa/motion/thresholds.json`）

| 素材 | 判定 | 理由 | VLM mc/sb/sg | coherence | div_p95 | edge_p05 | peak_stab | area_spike | centroid |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `sp32_city_establish` | **PASS** | - | 3/0/0 | 0.99 | 0.0126 | 0.871 | 1.012 | 1.35 | 0.043 |
| `sp18_heart_glow` | **PASS** | - | 5/0/0 | 0.843 | 0.0125 | 0.954 | 0.997 | 2.6 | 0.462 |
| `sp33_dr_pride` | **CHECK** | metric:flow_coherence_mean, metric:flicker_max, metric:dir_flip_count | 4/0/0 | 0.497 | 0.0917 | 0.754 | 0.865 | 3.3 | 0.337 |
| `sp34_steal` | **CHECK** | metric:flicker_max, metric:dir_flip_count | 5/0/0 | 0.777 | 0.2119 | 0.444 | 0.764 | 3.51 | 0.386 |
| `sp35_lyra_boot` | **PASS** | - | 5/0/0 | 0.554 | 0.0306 | 0.842 | 1.0 | 1.61 | 0.316 |
| `sp36_lyra_interest` | **PASS** | - | 4/0/0 | 0.506 | 0.0289 | 0.915 | 0.972 | 2.85 | 0.178 |
| `sp29_zeff_glance` | **PASS** | - | 4/0/0 | 0.807 | 0.2617 | 0.389 | 0.999 | 1.25 | 0.353 |
| `sp37_lyra_hand` | **PASS** | - | 4/0/0 | 0.899 | 0.0562 | 0.811 | 0.919 | 7.48 | 0.365 |
| `sp38_zeff_look` | **PASS** | - | 4/0/0 | 0.546 | 0.0987 | 0.79 | 0.863 | 4.42 | 0.362 |
| `sp39_lyra_look` | **PASS** | - | 4/0/0 | 0.527 | 0.0427 | 0.818 | 0.896 | 2.93 | 0.284 |
| `sp22_lyra_cat` | **CHECK** | metric:flicker_max, metric:area_spike_max, metric:centroid_jump_max | 4/0/0 | 0.838 | 0.1468 | 0.788 | 0.88 | 10.31 | 0.51 |
| `sp20_candela_away` | **CHECK** | metric:flow_coherence_mean, metric:flicker_max, metric:area_spike_max, metric:centroid_jump_max | 4/0/0 | 0.453 | 0.1366 | 0.735 | 0.895 | 4.5 | 0.626 |
| `sp41_endcard` | **CHECK** | metric:flow_coherence_mean, metric:centroid_jump_max, metric:dir_flip_count | 5/0/0 | 0.416 | 0.0231 | 0.942 | 0.995 | 1.72 | 0.53 |

**PASS 8 / 13**

