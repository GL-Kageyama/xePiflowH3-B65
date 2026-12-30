# Scripts index

TOP ディレクトリを整理するため、実行スクリプトはすべて `scripts/` に集約しています。
既存の ComfyUI 実行環境・モデル・出力は `$XEPI_ROOT`（通常は HDD の `xepiflow/`）にあり、スクリプトは `REPO_ROOT`（このリポジトリ直下）を基準に `prompts/`・`workflows/`・`bench/`・`custom_nodes/` を参照します。

## 起動・停止・セットアップ

| スクリプト | 用途 |
|---|---|
| `open_h3_comfyui.sh` | HDD マウント確認、ComfyUI (:8189) 起動、ブラウザ起動（デスクトップランチャーから実行） |
| `start_h3.sh` | サーバー単体起動（検証済み環境変数を設定して `restart_local.sh` を実行） |
| `restart_local.sh` | この機体向けの再起動（HDD・XPU・RAM 設定、GPU エラー直後はブロック） |
| `restart.sh` | 上流由来の再起動スクリプト（通常は `restart_local.sh` を使用） |
| `setup.sh` | 環境構築の再現用 |
| `finalize_install.py` | モデルの SHA256 検証とカスタムノード配置 |
| `dl_express.py` / `dl_express.sh` | 表現検証用モデルのダウンロード（`stage1` / `stage2`） |

## 生成（CLI）

| スクリプト | 用途 |
|---|---|
| `gen_h3.sh` | キャッシュ済み条件付けで pi-H3 動画生成（`NAME W H FRAMES SEED`） |
| `run_pih3.py` | pi-H3 2-step（FL2VA）本体 |
| `run_pih3_i2v.py` / `run_pih3_i2v_cached.py` | I2V 生成（通常 / 条件付けキャッシュ） |
| `run_pih3_framed_cached.py` | 先頭・末尾フレーム条件付けのキャッシュ生成 |
| `run_h3_standard.py` | 標準経路（Ref2VA / R2V / Turbo LoRA 等） |
| `run_h3_controlnet.py` | Fun ControlNet Union 2.0（Canny / Depth / Pose / Inpaint） |
| `run_h3_latent_upscale.py` | Latent Upscaler 3D |
| `run_omni.py` | EverWorld-Omni-1.0（T2VA / I2VA / FL2VA / REF2VA / Compose2VA、6step lcm または 50step euler、`COND_CACHE` 流用可） |
| `run_sdpose_extract.py` / `run_sdpose_image_test.py` | SDPose 前処理の検証用（この XPU 環境では不安定） |
| `concat_long_clips.sh` | 生成済みクリップの連結 |

## 条件付けエンコード

| スクリプト | 用途 |
|---|---|
| `encode_cond.py` | テキスト条件付け（`cond/<sha1>.pt`） |
| `encode_i2v_cond.py` | I2V 条件付け（`cond_i2v/`） |
| `encode_r2v_cond.py` | R2V / AddGuide 条件付け（`cond_r2v/`） |

## プロンプト・アセット・ワークフロー生成

| スクリプト | 用途 |
|---|---|
| `make_verify_prompts.py` | 16 ケース検証プロンプト |
| `make_b65_workflows.py` | `00_base` ワークフロー |
| `make_long_workflows.py` | `01_long_duration` ワークフロー |
| `make_expressiveness_workflows.py` | `02_`–`04_` 表現検証ワークフロー |
| `make_anime_assets.py` / `make_anime_prompts.py` / `make_anime_workflows.py` | アニメ演技検証の素材・プロンプト・ワークフロー |
| `make_multichar_prompts.py` / `make_multichar_workflows.py` | 複数人検証のプロンプト・ワークフロー |
| `make_thirdparty_workflows.py` | 第三者拡張検証（A0）の合格分ワークフロー（`08_thirdparty_ext/`） |
| `make_omni_workflows.py` | EverWorld-Omni-1.0 の GUI ワークフロー（`08_thirdparty_ext/everworld/`） |
| `make_a2_prompts.py` | A2 fast-motion 45 ケースのプロンプト/spec/manifest 生成（`prompts/fast_motion/`） |
| `make_pk_workflows.py` | 09 fast-motion short の合格分ワークフロー（`wf: true` を都度生成 → `09_fast_motion_short/h3_pk_<id>.json`＋ミラー） |
| `make_pk_prompts.py` | 09 のデザイン＋36 検証ケースのプロンプト/spec/manifest 生成（`prompts/film_steam/`） |
| `make_rd_prompts.py` | 10 演出深度カタログ 24 ケースのプロンプト/spec/manifest 生成（`prompts/shot_direction/`） |
| `make_rd_workflows.py` | 10 の合格分ワークフロー（`wf: true` を都度生成 → `10_shot_direction/h3_rd_<id>.json`＋ミラー。I2V 継続は対象外） |
| `make_film_steam_assets.py` | 09 のデザイン素材を生成（メイン ComfyUI 8188・Z-Image-Turbo / Qwen-Image 2.1 透過 → `input/film_steam/`） |

## 検証・評価

| スクリプト | 用途 |
|---|---|
| `verify_batch.py` | 16 ケース検証（encode / generate / status） |
| `verify_long.py` | 長尺検証（sweep / motifs / status） |
| `verify_expressiveness.py` | 表現検証 Stage 0–2 |
| `verify_anime.py` | アニメ演技検証 |
| `verify_multichar.py` | 複数人検証（`verify_anime.py` のラッパー） |
| `eval_s0_extra.py` | Stage 0 の追加客観評価 |
| `eval_a2.py` | A2 fast-motion の記述指標＋ストリップ生成（`eval/a2_metrics.json`, `a2_strip_*.png`） |
| `vlm_a2.py` | A2 rubric 採点（Qwen3-VL-8B、単体評価 7 項目） |
| `grade_a2.py` | A2 判定・集計（向き不向きマップ）・WF 代表選定（`--set-wf`） |
| `eval_pk.py` | 09 の記述指標・strips・連続性 PSNR（`eval/pk_metrics.json`, `pk_continuity.json`, `pk_strip_*.png`） |
| `vlm_pk.py` | 09 の rubric 採点（Qwen3-VL-8B、stylemix/camera/parkour/SB/charworld） |
| `grade_pk.py` | 09 の判定・集計・WF 代表選定（`--set-wf`、`eval/pk_judgment.json`） |
| `eval_rd.py` | 10 の記述指標・strips・チェーン連続性 PSNR（`eval/rd_metrics.json`, `rd_continuity.json`, `rd_strip_*.png`） |
| `vlm_rd.py` | 10 の rubric 採点（Qwen3-VL-8B、depth 0–10＋参照アンカー 2 枚） |
| `vlm_rd_pair.py` | 10 の参照とのペア比較（左右 2 回。**位置バイアスで使用不可**＝記録用） |
| `grade_rd.py` | 10 の判定（深度フロア＝アンカー平均−1）・集計・WF 選定（`--set-wf`） |
| `qual.py` | 動画 PSNR 比較 |
| `plot_compare.py` | 生成時間比較グラフ（`docs/assets/pih3_gpu_comparison.png`） |

## 最適化・実験用

`exp.sh`、`gate.sh`、`sweep1.sh` は上流由来の最適化実験用です。通常の生成・検証では使いません。
