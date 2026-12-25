# 多層検品レポート（stage5_wave3）

- 生成日: 2026-12-25 13:17:52
- 対象: 27候補 / attentionあり 27候補
## 2層の検品層

- ① **品物の検品層**: `/home/kage/models/Qwen3-VL-8B-Instruct`（原寸1問1答: script_fidelity / ref_composition / character_identity / outfit / hand_ownership / extra_character）＋機械検証（CLIP/DINOv2・構図・衣装色・検出器）
- ② **美的感覚の検品層**: `/home/kage/models/ArtiMuse-8B`（美学スコア0–100＋8属性講評）
- 補助スクリーニング（合否に使わない）: シートVLM(4B)=False / フレームVLM(4B)=False / Tier0=True
- 品物8Bが未実行のため4Bで代替: False
- 注意: 4Bはスクリーニングのみ。品物検品のattentionは8Bフレーム検品＋機械検証＋シート/ Tier0 の信号。美的感覚スコアは相対比較・人間ゲートの補助で、自動合否には使わない。

## 選好候補一覧

| Cut | 候補 | Tier0 | シートVLM(4B) | 品物:script | refcomp | identity | outfit | hand | extra | 美的ArtiMuse | 機械検証flags | 4Bscreen | attention(品物+機械) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S9-C1 | S9-C1__s5s01 | OK | - | 5/6 | 0/6 | 20/24 | 20/24 | - | 6/6 clean | 51.071 (max 53.484) | - | - | item_vlm:script_fidelity(5/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:girl(4/6), item_vlm:character_identity:boy(4/6), item_vlm:outfit:girl(4/6), item_vlm:outfit:boy(4/6) |
| S9-C2 | S9-C2__s5s03 | OK | - | 2/6 | 0/6 | 17/24 | 18/24 | - | 6/6 clean | 48.128 (max 51.918) | - | - | item_vlm:script_fidelity(2/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:dragon(5/6), item_vlm:character_identity:girl(3/6), item_vlm:character_identity:boy(3/6), item_vlm:outfit:dragon(4/6), item_vlm:outfit:girl(4/6), item_vlm:outfit:boy(4/6) |
| S9-C3 | S9-C3__s5s02 | OK | - | 0/6 | 0/6 | 18/24 | 18/24 | - | 6/6 clean | 49.369 (max 55.798) | - | - | item_vlm:script_fidelity(0/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:girl(4/6), item_vlm:character_identity:boy(4/6), item_vlm:character_identity:dragon(4/6), item_vlm:outfit:girl(5/6), item_vlm:outfit:boy(5/6), item_vlm:outfit:dragon(2/6) |
| S10-C1 | S10-C1__s5s02 | OK | - | 3/6 | 0/6 | 19/24 | 22/24 | - | 6/6 clean | 46.673 (max 56.196) | - | - | item_vlm:script_fidelity(3/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:girl(4/6), item_vlm:character_identity:boy(5/6), item_vlm:character_identity:dragon(4/6), item_vlm:outfit:boy(5/6), item_vlm:outfit:dragon(5/6) |
| S10-C2 | S10-C2__s5s02 | OK | - | 3/6 | 0/6 | 14/18 | 17/18 | 6/6 | 6/6 clean | 49.683 (max 54.264) | - | - | item_vlm:script_fidelity(3/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:girl(2/6), item_vlm:outfit:girl(5/6) |
| S10-C3 | S10-C3__s5s01 | OK | - | 0/6 | 0/6 | 17/24 | 17/24 | - | 6/6 clean | 42.311 (max 48.398) | - | - | item_vlm:script_fidelity(0/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:girl(4/6), item_vlm:character_identity:boy(4/6), item_vlm:character_identity:dragon(3/6), item_vlm:outfit:girl(4/6), item_vlm:outfit:boy(4/6), item_vlm:outfit:dragon(3/6) |
| S11-C1 | S11-C1__s5s01 | OK | - | 6/6 | 0/6 | 24/24 | 22/24 | - | 6/6 clean | 50.926 (max 57.446) | - | - | item_vlm:ref_composition(0/6), item_vlm:outfit:dragon(4/6) |
| S11-C2 | S11-C2__s5s01 | OK | - | 0/6 | 0/6 | 9/24 | 11/24 | - | 6/6 clean | 44.544 (max 49.387) | - | - | item_vlm:script_fidelity(0/6), item_vlm:ref_composition(0/6), item_vlm:character_identity:girl(2/6), item_vlm:character_identity:boy(3/6), item_vlm:character_identity:dragon(2/6), item_vlm:character_identity:whale(2/6), item_vlm:outfit:girl(3/6), item_vlm:outfit:boy(3/6), item_vlm:outfit:dragon(2/6), item_vlm:outfit:whale(3/6) |
| S12-C2 | S12-C2__s5s01 | OK | - | 3/6 | 0/6 | 18/18 | 18/18 | - | 6/6 clean | 51.594 (max 54.217) | identity_low:clip:dragon:0.5514 | - | item_vlm:script_fidelity(3/6), item_vlm:ref_composition(0/6), mech:identity_low:clip:dragon:0.5514 |

## attention の詳細

- `S9-C1__s5s01`: item_vlm:script_fidelity(5/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(4/6); item_vlm:character_identity:boy(4/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(4/6)
- `S9-C1__s5s02`: item_vlm:script_fidelity(2/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(3/6); item_vlm:character_identity:boy(4/6); item_vlm:character_identity:dragon(5/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(4/6)
- `S9-C1__s5s03`: item_vlm:script_fidelity(2/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(3/6); item_vlm:character_identity:boy(4/6); item_vlm:character_identity:dragon(5/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(4/6)
- `S9-C2__s5s01`: item_vlm:script_fidelity(3/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:dragon(5/6); item_vlm:character_identity:girl(1/6); item_vlm:character_identity:boy(2/6); item_vlm:outfit:whale(5/6); item_vlm:outfit:dragon(4/6); item_vlm:outfit:girl(3/6); item_vlm:outfit:boy(2/6)
- `S9-C2__s5s02`: item_vlm:script_fidelity(3/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:dragon(5/6); item_vlm:character_identity:girl(4/6); item_vlm:character_identity:boy(3/6); item_vlm:outfit:dragon(4/6); item_vlm:outfit:girl(5/6); item_vlm:outfit:boy(4/6)
- `S9-C2__s5s03`: item_vlm:script_fidelity(2/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:dragon(5/6); item_vlm:character_identity:girl(3/6); item_vlm:character_identity:boy(3/6); item_vlm:outfit:dragon(4/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(4/6)
- `S9-C3__s5s01`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(3/6); item_vlm:character_identity:boy(4/6); item_vlm:character_identity:dragon(4/6); item_vlm:outfit:girl(3/6); item_vlm:outfit:boy(4/6); item_vlm:outfit:dragon(3/6)
- `S9-C3__s5s02`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(4/6); item_vlm:character_identity:boy(4/6); item_vlm:character_identity:dragon(4/6); item_vlm:outfit:girl(5/6); item_vlm:outfit:boy(5/6); item_vlm:outfit:dragon(2/6)
- `S9-C3__s5s03`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(4/6); item_vlm:character_identity:boy(4/6); item_vlm:character_identity:dragon(4/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(4/6); item_vlm:outfit:dragon(4/6)
- `S10-C1__s5s01`: item_vlm:script_fidelity(1/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(4/6); item_vlm:character_identity:boy(4/6); item_vlm:character_identity:dragon(4/6); item_vlm:outfit:girl(5/6); item_vlm:outfit:boy(5/6); item_vlm:outfit:dragon(4/6)
- `S10-C1__s5s02`: item_vlm:script_fidelity(3/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(4/6); item_vlm:character_identity:boy(5/6); item_vlm:character_identity:dragon(4/6); item_vlm:outfit:boy(5/6); item_vlm:outfit:dragon(5/6)
- `S10-C1__s5s03`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(4/6); item_vlm:character_identity:boy(4/6); item_vlm:character_identity:dragon(4/6); item_vlm:outfit:girl(5/6); item_vlm:outfit:boy(5/6); item_vlm:outfit:dragon(4/6)
- `S10-C2__s5s01`: item_vlm:script_fidelity(4/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(4/6); item_vlm:outfit:girl(4/6); item_vlm:role_binding(5/6); vlm_consistency:role_binding=no
- `S10-C2__s5s02`: item_vlm:script_fidelity(3/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(2/6); item_vlm:outfit:girl(5/6)
- `S10-C2__s5s03`: item_vlm:script_fidelity(3/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(3/6); item_vlm:outfit:girl(4/6); item_vlm:role_binding(4/6); vlm_consistency:role_binding=no
- `S10-C3__s5s01`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(4/6); item_vlm:character_identity:boy(4/6); item_vlm:character_identity:dragon(3/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(4/6); item_vlm:outfit:dragon(3/6)
- `S10-C3__s5s02`: item_vlm:script_fidelity(1/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(3/6); item_vlm:character_identity:boy(3/6); item_vlm:character_identity:dragon(3/6); item_vlm:outfit:girl(3/6); item_vlm:outfit:boy(3/6); item_vlm:outfit:dragon(3/6)
- `S10-C3__s5s03`: item_vlm:script_fidelity(1/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:whale(5/6); item_vlm:character_identity:girl(4/6); item_vlm:character_identity:boy(4/6); item_vlm:character_identity:dragon(4/6); item_vlm:outfit:girl(4/6); item_vlm:outfit:boy(4/6); item_vlm:outfit:dragon(3/6)
- `S11-C1__s5s01`: item_vlm:ref_composition(0/6); item_vlm:outfit:dragon(4/6)
- `S11-C1__s5s02`: item_vlm:script_fidelity(3/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:whale(5/6); item_vlm:outfit:dragon(5/6)
- `S11-C1__s5s03`: item_vlm:script_fidelity(3/6); item_vlm:ref_composition(0/6); item_vlm:outfit:dragon(3/6)
- `S11-C2__s5s01`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(2/6); item_vlm:character_identity:boy(3/6); item_vlm:character_identity:dragon(2/6); item_vlm:character_identity:whale(2/6); item_vlm:outfit:girl(3/6); item_vlm:outfit:boy(3/6); item_vlm:outfit:dragon(2/6); item_vlm:outfit:whale(3/6)
- `S11-C2__s5s02`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(2/6); item_vlm:character_identity:boy(3/6); item_vlm:character_identity:dragon(2/6); item_vlm:character_identity:whale(3/6); item_vlm:outfit:girl(2/6); item_vlm:outfit:boy(3/6); item_vlm:outfit:dragon(2/6); item_vlm:outfit:whale(4/6)
- `S11-C2__s5s03`: item_vlm:script_fidelity(0/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(1/6); item_vlm:character_identity:boy(3/6); item_vlm:character_identity:dragon(2/6); item_vlm:character_identity:whale(2/6); item_vlm:outfit:girl(2/6); item_vlm:outfit:boy(3/6); item_vlm:outfit:dragon(2/6); item_vlm:outfit:whale(4/6)
- `S12-C2__s5s01`: item_vlm:script_fidelity(3/6); item_vlm:ref_composition(0/6); mech:identity_low:clip:dragon:0.5514
- `S12-C2__s5s02`: item_vlm:script_fidelity(1/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:dragon(3/6); item_vlm:outfit:dragon(3/6)
- `S12-C2__s5s03`: item_vlm:script_fidelity(2/6); item_vlm:ref_composition(0/6); item_vlm:character_identity:girl(5/6); item_vlm:character_identity:boy(5/6); item_vlm:character_identity:dragon(3/6); item_vlm:outfit:dragon(4/6)
