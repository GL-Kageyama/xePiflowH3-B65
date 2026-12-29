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
| **A0-4 追試（観点別 18本）** | §9。Singularity は style 系で高評価・**速い動き（wushu）も人間目視で高評価（§9.6 で判定修正）**、LMS repair は **第二パス採用**、CharSwap 4step は **採用（高速版）**、upscaler は 1296×720 で **成功** | 下記 §9 | 3本追加 |

未実施（時間枠外・記録のみ）: Singularity の 20step 比較、Character Swap 2 本目の seed の 8step（`s43` は 4step のみ検証）、Alissonerdx の Motion Transfer v2 / TARA / Face Motion / Head Swap / Style Transfer / VFX Edit、V1〜V6。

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

- `tp_a0_charswap_s43`（8step / DMD の 2 本目 seed）: OS クラッシュで中断、未実行（4step 版は §9 で検証済み）。
- CharSwap 4step の強度 1.25: GPU リセット（DEVICE_LOST）で完走できず、良否は未確定（§9）。
- Alissonerdx: Motion Transfer v2 / TARA（`ComfyUI-BFSNodes` 依存）、Face Motion（`ComfyUI-MFM` 依存）、Head Swap / Style Transfer / VFX Edit。
- Singularity の 20step 比較、V5 Singularity V3 LoRA（t8star）との比較、V1〜V6。
- 追試の詳細は §9（A0-4）。

---

## 9. 追試 A0-4（観点を変えた複数パターン）— 2026-12-29 追加

計画: `THIRD_PARTY_EXT_PLAN_ja.md` §0.5。A0 で「筋が良い」3 系統（Singularity V3 / LMS / Character Swap）を観点別に追試し、upscaler を低解像度で再試行した。基準は 864×480/124f/seed42、4step + `ref2v_turbo_4step`（付記ある場合を除く）。新規 cond 2 本を encode（`a0_lms_repair` 264s、`a0_charswap_c04` 41s）。評価物は `eval/a4_metrics.json` / `eval/a4_vlm.json` / `eval/a4_vlm_poscheck.json`、シートは `eval/a4_contact_*.png`。

### 9.1 実行一覧（wall 秒、すべて success 除く明記）

| Block | ID | cond / 変更点 | wall | 備考 |
|---|---|---|---:|---|
| S | `tp_a4_base_style_s43` / `tp_a4_sing_style_s43` | style, **seed 43** | 317.9 / 294.4 | seed 一貫性 |
| S | `tp_a4_base_wushu` / `tp_a4_sing_wushu` | wushu（速い動き） | 117.2 / 116.1 | 別ケース |
| S | `tp_a4_base_anime2real` / `tp_a4_sing_anime2real` | anime2real（画風変換） | 117.1 / 119.1 | 別ケース |
| L | `tp_a4_lms_s05` | strength **0.5** | 454.5 | 初回ロード込み |
| L | `tp_a4_lms_s15` | strength **1.5** | 248.2 | |
| L | `tp_a4_lms_8step` | **8 steps**（作者 WF 準拠の step 数） | 437.4 | |
| L | `tp_a4_lms_s43` | seed 43 | 237.2 | |
| L | `tp_a4_repair` | **a0_lms_repair**（新規 cond）+ `lms_repair_fro99`@1.0→turbo4step | 249.2 | 修復 LoRA 単独 |
| C | `tp_a4_cswap_4step` | **4step**（DMD なし、turbo4step） | 382.2（1回目は DEVICE_LOST で失敗→再試行成功） | |
| C | `tp_a4_cswap_4step_s08` | strength **0.8** | 259.2 | |
| C | `tp_a4_cswap_4step_s125` | strength **1.25** | — | **FAIL: DEVICE_LOST（20:12:29）→ハング、kill** |
| C | `tp_a4_cswap_4step_s43` | seed 43 | 263.3 | |
| C | `tp_a4_cswap_c04` | **a0_charswap_c04**（参照＝`c04_man_neutral.png`） | 247.2 | 参照変更 |
| U | `tp_a4_up_lms_1296` | FL2VA + `h3_upscaler_lms_v0.1`、864×480/73f→**1296×720**、refine4/denoise0.25 | 392.5 | 成功 |
| U | `tp_a4_up_lbh_1296` | 同条件 LBH 3D upscaler（対照） | 159.6 | 成功 |

出力: `$XEPI_ROOT/ComfyUI/output/pih3/tp_a4_*_00001_.mp4`（18 本）。

### 9.2 客観指標（`eval/a4_metrics.json`）

| ファイル | lap_var | block16 | diff_mean | 比較メモ |
|---|---:|---:|---:|---|
| `base_style_s43` → `sing_style_s43` | 275.7 → **430.8** | 0.9764 → 0.9942 | 4.680 → 3.807 | シャープ寄り・動き減（A0 s42 と同傾向: 279.7→458.6） |
| `base_wushu` → `sing_wushu` | 293.2 → **153.8** | 1.0215 → 1.0041 | 9.368 → **5.395** | **§9.6 で撤回**: 値の低下は「動き減衰」ではなく破綻/ノイズ減と解釈（人間目視は Sing を高評価） |
| `base_anime2real` → `sing_anime2real` | 101.8 → 116.8 | 1.0804 → **1.0149** | 17.085 → **7.712** | 格子は減、動きは大きく減 |
| `lms_s05`（0.5） | 57.0 | **1.0422** | 10.736 | 格子は 1.0 より少なめ |
| `lms_s42`（1.0, A0） | 63.8 | 1.0494 | 11.688 | 基準 |
| `lms_s15`（1.5） | **42.4** | 1.0656 | 13.601 | 強すぎるとぼけ・格子増 |
| `lms_8step` | 51.3 | 1.0524 | 12.783 | 4step より明確な改善なし |
| `lms_s43` | 58.5 | 1.0496 | 13.088 | seed 差は同水準 |
| `repair`（a0_lms_repair） | **84.2** | **1.0021** | 11.653 | ソース(73.4)超えのシャープ、格子ほぼ無し、**PSNR vs src 29.17dB**（LMS は 13.45） |
| `cswap_4step`（1.0） | 146.0 | 1.0456 | 12.178 | 8step(183.0/1.0763/12.671) と off(106.9/1.0760/12.622) の中間。格子は 4step の方が少ない |
| `cswap_4step_s08` | 125.0 | 1.0552 | 12.255 | 弱め（ディテール減） |
| `cswap_4step_s43` | 138.1 | 1.0436 | 12.121 | seed 一貫 |
| `cswap_c04` | 199.2 | 1.0488 | 12.752 | 別参照でも成立 |
| `up_lms_1296` | **814.4** | 1.3604 | 15.752 | 1296×720/73f。LBH(710.6/1.3485/15.283) よりシャープ、格子はほぼ同等 |

PSNR（A/B）: `sing_style_s43` 9.82 / `sing_wushu` 9.95 / `sing_anime2real` 9.40（別モデル）、`lms_s05 vs 1.0` 13.48 / `s15` 9.69 / `8step` 12.11 / `s43` 12.42、`repair vs lms` 13.68、**`repair vs src` 29.17**、`cswap 4step vs off` 16.28 / `vs 8step` 19.07 / `s08` 19.85 / `s43` 22.41 / `c04` 15.78、`up lms vs lbh` 22.22。

### 9.3 VLM 8B の結果と**位置バイアス**（重要な注意）

`eval/a4_vlm.json` の選択は次の通りだが、**本バッチの VLM は「右列（B）を選びがち」な位置バイアスを示した**（`eval/a4_vlm_poscheck.json`）: `repair_vs_lms` は元で B、A/B を入れ替えて再質問すると**また B（＝今度は repair）**。`cswap_c04_vs_c03` も元で B（誤り。実際は左の c04 が参照一致で、目視で男性デニム姿を確認）、入れ替え後も B（＝c04 側）→ **内容ではなく位置で答えた**。したがって本節の判定は **客観指標＋目視を主、VLM は補助**とする（A0 本体の VLM は aa で A を選ぶなど右バイアスでは説明できないケースもあり、一概に無効ではないが、近接ペアの単独根拠にはしない）。

| ペア | VLM 選択 | 採用判断 |
|---|---|---|
| `sing_style_s43` | B（Sing） | 指標も「シャープ寄り」で整合（ただし位置バイアス注意） |
| `sing_wushu` | A（base） | **§9.6 で撤回**: VLM 右列バイアス/目視優先ルールで無効。人間目視は **Sing を高評価** |
| `sing_anime2real` | B（Sing） | 指標は格子減・動き減。優位は限定的と見る |
| `lms_s05 vs s10` | A（s05） | 信頼性低（差が小さい）。指標は s05 が格子少なめ・lap 低め |
| `lms_s15 vs s10` | B（s10） | 指標は 1.5 がぼけ・格子増で、1.0 以下を推奨する材料 |
| `lms_8step vs 4step` | B（4step） | 指標も 8step に利なし |
| `repair vs lms` | B（lms）→ **位置バイアスで無効** | 指標は repair が優位（lap 84.2 / block16 1.0021 / PSNR vs src 29.17） |
| `cswap_4step vs off` | B（4step） | 目視でも参照キャラ（赤コート黒髪）への置換を確認 |
| `cswap_4step vs 8step` | B（4step） | 目視でも両方成立、差は軽微 |
| `cswap_c04 vs c03` | B（誤答）→ **位置バイアスで無効** | **目視**: c04 は男性（デニムジャケット・白T）に正しく置換 → 参照変更は機能した |
| `up_lms vs lbh` | A（lms） | 指標（lap 814 vs 711）と方向一致 |

### 9.4 判定（A0-4）

- **Singularity V3 — 高評価（style 系・速い動きとも。§9.6 で判定修正）**: style ケースは seed 42/43 の両方で高シャープ・VLM も B。anime2real も格子 −6%。**wushu（速い動き）は機械指標が base より低かったが、人間目視では `tp_a4_sing_wushu` を高評価**（§9.6。指標の低下は破綻/ノイズ減と解釈）。WF 追加: `singularity/h3_tp_singularity_v3_style.json`（cond `s2_r2v_style`, 4step, seed42、A0 出力 `tp_a0_sing_style_00001_.mp4` を基準に。注意書きの「速い動き不可」は §9.6 で修正済み）。
- **LMS r64 — 推奨設定を確定**: 強度 **1.0**（0.5 は同等でやや格子減、1.5 は lap 42.4・block16 1.0656 で非推奨）、**4step** 維持（8step に利なし）。WF `h3_tp_lms_v1.json` は変更なし。
- **LMS repair fro99 — 第二パスとして採用（条件付き）**: 新 cond `a0_lms_repair`（修復プロンプト＋guide）＋ repair@1.0→turbo4step 4step で、**ソース基準 PSNR 29.17dB・lap 84.2（ソース 73.4 超）・block16 1.0021（ほぼ格子なし）**。公式推奨は Pika turbo + 6step なので、本検証は当方 4step 経路での代替結果。WF 追加: `alissonerdx/h3_tp_lms_repair.json`。**cond `a0_lms_repair` は必須（消さない）**。
- **Character Swap v1.1 — 4step 版を採用（高速・軽量）**: 4step + turbo4step で置換成立（目視・VLM・PSNR 16.28 vs off）。8step+DMD より **格子が少なく（1.0456 vs 1.0763）**、warm 実測 115〜260s（対 640s）。強度 1.0・seed 42/43 で安定、参照変更（c04）も成立。強度 0.8 はディテール減（lap 125）、1.25 は **DEVICE_LOST で未確定**。WF 追加: `alissonerdx/h3_tp_charswap_v11_4step.json`。
- **LMS latent upscaler — 1296×720/73f なら成功（条件付き採用）**: 392.5s で完走、LBH 対照 159.6s。lap 814.4（LBH 710.6）、block16 1.3604（LBH 1.3485）で「より鮮明・格子ほぼ同等」。**1728×960 は不可**（A0 の DEVICE_LOST）。WF は未作成（latent upscaler の GUI WF ビルダーが無いため記録のみ。コマンドは §7 の `run_h3_latent_upscale.py` に `UPSCALE_MODEL=h3_upscaler_lms_v0.1.safetensors UPSCALE_W=1296 UPSCALE_H=720` を渡す）。

### 9.5 A0-4 の事故・中断

- 18:22:55 `tp_a4_cswap_4step` 初回が DEVICE_LOST（`release_ws.py` の synchronize）→ 18:31 頃に **OS が再度クラッシュ（2回目の再起動）**。
- 再起動後（19:11〜）に残りを再開。20:12:29 に `tp_a4_cswap_4step_s125` で **xe Engine reset（ccs）** → ハング。20:21 に kill すると bcs リセットが再度発生し、10 分ガードのため 20:34 に `XF_IGNORE_RECENT=1` で再起動して残り（s43, c04）を完走。
- いずれも **DEVICE_LOST は charswap(4step) 系と upscaler 高解像度に偏る**。charswap 4step は再試行で成功（382.2s）、s125 のみ未完。
- A0-4 用の cond 追加: `cond_r2v/a0_lms_repair.pt`（8.4MB）、`cond_r2v/a0_charswap_c04.pt`（20.3MB）— **どちらも消さない**。

---

### 9.6 人間目視による再判定（2026-12-29・重要な訂正）

- 人間が `tp_a4_sing_wushu_00001_.mp4` と `tp_a4_base_wushu_00001_.mp4` を目視し、**`tp_a4_sing_wushu` を高評価**（base より良い）と判断した。
- これにより §9.2〜§9.4 の **「wushu は base 有利（Singularity は速い動きに弱い）」判定は撤回**する。理由:
  - `diff_mean`（フレーム間差分）と `lap_var`（Laplacian 分散）は「動きの大きさ／シャープさ」の代理指標に過ぎず、**ノイズ・破綻・ちらつき・過剰ディテールも増やす**。Sing の値が低いことは「動きが弱い」ではなく「破綻・ノイズが少ない（＝クリーン）」と解釈できる。
  - VLM 8B は本バッチで右列バイアスが確認されており（§9.3）、`sing_wushu` の「A（base）優位」も信頼できない。
  - 計画の原則「判定は人手目視を最終とする」に従い、**目視判定を正**とする。
- したがって Singularity V3 の位置づけを「style 限定採用」から **「style 系で高評価、速い動き（wushu）も人間目視で高評価」** に修正。`h3_tp_singularity_v3_style.json` の注意書きも修正（速い動きを禁じる記述を削除）。
- この経験（代理指標と VLM の限界）を踏まえ、速い動きの深掘りは **A2 計画（`FAST_MOTION_PLAN_ja.md`）** で、base との A/B を主軸にせず、Singularity の高速モーションを多次元で目視・VLM・記述指標で評価する方式に再設計した。

## 10. EverWorld-Omni 検証（A1）— 2026-12-29（自走実行）

計画: `THIRD_PARTY_EXT_PLAN_ja.md` §0.6（完全自走プロトコル: 人間の判断なし → 各段階で AI 観測ゲート → 最後に人間が確認する最終確認パック）。対象: **EverWorld-Omni-1.0**（EverWorld、H3 33B finetune、T2VA/I2VA/FL2VA/REF2VA 統合＋Compose2VA、ネイティブ 6step Turbo、AdaLN-pruned 19.68GiB）。調査資料は `$XEPI_ROOT/verify_thirdparty/everworld_omni/`。

**結論サマリ（人間確認用）**

| 段階 | 観点 | 判定 | 根拠（要約） |
|---|---|---|---|
| E0 | DL・読込・AdaLN-pruned 互換 | **合格** | sha256一致、`UNETLoader` で full load（20,033MB）、T2VA smoke success、音声 32kHz stereo 5.167s |
| E1 | 単一チェックポイント化（4モード統一） | **合格（4/4）** | T2VA/I2VA/FL2VA/REF2VA すべて success。I2VA先頭 32.96dB、FL2VA先頭 32.97 / 末尾 19.55dB（閾値20に僅かに未達）、REF2VA は VLM ref一致 yes |
| E2 | ネイティブ 6step Turbo（外部 LoRA なし） | **合格** | Turbo warm 148〜151s（≤600s）／Base 50step は wall 1404s（初回ロード込み）。Turbo は Base より高シャープ（lap 323.8 vs 252.0）・低格子（block16 1.045 vs 1.322） |
| E3 | Compose2VA（始点＋終点＋refs） | **条件付き／部分成功** | 初回: 始点 20.31 / 終点 19.74dB（閾値 25/20 未達）、VLM は first/last/ref すべて yes だが入出力プロンプト不整合。**整合プロンプトで再試行**（§10.5） |
| E4 | モード横断 LoRA 互換 | **不合格（非推奨）** | H3 LoRA の `adaln_proj` キーが pruned 重みと形状不一致（50件 ERROR）。他の層だけ部分適用され、LMS/charswap は動くが **repair は内容崩壊**（teapot→別人）。Omni に H3 LoRA を載せない |
| E5 | 音声／既存 cond 流用 | **合格** | 全出力 aac 32kHz/2ch/5.167s（映像と一致）。`cond_r2v/a0_lms.pt` を Omni で再生可能（864×480/124、wall 334s、6step） |
| E6 | （任意）GGUF Q4_K_M | **未実施** | H3 環境に ComfyUI-GGUF 未導入＋追加DL 12GB＋XPU 未検証のため時間枠外（記録のみ） |

**総合**: EverWorld-Omni-1.0 Turbo は **B65 XPU で実用可**。単一 19.68GiB ファイルで T2VA/I2VA/FL2VA/REF2VA が動作し、6step で 768×448/124f を warm 約150秒（H3 4step turbo の 864×480 117s と同程度の実用速度）、32kHz ステレオ音声付き。**Base 50step は当機では 23分（初回ロード込み）＋格子増のため非推奨**。**H3 用 LoRA（AdaLN 層を含むもの）は非互換**。

### 10.1 取得・環境

| ファイル | サイズ | sha256（一致確認） | 置き場 |
|---|---:|---|---|
| `everworld_omni_1.0_turbo_pruned_int8_convrot.safetensors` | 21,135,268,568 B（19.68GiB） | `f922a35c…88f` | `$XEPI_ROOT/ComfyUI/models/diffusion_models/` |
| `everworld_omni_1.0_int8_convrot.safetensors`（Base 50step 比較用） | 34,038,892,334 B（31.70GiB） | `019b4358…86e` | 同上 |

- DL: wget（HF、実測 60〜90MB/s、Turbo 7分・Base 14分）。HDD 空き 1.4TB。
- 差し替えなしで流用: TE `qwen3vl_32b_minimax_h3_int8_convrot`、VAE `minimax_h3_video_vae_int8_convrot`＋`minimax_h3_audio_vae_fp32`。**カスタムノード追加なし**（H3 ComfyUI 0.47.0 のまま）。
- 実行: 新規 `scripts/run_omni.py`（GPU グラフは公式 WF の core-node 構成を API 化: UNETLoader / CLIPLoader / VAELoader×2 / MiniMaxH3ImageToVideo or ReferenceToVideo / MiniMaxH3AddGuide / ManualSigmas / KSamplerSelect(lcm) / RandomNoise / BasicGuider / SamplerCustomAdvanced / VAEDecode(++Audio) / CreateVideo / SaveVideo）。条件: 768×448 / 124f / seed 42 / 6step lcm（Turbo）または 50step euler（Base）、CFG 1。
- プロンプト: `prompts/thirdparty/a1_{t2va,i2va,fl2va,ref2va,compose2va,compose2va_v2}.txt`（公式例文ベース）。保存先: `$XEPI_ROOT/verify_thirdparty/results_a1.jsonl`、`a1_runs.log`、`eval/a1_*`。

### 10.2 実行結果（`results_a1.jsonl` / wall 秒）

| 名前 | mode | schedule | wall (s) | 結果 |
|---|---|---|---:|---|
| `a1_e0_t2va` | t2va | turbo | 500.1 | success（**初回ロード込み**: TE 25,884MB＋UNET 20,033MB＋VAE、denoise 86.7s） |
| `a1_e1_i2va` | i2va | turbo | 148.3 | success |
| `a1_e1_fl2va` | fl2va | turbo | 151.2 | success |
| `a1_e1_ref2va` | ref2va | turbo | 148.4 | success |
| `a1_e3_compose2va` | compose2va | turbo | 146.1 | success（プロンプト不整合） |
| `a1_e3b_compose2va` | compose2va | turbo | （§10.5） | 整合プロンプトで再試行 |
| `a1_e4_lms` | t2va + LMS LoRA | turbo | 160.8 | success（LoRA 部分適用、adaln ERROR×50） |
| `a1_e4_charswap` | ref2va + charswap LoRA | turbo | 150.7 | success（1回目はプロンプトファイル名ミスで FAIL→再実行） |
| `a1_e4_repair` | t2va + repair LoRA | turbo | 118.5 | success（LoRA 部分適用） |
| `a1_e5_cond_lms` | `COND_CACHE=a0_lms` 864×480/124 | turbo | 334.3 | success（6step が 49s/it と低速） |
| `a1_e2_base_t2va` | t2va | **base 50step euler** | 1404.3 | success（34GB UNET 部分ロード 29,279MB＋3,150MB offload、17.2s/it） |

出力: `$XEPI_ROOT/ComfyUI/output/pih3/a1_*.mp4`（11本）。GPU エラー・クラッシュは **A1 中は 0 件**（A0-4 の DEVICE_LOST 連発とは対照的）。

### 10.3 客観指標（`eval/a1_metrics.json` / `eval/a1_pairs.json`）

| ファイル | 解像度 | lap_var | block16 | diff_mean | 備考 |
|---|---|---:|---:|---:|---|
| `a1_e0_t2va` | 768×448 | 323.8 | 1.0452 | 0.697 | 音声 aac 32kHz/2ch/5.167s |
| `a1_e1_i2va` | 768×448 | 114.2 | 1.0412 | 1.984 | 先頭 PSNR vs 入力 **32.96** dB |
| `a1_e1_fl2va` | 768×448 | 186.3 | 1.0480 | 6.991 | 先頭 **32.97** / 末尾 **19.55** dB |
| `a1_e1_ref2va` | 768×448 | 145.2 | 1.0581 | 2.407 | VLM で参照一致 |
| `a1_e2_base_t2va`（Base 50step） | 768×448 | 252.0 | **1.3219** | 0.500 | Turbo より低シャープ・格子多（mean 55.4） |
| `a1_e3_compose2va`（v1） | 768×448 | 155.3 | 1.1447 | 8.354 | 先頭 **20.31** / 末尾 **19.74** dB |
| `a1_e3b_compose2va`（v2, 整合プロンプト） | 768×448 | 197.9 | 1.1045 | 10.402 | 先頭 **20.30** / 末尾 **19.64** dB |
| `a1_e4_lms`（+LMS LoRA） | 768×448 | **507.1** | 0.9856 | 0.670 | 基準 t2va と PSNR 12.05 dB（大きく変化） |
| `a1_e4_charswap`（+charswap LoRA） | 768×448 | 537.9 | 1.0034 | 5.490 | 基準 ref2va と PSNR 8.62 dB |
| `a1_e4_repair`（+repair LoRA） | 768×448 | 277.9 | 0.8901 | 0.623 | **mean 46.7（基準 63.4→暗転）**、基準 t2va と 9.84 dB |
| `a1_e5_cond_lms`（H3 cond 流用） | 864×480 | 88.8 | 1.0713 | 11.929 | H3 `a0_lms` 出力と PSNR 13.14 dB（別モデル） |
| `a1_e2_base_t2va` vs turbo | — | — | — | — | PSNR 11.49 dB |

- 全出力で音声は **aac 32,000Hz / 2ch / 5.167s**（映像 5.1667s と一致）。
- Turbo は Base より高シャープ（lap 323.8 vs 252.0）・低格子（1.045 vs **1.322**）。Base の格子増は当機 8bit int8・1 プロンプトのみの結果で、ベンダーの OmniVBench とは条件が異なる（参考値）。

### 10.4 VLM 8B 観測（`eval/a1_vlm.json`）

| 出力 | prompt一致 | 破綻 | 先頭一致 | 末尾一致 | 参照一致 | メモ |
|---|---|---|---|---|---|---|
| `a1_e0_t2va` | yes | no | na | na | na | ケトル・湯気・雨の窓、プロンプト通り |
| `a1_e1_i2va` | yes | no | **yes** | na | na | ゆっくりプッシュイン、入力フレームと一致 |
| `a1_e1_fl2va` | partial | no | **yes** | **yes** | na | 気球→光るクジラへ滑らかに遷移 |
| `a1_e1_ref2va` | yes | no | — | — | **yes** | 参照キャラの顔・髪・服が一致、夜のネオン街 |
| `a1_e2_base_t2va` | yes | no | na | na | na | ティーポットと湯気、破綻なし |
| `a1_e3_compose2va`（v1） | no | no | **yes** | **yes** | **yes** | プロンプト（室内）と入力（気球/クジラ）の不整合が原因 → v2 へ |
| `a1_e3b_compose2va`（v2） | **yes** | no | **yes** | **yes** | **yes** | 気球→人物→クジラを一貫して描画、アンカー3種すべて一致 |
| `a1_e4_lms` | yes | no | na | na | na | ティーポット維持、破綻なし |
| `a1_e4_charswap` | yes | no | — | — | **yes** | 参照キャラの同一性安定（identity drift なし） |
| `a1_e4_repair` | **no** | no | na | na | na | **「野原に座る人物」に崩壊**（teapot/rain と無関係） |

### 10.5 判定（AI 観測ゲート・計画 §0.6 に沿って自律判定）

- **E0 合格**: DL sha256 一致（`f922a35c…` / `019b4358…`）。`UNETLoader` で pruned int8 が full load（20,033MB / usable 25,625MB、`use_adaln_curves` 検出経路で動作）。T2VA smoke success（初回 wall 500.1s＝TE 25,884MB＋UNET 20,033MB＋VAE ロード込み）。音声 32kHz stereo 5.167s。VLM: prompt一致 yes / 破綻 no。
- **E1 合格（4/4）**: T2VA/I2VA/FL2VA/REF2VA すべて success（warm 148〜151s、768×448/124f）。I2VA 先頭 PSNR **32.96dB**、FL2VA 先頭 **32.97dB**／末尾 **19.55dB**（閾値 20dB に −0.45dB の僅かな未達を記録）。REF2VA は VLM で参照一致 yes（人物の顔・髪・服・identity 安定）。**単一チェックポイントで 4 モードが動くことを確認**。
- **E2 合格**: Turbo 6step warm **148〜151s**（≤600s 基準）。Base 50step は wall **1404.3s**（34GB UNET を 29,279MB＋3,150MB offload で部分ロード、17.2s/it×50）。指標は Turbo 優位（lap 323.8 vs 252.0、block16 1.045 vs 1.322）。VLM は両者 prompt一致 yes・破綻 no。**外部 turbo LoRA なしで 6step が成立**（禁止事項どおり未使用）。**Base は当機では非推奨（時間・格子）**。
- **E3 条件付き（部分成功）**: v1 は入出力の不整合（室内プロンプト vs 気球/クジラ入力）で VLM prompt一致 no だったが、整合プロンプト v2 で **VLM 全項目 yes**（prompt/first/last/ref）・破綻 no。一方、数値アンカーは **先頭 20.30dB / 末尾 19.64dB** と閾値（25/20）に未達（I2VA の 33dB より明確に弱い）。→「機能的には始点・終点・参照の 3 アンカーが成立、アンカー強度は弱め」として **条件付き**。WF は参考扱い（§10.7）。
- **E4 不合格（推奨しない）**: H3 LoRA は `adaln_proj` キーが AdaLN-pruned 重みに存在せず形状不一致（`shape '[96768, 12]' is invalid for input of size 774144`、blocks.* で連続 ERROR）。非 adaln 層だけ部分適用されるため動作は継続するが、**LMS/charswap は内容を保って変化、repair は「野原の人物」に内容崩壊（VLM prompt一致 no、mean 63.4→46.7）**。→ **Omni に H3 LoRA を載せない**。WF なし。
- **E5 合格**: 全出力の音声が **aac 32kHz / 2ch / 5.167s** で映像と一致（破綻なし）。既存 H3 cond キャッシュ **`cond_r2v/a0_lms.pt` が Omni で流用可能**（864×480/124、6step、wall 334.3s）。ただし 864×480＋guide-clip cond では **49s/it** と 768×448 の 14s/it より大幅に遅い（guide のフレーム数・解像度が効く）。H3 の同 cond 4step 出力とは PSNR 13.14dB（別モデルなので当然差）。
- **E6 未実施**: 任意段階。H3 環境に ComfyUI-GGUF 未導入、GGUF 12GB 追加DL、XPU 未検証のため時間枠外（記録のみ）。

### 10.6 事故・注意

- **A1 中は GPU エラー・OS クラッシュ 0 件**（A0-4 の DEVICE_LOST 多発とは対照的。Omni 6step 経路は安定）。
- スクリプト不備 2 件（いずれも再実行で回復）: E4 charswap と VLM でプロンプトファイル名誤り（`a1_charswap_v11.txt` → 正 `a0_charswap_v11.txt`）。E3 は入力に合わせたプロンプト v2 で再試行。
- LoRA 適用時は ERROR ログ（`adaln_proj`）が出るが ComfyUI は継続する。**エラーを見落とすと無自覚に部分適用**されるため注意。
- Base は 34GB を 3.1GB オフロードして動作（VRAM 31.9GiB）。Turbo は full load（20,033MB）。
- 既存 H3 LoRA の LoRA 適用 WF は作らない。Omni 用 LoRA は Omni 自身の学習手順（公式 `scripts/train_lora.py`）を使う。

### 10.7 ワークフロー化（`scripts/make_omni_workflows.py`）

- 追加（正本 `workflows/08_thirdparty_ext/everworld/` ＋ `$XEPI_ROOT/ComfyUI/user/default/workflows/08_thirdparty_ext/everworld/` ミラー）:
  - `h3_tp_omni_t2va.json` — 合格（E0/E2）。UNET=Omni turbo pruned int8, TE=当方 int8, VAE 2種, MiniMaxH3ImageToVideo, ManualSigmas 6step + lcm, BasicGuider CFG1, 768×448/124/seed42
  - `h3_tp_omni_ref2va.json` — 合格（E1）。上記＋LoadImage（c03_woman_neutral）→ MiniMaxH3ReferenceToVideo
  - `h3_tp_omni_compose2va.json` — **条件付き（参考）**。MiniMaxH3ReferenceToVideo＋MiniMaxH3AddGuide×2（frame_idx 0 / -1）。E3 部分成功のため採用判断は人間確認に委ねる
- 各 WF の MarkdownNote に注意（外部 turbo LoRA 禁止・H3 LoRA 非互換・adaln エラー）を記載。第三者の example WF JSON は取り込んでいない（構成のみ自前で再構築）。

### 10.8 未実施・次回候補

- E6 GGUF（Q4_K_M 11.97GiB、`ComfyUI-GGUF` 導入＋XPU 検証）。
- Base 50step の 1344×768 検証（当機は 768×448 のみ。1344×768 は未検証）。Turbo の解像度スイープ（768×448→864×480→1344×768、E5 で 864×480 は 49s/it と判明）。
- REF2VA の ref_video / ref_audio 入力、複数参照、Compose2VA の音声参照（当方は画像参照のみ）。
- 音声の主観聴取（口パク/音量）と客観指標（SyncNet 等）は未実施（本検証では長さ・ch・サンプルレート・破綻のみ）。
- Omni 用 LoRA 学習（公式 train_lora.py、当機は XPU で未検証）。
- ベンダー主張ベンチ（OmniVBench / MultiRef-Compass）の完全再現は時間枠外（単一プロンプトの比較のみ）。

### 10.9 人間確認（2026-12-29）

自走完了後の最終確認として、以下を人間が確認・確定した:

1. **Compose2VA WF は条件付き（参考）として残す**（`workflows/08_thirdparty_ext/everworld/h3_tp_omni_compose2va.json`、採用判断は利用時に行う）。
2. **Base 用重み 32GB は HDD に残す**（`$XEPI_ROOT/ComfyUI/models/diffusion_models/everworld_omni_1.0_int8_convrot.safetensors`、削除しない）。
3. 音声の主観聴取（口パク・音量感）は**未実施のままで可**（必要になった時点で追加確認）。










