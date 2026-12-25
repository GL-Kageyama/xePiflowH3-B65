# 多層検品レポート（stage5_wave3_v2）

- 生成日: 2026-12-25 18:00:11
- 対象: 12候補 / attentionあり 12候補
## 2層の検品層

- ① **品物の検品層**: `/home/kage/models/Qwen3-VL-8B-Instruct`（原寸1問1答: script_fidelity / ref_composition / character_identity / outfit / hand_ownership / extra_character）＋機械検証（CLIP/DINOv2・構図・衣装色・検出器）
- ② **美的感覚の検品層**: `/home/kage/models/ArtiMuse-8B`（美学スコア0–100＋8属性講評）
- 補助スクリーニング（合否に使わない）: シートVLM(4B)=False / フレームVLM(4B)=False / Tier0=True
- 品物8Bが未実行のため4Bで代替: False
- 注意: 4Bはスクリーニングのみ。品物検品のattentionは8Bフレーム検品＋機械検証＋シート/ Tier0 の信号。美的感覚スコアは相対比較・人間ゲートの補助で、自動合否には使わない。

## 選好候補一覧

| Cut | 候補 | Tier0 | シートVLM(4B) | 品物:script | refcomp | identity | outfit | hand | extra | 美的ArtiMuse | 機械検証flags | 4Bscreen | attention(品物+機械) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S9-C3 | S9-C3__s5v2s03 | OK | - | 0/6 | 1/6 | 17/24 | 17/24 | - | 6/6 clean | 47.051 (max 49.182) | - | - | item_vlm:script_fidelity(0/6), item_vlm:ref_composition(1/6), item_vlm:character_identity:girl(3/6), item_vlm:character_identity:boy(4/6), item_vlm:character_identity:dragon(4/6), item_vlm:outfit:girl(4/6), item_vlm:outfit:boy(4/6), item_vlm:outfit:dragon(3/6) |
| S10-C2 | S10-C2__s5v2s01 | OK | - | 1/6 | 0/6 | 18/18 | 16/18 | 6/6 | 6/6 clean | 51.392 (max 57.437) | - | - | item_vlm:script_fidelity(1/6), item_vlm:ref_composition(0/6), item_vlm:outfit:dragon(4/6) |
| S11-C1 | S11-C1__s5v2s01 | OK | - | 6/6 | 0/6 | 23/24 | 24/24 | - | 6/6 clean | 51.488 (max 54.728) | - | - | item_vlm:ref_composition(0/6), item_vlm:character_identity:whale(5/6) |
| S11-C2 | S11-C2__s5v2s01 | OK | - | 0/6 | 0/6 | 9/24 | 11/24 | - | 6/6 clean | 44.196 (max 48.455) | - | - | item_vlm:script_fidelity(0/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:girl(2/6), item_vlm:character_identity:boy(3/6), item_vlm:character_identity:dragon(2/6), item_vlm:character_identity:whale(2/6), item_vlm:outfit:girl(3/6), item_vlm:outfit:boy(3/6), item_vlm:outfit:dragon(2/6), item_vlm:outfit:whale(3/6) |

## attention の詳細

- `S9-C3__s5v2s01`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(3/6); item_vlm:character_identity:boy(4/6); item_vlm:character_identity:dragon(4/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(4/6); item_vlm:outfit:dragon(3/6)
- `S9-C3__s5v2s02`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(4/6); item_vlm:character_identity:boy(4/6); item_vlm:character_identity:dragon(4/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(4/6); item_vlm:outfit:dragon(4/6)
- `S9-C3__s5v2s03`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(1/6); item_vlm:character_identity:girl(3/6); item_vlm:character_identity:boy(4/6); item_vlm:character_identity:dragon(4/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(4/6); item_vlm:outfit:dragon(3/6)
- `S10-C2__s5v2s01`: item_vlm:script_fidelity(1/6); item_vlm:ref_composition(0/6); item_vlm:outfit:dragon(4/6)
- `S10-C2__s5v2s02`: item_vlm:script_fidelity(3/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(4/6)
- `S10-C2__s5v2s03`: item_vlm:script_fidelity(3/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(3/6); item_vlm:character_identity:boy(5/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:dragon(4/6); item_vlm:role_binding(5/6); vlm_consistency:role_binding=no
- `S11-C1__s5v2s01`: item_vlm:ref_composition(0/6); item_vlm:character_identity:whale(5/6)
- `S11-C1__s5v2s02`: item_vlm:script_fidelity(5/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:whale(4/6)
- `S11-C1__s5v2s03`: item_vlm:script_fidelity(5/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:whale(4/6)
- `S11-C2__s5v2s01`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(2/6); item_vlm:character_identity:boy(3/6); item_vlm:character_identity:dragon(2/6); item_vlm:character_identity:whale(2/6); item_vlm:outfit:girl(3/6); item_vlm:outfit:boy(3/6); item_vlm:outfit:dragon(2/6); item_vlm:outfit:whale(3/6)
- `S11-C2__s5v2s02`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(2/6); item_vlm:character_identity:boy(3/6); item_vlm:character_identity:dragon(2/6); item_vlm:character_identity:whale(2/6); item_vlm:outfit:girl(3/6); item_vlm:outfit:boy(3/6); item_vlm:outfit:dragon(2/6); item_vlm:outfit:whale(3/6)
- `S11-C2__s5v2s03`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(2/6); item_vlm:character_identity:boy(3/6); item_vlm:character_identity:dragon(2/6); item_vlm:character_identity:whale(1/6); item_vlm:outfit:girl(3/6); item_vlm:outfit:boy(3/6); item_vlm:outfit:dragon(2/6); item_vlm:outfit:whale(3/6)
