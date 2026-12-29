# MiniMax H3 第三者拡張 検証結果（A0: Singularity V3 / Alissonerdx）— 2026-12-29

関連: `THIRD_PARTY_EXT_PLAN_ja.md`（計画） / `../02_expressiveness/EXPRESSIVENESS_RESULTS_ja.md` / `../07_3min_silent_film/H3_VAE_GRID_NOTE_ja.md` / `workflows/README.md` / `../../scripts/README.md`

環境: Intel Arc Pro B65 (XPU), Ubuntu 26.04 / kernel 7.0.0-48, RAM 64GB, `XEPI_ROOT=/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow`, H3 ComfyUI 0.47.0 (port 8189, `scripts/start_h3.sh`, `XF_MEM_MAX=56G`, torch 2.15.0+xpu)。
基準条件: 864×480 / 124f (5.1667s) / 24fps / seed 42 / CFG 1.0 / `res_multistep` + `simple` / 標準経路（UNETLoader → LoraLoaderModelOnly×1〜2 → H3R2VCondLoad 系）。

**結論サマリ**

| 項目 | 結果 | 採用 | WF |
|---|---|---|---:|---:|
| A0-1 Singularity V3 本体（base ref2va と 4ケース A/B） | 8/8 完走。VLM は 2勝2敗、客観指標は混在（格子 3/4 で低下、動き量は全ケース減、シャープネスは増減） | **見送り**（中立・記録のみ） | なし |
| A0-2 Character Swap v1.1（8step + DMD turbo） | 完走 2/2。参照キャラへ置換が視認でき、背景・構図・動きを保持。VLM も ON を選択 | **採用（条件付き）** | `alissonerdx/h3_tp_charswap_v11.json` |
| A0-3 LMS v1.0 r64（シャープ化 LoRA） | 完走（4step + turbo）。16px 格子は低下（1.0774→1.0494）、VLM は crisper で LMS を選択。Laplacian はやや低下 | **採用（条件付き）** | `alissonerdx/h3_tp_lms_v1.json` |
| A0-3 LMS latent upscaler（2×: 1728×960） | **失敗**。2 回とも `UR_RESULT_ERROR_DEVICE_LOST`（xe engine reset）。この環境では実行不可 | **不採用** | なし |

未実施（時間枠外・記録のみ）: LMS Repair fro99、Character Swap 2 本目の seed（`s43`。OS クラッシュで中断）、Singularity の 20step 比較、Alissonerdx の Motion Transfer v2 / TARA / Face Motion / Head Swap / Style Transfer / VFX Edit、V1〜V6。

---

## 1. 取得物と配置（すべて HDD）

| 種類 | ファイル | サイズ | 置き場 / 由来 |
|---|---|---:|---|
| diffusion_models | `Minimax-h3_Singularity_ref2va_v3_pruned_int8.safetensors` | 20,967,647,456 B | `$XEPI_ROOT/ComfyUI/models/diffusion_models/`（HF `DataifyResearch/Minimax-h3_Singularity_V3`） |
| loras | `minimax_h3_character_swap_v1.1_ref2va_fro.safetensors` | 80.7 MB | `models/loras/`（HF `Alissonerdx/Minimax-H3-ComfyUI`） |
| loras | `minimax_h3_lms_v1.0_r64.safetensors` | 1.24 GB | 同上 |
| loras | `minimax_h3_lms_v1.0_repair_fro99.safetensors` | 106 MB | 同上（未使用） |
| loras | `minimax_h3_dmd_ref2va_8step_turbo_pruned.safetensors` | 2.29 GB | `models/loras/`（HF `RunningHubAI/...`、8step 用 DMD turbo） |
| latent_upscale_models | `h3_upscaler_lms_v0.1.safetensors` | 690.6 MB | `models/latent_upscale_models/`（Alissonerdx。LBH 3D upscaler と同サイズ） |
| 付帯 docs/WF | Alissonerdx の `docs/` `workflows/` | 1.7 MB | `$XEPI_ROOT/verify_thirdparty/alissonerdx/`（参照のみ・コミットしない） |

- 第三者リポジトリの**クローンは無し**（ノード導入なし。重みと docs のみ）。よって `THIRD_PARTY_REPOS_ja.md` は作成していない。
- 検証前スナップショット: `$XEPI_ROOT/verify_thirdparty/custom_nodes_before.txt`、`pip_freeze_before.txt`（site-packages 一覧）。
- 動画ガイド用 cond を新設（`scripts/encode_r2v_cond.py` を `{"video": ..., "audio_from_video": true, "frame_idx": 0}` 対応に拡張）:
  - 入力動画: `$XEPI_ROOT/ComfyUI/input/thirdparty/a0_guide_src.mp4`（既存 `expr_s2_r2v_identity` 出力のコピー）
  - `cond_r2v/a0_charswap.pt`（20.3 MB）: `<Picture 1>` = `input/anime/characters/c03_woman_neutral.png` ＋ 動画 guide
  - `cond_r2v/a0_lms.pt`（6.2 MB）: 動画 guide のみ
  - encode 実測: `a0_charswap` 253s（TE ロード込み）、`a0_lms` 35s（TE 常駐中）。**`cond_r2v/a0_*.pt` は WF に必須なので消さない**
  - プロンプト/仕様: `prompts/thirdparty/a0_charswap_v11.txt`、`a0_lms.txt`、`a0_charswap_spec.json`、`a0_lms_spec.json`
- スクリプト修正: `scripts/run_h3_standard.py` が空の `LORA2` / `LORA2_STRENGTH` 環境変数で落ちるバグを修正（空文字 → None / 既定 "1.0"）。

## 2. 実行ログ（`results.jsonl` / server wall 実測）

| 名前 | cond | UNET | LoRA（→LoRA2） | steps | wall (s) | 結果 |
|---|---|---|---|---:|---:|---|
| `tp_a0_aa1` | s2_r2v_identity | base ref2va | turbo4step | 4 | 260.2 | success（初回ロード込み） |
| `tp_a0_aa2` | s2_r2v_identity | base ref2va | turbo4step | 4 | 3.0 | success（**同一グラフ → キャッシュ応答**） |
| `tp_a0_base_identity` | s2_r2v_identity | base ref2va | turbo4step | 4 | 4.0 | success（同上。aa1 と同一出力） |
| `tp_a0_base_style` | s2_r2v_style | base ref2va | turbo4step | 4 | 117.1 | success |
| `tp_a0_base_video` | s2_r2v_video | base ref2va | turbo4step | 4 | 191.2 | success |
| `tp_a0_base_audio` | s2_r2v_audio | base ref2va | turbo4step | 4 | 115.1 | success |
| `tp_a0_sing_identity` | s2_r2v_identity | **Singularity V3** | turbo4step | 4 | 281.6 | success（モデルロード込み） |
| `tp_a0_sing_style` | s2_r2v_style | Singularity V3 | turbo4step | 4 | 117.1 | success |
| `tp_a0_sing_video` | s2_r2v_video | Singularity V3 | turbo4step | 4 | 189.2 | success |
| `tp_a0_sing_audio` | s2_r2v_audio | Singularity V3 | turbo4step | 4 | 117.2 | success |
| `tp_a0_charswap_s42` | a0_charswap | base ref2va | character_swap@1.0 → dmd8step@1.0 | 8 | 639.6 | success |
| `tp_a0_charswap_off` | a0_charswap | base ref2va | character_swap@**0.0** → dmd8step@1.0 | 8 | 656.6 | success（ベースライン） |
| `tp_a0_lms_s42` | a0_lms | base ref2va | lms_r64@1.0 → turbo4step@1.0 | 4 | 268.7 | success（LoRA ロード込み） |
| `tp_a0_lms_s43` | a0_lms | base ref2va | 同上 | 4 | 3.0 | success（**seed 未変更のため s42 と同一グラフ＝キャッシュ応答**） |
| `tp_a0_upscaler_lms` | — | — | `MiniMaxH3LatentUpscaleWithModel` + `h3_upscaler_lms_v0.1` | — | 268s で失敗 | **FAIL: `UR_RESULT_ERROR_DEVICE_LOST`**（xe `Engine reset: engine_class=bcs` 16:20:54） |
| `tp_a0_upscaler_lbh` | — | — | 同上（LBH 3D upscaler） | — | ハング（kill まで 28 分、rc=143） | **FAIL: DEVICE_LOST 後ハング** |

出力動画: `$XEPI_ROOT/ComfyUI/output/pih3/tp_a0_*_00001_.mp4`（14 本）。

**A/A 対照**: 同一グラフの再実行は ComfyUI のキャッシュで同一出力（PSNR 138.13 dB。`aa1` = `aa2` = `base_identity` = `guide_src`）。同一 seed なら決定的。リセットして再計算したとは言えないため、A/A は「同一 seed の再現性は完全」の確認にとどまる。

**事故・中断**:
- 15:12（`tp_a0_charswap_s43` 実行中）に **OS が落ちて再起動**（前回起動ログ末尾にカーネル trace）。再起動後 `results.jsonl` に NUL 混入 → NUL 除去で復旧。`s43` は未実行のまま。
- 16:20:54 に upscaler 実行で **xe engine reset**（`bcs`）。ハングした 2 本目を 16:49 に kill した際にも再度 reset（16:49:41）→ `restart_local.sh` の 10 分ガードで再起動がブロック → 17:01 まで待機して再開。

## 3. 客観指標（`$XEPI_ROOT/verify_thirdparty/eval/a0_metrics.json`）

| ファイル | mean | std | lap_var | block16 | block32 | diff_mean |
|---|---:|---:|---:|---:|---:|---:|
| `a0_guide_src`（= aa1 = aa2 = base_identity） | 67.99 | 67.17 | 73.4 | 1.0774 | 1.0846 | 10.682 |
| `tp_a0_base_style` | 116.0 | 61.09 | 279.7 | 1.0054 | 0.9912 | 4.651 |
| `tp_a0_sing_style` | 113.78 | 62.04 | **458.6** | **0.9901** | 0.9733 | 3.996 |
| `tp_a0_base_video` | 68.73 | 61.59 | 106.0 | 1.1892 | 1.1820 | 26.61 |
| `tp_a0_sing_video` | 75.57 | 58.7 | 119.3 | **1.0570** | 1.0734 | **20.543** |
| `tp_a0_base_audio` | 98.05 | 63.44 | 166.4 | 0.9949 | 1.0064 | 4.488 |
| `tp_a0_sing_audio` | 78.68 | 59.72 | 125.8 | 1.0212 | 1.0075 | 2.454 |
| `tp_a0_sing_identity` | 69.08 | 66.4 | 70.0 | **1.0301** | 1.0231 | 8.563 |
| `tp_a0_charswap_off` | 69.94 | 71.87 | 106.9 | 1.0760 | 1.0713 | 12.622 |
| `tp_a0_charswap_s42` | 66.76 | 68.8 | **183.0** | 1.0763 | 1.0829 | 12.671 |
| `tp_a0_lms_s42` | 70.13 | 66.68 | 63.8 | **1.0494** | 1.0585 | 11.688 |

PSNR（同一 seed・同条件のペア）:

| ペア | PSNR (dB) | 解釈 |
|---|---:|---|
| A/A（aa1 vs aa2） | 138.13 | 完全一致 |
| base vs Singularity: identity | 9.85 | 別モデル（構図が変わる） |
| base vs Singularity: style | 9.71 | 〃 |
| base vs Singularity: video | 10.07 | 〃 |
| base vs Singularity: audio | 9.67 | 〃 |
| charswap off vs on | 17.33 | 置換あり（人物が変わる） |
| guide_src vs charswap | 17.87 | 構図は近いが人物置換 |
| guide_src vs LMS | 13.45 | 再生成（LMS は guide を再エンコード） |

> `block16` = 横差分のうち 16px 境界の平均／それ以外の平均（1.0 に近いほど格子が弱い）。`lap_var` = Laplacian 分散（シャープネスの代理）。`diff_mean` = フレーム間差分平均（動き量の代理）。

## 4. VLM ブラインド A/B（Qwen3-VL-8B、`eval/a0_vlm.json`、H3 サーバー停止後に実行）

各ペアの 4 フレーム並べたコンタクトシート（左=A、右=B）を提示。charswap は参照人物画像も提示。

| ペア | 選択 | 要約 |
|---|---|---|
| `aa_identity`（**同一ファイル**） | A | **VLM は B に「motion blur / ghosting」を捏造** → 近接ペアでは補助指標として信用できない（重要な限界）。 |
| `sing_identity` | A（base） | B（Singularity）に「顔のスメア・プラスチック肌・背景の不整合」を指摘。 |
| `sing_style` | B（Singularity） | A（base）に「猫の顔の不整合・平坦な光・背景のボケ」を指摘。 |
| `sing_video` | B（Singularity） | A（base）に「ロボットの歪み・溶け・ライティング不安定」を指摘。 |
| `sing_audio` | A（base） | B に「不自然な表情・照明不整合・プラスチック肌」を指摘。 |
| `charswap_vs_off` | B（ON） | 「参照キャラの顔・髪・服装（赤コート・黒タートル）に一致、元の場面・カメラ・ポーズ・動きも保持」 |
| `lms_vs_src` | B（LMS） | 「B が一貫して crisp、背景の看板や服のエッジが明瞭、過剰シャープや破綻なし」 |
| `upscaler_lms_vs_lbh` | — | 出力なし（失敗）のため未実施 |

VLM の wall: load 約 40s、ask 5.6〜16.6s。

## 5. 判定と所見

### A0-1 Singularity V3 本体 — **見送り（中立）**
- 8/8 完走（ロード可・破綻なし）。4step＋`ref2v_turbo_4step` でも成立。
- VLM: 比較可能な 4 ケースで 2勝2敗（Singularity 勝ち: style / video、base 勝ち: identity / audio）。
- 指標: block16 は identity −4.4% / style −1.5% / video −11.1% / audio +2.6%。diff_mean は全 4 ケースで減少（−14%〜−45%、動きが穏やかになる）。lap_var は style +64%・video +12% だが identity −4.6%・audio −24%。一貫した優位は無し。
- 判定: **汎用の base 置き換えは推奨しない**（用途別に style/video 系で試す価値は残る）。WF 化はしない。モデルは HDD に残置（20.97GB）。

### A0-2 Character Swap v1.1 — **採用（条件付き）**
- off（強度 0）でもプロンプトの人物記述で別人になるが、ON では**参照画像のキャラ（黒髪・赤コート・黒タートル）に明確に置換**され、街並み・構図・ポーズ・動きは保持（VLM も ON を選択）。lap_var 106.9→183.0（ディテール増）。
- 条件: **参照画像の画風がそのまま被写体に乗る**（今回はアニメ調キャラシートを使ったため、背景は実写のまま被写体だけアニメ調になった）。実写人物を入れ替えたい場合は実写の参照画像を使うこと。
- 8step＋DMD turbo LoRA で wall 639.6s（同条件 off 656.6s）。4step 代替は未検証。
- WF: `workflows/08_thirdparty_ext/alissonerdx/h3_tp_charswap_v11.json`（cond `a0_charswap` 必須）。

### A0-3 LMS r64 — **採用（条件付き）**
- 4step＋`ref2v_turbo_4step` で完走（wall 268.7s、LoRA ロード込み）。
- block16 は 1.0774→1.0494（格子は弱まる）。VLM は「crisper」で LMS を選択。一方 `lap_var` は 73.4→63.8 でわずかに低下（客観的なシャープネス指標は上がっていない）。
- 条件: 劇的なシャープ化は確認できず、**「格子を増やさず軽く整える」程度の味付け**として扱う。強度・step の追い込み（8step 等）は未検証。`lms_v1.0_repair_fro99` は未使用。
- WF: `workflows/08_thirdparty_ext/alissonerdx/h3_tp_lms_v1.json`（cond `a0_lms` 必須）。

### A0-3 LMS latent upscaler — **不採用（実行不可）**
- 1728×960 への 2× refine（denoise 0.25）を 2 回試行し、いずれも `UR_RESULT_ERROR_DEVICE_LOST`（xe `Engine reset: engine_class=bcs`）。2 本目はハングし kill。
- 過去の Latent Upscaler 3D（LBH）は 864×480/73f→1296×720 で成功実績があるが、今回は LMS 重み・1728×960 の条件で失敗。解像度を下げた再試行は行っていない（時間枠）。
- 将来試すなら 1296×720 / 73f から段階的に。WF 化はしない。

## 6. ワークフロー化（合格分のみ）

- 生成: `python3 scripts/make_thirdparty_workflows.py --phase a0`（正本 `workflows/08_thirdparty_ext/` ＋ ミラー `$XEPI_ROOT/ComfyUI/user/default/workflows/08_thirdparty_ext/` を同時書き込み）
- 追加ファイル:
  - `08_thirdparty_ext/alissonerdx/h3_tp_charswap_v11.json` — UNET=base ref2va, cond=`a0_charswap`, LoRA=character_swap@1.0 → dmd8step@1.0, 8step, 864×480/124f/seed42, 出力 `pih3/gui_tp_charswap_v11`
  - `08_thirdparty_ext/alissonerdx/h3_tp_lms_v1.json` — UNET=base ref2va, cond=`a0_lms`, LoRA=lms_r64@1.0 → turbo4step@1.0, 4step, 864×480/124f/seed42, 出力 `pih3/gui_tp_lms_v1`
- `singularity/` は不採用のためフォルダ・WF なし。`upscaler` も失敗のため WF なし。
- 各 JSON の `MarkdownNote` に cond 名・LoRA チェーン・由来・出力名を追記済み。GUI では F5 で一覧更新（`Workflows → 08_thirdparty_ext/alissonerdx`）。

## 7. 再現手順（要点）

```bash
udisksctl mount -b /dev/sdb
cd ~/xePiflowH3-B65 && export XEPI_ROOT=/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow
# A0-1 base/Singularity（4step）
UNET=minimax_h3_ref2va_pruned_int8_convrot.safetensors LORA=minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors LORA_STRENGTH=1.0 \
  STEPS=4 COND_TYPE=r2v COND_NAME=s2_r2v_identity python3 scripts/run_h3_standard.py tp_a0_base_identity 864 480 124 42
# A0-2 charswap（8step + DMD）
UNET=minimax_h3_ref2va_pruned_int8_convrot.safetensors LORA=minimax_h3_character_swap_v1.1_ref2va_fro.safetensors LORA_STRENGTH=1.0 \
  LORA2=minimax_h3_dmd_ref2va_8step_turbo_pruned.safetensors LORA2_STRENGTH=1.0 STEPS=8 COND_TYPE=r2v COND_NAME=a0_charswap \
  python3 scripts/run_h3_standard.py tp_a0_charswap_s42 864 480 124 42
# A0-3 LMS（4step）
UNET=minimax_h3_ref2va_pruned_int8_convrot.safetensors LORA=minimax_h3_lms_v1.0_r64.safetensors LORA_STRENGTH=1.0 \
  LORA2=minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors LORA2_STRENGTH=1.0 STEPS=4 COND_TYPE=r2v COND_NAME=a0_lms \
  python3 scripts/run_h3_standard.py tp_a0_lms_s42 864 480 124 42
# 評価（H3 サーバー停止後に VLM、VLM は 8B）
$XEPI_ROOT/.venv/bin/python /tmp/a0_eval.py   # 指標＋コンタクトシート → $XEPI_ROOT/verify_thirdparty/eval/
$XEPI_ROOT/.venv/bin/python /tmp/a0_vlm.py
```

- H3 サーバーは実行前に起動（`scripts/start_h3.sh`）、生成後は停止（`pkill -f 'main.py --listen 127.0.0.1 --port 8189'`）。VLM は 8B（`/home/kage/models/Qwen3-VL-8B-Instruct`）で、H3 サーバー停止後に実行。
- 評価スクリプト `/tmp/a0_eval.py`・`/tmp/a0_vlm.py` はリポジトリ外（再起動で消えるため、必要なら本ドキュメントの指標定義に沿って再作成）。指標・シート・VLM 結果は `$XEPI_ROOT/verify_thirdparty/eval/` に保存済み。
- GPU エラー（`Engine reset`）後は 10 分待ってから `scripts/start_h3.sh`（`restart_local.sh` のガード）。連続で重い処理をしない。

## 8. 未実施・次回候補

- `tp_a0_charswap_s43`（2 本目 seed）: OS クラッシュで中断、未実行。
- LMS 8step / 強度違い、`lms repair fro99` LoRA。
- upscaler の低解像度再試行（1296×720/73f）。
- Alissonerdx: Motion Transfer v2 / TARA（`ComfyUI-BFSNodes` 依存）、Face Motion（`ComfyUI-MFM` 依存）、Head Swap / Style Transfer / VFX Edit。
- Singularity の 20step 比較、V5 Singularity V3 LoRA（t8star）との比較、V1〜V6。



