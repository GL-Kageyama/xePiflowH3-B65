# 多層検品（13.2）実装・実測メモ — 3min_silent_film

最終更新: 2026-12-23  
対象: `projects/3min_silent_film`（VIDEO_GENERATION_PLAN.md 第13節）

## 0. 検品層の構成（2層の検品層）

| 層 | モデル | 検品内容 |
|---|---|---|
| **① 品物の検品** | `Qwen3-VL-8B-Instruct`（＋機械検証） | キャラ同一性、衣装/色、手の持ち主、参照構図、余分な人物、脚本のビート（原寸1問1答） |
| **② 美的感覚の検品** | `ArtiMuse-8B` | 美学スコア0–100、8属性講評（構図・要素・技術・独創性・主題・感情・全体・総合） |
| 補助（スクリーニング） | `Qwen3-VL-4B-Instruct` | シートVLM（probe_v6）＋フレーム1問1答（合否には使わない） |

- 最終判断は人間ゲート（6フレーム＋参照＋両層の結果）。2つの8Bは同時にVRAMへ載せず、H3停止状態で順次実行する。

## 1. 目的

Stage 1 のシートVLM（Qwen3-VL-4B-Instruct に3〜4フレームのシートを一括で見せる方式）は
`ref_variants` 84候補を **84/84 pass・大半が全項目5** と判定しており、人物の衣装違い・
手の持ち主・参照構図との不一致を見落としていた。13.2 では次を追加し、4B単体に依存しない
多層検品に切り替えた。

1. カットごとの脚本チェックリスト JSON
2. 原寸フレーム1枚・1質問1項目の VLM yes/no スクリーニング（キャッシュ付き）
3. 機械検証（CLIP/DINOv2 類似度、構図類似、人物領域の衣装色、検出器人数）
4. 4層（Tier0 / シートVLM / フレームVLM / 機械検証）の統合レポートと人間ゲート用シート

> 4B はスクリーニング専用。最終承認は 7B/8B クラス以上・複数モデル合議・人間目視で行う。
> `attention` は自動不合格ではなく、人間が確認するための信号。

## 2. 追加スクリプト

| スクリプト | 役割 | 主な出力 |
|---|---|---|
| `scripts/build_script_checklists.py` | SHOT_LIST / PROBE_DESC / SCENES からカット別チェックリストを生成 | `results/script_checklists/<Cut>.json`（28）＋`index.json` |
| `scripts/vlm_frame_checks.py` | 原寸フレーム×1質問1項目の yes/no VLM（4B/8B/32B 切替可） | `results/<stage>_frame_vlm.json`、`results/frame_audit_cache/` |
| `scripts/mech_checks.py` | 埋め込み・構図・衣装色・検出器の機械検証 | `results/<stage>_mech_checks.json`、`results/embedding_cache/` |
| `scripts/multi_layer_report.py` | 4層統合＋attention 集計 | `results/<stage>_multilayer.json`、`qa/MULTILAYER_REVIEW.md` |
| `scripts/make_human_review_sheets.py` | 6フレーム＋参照＋フラグの1枚シート（人間ゲート用） | `$XEPI_ROOT/verify_film/stages/<stage>/human_review/<candidate>.jpg` |
| `scripts/artimuse_eval.py` | 第5層: ArtiMuse-8B 美学スコア(0–100)＋8属性講評（13.4） | `results/<stage>_artimuse.json`、`results/artimuse_cache/` |

`vlm_audit.load_vlm(model_id=None)` にモデル差し替え引数を追加（既存呼び出しは互換）。

### 2.1 フレームVLMの質問（1問1項目）

- `script_fidelity`: 脚本の1ビートが読めるか
- `ref_composition`: cut ref（Image 2）と主構図が合うか（緩い再解釈は許容）
- `character_identity:<char>`: キャラ正本（Image 2）と造形・色が一致し、画面に居るか（クジラは尾・ひれ・目の一部でも可、遠景可）
- `outfit:<char>`: 正本衣装/外観か（少女=黄色ワンピース＋黄色リボン、少年=青T＋ベージュ短パン、ドラゴン=青緑＋淡青の翼、クジラ=淡い虹色の水彩）
- `hand_ownership`: 手の持ち主・子どもの手か・余分な手がないか（手が主役の6カットのみ）
- `extra_character`: 許可4キャラ以外・余分な人物・背景人物がいないか（yes=余分あり）

キャッシュキー: `sha256(frame) + sha256(参照画像群) + qid + sha256(質問文) + model_key + RUBRIC`。
`RUBRIC=frame_q_v2`。質問文を変えると自動で無効化される。

### 2.2 機械検証の内容

- **キャラクター同一性**: CLIP (`openai/clip-vit-base-patch32`) と DINOv2 (`facebook/dinov2-small`) の
  画像埋め込みを、キャラ正本4枚（`assets/characters/`）と cosine 比較。期待キャラごとに max/mean/最良フレーム/最寄り他キャラと margin を記録。
- **構図類似**: cut ref との 9×5 輝度レイアウト相関、HSV ヒストグラム交差、Sobel エッジ相関、埋め込み cosine。
- **衣装色**: 全画面と人物検出ボックス内の黄色（H18–40°/S≥0.22/V≥0.50）/青色（H185–245°/S≥0.20/V≥0.18）画素率。
- **検出器**: 人物=torchvision FasterRCNN MobileNetV3 320（COCO_V1）、顔=OpenCV YuNet（`~/models/detectors/face_detection_yunet_2023mar.onnx`）、手=MediaPipe HandLandmarker（`~/models/detectors/hand_landmarker.task`）。水彩画風のため検出は弱く、**過剰検出のみフラグ**。

### 2.3 attention フラグ（実データで校正済み・2026-12-23）

- `identity_low`: CLIP<0.56 または DINO<0.12。margin はほぼ全候補で負になったためフラグから外し生メトリクスのみ。
- `composition_low`: layout_corr<0.0、または layout<0.10 かつ color_hist_sim<0.55。
- `yellow_low_person_region` / `blue_low_person_region`: 人物ボックスがある場合、少女=黄<0.05、少年=青<0.03。ボックスなしは全画面値（黄<0.004 / 青<0.02）。
- `person_count_high`: 期待人物数+1 を超える。`person_count_zero` は水彩の検出限界のためフラグにしない。

## 3. 実測（2026-12-23, `ref_variants` 86候補: 84本＋追加シード2本）

### 3.1 機械検証（3フレーム/候補、258フレーム）

- 結果: **86/86 ok**、フラグあり **15候補**（`composition_low` 8、`identity_low` 5、`blue_low_person_region` 2）。
  - 例: `S5-C1` 全3候補 composition_low（layout≈-0.47）、`S12-C3` 全4候補 dragon identity_low（CLIP 0.541〜0.556）、
    `S6-C2__s01` girl identity_low（DINO 0.070）、`S8-C2__s03`・`S9-C2__s01` blue_low_person_region（0.020前後）
- 人物ボックスは 86候補中 55候補で取得。少女登場カットの人物領域黄色率は中央値 0.194（非少女カット 0.012）、
  少年登場カットの青色率中央値 0.189。全画面値より識別力が高い。
- 検出器の弱さ（参考）: person max 分布 {0:31, 1:28, 2:24, 3:3}、face {0:45, 1:22, 2:19}、hand {0:70, 1:14, 2:2}。
  水彩の子どもはしばしば未検出になるため、人数は「過剰検出のみ」を信号にした。
- 埋め込み cosine 範囲: CLIP 0.541〜0.784、DINO 0.070〜0.610（DINO は遠景の小さな子どもで低い）。
- 実行時間: 初回 468.6s（モデルDL込み）、2回目 410.4s。埋め込みキャッシュ（`results/embedding_cache/`）で再実行は高速。

### 3.2 フレームVLM 4B（スクリーニング・参考）: Qwen3-VL-4B-Instruct（選好28本、3フレーム/本、計822問）

- 実行: **2227.3秒**（平均 79.5秒/候補、1問あたり約2.7秒）。キャッシュ822件。
- フラグ候補数（28候補中）: `ref_composition` 22、`script_fidelity` 21、`character_identity:girl` 20、
  `outfit:whale` 17、`character_identity:whale` 14、`outfit:girl` 13、`outfit:boy` 12、`character_identity:boy` 11、
  `outfit:dragon` 10、`character_identity:dragon` 7、`hand_ownership` 3、**`extra_character` 0**。
- 質問別の no 数: script 53/84、refcomp 58/84、girl identity 54/81、whale identity 39/69、boy identity 33/72、
  dragon identity 15/54、girl outfit 37/81、whale outfit 46/69、boy outfit 32/72、dragon outfit 22/54、
  hand 9/18、extra 0/84。
- yes 回数は二峰性（例: girl identity 0/3が16本・3/3が7本、girl outfit 0/3が11本・3/3が14本、hand 0/3が3本・3/3が3本）。
  部分一致（1〜2/3）は曖昧なので、`multi_layer_report` は `qid(yes/3)` 形式で表示する。
- 主な所見（シートVLM 4B では pass だった問題を検出）:
  - `S3-C2__s01`・`S12-C1__s01`・`S12-C3__s02`: 手が大人サイズ（hand_ownership 全フレーム no）
  - `S12-C3__s02`: 少女が赤いワンピース＋赤リボン、少年が緑Tシャツ＋青ショートパンツ（正本は黄/青）
  - `S1-C1__s01`: クジラが青紫＋虹アーチで、淡い虹色の水彩ウォッシュではない
  - `S1-C2__s01` など: cut ref の構図と横顔/地平線が不一致
- 注意: 4Bは strict な問い方のため、選好28本すべてに何らかのフラグが立つ（**28/28 attention**）。
  これは最終不合格ではない。**4Bはスクリーニング専用**とし、品物検品の本番は下記の Qwen3-VL-8B が担う。

### 3.3 統合レポート・人間ゲートシート

- `results/ref_variants_multilayer.json`: 86候補、attention 36候補（選好28本は全件 attention）。**attention は品物検品層（Qwen3-VL-8Bフレーム検品＋機械検証）＋シート/Tier0の信号**から算出。4Bフレーム検品は `screen_vlm` として併記（attention外）、ArtiMuseは参考列（attention外）。
- `qa/MULTILAYER_REVIEW.md`: 「2層の検品層」の説明、選好候補一覧（品物:script/refcomp/identity/outfit/hand/extra、美的ArtiMuse、機械検証flags、4Bscreen、attention）＋attention詳細。
- `$XEPI_ROOT/verify_film/stages/ref_variants/human_review/<candidate>.jpg`: 選好28本分。
  1枚に 6フレーム（0.05/0.20/0.38/0.55/0.75/0.93）＋cut ref＋シートVLM/ArtiMuse/attention を表示。
- `results/ref_variants_human_review_sheets.json`。

### 3.4 8Bスモーク（13.3 の先行実測）

- `Qwen3-VL-8B-Instruct` を XPU にロード成功（H3停止状態、bf16 17.5GB）。
- `S12-C3__s02` 3フレーム×10問=30問を **125.1秒**（1問 1.8〜3.6秒、初回のみ7.2秒）。
- 4B と同じ所見（赤ワンピース・大人の手）に加え、少年の茶髪/緑T/青ショートパンツ、ドラゴンの青/黄を指摘。
  一方で同一モデル内で `character_identity:dragon`=no と `outfit:dragon`=yes が併存するなど、
  1問1答でも自己矛盾が残るため、**合議・複数質問の整合・人間目視は依然必須**。
- 出力: `results/vlm_model_verification_8b_smoke.json`。詳細は `docs/b65/VLM_MODEL_VERIFICATION.md`。

### 3.5 美的感覚の検品層: ArtiMuse-8B（13.4、2026-12-23）

- モデル: `Thunderbolt215215/ArtiMuse`（Apache-2.0、7.94B BF16 15.9GB、InternVL3-8Bベース）。`/home/kage/models/ArtiMuse-8B` に取得。HFカスタムコードを transformers 5.27.1 で動かすため `scripts/artimuse_eval.py` にクラス限定の互換シム（`all_tied_weights_keys`）を実装。
- 実測（H3停止、XPU）: ロード4.6〜5.0秒。美学スコアは**84枚を24.9秒**（定常0.2秒/フレーム、初回1.7秒）。8属性講評は `max_new_tokens=200` で約5秒/属性。
- 選好28本×3フレームのスコア: **min 33.09 / median 49.77 / max 61.95**（平均が低い: S4-C1 37.8、S1-C1 38.2、S3-C2 38.5／高い: S6-C1 59.8、S12-C1 59.4、S10-C1 56.8）。属性講評はスコア傾向と整合（S1-C1はAI生成アーティファクト指摘、S6-C1は高評価）。
- 前処理は公式準拠の448単一リサイズを既定、`--preprocess pad`（アスペクト保持）も選択可（3カット比較で差+0.2〜+1.6点）。
- `multi_layer_report.py` に「審美ArtiMuse」列（平均・最大）を追加。**attentionには入れず自動合否に使わない**（人間ゲートの参考指標）。`qa/MULTILAYER_REVIEW.md` と人間ゲートシートのヘッダーに表示。
- 出力: `results/ref_variants_artimuse.json`、`results/ref_variants_artimuse_attrs_sample.json`、`results/ref_variants_artimuse_pad_sample.json`。詳細 `docs/b65/VLM_MODEL_VERIFICATION.md` の ArtiMuse-8B 節。

### 3.6 品物の検品層 本番: Qwen3-VL-8B-Instruct（選好28本、3フレーム/本、計822問）

- 実行: **2097.9秒**（平均74.9秒/候補、1問1.8〜3.6秒、S12-C3はスモーク30問をキャッシュ再利用）。キャッシュ追加792件（合計852件の4B/8Bキャッシュ）。
- フラグ候補数（28候補中）: `ref_composition` 22、`script_fidelity` 21、`character_identity:girl` 21、
  `character_identity:boy` 16、`outfit:girl` 15、`outfit:boy` 13、`character_identity:whale` 12、`outfit:whale` 11、
  `outfit:dragon` 6、`character_identity:dragon` 4、`hand_ownership` 2（**S12-C1**・**S12-C3**）、**`extra_character` 0**。
- 質問別 no 数: script 55/84、refcomp 60/84、girl identity 63/81、boy identity 37/72、whale identity 30/69、
  dragon identity 11/54、girl outfit 42/81、boy outfit 33/72、whale outfit 27/69、dragon outfit 14/54、hand 6/18、extra 0/84。
- 全フレーム no（0/3、確度の高い指摘）: `hand_ownership` 2カット（S12-C1: 大人サイズの手・赤いオーバーオール／白シャツ、S12-C3: 大人の手）、
  `character_identity:girl` 21カット、`outfit:girl` 13カット、`character_identity:whale` 9カット、`outfit:boy` 9カット、
  `outfit:whale` 7カット、`character_identity:boy` 10カット、`outfit:dragon` 3カット、`character_identity:dragon` 3カット。
- 4Bフレーム検品との一致率: **85.9%（706/822問）**。主な差分: outfitで4Bがno/8Bがyes 34問（8Bの方が衣装に寛容）、
  identityは両方向23問ずつ、scriptは8Bのみno 8問・4Bのみno 6問、refcompは8Bのみno 4問・4Bのみno 2問。
- 主な所見: S12-C3の赤ワンピース・緑Tシャツ・大人の手、S12-C1の大人の手と赤いオーバーオール、S6-C2の少女がオレンジ髪＋ピンクのワンピース、
  S1-C1のクジラが水たまりから跳ねていない等（4Bの所見と一致するものが多い）。S12-C2は `ref_composition` のみで他はpass。
- 出力: `results/ref_variants_frame_vlm_8b.json`。詳細 `docs/b65/VLM_MODEL_VERIFICATION.md`。

### 3.7 32B 4bit（SDNQ uint4）最終演技確認（13.6、2026-12-24）

- モデル: `Disty0/Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32`（20.59GB）を `/home/kage/models/Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32` に取得、`sdnq 0.3.1` を `/home/kage/models/sdnq_pkg` に隔離導入（GPL-3.0、再配布しない）。`vlm_audit.load_vlm()` がSDNQパスで自動import。
- 実測（H3停止、XPU、eagerフォールバック）: ロード **18.6秒（温）/55.6秒（冷）**。1問1答 **55.9〜132.5秒/問（中央値83.9秒・平均88.7秒）**。8Bの約25〜45倍遅いため、**全候補・全フレームには使わない**。
- 8B比較（S12-C3__s02 / S6-C2__s01 / S1-C1__s01 のframe0、同一16問）: **8B一致12/16（75%）・4B一致13/16（81%）**。差異は script_fidelity 3件（32B=yes/8B=no）、whale identity 1件（32B=no/8B=yes）。32Bは「脚本ビート」と「属性（衣装色・淡い虹色・手）」を分けて判定する傾向。4bit化の明白な破綻は見られず。
- 運用: 最終生成の演技確認用に限定（1カット代表1〜3フレーム×3〜5問、または8Bで0/3・要確認のカット）。3〜5問で約4〜8分/フレーム。比較データ `results/qwen32b_sdnq_compare.json`、スクリプト `scripts/qwen32b_sdnq_compare.py`。

### 3.8 Stage 1 修正・再生成ループ検品（v2/v3、2026-12-24）

- Stage 1 範囲で2ループ実施（採用可否は保留）: Loop1=v2（6カットにキャラ正本参照＋衣装/手/クジラ/ビート明示）、Loop2=v3（残課題4カット再調整）。検品は Qwen3-VL-8B（3フレーム）＋機械検証＋ArtiMuse-8B。
- 同一シードの8Bフラグ: Loop1 **33→12**（ref_composition除く29→6、改善5/6）、Loop2 **20→17**（ref除く12→9、改善4・同等3・退行1）。
- 改善: S12-C1（手・少女・衣装・脚本pass）、S12-C3（衣装・script/identity pass、手は残）、S6-C2（衣装・クジラ・script pass、少女の髪型残）、S6-C1（ドラゴン翼解消）、S1-C2（whale pass）。残: S12-C3の手、S6-C2の少女の髪型、S1-C1のクジラ色/雲。
- Loop3=v4（残課題3カット: STYLE固定文除去・正本c01の頭部/手クロップ参照・whale主参照化）: 8Bフラグは15→16（改善0・同等5・退行1）で頭打ち。ArtiMuseはS6-C2 45.2→48.1、S1-C1 39.2→40.5に改善。S12-C3の手は未解消。**自動ループは停止**し人間確認へ。
- 詳細 `qa/REF_VARIANTS_LOOP1_REVIEW.md`、集計 `results/ref_variants_stage1_loop_report.json`、比較シート `$XEPI_ROOT/verify_film/stages/ref_variants_loop/compare/<Cut>_v1_v2_v3.jpg`（6枚）・`..._v4.jpg`（3枚）。

### 3.9 検品方法の確立とS12-C3の文脈校正（13.7、2026-12-24）

- 標準手順を `docs/verification/07_3min_silent_film/INSPECTION_METHOD_ja.md` に文書化。チェックリストを **v2** に更新し、`role_binding`（前景の手/腕が同じキャラ本人のものか）と `duplicate_character`（同キャラの重複）を追加（S12-C3/S12-C1/S8-C2/S2-C1/S3-C2/S10-C2）。
- S12-C3の校正（`results/ref_variants_relation_check_S12-C3.json`）: v1は `role_binding=no`（赤ドレス）。v2/v3/v4は `role_binding=yes`・`duplicate_character=no` だが `hand_ownership=no` で**質問間矛盾** → 自動passにせず仲裁/人間確認。
- ユーザー指摘「奥にもうひとり女の子が写っている」は8Bの `duplicate_character=no` では拾えない構図・映像文法の問題 → 人間ゲートに「同じ人物に見えるか」を必須化し、生成は over-the-shoulder／腕の接続を明示する構図へ。
- **ネガティブプロンプトは現行H3 R2V経路で入力不可**（positiveのみ・CFGなし・蒸留4step）。関係性制御はポジティブな関係記述・構図・参照クロップ・I2V/インペイントで行う。
- `multi_layer_report.py` に `vlm_consistency`（質問間矛盾）を追加。
- **Loop4（v5、S12-C3）で文脈問題が解消**: over-the-shoulder構図＋同一人物の黄色袖の腕接続＋小さな子どもの手を明示し、同一シード5→3（ref除く3→1、改善2）。**v5s01は hand_ownership 3/3・role_binding 3/3・duplicate_character 0/3 clean・script/identity/outfit pass（残りref_compositionのみ）**、ArtiMuse 48.24→52.21。`vlm_frame_checks.py` の既定質問に role_binding/duplicate_character を追加。詳細 `qa/REF_VARIANTS_LOOP1_REVIEW.md` §2.7。

## 4. 実行コマンド

```bash
cd ~/xePiflowH3-B65/projects/3min_silent_film
# 1) チェックリスト
python3 scripts/build_script_checklists.py
# 2) 機械検証（初回は CLIP/DINO/検出器の重みを取得）
CLIP_ID=/home/kage/models/clip-vit-base-patch32 \
  ~/ComfyUI/.venv/bin/python scripts/mech_checks.py \
  --manifest results/ref_variants_manifest.json --stage ref_variants --frames 3 \
  --embed-models clip,dino --detectors on
# 3) フレームVLM（4B=スクリーニング。--selected-from で選好のみ）
~/ComfyUI/.venv/bin/python scripts/vlm_frame_checks.py \
  --manifest results/ref_variants_manifest.json --stage ref_variants --frames 3 \
  --selected-from results/ref_variants_selection.json
# 3b) 品物の検品層: Qwen3-VL-8B本番（H3停止、約35分）
~/ComfyUI/.venv/bin/python scripts/vlm_frame_checks.py \
  --manifest results/ref_variants_manifest.json --stage ref_variants --frames 3 \
  --selected-from results/ref_variants_selection.json \
  --vlm-id /home/kage/models/Qwen3-VL-8B-Instruct \
  --out results/ref_variants_frame_vlm_8b.json
# 4) 統合レポート
python3 scripts/multi_layer_report.py
# 5) 人間ゲート用シート（要 ~/ComfyUI/.venv の numpy/Pillow）
~/ComfyUI/.venv/bin/python scripts/make_human_review_sheets.py
# 6) 第5層 ArtiMuse-8B 美学スコア（H3停止、選好のみ・約25秒）
~/ComfyUI/.venv/bin/python scripts/artimuse_eval.py --model /home/kage/models/ArtiMuse-8B \
  --manifest results/ref_variants_manifest.json --stage ref_variants \
  --selected-from results/ref_variants_selection.json --frames 3 \
  --out results/ref_variants_artimuse.json
```

## 5. 残課題

- Qwen3-VL-8B本番は選好28本のみ実施済み。候補比較（84本）への拡張、32Bの量子化可否判断は未実施。
- 13.1 参照の役割分担（キャラ正本をR2V参照へ追加→cond再エンコード）。とくに S12-C3/S12-C1 の手・衣装、
  S6-C2 のキャラ追加は今回の所見と直結。
- 8Bの0/3（全フレームno）と部分一致（1-2/3）の重み付けを人間ゲート運用に反映。
- シートVLM（`probe_v6`）とフレームVLM（`frame_q_v2`）の役割整理。
- ArtiMuse-8B: 8属性講評はサンプル3カットのみ。必要なら対象カット・属性を絞って拡張、AVA等バリアントの比較、
  スコアと他層フラグの相関分析（絶対値は自動合否に使わない）。
- 32B/ArtiMuse併用時のVRAM運用（H3停止必須）と、8B VLMとの同時実行可否の整理。

