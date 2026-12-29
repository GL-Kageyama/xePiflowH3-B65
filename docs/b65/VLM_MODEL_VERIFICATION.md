# VLMモデル検証（13.3） — Qwen3-VL 4B / 8B / 32B

最終更新: 2026-12-23  
対象: `projects/3min_silent_film`（VIDEO_GENERATION_PLAN.md 13.3 / 13.4）

## 検品層の構成（2層の検品層・2026-12-23）

| 層 | モデル | 検品内容 | 出力 |
|---|---|---|---|
| **① 品物の検品** | `Qwen3-VL-8B-Instruct`（＋機械検証） | 何が写っているか・正しいか: キャラ同一性、衣装/色、手の持ち主、参照構図、余分な人物、脚本のビート | 原寸1問1答の yes/no（script_fidelity / ref_composition / character_identity / outfit / hand_ownership / extra_character）＋CLIP/DINOv2・構図・衣装色・検出器 |
| **② 美的感覚の検品** | `ArtiMuse-8B` | 絵として美しいか: 美学スコアと専門講評 | 美学スコア0–100＋8属性講評（Composition & Design / Visual Elements & Structure / Technical Execution / Originality & Creativity / Theme & Communication / Emotion & Viewer Response / Overall Gestalt / Comprehensive Evaluation） |
| 補助（スクリーニング） | `Qwen3-VL-4B-Instruct` | 候補の絞り込み | シートVLM（probe_v6）＋フレーム1問1答（screenのみ、合否に使わない） |

- 最終判断は人間ゲート（6フレーム＋参照＋両層の結果）。
- 2つの8Bは同時にVRAMへ載せない（H3停止、順次実行）。
- マシン内の観測モデル一覧（配置・サイズ・32B 4bit候補）: [`OBSERVATION_MODELS_ja.md`](OBSERVATION_MODELS_ja.md)

## 環境

| 項目 | 値 |
|---|---|
| GPU | Intel Arc Pro B65（XPU VRAM 34.2GB） |
| システムRAM | 30GB（空き 24〜26GB）※2026-12-23検証当時。2026-12-27 以降は 64GB（MemTotal 60.5GiB） |
| SSD | 空き 137〜150GB（`/dev/sda4`） |
| Python | `~/ComfyUI/.venv`（Python 3.14 / torch 2.15.0+xpu / transformers 5.27.1） |
| 実行時状態 | H3 ComfyUI（:8189）停止。アイドル時は約22.8GBをVRAM予約するため、7B/8B級はH3停止で検証 |
| 検出器モデル | `~/models/detectors/{face_detection_yunet_2023mar.onnx, hand_landmarker.task}` |
| 埋め込みモデル | CLIP `~/models/clip-vit-base-patch32`（605MB, pytorch_model.bin）、DINOv2 `facebook/dinov2-small`（HFキャッシュ） |

## 取得状況

| モデル | サイズ | ローカルパス | 取得方法 | 状態 |
|---|---:|---|---|---|
| Qwen3-VL-4B-Instruct | 8.3GB | `/home/kage/models/Qwen3-VL-4B-Instruct` | 既存 | 利用可（スクリーニング） |
| Qwen3-VL-8B-Instruct | 17.5GB（4シャード） | `/home/kage/models/Qwen3-VL-8B-Instruct` | `scripts/download_vlm.py`（並列Range、8workers、32MBチャンク） | **取得完了**（2026-12-23、約4.7MiB/sで約70分） |
| Qwen3-VL-32B-Instruct | 66.7GB (bf16) | 未取得 | — | 未取得。bf16はVRAM 34.2GB・RAM 30GBに入らない → 量子化版（GGUF/AWQ/int4等）またはオフロードの検討が必要 |
| ArtiMuse-8B | 15.9GB（7.94B params / BF16・4シャード） | `/home/kage/models/ArtiMuse-8B` | `scripts/download_vlm.py`（並列Range） | **取得完了**（2026-12-23 20:07→21:03、約56分・平均4.5MiB/s） |
| Qwen3-VL-32B-Instruct SDNQ uint4-svd-r32 | 20.59GB（5シャード） | `/home/kage/models/Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32` | `scripts/download_vlm.py`＋`sdnq` 0.3.1（`/home/kage/models/sdnq_pkg`） | **取得・XPU検証済み**（2026-12-24、約8MiB/s・約60分） |
| Qwen2.5-VL-7B / 32B | 同サイズ級 | 未取得 | — | 未取得（比較候補） |

## 実測（2026-12-23）

| モデル | ロード | 1回の推論 | 実測条件 | 実用可否 |
|---|---|---|---|---|
| Qwen3-VL-4B-Instruct | XPU、数十秒 | シート監査（2画像・長文・最大900tok）: 約13秒/本 | `vlm_audit.py` `probe_v6`（84本） | 可。**スクリーニング専用**（全項目5の甘い判定を確認） |
| Qwen3-VL-4B-Instruct | XPU | 1問1答（3フレーム×最大10問）: 平均79.5秒/候補、1問約2.7秒 | `vlm_frame_checks.py` `frame_q_v2`、選好28本・822問で2227.3秒 | 可。件数が多いのでキャッシュ必須 |
| Qwen3-VL-8B-Instruct | XPU、約60〜80秒（bf16 17.5GB、H3停止、RAM RSS約4GB） | 1問1答: 1.8〜3.6秒/問（初回7.2秒） | **選好28本×3フレーム822問を2097.9秒（平均74.9秒/本）**、`S12-C3__s02` 30問125.1秒 | **可**。品物の検品層（4Bより詳細な所見） |
| Qwen3-VL-32B-Instruct | 未検証 | — | — | bf16は非搭載。量子化版の取得・検証待ち |
| ArtiMuse-8B（InternVL3-8B系・美学評価） | XPU、約5秒（4.6〜5.0秒） | 美学スコア: 0.2秒/フレーム（初回1.7秒）／8属性講評: 約5秒/属性（max_new_tokens=200） | `scripts/artimuse_eval.py`、選好28本×3フレーム84枚を25秒で採点 | **可**（第5層「審美・絵画品質」の参考指標） |
| Qwen3-VL-32B-Instruct SDNQ uint4 | XPU、18.6秒（温）/ 55.6秒（冷） | 1問1答: **56〜133秒/問、中央値83.9秒**（eager、max_new_tokens=160） | `vlm_frame_checks.py`/`vlm_audit.py`（sdnq自動import）、3カット16問=1437.8秒 | **可（限定運用）**。最終演技確認用。全候補875問は非現実的 |

### 8Bスモークの比較（`S12-C3__s02`）

- 4B・8Bとも「手が大人サイズ」「少女が赤ワンピース＋赤リボン」を検出。
- 8Bは追加で「少年が茶髪・緑Tシャツ・青ショートパンツ」「ドラゴンが青/黄」を指摘。
- 8Bでも `character_identity:dragon`=no と `outfit:dragon`=yes が併存（1問1答の自己矛盾）。
  **合議・複数質問の整合・人間目視は依然必須**。
- 出力: `results/vlm_model_verification_8b_smoke.json`、キャッシュ: `results/frame_audit_cache/`（model_key=`Qwen3-VL-8B-Instruct`）。

### 8B本番（選好28本×3フレーム=822問、`results/ref_variants_frame_vlm_8b.json`）

- 実行: **2097.9秒**（平均74.9秒/候補、1問1.8〜3.6秒、S12-C3はスモーク30問を再利用）。`model_role=final_review_candidate`。
- フラグ候補数（28候補中）: `ref_composition` 22、`script_fidelity` 21、`character_identity:girl` 21、`character_identity:boy` 16、`outfit:girl` 15、`outfit:boy` 13、`character_identity:whale` 12、`outfit:whale` 11、`outfit:dragon` 6、`character_identity:dragon` 4、`hand_ownership` 2（S12-C1・S12-C3）、`extra_character` 0。
- 質問別 no 数: script 55/84、refcomp 60/84、girl identity 63/81、boy identity 37/72、whale identity 30/69、dragon identity 11/54、girl outfit 42/81、boy outfit 33/72、whale outfit 27/69、dragon outfit 14/54、hand 6/18、extra 0/84。
- **4Bとの一致率: 85.9%（706/822問）**。差分: outfitは「4B no / 8B yes」34問（8Bが寛容）、identityは両方向23問ずつ、scriptは8Bのみno 8問・4Bのみno 6問、refcompは8Bのみno 4問・4Bのみno 2問、handは4Bのみno 3問。
- 全フレーム no（0/3）の主な指摘: S12-C1（大人の手・赤いオーバーオール／白シャツ）、S12-C3（大人の手・赤いワンピース・緑Tシャツ）、S6-C2（少女がオレンジ髪＋ピンクのワンピース）、S1-C1（クジラが水たまりから跳ねていない）など。S12-C2は `ref_composition` のみ。
- 品物検品のattentionはこの8B結果＋機械検証で算出（4Bは `screen_vlm` として併記のみ）。

## 運用上の注意

- H3 ComfyUIはアイドル時も約22.8GBをVRAM予約する。8B（17.5GB）は同時搭載できないため、
  8B検証中はH3を停止する（4BもH3停止を推奨）。
- 4Bのpassを最終承認に使わない。4Bは候補絞り込み・スクリーニングに限定し、
  最終は7B/8B級以上＋複数モデル合議＋人間のコンタクトシート確認。
- 8B本番実行のコマンド例:
  `~/ComfyUI/.venv/bin/python scripts/vlm_frame_checks.py --manifest results/ref_variants_manifest.json --stage ref_variants --frames 3 --selected-from results/ref_variants_selection.json --vlm-id /home/kage/models/Qwen3-VL-8B-Instruct --out results/ref_variants_frame_vlm_8b.json`
  （822問×約2.5秒 ≒ 35〜40分。4Bキャッシュとは別キーで保存される）
- 32Bはまず量子化版（例: GGUF Q4）の取得可否・XPU推論可否を検証してから判断する。

## Qwen3-VL-32B-Instruct SDNQ uint4（13.6 最終演技確認・2026-12-24 検証）

### モデル・実行環境
- `Disty0/Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32`（Qwen3-VL-32B-Instruct の uint4＋SVD rank32 量子化、weights Apache-2.0、safetensors 5シャード計 **20.59GB**）。配置 `/home/kage/models/Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32`。
- ランタイム: `sdnq 0.3.1`（GPL-3.0、**再配布しない**）を `/home/kage/models/sdnq_pkg` に隔離インストール（ComfyUI venvは未変更）。`vlm_audit.load_vlm()` がモデルパスに `sdnq` を含む場合に自動でimportする。
- transformers 5.27.1 / torch 2.15.0+xpu / `~/ComfyUI/.venv`、H3 ComfyUI停止、xpu:0。
- コンパイラ（gcc等）未導入のため SDNQ は **Torch Compile/Triton不可 → PyTorch Eagerフォールバック**（OpenVINOも未導入）。このため低速。
- ロード: **55.6秒（初回）／18.6秒（2回目・ページキャッシュ温）**。VRAMは34.2GB内（4bit weights 20GB級＋KV/activation）、RAMはシステム全体で約7GB使用。

### 推論速度（1問1答、max_new_tokens=160）
- 16問: **最小55.9秒 / 中央値83.9秒 / 平均88.7秒 / 最大132.5秒**。
- 8B（1.8〜3.6秒/問）の **約25〜45倍遅い**。全822問を流すと約20時間 → **全候補・全フレームには使わない**。

### 8Bとの比較（同一フレーム・同一質問16問：S12-C3__s02 / S6-C2__s01 / S1-C1__s01 の frame0）
- 一致率: **8Bと12/16（75%）、4Bと13/16（81%）**。総時間1437.8秒（ロード込み）。
- 差異4件:
  - `S12-C3 script_fidelity`: 32B=yes / 8B=no / 4B=no（「手のひらのしずく＋水たまり＋3者」のビートとして可と判定）
  - `S6-C2 script_fidelity`: 32B=yes / 8B=no / 4B=yes（ドラゴンがクジラの上、少女少年が下を走る→ビート成立と判定）
  - `S6-C2 character_identity:whale`: 32B=no / 8B=yes / 4B=no（暗い青＋白で淡い虹色・尾ひれが無いと指摘）
  - `S1-C1 script_fidelity`: 32B=yes / 8B=no / 4B=no（水たまりからクジラが跳ね水しぶき、のビートを可と判定）
- 傾向: 32Bは**「脚本ビート（誰がどこで何を）」と「属性（衣装色・淡い虹色・大人の手）」を分けて判定**し、演技確認系の質問では8Bより寛容に出やすい。属性の厳しさは質問により8Bと逆転（S6-C2 whaleは32Bがno、8Bがyes）。4bit化による明白な破綻は今回の16問では見られず、回答は具体的で整合的。
- 結論: **最終生成の演技確認用として限定運用で実用可**。1カットあたり代表1〜3フレーム×3〜5問（`script_fidelity` 中心＋`hand_ownership`/`character_identity`/`extra_character`）を、8Bで0/3・要確認のカットや重要カット（S1-C1 / S6-C2 / S8-C2 / S12-C1 / S12-C3 など）に限定する。目安: 3〜5問で約4〜8分/フレーム。
- 高速化の余地（未検証）: gcc等の導入で torch.compile/Triton（SDNQのXPUカーネル）が使える可能性、画像リサイズによるprefill短縮。
- 出力: `results/qwen32b_sdnq_compare.json`、比較スクリプト `projects/3min_silent_film/scripts/qwen32b_sdnq_compare.py`、キャッシュ `results/frame_audit_cache/`（model_key=`Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32`）。

## ArtiMuse-8B（13.4 審美・絵画品質／2026-12-23 検証）

### モデル概要
- リポジトリ: `Thunderbolt215215/ArtiMuse`（CVPR 2026、Apache-2.0、非gated）。ベース `OpenGVLab/InternVL3-8B`（LLM=Qwen2系 hidden 3584/28層、Vision=InternViT 448px）。
- パラメータ: **7,944,373,760（BF16）**、safetensors 4シャード計 15.89GB。
- 出力: ①**美学スコア 0–100**（101美学トークン `aa`〜`ey` の最終位置logitsをsoftmaxし0..100で重み付き期待値）②**8属性講評**（Composition & Design / Visual Elements & Structure / Technical Execution / Originality & Creativity / Theme & Communication / Emotion & Viewer Response / Overall Gestalt / Comprehensive Evaluation）。
- バリアント: `ArtiMuse`（汎用）、`_AVA` / `_PARA` / `_TAD66K` / `_FLICKR-AES`。本検証は汎用 `ArtiMuse`。

### transformers 5 互換（重要）
- 公式evalコード（GitHub `master`）は `transformers==4.37.2` 固定で、GitHub版 `modeling_artimuse.py` に `score()`/`chat()` がある。HFリポジトリのカスタムコードは `chat()`/`batch_chat()` のみで `score()` は無い。
- 事前確認: 現在の `transformers==5.27.1` で HF版の `AutoConfig` と `InternVLChatModel` クラスimportは成功。トークナイザ語彙（151,674）に `aa`〜`ey` が単一トークンとして存在し、公式 `aes_tokens.py` の101トークン列と完全一致（IDは一意、例 `aa`=5305）。
- 実ロードでは transformers 5 で `InternVLChatModel` に `all_tied_weights_keys` 属性が無いエラーで停止。`scripts/artimuse_eval.py` に**クラス限定の互換シム**（`all_tied_weights_keys` のgetter/setterを追加）を入れ、`get_class_from_dynamic_module` でクラス取得して `from_pretrained(dtype=bfloat16, low_cpu_mem_usage=True, use_flash_attn=False)` することで解決。
- 旧venv（Python 3.12 + transformers 4.37.2）は不要だった。flash-attn未導入のため eager attention で動作。

### 実測（2026-12-23、H3停止、`~/ComfyUI/.venv` Python 3.14 / torch 2.15.0+xpu）
- ロード: **4.6〜5.0秒**（SSDからbf16 15.9GB）。device `xpu:0`。パラメータ数・dtype・重み統計を確認（param count 7,944,373,760、bf16、lm_head norm 275.6）。
- 美学スコア: 選好28本×3フレーム=**84枚を合計24.9秒**（ロード込み、定常 **約0.2秒/フレーム**、初回のみ1.7秒）。
- 属性講評: `max_new_tokens=200` で **約4.9〜5.7秒/属性**（3カット×3属性=54.0秒、スコアはキャッシュ）。`--max-new-tokens` を絞らないと長文生成で時間が伸びる。
- 前処理: 公式 `eval_image.py` と同じ単一448×448リサイズを既定に採用（864×480→448×448の縮小・縦横比変更あり）。白パディングでアスペクト保持する `--preprocess pad` も比較: 3カットで差は +0.2〜+1.6点（S4-C1 37.8→38.0、S12-C1 59.4→61.0、S6-C1 59.8→60.1）。

### 選好28本のスコア（`results/ref_variants_artimuse.json`）
- 84フレーム: **min 33.09 / median 49.77 / max 61.95**。
- 低いカット（平均）: S4-C1 37.8、S1-C1 38.2、S3-C2 38.5、S3-C1 40.2、S9-C1 41.2、S10-C3 41.3。
- 高いカット（平均）: S6-C1 59.8、S12-C1 59.4、S10-C1 56.8、S11-C2 56.0、S9-C2 54.7、S8-C1 53.8。
- 属性講評サンプル（`results/ref_variants_artimuse_attrs_sample.json`）: S1-C1（38.2）は「AI生成特有の不自然なテクスチャ・不整合な光」を指摘、S6-C1（59.8）は「調和のとれた構図・色彩」と評価、S12-C2（51.8）は「物語性とキャラクターの相互作用」を評価。スコア順と講評の傾向は整合。

### 位置づけ・制限
- **多層検品の第5層「審美・絵画品質」**。キャラ同一性・衣装・手・脚本忠実度の判定は Qwen3-VL（4B/8B）＋機械検証が担当し、ArtiMuseは代替しない。
- スコア0–100は汎用美学モデルの学習データ基準。本作での絶対値の意味は限定的なので**候補間・カット間の相対比較**と人間ゲートの補助に使う（自動合否には使わない）。
- 出力: `results/ref_variants_artimuse.json`、`results/ref_variants_artimuse_attrs_sample.json`、`results/ref_variants_artimuse_pad_sample.json`、キャッシュ `results/artimuse_cache/`。統合レポート `qa/MULTILAYER_REVIEW.md` に「審美ArtiMuse」列を追加。
- 実行コマンド例:
  `~/ComfyUI/.venv/bin/python scripts/artimuse_eval.py --model /home/kage/models/ArtiMuse-8B --manifest results/ref_variants_manifest.json --stage ref_variants --selected-from results/ref_variants_selection.json --frames 3 --out results/ref_variants_artimuse.json`
- 注意: H3 ComfyUIはアイドル時も約22.8GBをVRAM予約するため、ArtiMuse-8B実行時はH3を停止する。
