# S12-C2 別解釈5パターン検証（2026-12-23・第2ラウンド水彩スタイル）

## 目的
- S6-C1で採用した水彩スタイル（淡い白紙背景・輪郭溶解・低彩度・クジラは登場カットのみ）を、別カット S12-C2 に適用。
- 話の筋への忠実さを `content_validity` で検証（顔可視は検証上の参考条件、筋を優先）。
- 注意: 共通スタイル文にクジラ句が入っていた初回試行では、S12-C2（期待キャラ: 少女・少年・ドラゴン、クジラなし）に余分なクジラが描かれたため、クジラ句を「クジラ登場カットのみ」に条件分岐して再生成した。

## 生成方式
- pi-H3 1.5 DWD 2-step プロンプトのみ（参照画像は検品シートのみ）/ 22f / 864×480 / 24fps
- 5テンプレート: balanced medium / low angle sky / intimate close / wide airy / over-shoulder
- プロンプト: `prompts/variants_pih3/S12-C2_v0*.txt`
- マニフェスト: `results/variant_s12c2_manifest.json`

## 結果

| 候補 | seed | VLM | content_validity (VLM) | style/water | 手動content_validity | 所見 |
|---|---:|---|---:|---|---|---|
| `S12-C2__v01_balanced_medium` | 17122 | pass | 5 | 5/5 | OK | 少女・少年・ドラゴンの3人、しずく、淡い白紙背景。バランス型 |
| `S12-C2__v02_low_angle_sky` | 18122 | pass | 3 | 5/5 | 要確認（VLM: Frame 4 empty issue） | 構図は可だがVLMが空フレーム疑いを指摘 |
| `S12-C2__v03_intimate_close` | 19122 | pass | 5 | 5/5 | OK | 三人の近め、白紙ミニマル |
| `S12-C2__v04_wide_airy` | 20122 | pass | 5 | 5/5 | OK | ワイド・白紙余白多め |
| `S12-C2__v05_over_shoulder` | 21122 | pass | 5 | 5/5 | **NG（目視）** | 前景に想定外の人物（後ろ頭）が入る。VLMはcontent 5と誤判定 |

- 自動選好: `S12-C2__v01_balanced_medium`（VLMスコア上位、`results/variant_s12c2_selection.json`）
- 有効候補（手動補正）: **v01 / v03 / v04**。v02はVLM content 3、v05は余分な前景人物でNG。
- 比較シート: `$XEPI_ROOT/verify_film/stages/variant_s12c2/compare/S12-C2_compare.jpg`
- 候補動画: `$XEPI_ROOT/ComfyUI/output/pih3/film_variants/S12-C2_v0*_00001_.mp4`
- 提案: `$XEPI_ROOT/verify_film/stages/variant_s12c2/proposed/`

## 次の判断
- S12-C2の採用候補（推奨: v01、次点 v03/v04）を人間が選択。
- 残りのカットも `scripts/build_pih3_variants_generic.py --cut <Cut>` で同スタイル5解釈を順次生成できる（クジラ句は自動でカットのexpected_charsに応じて切替）。
