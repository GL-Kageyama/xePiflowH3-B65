# 07_3min_silent_film — R2V カット別ワークフロー

3分無声水彩アニメ『空飛ぶクジラ（仮）』のカット別R2Vワークフロー。

## 現在の配置（Stage 1: probe / Stage 2: full pilot）

- `probe/cuts/<Cut>.json` — 22f（0.917秒）アセット準拠プローブ用GUI（28本）
- `probe/api/<Cut>.json` — 同APIプロンプトグラフ（28本）
- `full/cuts/<Cut>.json` — 本生成パイロット6カット用GUI（S1-C1, S2-C1, S3-C2, S6-C1, S12-C1, S12-C3）
- `full/api/<Cut>.json` — 同APIプロンプトグラフ（6本）
- H3 GUIミラー: `$XEPI_ROOT/ComfyUI/user/default/workflows/07_3min_silent_film/{probe,full}/cuts/<Cut>.json`
- プロンプト: `projects/3min_silent_film/prompts/{probe,cuts}/<Cut>.txt`
- 参照spec: `projects/3min_silent_film/prompts/{probe,cuts}/<Cut>.spec.json`
- マニフェスト: `projects/3min_silent_film/results/{probe_manifest,full_manifest}.json`
- 検証レポート: `projects/3min_silent_film/results/{probe_workflow_report,full_workflow_report}.json`

## 共通設定（2026-12-22 改訂）

- UNET: `minimax_h3_ref2va_pruned_int8_convrot.safetensors`
- LoRA: `minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors` (1.0)
- H3R2VCondLoad: `probe_<Cut>` / `full_<Cut>` / $XEPI_ROOT/cond_r2v/{probe,full}_<Cut>.pt
- probe: 864×480 / 22 frames / 24fps / seed 7101〜7128
- full pilot: 864×480 / 124f or 209f / 24fps / seed 7201〜7206
- 参照画像: **カット専用参照（`cuts/<Cut>/ref_01`, `ref_02`）は緩めの参照ヒント（loose）**。
  参照画像をそのまま再現せず、構図・ポーズ・描画はプロンプト/脚本を優先してルーズな水彩で再解釈する。
  共通の `backgrounds/`・`characters/`・`props/` は他カットの場面・人物が混入するため
  原則として画像参照に使わない（しずく系カットのみ `prop1_rainbow_drop.png` を弱いヒントとして追加）。
  - 旧 `assets/style/style_ref_water.png`（赤コート女性入り）は削除済み。
- 水彩方向: よりルーズでにじむ水彩（白い紙の余白・ウェットオンヴェットのにじみ・溶けるような輪郭・
  透明感のある色だまり）を許容。クジラも固体のグラデーションではなく、淡い虹色が紙ににじむ水彩として描く。
  全プロンプトに「列挙した被写体以外を追加しない（no extra people/children/crowds）」制約を入れる。
- 2026-12-23追記: Stage 1は各カット2〜3候補を生成して最良を選び、候補比較シートを提示して
  人間の了承を得てからStage 2へ進む。Stage 2以降も各カット数候補→最良選択＋人間承認。

## 再生成

```bash
cd ~/xePiflowH3-B65/projects/3min_silent_film
# プローブcond（TEロード）→ H3清浄再起動 → プローブ生成
python3 scripts/encode_r2v_cond.py --manifest results/probe_manifest.json
python3 scripts/generate_cuts.py --manifest results/probe_manifest.json
# カット別ワークフロー再生成＋ミラー
XEPI_ROOT=$XEPI_ROOT python3 scripts/make_r2v_workflows.py --stage probe
```

各GUIのMarkdownNoteに、プロンプト・参照Picture一覧・cond・seed・フレーム数・出力prefixを記録している。
