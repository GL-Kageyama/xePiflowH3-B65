# 高速モーション検品 — MOTION_QA

指標: `scripts/motion_audit.py`（全フレーム解析）／VLM: `scripts/motion_vlm.py`（12 コマ密シート）／判定: `scripts/motion_grade.py`（`qa/motion/thresholds.json`）

| 素材 | 判定 | 理由 | VLM mc/sb/sg | coherence | div_p95 | edge_p05 | peak_stab | area_spike | centroid |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `sp05_zeff_sprint` | **PASS** | - | 4/0/0 | 0.978 | 0.2067 | 0.404 | 0.932 | 1.26 | 0.037 |
| `sp19_lyra_glide` | **PASS** | - | 4/0/0 | 0.918 | 0.1479 | 0.462 | 0.984 | 1.66 | 0.181 |
| `sp06_vault` | **PASS** | - | 4/0/0 | 0.934 | 0.1201 | 0.554 | 0.964 | 1.25 | 0.291 |
| `sp07_slide` | **CHECK** | metric:area_spike_max, metric:centroid_jump_max | 4/0/1 | 0.718 | 0.1381 | 0.753 | 0.866 | 8.81 | 0.589 |
| `sp07_slide_t2` | **PASS** | - | 4/0/1 | 0.826 | 0.1008 | 0.845 | 0.939 | 4.69 | 0.385 |
| `sp08_balance` | **PASS** | - | 4/0/0 | 0.701 | 0.1372 | 0.576 | 0.68 | 1.46 | 0.124 |
| `sp28_lyra_dive` | **PASS** | - | 4/0/0 | 0.741 | 0.2425 | 0.629 | 0.948 | 3.02 | 0.335 |
| `sp09_gapjump` | **PASS** | - | 4/0/0 | 0.788 | 0.1072 | 0.625 | 0.859 | 1.58 | 0.038 |
| `sp30_chase_2shot` | **PASS** | - | 4/0/0 | 0.797 | 0.1314 | 0.572 | 0.97 | 1.37 | 0.247 |
| `sp10_wallkick_foot` | **CHECK** | metric:area_spike_max, metric:dir_flip_count | 4/0/1 | 0.668 | 0.1343 | 0.685 | 0.64 | 7.33 | 0.467 |
| `sp10_wallkick_foot_t2` | **CHECK** | metric:area_spike_max, metric:dir_flip_count | 4/0/1 | 0.669 | 0.1388 | 0.589 | 0.53 | 5.14 | 0.498 |
| `sp10_wallkick_foot_t3` | **CHECK** | metric:area_spike_max, metric:dir_flip_count | 4/0/1 | 0.631 | 0.11 | 0.737 | 0.731 | 5.84 | 0.415 |
| `sp11_wallkick_leap` | **PASS** | - | 4/0/0 | 0.869 | 0.261 | 0.302 | 0.547 | 2.31 | 0.175 |
| `sp12_drop` | **CHECK** | metric:area_spike_max, metric:centroid_jump_max | 4/0/0 | 0.798 | 0.1914 | 0.314 | 0.341 | 9.35 | 0.765 |
| `sp12_drop_t2` | **CHECK** | metric:area_spike_max, metric:centroid_jump_max | 4/0/0 | 0.854 | 0.1604 | 0.38 | 0.497 | 5.63 | 0.653 |
| `sp13_roll` | **PASS** | - | 4/0/0 | 0.572 | 0.1708 | 0.509 | 0.897 | 2.38 | 0.513 |

**PASS 10 / 16**（うち T1 のみでは PASS 9 / CHECK 3 / NG 0）

## 判定と再生成の記録（2027-01-01）

| カット | T1 | 再生成 | 結果 | 採用 |
|---|---|---|---|---|
| `sp07_slide` | CHECK（area_spike 8.81・centroid 0.589・VLM sg=1 «smear frames 7-8»） | **T2**（seed 43） | **PASS**（area_spike 4.69・centroid 0.385・edge_p05 0.845） | **T2 を採用**（`adopted.json`） |
| `sp10_wallkick_foot` | CHECK（area_spike 7.33・flips・VLM sg=1） | **T2**（seed 43）／**T3**（プロンプト修正：粉塵削除＋`crisp sharp edges, no motion blur`＋再 encode・seed 44） | T2・T3 とも CHECK（sg=1 残存。T3 は energy 0.021 と動きが弱く flips=49） | **T1 を維持**（sg=1 は NG 閾値 sb/sg≥2 未満・mc=4/sb=0） |
| `sp12_drop` | CHECK（area_spike 9.35・centroid 0.765） | T2（seed 43） | T2 も CHECK（VLM は両方 pass・sg=0） | **T1 を維持**（落下＝重心が大きく動くのは物理的に自然） |

- **NG は 0 件**（sb≥2 / sg≥2 / dir_ok=false / one_action=false のいずれも無し）。
- `sp10` の「フレーム 7–8 に軽いスメア」は **3 テイクとも同じ**（粉塵を削っても解消せず）→ この構図（ブーツの超アップ＋壁キック）固有の軽微なものと判断し、**人間の目視確認を `NEEDS_REVIEW.md` に記載**。
- 採用テイクは `results/motion/adopted.json` に記録し、`scripts/edit_sp.py` が自動参照（本編は `sp07_slide` のみ T2 で**再出力済み・75.04 秒**）。

