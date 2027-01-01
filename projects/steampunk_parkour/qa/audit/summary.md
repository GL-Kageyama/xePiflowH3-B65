# 全体検品サマリ — STEAM HEART v3

- 作品: `results/steamheart_v3.mp4`
- 判定: **PASS 19 / FAIL 13 / n/a 0**

| ID | 層 | 指標 | 条件 | 実測 | 判定 |
|---|---|---|---|---:|---|
| S1a | L8 | `prop_absent_run_max` | <= 2 | 6 | **FAIL** |
| S1b | L8 | `n_cuts_with_character` (character=candela,before_act=ACT3) | >= 2 | 1 | **FAIL** |
| S2 | L8 | `n_cuts_with_character` (character=zeff,before_act=ACT2) | >= 1 | 1 | **PASS** |
| S3 | L8 | `first_appearance_pct` (character=candela) | <= 0.45 | 0.243 | **PASS** |
| S4a | L8 | `dialogue_max_gap_s` | <= 20 | 30.0 | **FAIL** |
| S4b | L8 | `dialogue_head_gap_s` | <= 20 | 15.5 | **PASS** |
| S4c | L8 | `acts_missing_dialogue` | == 0 | 0 | **PASS** |
| S5a | L8 | `urgency_range` | >= 3 | 5 | **PASS** |
| S5b | L8 | `urgency_flat_run_max` | <= 4 | 10 | **FAIL** |
| S5c | L8 | `intense_run_max` | <= 6 | 6 | **PASS** |
| S5d | L8 | `calm_run_max` | <= 4 | 5 | **FAIL** |
| S6a | L8 | `character_arc_steps` (character=zeff) | >= 2 | 5 | **PASS** |
| S6b | L8 | `character_arc_steps` (character=lyra) | >= 2 | 4 | **PASS** |
| S6c | L8 | `character_arc_steps` (character=dr_puffington) | >= 2 | 3 | **PASS** |
| S6d | L8 | `character_arc_steps` (character=candela) | >= 2 | 3 | **PASS** |
| S7a | L8 | `screen_share` (character=zeff) | >= 0.25 | 0.187 | **FAIL** |
| S7b | L8 | `screen_share` (character=lyra) | >= 0.15 | 0.207 | **PASS** |
| S7c | L8 | `screen_share` (character=lyra) | <= 0.25 | 0.207 | **PASS** |
| S7d | L8 | `screen_share` (character=dr_puffington) | >= 0.1 | 0.146 | **PASS** |
| S7e | L8 | `screen_share` (character=candela) | >= 0.06 | 0.073 | **PASS** |
| S8a | L8 | `act_seconds_min` | >= 25 | 26.0 | **PASS** |
| S8b | L8 | `act_seconds_max` | <= 35 | 35.0 | **PASS** |
| S8c | L8 | `camera_repeat_run_max` | <= 2 | 5 | **FAIL** |
| S8d | L8 | `avg_shot_len` | >= 3.0 | 3.24 | **PASS** |
| S9 | L8 | `dialogue_keyword_present` (keyword=世界にたった) | >= 1 | 1 | **PASS** |
| S10 | L8 | `last_cut_has_prop` | == True | True | **PASS** |
| R1 | L8VLM | `fast_score` | >= 6 | 3 | **FAIL** |
| R2 | L8VLM | `final_score` | >= 6 | 5 | **FAIL** |
| R3 | L8VLM | `fast_setup_payoff` | >= 4 | 2 | **FAIL** |
| R4 | L8VLM | `final_setup_payoff` | >= 4 | 3 | **FAIL** |
| R5 | L8VLM | `fast_ending` | >= 3 | 2 | **FAIL** |
| R6 | L8VLM | `final_ending` | >= 3 | 2 | **FAIL** |
