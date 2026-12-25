# 多層検品レポート（stage4_wave2）

- 生成日: 2026-12-25 06:45:46
- 対象: 24候補 / attentionあり 24候補
## 2層の検品層

- ① **品物の検品層**: `/home/kage/models/Qwen3-VL-8B-Instruct`（原寸1問1答: script_fidelity / ref_composition / character_identity / outfit / hand_ownership / extra_character）＋機械検証（CLIP/DINOv2・構図・衣装色・検出器）
- ② **美的感覚の検品層**: `/home/kage/models/ArtiMuse-8B`（美学スコア0–100＋8属性講評）
- 補助スクリーニング（合否に使わない）: シートVLM(4B)=False / フレームVLM(4B)=False / Tier0=True
- 品物8Bが未実行のため4Bで代替: False
- 注意: 4Bはスクリーニングのみ。品物検品のattentionは8Bフレーム検品＋機械検証＋シート/ Tier0 の信号。美的感覚スコアは相対比較・人間ゲートの補助で、自動合否には使わない。

## 選好候補一覧

| Cut | 候補 | Tier0 | シートVLM(4B) | 品物:script | refcomp | identity | outfit | hand | extra | 美的ArtiMuse | 機械検証flags | 4Bscreen | attention(品物+機械) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S5-C1 | S5-C1__s4s01 | OK | - | 4/6 | 0/6 | 14/18 | 16/18 | - | 6/6 clean | 49.614 (max 53.519) | - | - | item_vlm:script_fidelity(4/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:girl(4/6), item_vlm:character_identity:whale(4/6), item_vlm:outfit:whale(4/6) |
| S5-C2 | S5-C2__s4s03 | OK | - | 6/6 | 0/6 | 17/18 | 18/18 | - | 6/6 clean | 50.183 (max 55.225) | - | - | item_vlm:ref_composition(0/6), item_vlm:character_identity:girl(5/6) |
| S6-C2 | S6-C2__s4s03 | OK | - | 5/6 | 0/6 | 21/24 | 22/24 | - | 6/6 clean | 44.846 (max 55.81) | - | - | item_vlm:script_fidelity(5/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:girl(5/6), item_vlm:character_identity:boy(4/6), item_vlm:outfit:girl(5/6), item_vlm:outfit:boy(5/6) |
| S6-C3 | S6-C3__s4s01 | OK | - | 5/6 | 0/6 | 23/24 | 24/24 | - | 6/6 clean | 51.346 (max 55.705) | - | - | item_vlm:script_fidelity(5/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:whale(5/6) |
| S7-C1 | S7-C1__s4s01 | OK | - | 0/6 | 0/6 | 18/24 | 19/24 | - | 6/6 clean | 44.568 (max 52.077) | - | - | item_vlm:script_fidelity(0/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:girl(3/6), item_vlm:character_identity:boy(3/6), item_vlm:outfit:girl(4/6), item_vlm:outfit:boy(3/6) |
| S7-C2 | S7-C2__s4s01 | OK | - | 0/6 | 0/6 | 16/24 | 17/24 | - | 6/6 clean | 45.875 (max 48.641) | - | - | item_vlm:script_fidelity(0/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:whale(3/6), item_vlm:character_identity:girl(3/6), item_vlm:character_identity:boy(4/6), item_vlm:outfit:whale(3/6), item_vlm:outfit:girl(4/6), item_vlm:outfit:boy(4/6) |
| S8-C1 | S8-C1__s4s01 | OK | - | 6/6 | 0/6 | 24/24 | 24/24 | - | 6/6 clean | 54.279 (max 58.44) | - | - | item_vlm:ref_composition(0/6) |
| S8-C2 | S8-C2__s4s01 | OK | - | 1/6 | 0/6 | 16/24 | 21/24 | 4/6 | 6/6 clean | 51.645 (max 53.663) | - | - | item_vlm:script_fidelity(1/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:girl(0/6), item_vlm:character_identity:whale(4/6), item_vlm:outfit:girl(4/6), item_vlm:outfit:whale(5/6), item_vlm:hand_ownership(4/6), item_vlm:role_binding(4/6), item_vlm:arm_connection(5/6), vlm_consistency:role_binding=no, vlm_consistency:arm_connection=no |

## attention の詳細

- `S5-C1__s4s01`: item_vlm:script_fidelity(4/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(4/6); item_vlm:character_identity:whale(4/6); item_vlm:outfit:whale(4/6)
- `S5-C1__s4s02`: item_vlm:script_fidelity(4/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(5/6); item_vlm:character_identity:boy(5/6); item_vlm:character_identity:whale(3/6); item_vlm:outfit:boy(5/6); item_vlm:outfit:whale(4/6)
- `S5-C1__s4s03`: item_vlm:script_fidelity(4/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(3/6); item_vlm:character_identity:boy(5/6); item_vlm:character_identity:whale(3/6); item_vlm:outfit:whale(4/6)
- `S5-C2__s4s01`: item_vlm:script_fidelity(4/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(1/6)
- `S5-C2__s4s02`: item_vlm:script_fidelity(5/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(4/6); item_vlm:character_identity:whale(5/6)
- `S5-C2__s4s03`: item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(5/6)
- `S6-C2__s4s01`: item_vlm:script_fidelity(5/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:dragon(5/6); item_vlm:character_identity:girl(1/6); item_vlm:character_identity:boy(3/6); item_vlm:outfit:girl(5/6); item_vlm:outfit:boy(4/6)
- `S6-C2__s4s02`: item_vlm:script_fidelity(4/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(2/6); item_vlm:character_identity:boy(4/6); item_vlm:outfit:dragon(5/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(4/6)
- `S6-C2__s4s03`: item_vlm:script_fidelity(5/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(5/6); item_vlm:character_identity:boy(4/6); item_vlm:outfit:girl(5/6); item_vlm:outfit:boy(5/6)
- `S6-C3__s4s01`: item_vlm:script_fidelity(5/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:whale(5/6)
- `S6-C3__s4s02`: item_vlm:script_fidelity(2/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:dragon(5/6); item_vlm:character_identity:girl(5/6); item_vlm:character_identity:whale(4/6); item_vlm:outfit:dragon(4/6); item_vlm:outfit:whale(4/6)
- `S6-C3__s4s03`: item_vlm:script_fidelity(3/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(4/6); item_vlm:character_identity:boy(4/6); item_vlm:character_identity:whale(4/6); item_vlm:outfit:dragon(5/6); item_vlm:outfit:girl(5/6); item_vlm:outfit:boy(5/6); item_vlm:outfit:whale(4/6)
- `S7-C1__s4s01`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(3/6); item_vlm:character_identity:boy(3/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(3/6)
- `S7-C1__s4s02`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:dragon(4/6); item_vlm:character_identity:whale(2/6); item_vlm:character_identity:girl(4/6); item_vlm:character_identity:boy(4/6); item_vlm:outfit:dragon(4/6); item_vlm:outfit:whale(3/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(4/6); mech:composition_low
- `S7-C1__s4s03`: item_vlm:script_fidelity(1/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:dragon(5/6); item_vlm:character_identity:girl(4/6); item_vlm:character_identity:boy(5/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(5/6); mech:composition_low
- `S7-C2__s4s01`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:whale(3/6); item_vlm:character_identity:girl(3/6); item_vlm:character_identity:boy(4/6); item_vlm:outfit:whale(3/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(4/6)
- `S7-C2__s4s02`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:whale(3/6); item_vlm:character_identity:girl(2/6); item_vlm:character_identity:boy(4/6); item_vlm:outfit:whale(3/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(4/6)
- `S7-C2__s4s03`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:whale(3/6); item_vlm:character_identity:girl(2/6); item_vlm:character_identity:boy(4/6); item_vlm:outfit:whale(3/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(4/6)
- `S8-C1__s4s01`: item_vlm:ref_composition(0/6)
- `S8-C1__s4s02`: item_vlm:ref_composition(0/6)
- `S8-C1__s4s03`: item_vlm:ref_composition(0/6); item_vlm:character_identity:whale(5/6); item_vlm:outfit:whale(5/6)
- `S8-C2__s4s01`: item_vlm:script_fidelity(1/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(0/6); item_vlm:character_identity:whale(4/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:whale(5/6); item_vlm:hand_ownership(4/6); item_vlm:role_binding(4/6); item_vlm:arm_connection(5/6); vlm_consistency:role_binding=no; vlm_consistency:arm_connection=no
- `S8-C2__s4s02`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(0/6); item_vlm:character_identity:whale(4/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(5/6); item_vlm:outfit:whale(4/6); item_vlm:hand_ownership(3/6); item_vlm:role_binding(3/6); item_vlm:arm_connection(3/6); vlm_consistency:role_binding=no; vlm_consistency:arm_connection=no
- `S8-C2__s4s03`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(0/6); item_vlm:character_identity:whale(4/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:whale(4/6); item_vlm:hand_ownership(4/6); item_vlm:role_binding(4/6); item_vlm:arm_connection(5/6); vlm_consistency:role_binding=no; vlm_consistency:arm_connection=no
