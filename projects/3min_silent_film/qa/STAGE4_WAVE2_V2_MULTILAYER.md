# 多層検品レポート（stage4_wave2_v2）

- 生成日: 2026-12-25 09:07:34
- 対象: 3候補 / attentionあり 3候補
## 2層の検品層

- ① **品物の検品層**: `/home/kage/models/Qwen3-VL-8B-Instruct`（原寸1問1答: script_fidelity / ref_composition / character_identity / outfit / hand_ownership / extra_character）＋機械検証（CLIP/DINOv2・構図・衣装色・検出器）
- ② **美的感覚の検品層**: `/home/kage/models/ArtiMuse-8B`（美学スコア0–100＋8属性講評）
- 補助スクリーニング（合否に使わない）: シートVLM(4B)=False / フレームVLM(4B)=False / Tier0=True
- 品物8Bが未実行のため4Bで代替: False
- 注意: 4Bはスクリーニングのみ。品物検品のattentionは8Bフレーム検品＋機械検証＋シート/ Tier0 の信号。美的感覚スコアは相対比較・人間ゲートの補助で、自動合否には使わない。

## 選好候補一覧

| Cut | 候補 | Tier0 | シートVLM(4B) | 品物:script | refcomp | identity | outfit | hand | extra | 美的ArtiMuse | 機械検証flags | 4Bscreen | attention(品物+機械) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S5-C1 | S5-C1__s4v2s01 | OK | - | 3/6 | 0/6 | 13/18 | 18/18 | - | 6/6 clean | 43.903 (max 46.492) | - | - | item_vlm:script_fidelity(3/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:girl(1/6) |

## attention の詳細

- `S5-C1__s4v2s01`: item_vlm:script_fidelity(3/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(1/6)
- `S5-C1__s4v2s02`: item_vlm:script_fidelity(2/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(4/6); item_vlm:character_identity:whale(3/6); item_vlm:outfit:whale(4/6)
- `S5-C1__s4v2s03`: item_vlm:script_fidelity(4/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(2/6); item_vlm:character_identity:whale(4/6); item_vlm:outfit:whale(4/6)
