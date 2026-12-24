# S6-C1 別解釈5パターン検証 第2ラウンド（2026-12-23）

> **有力候補（2026-12-23 採用可否は保留）: `S6-C1__v02_low_angle`（seed 18111）。**  
> 理由: 子どもの視線がクジラに向かう構図が話の筋に忠実。子どもの顔が見えることは検証レベルの希望であり、筋の忠実さを優先する。  
> 全28カット5パターンのStage 1検証が完了するまで採用は確定しない（採用可否保留）。  
> 候補動画: `$XEPI_ROOT/verify_film/stages/variant_s6c1/pending/S6-C1_v02_low_angle_18111_v1.mp4`  
> 記録: `results/variant_s6c1_adoption.json`

## 目的

- `anime_p1_c0*_st_water` に加え `anime_p2_e2_c02_boy__st_water` を参考に、背景をほぼ白紙の淡いにじみ、人物の輪郭・髪・服・翼を紙へ溶かす、低彩度・低コントラストへさらに寄せる。
- 4キャラ（少女・少年・ドラゴン・クジラ）可視＋子どもの顔が見えることを **content_validity（内容妥当性）** として独立検証する。
- スタイル評価と内容妥当性を分離し、VLMの誤判定は目視で補正する。

## 生成方式

- pi-H3 1.5 DWD 2-step プロンプトのみ（参照画像は検品シートのみ）/ 22f / 864×480 / 24fps
- プロンプト: `prompts/variants_pih3/S6-C1_v0*.txt`、マニフェスト: `results/variant_s6c1_manifest.json`
- ComfyUIは起動したままVLM監査まで実施。TE→DiT切替の途中でXPU DEVICE_LOSTが1回発生したため、その時のみ再起動（`XF_IGNORE_RECENT=1`）。通常の生成・VLMでは再起動不要だった。

## 第2ラウンド結果

| 候補 | seed | content_validity(VLM) | 手動content_validity | style/water/motion | 解釈・所見 |
|---|---:|---:|---|---|---|
| `S6-C1__v01_medium_group` | 17111 | 5 | OK: 全4キャラ可視、少女・少年の顔◎、ドラゴンの顔も可視 | 5/5/5 | ミディアム群像。少女・少年の顔が正面寄り、ドラゴン横、クジラ空 |
| `S6-C1__v02_low_angle` | 18111 | 5 | NG（内容妥当性）: 子どもが後ろ姿で顔が見えない（VLMはcontent 5と誤判定） | 5/5/5 | ローアングル。子どもが後ろ姿（顔が見えない） |
| `S6-C1__v03_over_shoulder_dragon` | 19111 | 5 | OK: 全4キャラ可視、少女・少年の顔◎（ドラゴンは後ろ姿） | 5/5/5 | ドラゴン後ろ姿越しに少女・少年の顔、クジラ |
| `S6-C1__v04_wide_airy` | 20111 | 5 | OK: 全4キャラ可視、修正後は子どもの顔が読める大きさ | 5/5/5 | ミディアムワイド。修正後は子どもの顔が読める |
| `S6-C1__v05_close_trio_sky_whale` | 21111 | 5 | OK: 全4キャラ可視、子どもの顔が最も大きく読みやすい | 5/5/5 | 近めの三人＋背後のクジラ。子どもの顔が最も大きい |

- VLMは全5本 pass / content_validity 5 / style 5 / watercolor 5。
- **目視補正: v02は子どもが後ろ向きで顔が見えないため content_validity NG。** VLMのcontent 5は誤判定。
- 有効候補: **v01 / v03 / v04 / v05**（v03はドラゴンのみ後ろ姿、子どもの顔は可視）。
- 推奨: **v01**（バランス・全顔可視）または **v05**（子どもの顔が最大）。

## パス

- 比較シート: `$XEPI_ROOT/verify_film/stages/variant_s6c1/compare/S6-C1_compare.jpg`
- 候補動画: `$XEPI_ROOT/ComfyUI/output/pih3/film_variants/S6-C1_v0*_00001_.mp4`
- VLM監査: `results/variant_s6c1_vlm_audit.json` / 選好: `results/variant_s6c1_selection.json`
- 提案: `$XEPI_ROOT/verify_film/stages/variant_s6c1/proposed/`（自動選好はv01。手動補正でv02は除外）

## 次の判断

- v01 / v03 / v04 / v05 のどれをベースにするか、Stage 1全28カットへこの第2ラウンドのスタイルを展開してよいかの了承を待つ。
