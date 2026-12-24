# 多層検品レポート（stage2_pilot）

- 生成日: 2026-12-24 21:06:54
- 対象: 18候補 / attentionあり 18候補
## 2層の検品層

- ① **品物の検品層**: `/home/kage/models/Qwen3-VL-8B-Instruct`（原寸1問1答: script_fidelity / ref_composition / character_identity / outfit / hand_ownership / extra_character）＋機械検証（CLIP/DINOv2・構図・衣装色・検出器）
- ② **美的感覚の検品層**: `/home/kage/models/ArtiMuse-8B`（美学スコア0–100＋8属性講評）
- 補助スクリーニング（合否に使わない）: シートVLM(4B)=False / フレームVLM(4B)=False / Tier0=True
- 品物8Bが未実行のため4Bで代替: False
- 注意: 4Bはスクリーニングのみ。品物検品のattentionは8Bフレーム検品＋機械検証＋シート/ Tier0 の信号。美的感覚スコアは相対比較・人間ゲートの補助で、自動合否には使わない。

## 選好候補一覧

| Cut | 候補 | Tier0 | シートVLM(4B) | 品物:script | refcomp | identity | outfit | hand | extra | 美的ArtiMuse | 機械検証flags | 4Bscreen | attention(品物+機械) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1-C1 | S1-C1__s2s02 | OK | - | 0/6 | 0/6 | 2/6 | 3/6 | - | 6/6 clean | 49.825 (max 56.049) | - | - | item_vlm:script_fidelity(0/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:whale(2/6), item_vlm:outfit:whale(3/6) |
| S2-C1 | S2-C1__s2s01 | OK | - | 5/6 | 0/6 | 11/12 | 12/12 | 6/6 | 6/6 clean | 55.89 (max 58.729) | - | - | item_vlm:script_fidelity(5/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:whale(5/6) |
| S3-C2 | S3-C2__s2s01 | OK | - | 0/6 | 0/6 | 9/18 | 10/18 | 4/6 | 6/6 clean | 45.704 (max 47.67) | - | - | item_vlm:script_fidelity(0/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:girl(3/6), item_vlm:character_identity:boy(3/6), item_vlm:character_identity:whale(3/6), item_vlm:outfit:girl(3/6), item_vlm:outfit:boy(3/6), item_vlm:outfit:whale(4/6), item_vlm:hand_ownership(4/6), item_vlm:role_binding(4/6), item_vlm:arm_connection(3/6), vlm_consistency:role_binding=no, vlm_consistency:arm_connection=no |
| S6-C1 | S6-C1__s2s02 | OK | - | 3/6 | 0/6 | 19/24 | 18/24 | - | 6/6 clean | 51.771 (max 57.696) | - | - | item_vlm:script_fidelity(3/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:girl(5/6), item_vlm:character_identity:boy(4/6), item_vlm:character_identity:whale(4/6), item_vlm:outfit:dragon(3/6), item_vlm:outfit:girl(5/6), item_vlm:outfit:boy(4/6) |
| S12-C1 | S12-C1__s2s02 | OK | - | 1/6 | 0/6 | 14/18 | 13/18 | 3/6 | 6/6 clean | 50.788 (max 55.141) | - | - | item_vlm:script_fidelity(1/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:girl(3/6), item_vlm:character_identity:boy(5/6), item_vlm:outfit:girl(3/6), item_vlm:outfit:boy(5/6), item_vlm:outfit:dragon(5/6), item_vlm:hand_ownership(3/6), vlm_consistency:hand_ownership=no/role_binding=yes |
| S12-C3 | S12-C3__s2s01 | OK | - | 4/6 | 0/6 | 15/18 | 16/18 | 6/6 | 6/6 clean | 53.476 (max 55.676) | - | - | item_vlm:script_fidelity(4/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:girl(4/6), item_vlm:character_identity:boy(5/6), item_vlm:outfit:boy(4/6) |

## attention の詳細

- `S1-C1__s2s01`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:whale(2/6); item_vlm:outfit:whale(5/6)
- `S1-C1__s2s02`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:whale(2/6); item_vlm:outfit:whale(3/6)
- `S1-C1__s2s03`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:whale(2/6); item_vlm:outfit:whale(4/6)
- `S2-C1__s2s01`: item_vlm:script_fidelity(5/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:whale(5/6)
- `S2-C1__s2s02`: item_vlm:script_fidelity(5/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:whale(2/6)
- `S2-C1__s2s03`: item_vlm:script_fidelity(5/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(5/6); item_vlm:outfit:girl(5/6); mech:composition_low
- `S3-C2__s2s01`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(3/6); item_vlm:character_identity:boy(3/6); item_vlm:character_identity:whale(3/6); item_vlm:outfit:girl(3/6); item_vlm:outfit:boy(3/6); item_vlm:outfit:whale(4/6); item_vlm:hand_ownership(4/6); item_vlm:role_binding(4/6); item_vlm:arm_connection(3/6); vlm_consistency:role_binding=no; vlm_consistency:arm_connection=no
- `S3-C2__s2s02`: item_vlm:script_fidelity(1/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(3/6); item_vlm:character_identity:boy(3/6); item_vlm:character_identity:whale(3/6); item_vlm:outfit:girl(3/6); item_vlm:outfit:boy(3/6); item_vlm:outfit:whale(4/6); item_vlm:hand_ownership(4/6); item_vlm:role_binding(4/6); item_vlm:arm_connection(4/6); vlm_consistency:role_binding=no; vlm_consistency:arm_connection=no
- `S3-C2__s2s03`: item_vlm:script_fidelity(1/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(2/6); item_vlm:character_identity:boy(3/6); item_vlm:character_identity:whale(3/6); item_vlm:outfit:girl(3/6); item_vlm:outfit:boy(3/6); item_vlm:outfit:whale(4/6); item_vlm:hand_ownership(3/6); item_vlm:role_binding(2/6); item_vlm:arm_connection(2/6); vlm_consistency:role_binding=no; vlm_consistency:arm_connection=no
- `S6-C1__s2s01`: item_vlm:script_fidelity(4/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(5/6); item_vlm:character_identity:boy(4/6); item_vlm:character_identity:whale(4/6); item_vlm:outfit:dragon(5/6); item_vlm:outfit:girl(5/6); item_vlm:outfit:boy(4/6)
- `S6-C1__s2s02`: item_vlm:script_fidelity(3/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(5/6); item_vlm:character_identity:boy(4/6); item_vlm:character_identity:whale(4/6); item_vlm:outfit:dragon(3/6); item_vlm:outfit:girl(5/6); item_vlm:outfit:boy(4/6)
- `S6-C1__s2s03`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(4/6); item_vlm:character_identity:boy(3/6); item_vlm:character_identity:whale(4/6); item_vlm:outfit:dragon(4/6); item_vlm:outfit:girl(5/6); item_vlm:outfit:boy(4/6); item_vlm:outfit:whale(5/6)
- `S12-C1__s2s01`: item_vlm:script_fidelity(1/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(2/6); item_vlm:character_identity:boy(4/6); item_vlm:character_identity:dragon(5/6); item_vlm:outfit:girl(2/6); item_vlm:outfit:boy(4/6); item_vlm:outfit:dragon(4/6); item_vlm:hand_ownership(2/6); item_vlm:role_binding(3/6); vlm_consistency:role_binding=no
- `S12-C1__s2s02`: item_vlm:script_fidelity(1/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(3/6); item_vlm:character_identity:boy(5/6); item_vlm:outfit:girl(3/6); item_vlm:outfit:boy(5/6); item_vlm:outfit:dragon(5/6); item_vlm:hand_ownership(3/6); vlm_consistency:hand_ownership=no/role_binding=yes
- `S12-C1__s2s03`: item_vlm:script_fidelity(1/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(3/6); item_vlm:character_identity:boy(5/6); item_vlm:character_identity:dragon(5/6); item_vlm:outfit:girl(3/6); item_vlm:outfit:boy(4/6); item_vlm:outfit:dragon(5/6); item_vlm:hand_ownership(2/6); item_vlm:role_binding(4/6); vlm_consistency:role_binding=no
- `S12-C3__s2s01`: item_vlm:script_fidelity(4/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(4/6); item_vlm:character_identity:boy(5/6); item_vlm:outfit:boy(4/6)
- `S12-C3__s2s02`: item_vlm:script_fidelity(2/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(2/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(5/6); item_vlm:hand_ownership(4/6); item_vlm:role_binding(4/6); vlm_consistency:role_binding=no; mech:composition_low
- `S12-C3__s2s03`: item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(1/6); item_vlm:character_identity:boy(5/6); item_vlm:outfit:girl(3/6); item_vlm:outfit:boy(4/6); item_vlm:hand_ownership(4/6); item_vlm:role_binding(3/6); vlm_consistency:role_binding=no; mech:composition_low
