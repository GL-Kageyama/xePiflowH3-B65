# 多層検品レポート（ref_variants）

- 生成日: 2026-12-24 06:04:25
- 対象: 86候補 / attentionあり 36候補
## 2層の検品層

- ① **品物の検品層**: `/home/kage/models/Qwen3-VL-8B-Instruct`（原寸1問1答: script_fidelity / ref_composition / character_identity / outfit / hand_ownership / extra_character）＋機械検証（CLIP/DINOv2・構図・衣装色・検出器）
- ② **美的感覚の検品層**: `/home/kage/models/ArtiMuse-8B`（美学スコア0–100＋8属性講評）
- 補助スクリーニング（合否に使わない）: シートVLM(4B)=True / フレームVLM(4B)=True / Tier0=True
- 品物8Bが未実行のため4Bで代替: False
- 注意: 4Bはスクリーニングのみ。品物検品のattentionは8Bフレーム検品＋機械検証＋シート/ Tier0 の信号。美的感覚スコアは相対比較・人間ゲートの補助で、自動合否には使わない。

## 選好候補一覧

| Cut | 候補 | Tier0 | シートVLM(4B) | 品物:script | refcomp | identity | outfit | hand | extra | 美的ArtiMuse | 機械検証flags | 4Bscreen | attention(品物+機械) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1-C1 | S1-C1__s01 | OK | pass | 0/3 | 3/3 | 3/3 | 3/3 | - | 3/3 clean | 38.195 (max 42.443) | - | 3 | item_vlm:script_fidelity(0/3) |
| S1-C2 | S1-C2__s01 | OK | pass | 2/3 | 0/3 | 3/6 | 3/6 | - | 3/3 clean | 46.952 (max 48.283) | - | 3 | item_vlm:script_fidelity(2/3), item_vlm:ref_composition(0/3), item_vlm:character_identity:whale(0/3), item_vlm:outfit:whale(0/3) |
| S2-C1 | S2-C1__s01 | OK | pass | 0/3 | 0/3 | 3/6 | 6/6 | 3/3 | 3/3 clean | 50.631 (max 52.253) | - | 2 | item_vlm:script_fidelity(0/3), item_vlm:ref_composition(0/3), item_vlm:character_identity:whale(0/3) |
| S2-C2 | S2-C2__s01 | OK | pass | 0/3 | 0/3 | 0/6 | 4/6 | - | 3/3 clean | 51.905 (max 52.847) | - | 4 | item_vlm:script_fidelity(0/3), item_vlm:ref_composition(0/3), item_vlm:character_identity:girl(0/3), item_vlm:character_identity:whale(0/3), item_vlm:outfit:girl(1/3) |
| S3-C1 | S3-C1__s01 | OK | pass | 1/3 | 0/3 | 3/6 | 6/6 | - | 3/3 clean | 40.206 (max 41.398) | - | 3 | item_vlm:script_fidelity(1/3), item_vlm:ref_composition(0/3), item_vlm:character_identity:girl(0/3) |
| S3-C2 | S3-C2__s01 | OK | pass | 1/3 | 0/3 | 3/9 | 6/9 | 3/3 | 3/3 clean | 38.467 (max 39.855) | - | 6 | item_vlm:script_fidelity(1/3), item_vlm:ref_composition(0/3), item_vlm:character_identity:girl(0/3), item_vlm:character_identity:whale(0/3), item_vlm:outfit:whale(0/3) |
| S4-C1 | S4-C1__s01 | OK | pass | 0/3 | 0/3 | 5/9 | 6/9 | - | 3/3 clean | 37.785 (max 40.309) | - | 4 | item_vlm:script_fidelity(0/3), item_vlm:ref_composition(0/3), item_vlm:character_identity:girl(0/3), item_vlm:character_identity:whale(2/3), item_vlm:outfit:whale(0/3) |
| S4-C2 | S4-C2__s01 | OK | pass | 0/3 | 0/3 | 3/9 | 9/9 | - | 3/3 clean | 46.058 (max 47.625) | - | 3 | item_vlm:script_fidelity(0/3), item_vlm:ref_composition(0/3), item_vlm:character_identity:girl(0/3), item_vlm:character_identity:boy(0/3) |
| S5-C1 | S5-C1__s01 | OK | pass | 3/3 | 0/3 | 6/9 | 6/9 | - | 3/3 clean | 41.713 (max 46.742) | composition_low | 4 | item_vlm:ref_composition(0/3), item_vlm:character_identity:girl(0/3), item_vlm:outfit:girl(0/3), mech:composition_low |
| S5-C2 | S5-C2__s01 | OK | pass | 3/3 | 0/3 | 6/9 | 7/9 | - | 3/3 clean | 44.246 (max 51.231) | - | 3 | item_vlm:ref_composition(0/3), item_vlm:character_identity:girl(0/3), item_vlm:outfit:whale(1/3) |
| S6-C1 | S6-C1__s01 | OK | pass | 0/3 | 3/3 | 5/12 | 9/12 | - | 3/3 clean | 59.838 (max 61.95) | - | 6 | item_vlm:script_fidelity(0/3), item_vlm:character_identity:dragon(0/3), item_vlm:character_identity:boy(2/3), item_vlm:character_identity:whale(0/3), item_vlm:outfit:whale(0/3) |
| S6-C2 | S6-C2__s01 | OK | pass | 0/3 | 0/3 | 5/12 | 3/12 | - | 3/3 clean | 42.634 (max 47.385) | identity_low:dino:girl:0.0701 | 8 | item_vlm:script_fidelity(0/3), item_vlm:ref_composition(0/3), item_vlm:character_identity:whale(2/3), item_vlm:character_identity:girl(0/3), item_vlm:character_identity:boy(0/3), item_vlm:outfit:whale(0/3), item_vlm:outfit:girl(0/3), item_vlm:outfit:boy(0/3), mech:identity_low:dino:girl:0.0701 |
| S6-C3 | S6-C3__s01 | OK | pass | 1/3 | 2/3 | 8/12 | 10/12 | - | 3/3 clean | 52.848 (max 54.595) | - | 8 | item_vlm:script_fidelity(1/3), item_vlm:ref_composition(2/3), item_vlm:character_identity:boy(2/3), item_vlm:character_identity:whale(0/3), item_vlm:outfit:boy(2/3), item_vlm:outfit:whale(2/3) |
| S7-C1 | S7-C1__s01 | OK | pass | 0/3 | 0/3 | 3/12 | 3/12 | - | 3/3 clean | 42.794 (max 44.449) | - | 10 | item_vlm:script_fidelity(0/3), item_vlm:ref_composition(0/3), item_vlm:character_identity:whale(0/3), item_vlm:character_identity:girl(0/3), item_vlm:character_identity:boy(0/3), item_vlm:outfit:whale(0/3), item_vlm:outfit:girl(0/3), item_vlm:outfit:boy(0/3) |
| S7-C2 | S7-C2__s01 | OK | pass | 0/3 | 1/3 | 5/12 | 6/12 | - | 3/3 clean | 44.119 (max 46.997) | - | 7 | item_vlm:script_fidelity(0/3), item_vlm:ref_composition(1/3), item_vlm:character_identity:whale(2/3), item_vlm:character_identity:girl(0/3), item_vlm:character_identity:boy(0/3), item_vlm:outfit:girl(0/3), item_vlm:outfit:boy(0/3) |
| S8-C1 | S8-C1__s01 | OK | pass | 3/3 | 3/3 | 8/12 | 4/12 | - | 3/3 clean | 53.795 (max 55.288) | - | 3 | item_vlm:character_identity:girl(0/3), item_vlm:character_identity:boy(2/3), item_vlm:outfit:girl(0/3), item_vlm:outfit:boy(1/3), item_vlm:outfit:dragon(0/3) |
| S8-C2 | S8-C2__s01 | OK | pass | 0/3 | 0/3 | 9/12 | 3/12 | 3/3 | 3/3 clean | 50.555 (max 50.898) | composition_low | 7 | item_vlm:script_fidelity(0/3), item_vlm:ref_composition(0/3), item_vlm:character_identity:girl(0/3), item_vlm:outfit:girl(0/3), item_vlm:outfit:boy(0/3), item_vlm:outfit:whale(0/3), mech:composition_low |
| S9-C1 | S9-C1__s01 | OK | pass | 1/3 | 3/3 | 3/12 | 4/12 | - | 3/3 clean | 41.153 (max 44.11) | - | 8 | item_vlm:script_fidelity(1/3), item_vlm:character_identity:girl(0/3), item_vlm:character_identity:boy(0/3), item_vlm:character_identity:dragon(0/3), item_vlm:outfit:girl(0/3), item_vlm:outfit:boy(0/3), item_vlm:outfit:dragon(1/3) |
| S9-C2 | S9-C2__s01 | OK | pass | 3/3 | 1/3 | 6/12 | 6/12 | - | 3/3 clean | 54.688 (max 56.998) | blue_low_person_region:0.02105 | 6 | item_vlm:ref_composition(1/3), item_vlm:character_identity:girl(0/3), item_vlm:character_identity:boy(0/3), item_vlm:outfit:girl(0/3), item_vlm:outfit:boy(0/3), mech:blue_low_person_region:0.02105 |
| S9-C3 | S9-C3__s01 | OK | pass | 0/3 | 3/3 | 6/12 | 6/12 | - | 3/3 clean | 54.346 (max 55.066) | - | 6 | item_vlm:script_fidelity(0/3), item_vlm:character_identity:girl(0/3), item_vlm:character_identity:boy(0/3), item_vlm:outfit:girl(0/3), item_vlm:outfit:boy(0/3) |
| S10-C1 | S10-C1__s01 | OK | pass | 0/3 | 3/3 | 8/12 | 8/12 | - | 3/3 clean | 56.779 (max 58.081) | - | 4 | item_vlm:script_fidelity(0/3), item_vlm:character_identity:girl(0/3), item_vlm:character_identity:boy(2/3), item_vlm:outfit:girl(2/3), item_vlm:outfit:dragon(0/3) |
| S10-C2 | S10-C2__s01 | OK | pass | 2/3 | 2/3 | 6/9 | 9/9 | 3/3 | 3/3 clean | 50.512 (max 51.654) | - | 4 | item_vlm:script_fidelity(2/3), item_vlm:ref_composition(2/3), item_vlm:character_identity:girl(0/3) |
| S10-C3 | S10-C3__s01 | OK | pass | 3/3 | 0/3 | 0/12 | 6/12 | - | 3/3 clean | 41.277 (max 41.984) | composition_low | 9 | item_vlm:ref_composition(0/3), item_vlm:character_identity:whale(0/3), item_vlm:character_identity:girl(0/3), item_vlm:character_identity:boy(0/3), item_vlm:character_identity:dragon(0/3), item_vlm:outfit:girl(0/3), item_vlm:outfit:dragon(0/3), mech:composition_low |
| S11-C1 | S11-C1__s01 | OK | pass | 3/3 | 0/3 | 10/12 | 8/12 | - | 3/3 clean | 52.046 (max 53.061) | - | 3 | item_vlm:ref_composition(0/3), item_vlm:character_identity:boy(1/3), item_vlm:outfit:boy(1/3), item_vlm:outfit:dragon(2/3), item_vlm:outfit:whale(2/3) |
| S11-C2 | S11-C2__s01 | OK | pass | 0/3 | 0/3 | 3/12 | 2/12 | - | 3/3 clean | 55.998 (max 57.622) | composition_low | 9 | item_vlm:script_fidelity(0/3), item_vlm:ref_composition(0/3), item_vlm:character_identity:girl(0/3), item_vlm:character_identity:boy(0/3), item_vlm:character_identity:whale(0/3), item_vlm:outfit:girl(0/3), item_vlm:outfit:boy(0/3), item_vlm:outfit:dragon(1/3), item_vlm:outfit:whale(1/3), mech:composition_low |
| S12-C1 | S12-C1__s01 | OK | pass | 0/3 | 0/3 | 3/9 | 3/9 | 0/3 | 3/3 clean | 59.395 (max 60.235) | - | 8 | item_vlm:script_fidelity(0/3), item_vlm:ref_composition(0/3), item_vlm:character_identity:girl(0/3), item_vlm:character_identity:boy(0/3), item_vlm:outfit:girl(0/3), item_vlm:outfit:boy(0/3), item_vlm:hand_ownership(0/3) |
| S12-C2 | S12-C2__s01 | OK | pass | 3/3 | 0/3 | 9/9 | 9/9 | - | 3/3 clean | 51.84 (max 53.151) | - | 3 | item_vlm:ref_composition(0/3) |
| S12-C3 | S12-C3__s02 | OK | pass | 0/3 | 0/3 | 3/9 | 5/9 | 0/3 | 3/3 clean | 46.654 (max 48.243) | identity_low:clip:dragon:0.5413 | 6 | item_vlm:script_fidelity(0/3), item_vlm:ref_composition(0/3), item_vlm:character_identity:girl(0/3), item_vlm:character_identity:boy(2/3), item_vlm:character_identity:dragon(1/3), item_vlm:outfit:girl(0/3), item_vlm:outfit:boy(2/3), item_vlm:hand_ownership(0/3), mech:identity_low:clip:dragon:0.5413 |

## attention の詳細

- `S1-C1__s01`: item_vlm:script_fidelity(0/3)
- `S1-C2__s01`: item_vlm:script_fidelity(2/3); item_vlm:ref_composition(0/3); item_vlm:character_identity:whale(0/3); item_vlm:outfit:whale(0/3)
- `S2-C1__s01`: item_vlm:script_fidelity(0/3); item_vlm:ref_composition(0/3); item_vlm:character_identity:whale(0/3)
- `S2-C2__s01`: item_vlm:script_fidelity(0/3); item_vlm:ref_composition(0/3); item_vlm:character_identity:girl(0/3); item_vlm:character_identity:whale(0/3); item_vlm:outfit:girl(1/3)
- `S2-C2__s03`: mech:composition_low
- `S3-C1__s01`: item_vlm:script_fidelity(1/3); item_vlm:ref_composition(0/3); item_vlm:character_identity:girl(0/3)
- `S3-C2__s01`: item_vlm:script_fidelity(1/3); item_vlm:ref_composition(0/3); item_vlm:character_identity:girl(0/3); item_vlm:character_identity:whale(0/3); item_vlm:outfit:whale(0/3)
- `S4-C1__s01`: item_vlm:script_fidelity(0/3); item_vlm:ref_composition(0/3); item_vlm:character_identity:girl(0/3); item_vlm:character_identity:whale(2/3); item_vlm:outfit:whale(0/3)
- `S4-C2__s01`: item_vlm:script_fidelity(0/3); item_vlm:ref_composition(0/3); item_vlm:character_identity:girl(0/3); item_vlm:character_identity:boy(0/3)
- `S5-C1__s01`: item_vlm:ref_composition(0/3); item_vlm:character_identity:girl(0/3); item_vlm:outfit:girl(0/3); mech:composition_low
- `S5-C1__s02`: mech:composition_low
- `S5-C1__s03`: mech:composition_low
- `S5-C2__s01`: item_vlm:ref_composition(0/3); item_vlm:character_identity:girl(0/3); item_vlm:outfit:whale(1/3)
- `S6-C1__s01`: item_vlm:script_fidelity(0/3); item_vlm:character_identity:dragon(0/3); item_vlm:character_identity:boy(2/3); item_vlm:character_identity:whale(0/3); item_vlm:outfit:whale(0/3)
- `S6-C2__s01`: item_vlm:script_fidelity(0/3); item_vlm:ref_composition(0/3); item_vlm:character_identity:whale(2/3); item_vlm:character_identity:girl(0/3); item_vlm:character_identity:boy(0/3); item_vlm:outfit:whale(0/3); item_vlm:outfit:girl(0/3); item_vlm:outfit:boy(0/3); mech:identity_low:dino:girl:0.0701
- `S6-C3__s01`: item_vlm:script_fidelity(1/3); item_vlm:ref_composition(2/3); item_vlm:character_identity:boy(2/3); item_vlm:character_identity:whale(0/3); item_vlm:outfit:boy(2/3); item_vlm:outfit:whale(2/3)
- `S7-C1__s01`: item_vlm:script_fidelity(0/3); item_vlm:ref_composition(0/3); item_vlm:character_identity:whale(0/3); item_vlm:character_identity:girl(0/3); item_vlm:character_identity:boy(0/3); item_vlm:outfit:whale(0/3); item_vlm:outfit:girl(0/3); item_vlm:outfit:boy(0/3)
- `S7-C2__s01`: item_vlm:script_fidelity(0/3); item_vlm:ref_composition(1/3); item_vlm:character_identity:whale(2/3); item_vlm:character_identity:girl(0/3); item_vlm:character_identity:boy(0/3); item_vlm:outfit:girl(0/3); item_vlm:outfit:boy(0/3)
- `S8-C1__s01`: item_vlm:character_identity:girl(0/3); item_vlm:character_identity:boy(2/3); item_vlm:outfit:girl(0/3); item_vlm:outfit:boy(1/3); item_vlm:outfit:dragon(0/3)
- `S8-C2__s01`: item_vlm:script_fidelity(0/3); item_vlm:ref_composition(0/3); item_vlm:character_identity:girl(0/3); item_vlm:outfit:girl(0/3); item_vlm:outfit:boy(0/3); item_vlm:outfit:whale(0/3); mech:composition_low
- `S8-C2__s03`: mech:blue_low_person_region:0.01954
- `S9-C1__s01`: item_vlm:script_fidelity(1/3); item_vlm:character_identity:girl(0/3); item_vlm:character_identity:boy(0/3); item_vlm:character_identity:dragon(0/3); item_vlm:outfit:girl(0/3); item_vlm:outfit:boy(0/3); item_vlm:outfit:dragon(1/3)
- `S9-C2__s01`: item_vlm:ref_composition(1/3); item_vlm:character_identity:girl(0/3); item_vlm:character_identity:boy(0/3); item_vlm:outfit:girl(0/3); item_vlm:outfit:boy(0/3); mech:blue_low_person_region:0.02105
- `S9-C3__s01`: item_vlm:script_fidelity(0/3); item_vlm:character_identity:girl(0/3); item_vlm:character_identity:boy(0/3); item_vlm:outfit:girl(0/3); item_vlm:outfit:boy(0/3)
- `S10-C1__s01`: item_vlm:script_fidelity(0/3); item_vlm:character_identity:girl(0/3); item_vlm:character_identity:boy(2/3); item_vlm:outfit:girl(2/3); item_vlm:outfit:dragon(0/3)
- `S10-C2__s01`: item_vlm:script_fidelity(2/3); item_vlm:ref_composition(2/3); item_vlm:character_identity:girl(0/3)
- `S10-C3__s01`: item_vlm:ref_composition(0/3); item_vlm:character_identity:whale(0/3); item_vlm:character_identity:girl(0/3); item_vlm:character_identity:boy(0/3); item_vlm:character_identity:dragon(0/3); item_vlm:outfit:girl(0/3); item_vlm:outfit:dragon(0/3); mech:composition_low
- `S11-C1__s01`: item_vlm:ref_composition(0/3); item_vlm:character_identity:boy(1/3); item_vlm:outfit:boy(1/3); item_vlm:outfit:dragon(2/3); item_vlm:outfit:whale(2/3)
- `S11-C2__s01`: item_vlm:script_fidelity(0/3); item_vlm:ref_composition(0/3); item_vlm:character_identity:girl(0/3); item_vlm:character_identity:boy(0/3); item_vlm:character_identity:whale(0/3); item_vlm:outfit:girl(0/3); item_vlm:outfit:boy(0/3); item_vlm:outfit:dragon(1/3); item_vlm:outfit:whale(1/3); mech:composition_low
- `S11-C2__s02`: mech:composition_low
- `S12-C1__s01`: item_vlm:script_fidelity(0/3); item_vlm:ref_composition(0/3); item_vlm:character_identity:girl(0/3); item_vlm:character_identity:boy(0/3); item_vlm:outfit:girl(0/3); item_vlm:outfit:boy(0/3); item_vlm:hand_ownership(0/3)
- `S12-C2__s01`: item_vlm:ref_composition(0/3)
- `S12-C3__s01`: sheet_vlm:min3; mech:identity_low:clip:dragon:0.543
- `S12-C3__s02`: item_vlm:script_fidelity(0/3); item_vlm:ref_composition(0/3); item_vlm:character_identity:girl(0/3); item_vlm:character_identity:boy(2/3); item_vlm:character_identity:dragon(1/3); item_vlm:outfit:girl(0/3); item_vlm:outfit:boy(2/3); item_vlm:hand_ownership(0/3); mech:identity_low:clip:dragon:0.5413
- `S12-C3__s03`: mech:identity_low:clip:dragon:0.5562
- `S12-C3__s04`: mech:identity_low:clip:dragon:0.556
