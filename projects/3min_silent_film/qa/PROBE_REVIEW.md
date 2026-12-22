# Stage 1: 22fアセット準拠プローブ 検品記録（2026-12-22）

> この文書は旧方針（style anchor＋共通参照込み・単一候補）のStage 1記録です。
> 現行のStage 1（改訂方針・2候補/カット・本生成8観点の先取り検品）は
> `qa/STAGE1_CANDIDATE_REVIEW.md` を参照してください。旧記録は
> `results/oldstyle_probe/PROBE_REVIEW_v1.md` にも退避済みです。

## 目的
本生成（124f/209f）の前に、全28カットを0.5〜1秒の短尺プローブとして生成し、
カット専用参照アセット（style / ref_01 / ref_02 / キャラ同定 / 背景・小物）に準拠しているかを検品した。

## 実行条件
- H3グリッド: 17k+5 @24fps の **22 frames = 0.916667秒**
- 方式: R2V（Ref2VA + Ref2V Turbo4step LoRA、4step / res_multistep / simple）
- 解像度: 864×480 / 24fps / seed 7101〜7128
- 参照: 各カット専用参照（最大7枚）。スタイル専用Picture 1はキャラクターなしの
  `assets/backgrounds/bg3_sky_cumulonimbus.png` を使用。
- 条件付け: `$XEPI_ROOT/cond_r2v/probe_<Cut>.pt`（28/28）
- 出力: `$XEPI_ROOT/ComfyUI/output/pih3/film_probe/<Cut>_00001_.mp4`
- ワークフロー: `workflows/07_3min_silent_film/probe/{cuts,api}/<Cut>.json`（GUI/API 28本ずつ）
- 監査: 4フレームシート＋専用参照シートをQwen3-VL-4B-Instructで厳格JSON監査
  - 観点: style_match / asset_vibe_match / watercolor_consistency / character_consistency /
    character_presence / composition_match / artifact_check / unexpected_characters

## 結果
- **Stage 1ゲート: 28/28 pass**
- VLMスコア: 全28カットで主要6項目が4〜5（平均4.9前後）。
- 技術検証: 28/28 OK（864×480 / 24fps / 22f / 0.916667s）。
- 承認成果物: `$XEPI_ROOT/verify_film/stages/01_probe/approved/`（28本）
- 検証シート: `$XEPI_ROOT/verify_film/stages/01_probe/sheets/`（4フレーム＋参照 56枚）
- レポート: `results/film_probe_report.json`、`results/probe_metrics.json`、
  `results/probe_vlm_audit.json`、`results/probe_manifest.json`

## 修正ループ
1. **S1-C1（初回）**: スタイルアンカー `assets/style/style_ref_water.png` に含まれる
   赤いコートの女性がR2V出力に混入した。スタイル参照をキャラクターなしの
   `backgrounds/bg3_sky_cumulonimbus.png` に差し替え、`style_ref_water.png` はアセットから削除。
   再エンコード・再生成後、VLMで「人間なし・赤コートなし・虹色クジラあり」を確認しpass。
2. **S5-C2（初回）**: VLMがwhale欠落を検出（fail）。
   プローブ記述でクジラを画面上半分に大きく明示するよう修正し、cond再エンコード・再生成。
   再監査で `visible_characters=[girl,boy,whale]`、pass。
   初回失敗版は `stages/01_probe/rejected/S5-C2_attempt01_e75d3c65.mp4` に退避。

## 次ステップ
- Stage 2 パイロット6カット（S1-C1, S2-C1, S3-C2, S6-C1, S12-C1, S12-C3）の
  本生成（124f/209f）へ進む。本生成用プロンプト・cond・ワークフローは
  Stage 2で同じ共通部品・参照セットを使って構築する。
