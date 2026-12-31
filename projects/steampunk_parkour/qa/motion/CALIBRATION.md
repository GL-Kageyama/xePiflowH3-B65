# 校正 — 高速モーション検品（thresholds）

- 合格群 15 本 / 破綻群 1 本
- margin: higher_better ×0.9 / higher_worse ×1.1
- 合格群: pk_cam_lowtrack, pk_cam_overhead, pk_cam_pushin, pk_cam_snapzoom, pk_cam_tilt, pk_cam_whip, pk_mv_climb, pk_mv_leap, pk_mv_roll, pk_mv_slide, pk_mv_vault, pk_mv_wallrun, rd_r1_pursuer_night, rd_r5_steam_reveal, rd_r6_shadow_wall
- 破綻群: rd_f5_birds_flurry

| 指標 | 向き | 閾値 | good p05 | good p95 | bad 値 | 分離 |
|---|---|---:|---:|---:|---|---|
| `edge_iou_p05` | higher_better | **0.3002** | 0.3336 | 0.7468 | 0.3830 | weak |
| `edge_iou_min` | higher_better | **0.1529** | 0.1699 | 0.6990 | 0.3350 | weak |
| `peak_stability` | higher_better | **0.3301** | 0.3668 | 1.0386 | 0.5990 | weak |
| `flow_coherence_mean` | higher_better | **0.5176** | 0.5751 | 0.9020 | 0.4380 | ok |
| `flow_div_p95` | higher_worse | **0.4295** | 0.0907 | 0.3904 | 0.7135 | ok |
| `flicker_max` | higher_worse | **0.0711** | 0.0073 | 0.0646 | 0.0660 | weak |
| `area_spike_max` | higher_worse | **4.0260** | 1.2350 | 3.6600 | 2.3600 | weak |
| `centroid_jump_max` | higher_worse | **0.5030** | 0.0526 | 0.4573 | 0.2190 | weak |
| `dir_flip_count` | higher_worse | **36.9600** | 0.0000 | 33.6000 | 18.0000 | weak |

判定：higher_better は `値 < 閾値` で NG、higher_worse は `値 > 閾値` で NG。
