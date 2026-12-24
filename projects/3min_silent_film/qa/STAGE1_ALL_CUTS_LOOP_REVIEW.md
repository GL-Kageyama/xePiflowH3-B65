# Stage 1 全カット検品・修正ループ レビュー（2026-12-24）

- ステータス: **Stage 1 確定（人間承認済み、2026-12-24）**。全28カットの採用候補が確定し、承認パターンは76本（24カット×3パターン＋残り4カット×推奨1）。Stage 2 は未着手。
- 方針: 参照は独立素材のみ（キャラクター/ディテールクロップ/空の背景/小道具）。複合フレーム・前回候補フレームは不使用。構図は各カット・各シードで自由。
- 検品: Qwen3-VL-8B フレーム1問1答（チェックリストv3: role_binding/duplicate_character/arm_connection含む）＋機械検証（DINOv2/検出器）＋ArtiMuse-8B（参考）。ref_compositionはカット参照を使わないため参考外（非refフラグで集計）。

## ラウンド概要

- **v8（全28カット×3シード=84本）**: 独立素材のみ＋自由構図。clean_nonref 22/84。
- **v9（クリーン0の16カット×3シード=48本）**: 否定色語を避けたポジティブ記述、構図/関係の具体化、S12-C1に独立した手＋しずく素材参照を追加。clean_nonref 3/48。
- **v10（S12-C1追加3シード）＋v2 S12-C1のv3再検証**: v2の独立手＋しずく参照レシピを再利用。S12-C1の手/腕/役割質問を通過する候補を確保（v2 clean_nonref 1/2）。

## 推奨（各カット上位3パターン）

| cut | 推奨1 | 3パターン（推奨順） | 非refフラグ | ArtiMuse |
|---|---|---|---|---|
| S1-C1 | `S1-C1__v9s03` | `S1-C1__v9s03` / `S1-C1__v8s01` / `S1-C1__v8s03` | S1-C1__v9s03:character_identity:whale,script_fidelity; S1-C1__v8s01:character_identity:whale,script_fidelity; S1-C1__v8s03:character_identity:whale,script_fidelity | 49.9 / 48.7 / 47.3 |
| S1-C2 | `S1-C2__v8s03` | `S1-C2__v8s03` / `S1-C2__v8s02` / `S1-C2__v8s01` | S1-C2__v8s03:clean; S1-C2__v8s02:clean; S1-C2__v8s01:extra_character | 38.5 / 38.4 / 36.5 |
| S2-C1 | `S2-C1__v8s01` | `S2-C1__v8s01` / `S2-C1__v9s01` / `S2-C1__v8s02` | S2-C1__v8s01:script_fidelity; S2-C1__v9s01:script_fidelity; S2-C1__v8s02:script_fidelity | 53.9 / 51.3 / 49.1 |
| S2-C2 | `S2-C2__v8s01` | `S2-C2__v8s01` / `S2-C2__v9s02` / `S2-C2__v9s01` | S2-C2__v8s01:script_fidelity; S2-C2__v9s02:script_fidelity; S2-C2__v9s01:script_fidelity | 48.2 / 43.4 / 43.3 |
| S3-C1 | `S3-C1__v8s01` | `S3-C1__v8s01` / `S3-C1__v8s03` / `S3-C1__v9s02` | S3-C1__v8s01:script_fidelity; S3-C1__v8s03:script_fidelity; S3-C1__v9s02:script_fidelity | 50.3 / 49.6 / 46.2 |
| S3-C2 | `S3-C2__v9s03` | `S3-C2__v9s03` / `S3-C2__v9s01` / `S3-C2__v9s02` | S3-C2__v9s03:character_identity:girl; S3-C2__v9s01:character_identity:girl; S3-C2__v9s02:script_fidelity | 44.8 / 41.5 / 41.4 |
| S4-C1 | `S4-C1__v8s03` | `S4-C1__v8s03` / `S4-C1__v8s02` / `S4-C1__v8s01` | S4-C1__v8s03:clean; S4-C1__v8s02:character_identity:girl; S4-C1__v8s01:character_identity:girl | 51.0 / 47.8 / 46.4 |
| S4-C2 | `S4-C2__v9s03` | `S4-C2__v9s03` / `S4-C2__v8s01` / `S4-C2__v9s01` | S4-C2__v9s03:script_fidelity; S4-C2__v8s01:character_identity:girl; S4-C2__v9s01:character_identity:girl,script_fidelity | 42.5 / 36.3 / 42.1 |
| S5-C1 | `S5-C1__v8s02` | `S5-C1__v8s02` / `S5-C1__v8s01` / `S5-C1__v8s03` | S5-C1__v8s02:clean; S5-C1__v8s01:clean; S5-C1__v8s03:character_identity:girl | 44.1 / 40.5 / 47.6 |
| S5-C2 | `S5-C2__v8s01` | `S5-C2__v8s01` / `S5-C2__v8s02` / `S5-C2__v8s03` | S5-C2__v8s01:clean; S5-C2__v8s02:character_identity:girl; S5-C2__v8s03:character_identity:girl | 48.2 / 50.4 / 48.1 |
| S6-C1 | `S6-C1__v8s01` | `S6-C1__v8s01` / `S6-C1__v8s02` / `S6-C1__v8s03` | S6-C1__v8s01:clean; S6-C1__v8s02:outfit:dragon; S6-C1__v8s03:character_identity:girl | 52.9 / 55.2 / 49.8 |
| S6-C2 | `S6-C2__v8s01` | `S6-C2__v8s01` / `S6-C2__v8s03` / `S6-C2__v8s02` | S6-C2__v8s01:clean; S6-C2__v8s03:clean; S6-C2__v8s02:character_identity:girl | 48.3 / 43.8 / 45.1 |
| S6-C3 | `S6-C3__v9s02` | `S6-C3__v9s02` / `S6-C3__v9s03` / `S6-C3__v8s01` | S6-C3__v9s02:clean; S6-C3__v9s03:script_fidelity; S6-C3__v8s01:character_identity:whale,script_fidelity | 57.8 / 54.6 / 56.2 |
| S7-C1 | `S7-C1__v9s03` | `S7-C1__v9s03` / `S7-C1__v9s01` / `S7-C1__v8s01` | S7-C1__v9s03:script_fidelity; S7-C1__v9s01:script_fidelity; S7-C1__v8s01:script_fidelity | 50.3 / 48.3 / 43.8 |
| S7-C2 | `S7-C2__v9s03` | `S7-C2__v9s03` / `S7-C2__v8s01` / `S7-C2__v9s01` | S7-C2__v9s03:clean; S7-C2__v8s01:script_fidelity; S7-C2__v9s01:character_identity:girl | 45.4 / 42.6 / 41.9 |
| S8-C1 | `S8-C1__v8s03` | `S8-C1__v8s03` / `S8-C1__v8s02` / `S8-C1__v8s01` | S8-C1__v8s03:clean; S8-C1__v8s02:clean; S8-C1__v8s01:clean | 56.6 / 53.2 / 51.7 |
| S8-C2 | `S8-C2__v9s01` | `S8-C2__v9s01` / `S8-C2__v8s02` / `S8-C2__v8s01` | S8-C2__v9s01:character_identity:girl,script_fidelity; S8-C2__v8s02:character_identity:girl,script_fidelity; S8-C2__v8s01:character_identity:girl,script_fidelity | 51.8 / 50.4 / 50.2 |
| S9-C1 | `S9-C1__v8s01` | `S9-C1__v8s01` / `S9-C1__v9s03` / `S9-C1__v8s03` | S9-C1__v8s01:character_identity:girl; S9-C1__v9s03:character_identity:dragon,character_identity:girl; S9-C1__v8s03:character_identity:dragon,character_identity:girl | 50.7 / 48.4 / 48.1 |
| S9-C2 | `S9-C2__v8s01` | `S9-C2__v8s01` / `S9-C2__v8s02` / `S9-C2__v8s03` | S9-C2__v8s01:clean; S9-C2__v8s02:clean; S9-C2__v8s03:character_identity:boy,character_identity:dragon,character_identity:girl,outfit:boy,script_fidelity | 48.9 / 44.9 / 42.8 |
| S9-C3 | `S9-C3__v9s02` | `S9-C3__v9s02` / `S9-C3__v9s03` / `S9-C3__v8s02` | S9-C3__v9s02:script_fidelity; S9-C3__v9s03:script_fidelity; S9-C3__v8s02:script_fidelity | 54.1 / 51.7 / 50.4 |
| S10-C1 | `S10-C1__v8s02` | `S10-C1__v8s02` / `S10-C1__v8s03` / `S10-C1__v8s01` | S10-C1__v8s02:clean; S10-C1__v8s03:script_fidelity; S10-C1__v8s01:script_fidelity | 47.4 / 50.3 / 46.8 |
| S10-C2 | `S10-C2__v8s01` | `S10-C2__v8s01` / `S10-C2__v8s02` / `S10-C2__v8s03` | S10-C2__v8s01:clean; S10-C2__v8s02:character_identity:girl; S10-C2__v8s03:character_identity:girl,outfit:girl,role_binding,script_fidelity | 48.0 / 47.4 / 49.7 |
| S10-C3 | `S10-C3__v8s02` | `S10-C3__v8s02` / `S10-C3__v9s02` / `S10-C3__v9s01` | S10-C3__v8s02:script_fidelity; S10-C3__v9s02:script_fidelity; S10-C3__v9s01:script_fidelity | 48.8 / 46.2 / 43.1 |
| S11-C1 | `S11-C1__v8s02` | `S11-C1__v8s02` / `S11-C1__v8s01` / `S11-C1__v8s03` | S11-C1__v8s02:clean; S11-C1__v8s01:clean; S11-C1__v8s03:clean | 52.7 / 52.2 / 45.7 |
| S11-C2 | `S11-C2__v9s01` | `S11-C2__v9s01` / `S11-C2__v9s02` / `S11-C2__v8s02` | S11-C2__v9s01:character_identity:girl,script_fidelity; S11-C2__v9s02:character_identity:dragon,character_identity:girl,script_fidelity; S11-C2__v8s02:character_identity:dragon,character_identity:whale,outfit:whale,script_fidelity | 50.1 / 45.5 / 52.5 |
| S12-C1 | `S12-C1__v2s01` | `S12-C1__v2s01` / `S12-C1__v10s01` / `S12-C1__v2s02` | S12-C1__v2s01:clean; S12-C1__v10s01:character_identity:girl; S12-C1__v2s02:character_identity:girl,outfit:girl | 59.9 / 59.0 / 58.8 |
| S12-C2 | `S12-C2__v9s01` | `S12-C2__v9s01` / `S12-C2__v8s02` / `S12-C2__v8s03` | S12-C2__v9s01:clean; S12-C2__v8s02:script_fidelity; S12-C2__v8s03:script_fidelity | 51.5 / 53.5 / 51.4 |
| S12-C3 | `S12-C3__v8s02` | `S12-C3__v8s02` / `S12-C3__v8s01` / `S12-C3__v8s03` | S12-C3__v8s02:clean; S12-C3__v8s01:clean; S12-C3__v8s03:clean | 54.2 / 54.0 / 53.3 |

## 推奨の要点

- **クリーン/ほぼクリーンで推奨**: S12-C3 (`v8s01`〜`v8s03` 全clean、ArtiMuse 53〜54)、S12-C1 (`v2s01` clean / `v10s01` は少女identityのみ・ArtiMuse 59.0)、S6-C3 (`v9s02` clean、ArtiMuse 57.8)、S7-C2 (`v9s03` clean)、S12-C2 (`v9s01` clean)。
- **既に良好（v8でclean多数）**: S8-C1 (`v8s03` 56.6)、S11-C1 (`v8s02` 52.7)、S6-C1 (`v8s01` 52.9)、S10-C2 (`v8s01` clean)、S10-C1 (`v8s02` clean)、S9-C2 (`v8s01`/`s02` clean)、S6-C2 (`v8s01`/`s03` clean)、S5-C1/S5-C2、S1-C2、S4-C1。
- **残課題（人間判断/別方式）**: S1-C1（クジラが青紫系になり淡い虹色水彩・全身/跳躍の8B判定が全候補で残る。プロンプトのみでは限界。I2V/FL2VA/ControlNet等の別方式または人手選択を推奨）、S2-C1/S2-C2（水面反射の解釈差でscriptフラグ）、S3-C1（停止・見上げの動きが8B判定で残る）、S4-C2/S9-C3/S10-C3（遠景の子ども/クジラのidentity厳格判定）、S8-C2（手が尾に触れる判定）、S11-C2（遠景クジラ＋光の粒）、一部で少女の髪型/遠景identity。
- **承認結果（2026-12-24）**: クリーン/ほぼクリーン強く推奨（16カット）＋人間目視確認推奨（8カット）の24カットは**3パターンすべて承認**。残課題の4カットは**推奨1のみ承認**（S1-C1 `v9s03`、S2-C1 `v8s01`、S2-C2 `v8s01`、S3-C1 `v8s01`）。→ **全28カット Stage 1 確定**（承認パターン76本）。記録: `results/ref_variants_stage1_approved_manifest.json`、`results/ref_variants_stage1_final3.json`（`stage1_status: confirmed`）。**Stage 2 は別途着手判断。**

## 成果物

- 選定: `results/ref_variants_stage1_final3.json` / `results/ref_variants_stage1_final3_manifest.json`
- 集計: `results/ref_variants_v{8,9,10}_summary.json`、`qa/ref_variants_v{8,9,10}_summary.md`
- データ: `results/ref_variants_v{8,9,10}_{frame_vlm_8b,mech_checks,artimuse}.json`、`results/ref_variants_v2_S12-C1_v3check.json`
- シート: `$XEPI_ROOT/verify_film/stages/ref_variants_v8|v9|v10/sheets/`、最終3パターン `.../ref_variants_stage1_final3/sheets/`
- プロンプト: `prompts/ref_variants_v8/`（28）、`prompts/ref_variants_v9/`（16）、`results/ref_variants_v{8,9,10}_manifest.json`
- ワークフロー: `workflows/07_3min_silent_film/loop7|loop8|loop9/api/`
