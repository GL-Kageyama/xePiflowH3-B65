# 観測モデル台帳（VLM・検出器・埋め込み等）— Intel Arc Pro B65 マシン

最終更新: 2026-12-27  
対象マシン: `/home/kage`（Arc Pro B65 34.2GB VRAM / RAM 64GB（MemTotal 60.5GiB、2026-12-27 に32GBから増設）/ SSD・HDD）  
対象範囲: **観測・検品・評価・前処理用モデル**（VLM、美学評価、画像埋め込み、検出器、キャプション/深度）。画像・動画の**生成モデル**は含まない（→ `~/ComfyUI/RUNBOOK.md`）。

## 1. 早見表（導入済み）

| 用途 | モデル | サイズ | 配置 | 主な利用スクリプト / 状態 |
|---|---|---:|---|---|
| VLM（スクリーニング） | `Qwen3-VL-4B-Instruct` | 8.3GB | `/home/kage/models/Qwen3-VL-4B-Instruct` | `vlm_audit.py`（シート監査）、`vlm_frame_checks.py`（4B screen）。**合否には使わない** |
| VLM（品物の検品） | `Qwen3-VL-8B-Instruct` | 17GB（17.5GB） | `/home/kage/models/Qwen3-VL-8B-Instruct` | `vlm_frame_checks.py --vlm-id ...8B`（原寸1問1答）。2026-12-23本番実行済み |
| VLM（最終演技確認・32B 4bit） | `Qwen3-VL-32B-Instruct` SDNQ uint4-svd-r32 | 20GB（20.59GB） | `/home/kage/models/Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32` | `vlm_frame_checks.py`/`vlm_audit.py`（`sdnq 0.3.1` を `/home/kage/models/sdnq_pkg` に隔離導入）。XPUロード可、1問55〜133秒（eager）のため限定運用 |
| 美学評価VLM | `ArtiMuse-8B`（`Thunderbolt215215/ArtiMuse`） | 15GB（15.9GB / 7.94B BF16） | `/home/kage/models/ArtiMuse-8B` | `artimuse_eval.py`（美学スコア0–100＋8属性講評）。2026-12-23検証済み |
| 画像埋め込み | `openai/clip-vit-base-patch32` | 581MB | `/home/kage/models/clip-vit-base-patch32` | `mech_checks.py`（キャラ同一性） |
| 画像埋め込み | `facebook/dinov2-small` | 85MB | `~/.cache/huggingface/hub/models--facebook--dinov2-small` | `mech_checks.py`（キャラ同一性） |
| 顔検出 | OpenCV YuNet 2023mar（ONNX） | 232KB | `/home/kage/models/detectors/face_detection_yunet_2023mar.onnx` | `mech_checks.py`（顔カウント） |
| 手検出 | MediaPipe HandLandmarker | 7.8MB | `/home/kage/models/detectors/hand_landmarker.task` | `mech_checks.py`（手カウント） |
| 人物検出 | torchvision FasterRCNN MobileNetV3-Large-320 (COCO_V1) | 78MB | `~/.cache/torch/hub/checkpoints/fasterrcnn_mobilenet_v3_large_320_fpn-907ea3f9.pth` | `mech_checks.py`（人物検出・人物領域衣装色） |

## 2. 参考・旧検証用（HFキャッシュに残存）

| モデル | サイズ | 配置 | 備考 |
|---|---:|---|---|
| `HuggingFaceTB/SmolVLM-256M-Instruct` | 494MB | `~/.cache/huggingface/hub/models--HuggingFaceTB--SmolVLM-256M-Instruct` | 旧小型VLM検証 |
| `HuggingFaceTB/SmolVLM-500M-Instruct` | 973MB | `~/.cache/huggingface/hub/models--HuggingFaceTB--SmolVLM-500M-Instruct` | 旧監査用（Qwen3-VL-4Bへ移行、`results/smolvlm500/` に退避） |
| `Salesforce/blip-image-captioning-base` | 1.9GB | `~/.cache/huggingface/hub/models--Salesforce--blip-image-captioning-base` | 旧キャプション検証（現行パイプライン未使用） |
| `LiheYoung/depth-anything-small-hf` | 95MB | `~/.cache/huggingface/hub/models--LiheYoung--depth-anything-small-hf` | 深度推定（現行の3分映画検品では未使用） |
| `openai/clip-vit-base-patch32`（HFキャッシュ断片） | 3.5MB | `~/.cache/huggingface/hub/models--openai--clip-vit-base-patch32` | tokenizer/config のみ。本体は `/home/kage/models/clip-vit-base-patch32` |

## 3. ComfyUI 側の前処理アノテータ（`comfyui_controlnet_aux`）

配置: `~/ComfyUI/custom_nodes/comfyui_controlnet_aux/ckpts/lllyasviel/Annotators/`（計 約487MB）

| ファイル | サイズ | 用途 |
|---|---:|---|
| `body_pose_model.pth` | 209MB | 人物ポーズ推定（OpenPose系） |
| `hand_pose_model.pth` | 147MB | 手ポーズ推定 |
| `facenet.pth` | 154MB | 顔検出/埋め込み（アノテータ内部用） |

その他のアノテータ（Canny/Depth/Lineart 等）は必要時に初回DL。ComfyUI の詳細は `~/ComfyUI/RUNBOOK.md`。

## 4. 32B 4bit（13.6）: 導入済みSDNQと未導入候補

bf16 の 32B（約65GB）は VRAM 34.2GB / RAM 64GB（MemTotal 60.5GiB）にも搭載不可。**4bit量子化（約18〜21GB）が現実的**。H3 ComfyUI 停止状態で実行する。

### 導入済み・検証済み（2026-12-24）
| モデル | サイズ | 配置 | 検証結果 |
|---|---:|---|---|
| SDNQ uint4-svd-r32（Qwen3-VL-32B-Instruct） | 20.59GB | `/home/kage/models/Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32`（`sdnq 0.3.1` は `/home/kage/models/sdnq_pkg`） | XPUロード可（温18.6秒/冷55.6秒）。1問1答は **55.9〜132.5秒/問（中央値83.9秒）**＝eagerフォールバックのため8Bの約25〜45倍遅い。3カット16問の比較で8B一致12/16・4B一致13/16。**最終演技確認の限定運用向け** |

- 詳細記録: `docs/b65/VLM_MODEL_VERIFICATION.md`「Qwen3-VL-32B-Instruct SDNQ uint4」節、比較データ `projects/3min_silent_film/results/qwen32b_sdnq_compare.json`、計画 `projects/3min_silent_film/VIDEO_GENERATION_PLAN.md` 13.6。
- 用途: 選好・採用候補の最終演技確認（1カット代表1〜3フレーム×3〜5問、または8Bで0/3・要確認のカットに限定）。全候補・全フレームには使わない。

### 未導入候補
| 候補 | サイズ | 取得元 | 実行方式 | 状況・注意 |
|---|---:|---|---|---|
| GGUF Q4_K_M＋mmproj-F16 | 19.76GB＋1.20GB | `unsloth/Qwen3-VL-32B-Instruct-GGUF` | llama.cpp / llama-server（Vision mmproj） | 未導入。**llama.cpp・ollama・コンパイラ無し**。プリビルド（Vulkan/SYCL/CPU）の入手可否を要確認 |
| GGUF 小型（参考） | Q3_K_M 15.97GB / IQ4_XS 17.71GB / UD-Q4_K_XL 20.06GB | 同上 | 同上 | 品質・速度の比較候補 |
| bnb-4bit | 約20GB | `unsloth/Qwen3-VL-32B-Instruct-bnb-4bit` | transformers + bitsandbytes | bitsandbytes の XPU 対応が限定的なため優先度低 |
| BF16 32B | 約65GB | `Qwen/Qwen3-VL-32B-Instruct` | transformers | 搭載不可（参考） |

## 5. 実行環境メモ（観測系）

- `~/ComfyUI/.venv`: Python 3.14.4 / torch 2.15.0+xpu / transformers 5.27.1 / timm / peft / opencv 5.1 / mediapipe 1.4.0 / onnxruntime / numpy・Pillow（観測系は主にこちら）
- `$XEPI_ROOT/.venv`: Python 3.12.16 / torch 2.15.0+xpu / triton 3.9.1（H3用。必要なら観測にも使用可）
- **未導入**: `llama.cpp` / `ollama` / `vllm` / `bitsandbytes` / `torchao` / `gcc`・`cmake`・`icpx`（コンパイラ無し）。`sdnq 0.3.1` は `/home/kage/models/sdnq_pkg` に隔離導入済み（GPL-3.0、再配布しない。`vlm_audit.load_vlm()` がSDNQパスで自動import）。
- 運用: 8B級（Qwen3-VL-8B / ArtiMuse-8B / Qwen3-VL-32B 4bit）は **H3 ComfyUI（:8189）を停止**してから実行（アイドル時も約22.8GBをVRAM予約するため）。2モデルを同時に載せない。
- 再取得の例: `~/ComfyUI/.venv/bin/python projects/3min_silent_film/scripts/download_vlm.py <HF repo> <保存先> --workers 8 --chunk-mb 32`
- モデル本体の整理先: 大型VLMは `/home/kage/models/<name>/`、HFキャッシュはそのまま `~/.cache/huggingface/hub/`、検出器は `/home/kage/models/detectors/`。

## 6. 更新ルール

- 観測・検品用のモデルを追加/削除/更新したら、この台帳の表と `docs/b65/VLM_MODEL_VERIFICATION.md`（検証記録）を更新する。
- 生成モデル（FLUX/H3 等）はこの台帳に含めず `~/ComfyUI/RUNBOOK.md` に記載する。
