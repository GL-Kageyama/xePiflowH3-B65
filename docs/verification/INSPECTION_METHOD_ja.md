# 検品方法（Stage 1〜本生成で共通）— 3min_silent_film

最終更新: 2026-12-24  
対象: `projects/3min_silent_film`（検品の標準手順・版管理）

## 1. 原則

- **検品は「品物」と「美的感覚」の2層を基本**とし、その前段に**脚本コンテキスト（関係・重複）**、後段に**仲裁（32B）と人間ゲート**を置く。
- 4B（Qwen3-VL-4B）は**スクリーニング専用**。4Bのpassは合否に使わない。
- 単一質問の回答は絶対視しない。**質問間の矛盾・0/3以外の部分一致・人間の違和感は「要仲裁」**として扱う。
- 検品結果は「pass/fail」だけでなく、**どの層で何が検出されたか・矛盾の有無**を残す。

## 2. 層構成

| 層 | 内容 | ツール/モデル | 出力 |
|---|---|---|---|
| **L0 脚本コンテキスト** | カットごとの関係・役割・人数（例: 前景の手＝奥の同じ少女の手、少女は1人だけ） | `scripts/build_script_checklists.py`（`relations` / `RELATION_CUTS`） | `results/script_checklists/<Cut>.json` |
| **L1 品物の検品** | 原寸フレーム1問1答（キャラ同一性、衣装、手の所有者、参照構図、余分人物、重複人物、脚本ビート、役割バインド） | `scripts/vlm_frame_checks.py` + Qwen3-VL-**8B** | `results/<stage>_frame_vlm_8b.json` |
| **L2 機械検証** | CLIP/DINOv2埋め込み、人物領域の衣装色、構図類似、検出器人数 | `scripts/mech_checks.py` | `results/<stage>_mech_checks.json` |
| **L3 美的感覚** | 美学スコア0–100＋8属性講評（参考値・自動合否に使わない） | `scripts/artimuse_eval.py` + ArtiMuse-8B | `results/<stage>_artimuse.json` |
| **L4 仲裁** | 矛盾・重要カットのみ。長文文脈質問や同一フレーム再判定 | Qwen3-VL-**32B**（SDNQ 4bit、限定運用） | 個別JSON |
| **L5 人間ゲート** | 6フレーム＋参照＋フラグの比較シートで最終確認 | `scripts/make_human_review_sheets.py` | `human_review/<id>.jpg` |

## 3. 質問カタログ（L1、1問1項目）

| qid | 問う内容 | 期待回答 | 扱い |
|---|---|---|---|
| `script_fidelity` | 脚本の1ビート（誰がどこで何を）が読めるか | yes | 必須・ソフト |
| `ref_composition` | カット参照との構図一致（脚本優先のため**参考指標**） | yes | 情報のみ |
| `character_identity:<char>` | 正本との造形・色の一致、画面にいるか | yes | 必須 |
| `outfit:<char>` | 正本衣装/外観（少女=黄ドレス＋黄リボン、少年=青T＋ベージュ短パン等） | yes | 必須 |
| `hand_ownership` | 手が子どもの手か、誰の手か、大人の手・余分な手がないか | yes | 必須（手が主役のカット） |
| `extra_character` | 許可4キャラ以外の人物・動物・背景人物がいないか | no | 必須 |
| `role_binding` | **前景の手/体の一部が、画面にいる同じキャラ本人のものか**（例: 前景の手＝奥の同じ少女の手、少女は1人だけ） | yes | 必須（部分描写カット） |
| `duplicate_character` | **同じキャラが2つの別個体として重複していないか**（例: 前景の手＋別の少女） | no | 必須（部分描写カット） |

`role_binding` / `duplicate_character` は `RELATION_CUTS`（S12-C3, S12-C1, S8-C2, S2-C1, S10-C2）に定義。チェックリスト v2 から追加（`results/script_checklists/`、キャッシュキーはqid+質問文を含むため既存結果は壊れない）。

## 4. 矛盾・仲裁ルール

- **ハードNG（fail）**: 必須キャラ欠落、明確な衣装/色違い、余分な人物、非水彩スタイル、重大破綻、主アクション完全欠落。
- **要仲裁（自動passにしない）**:
  - 同一候補で質問間が矛盾（例: `role_binding=yes` かつ `hand_ownership=no`）。
  - `role_binding=no` または `duplicate_character=yes`。
  - 8Bのフラグが1〜2/3（部分一致）で、重要カット・境界カット。
  - 人間が比較シートで違和感を持つ（文脈・同じ人物に見えない等）。
- **仲裁手順**: ①32B 4bitで同じ質問＋文脈質問を実行（1問55〜133秒、限定）→ ②シート（複数フレーム）で文脈確認 → ③人間が最終判断。矛盾は `multi_layer_report.py` の `vlm_consistency` として attention に自動表示。

## 5. ネガティブプロンプトの扱い（重要）

- 現行 **H3 Ref2VA（R2V）4step Turbo 経路にはネガティブプロンプト入力が無い**。
  - `MiniMaxH3ReferenceToVideo` は `positive` conditioning のみ出力、`H3R2VCondLoad` も positive のみ保存。
  - 生成グラフは `BasicGuider`（positiveのみ、CFGなし）＋4step蒸留LoRA。`CFGGuider` はComfyコアにあるが、H3のR2V conditioningはref blocksをpositiveに含む構造で、negative付与は未検証・蒸留モデルでは悪化リスク。
- したがって「奥にもうひとり女の子」のような**関係性・同一人物性の制御はネガティブプロンプトでは解決しない**（そもそも入力できない）。
- 代替手段（優先順）:
  1. **ポジティブな関係記述＋構図指定**: 「彼女自身の腕が右下の袖から手前に伸びる」「同じ少女は1人だけ、奥の少女はその本人」「肩越し（over-the-shoulder）で奥の少女の背中と手前の手がつながって見える」。背景に全身の少女を別個に描かせない。
  2. **参照クロップの追加**（`assets/loop3/girl_small_hands.png` 等）＋STYLEの矛盾文除去（v4で実施）。
  3. **I2V / FL2VA / インペイント**: 手と人物の接続が破綻しない開始フレームを先に作り、それを動かす/手だけ描き直す。
  4. どうしてもネガティブが必要なら、CFG対応の標準経路で別途検証（未実施・非推奨）。

## 6. 校正ログ（S12-C3の文脈問題・2026-12-24）

S12-C3（前景の手＝奥の同じ少女の手、少女は1人だけ）で、v1〜v4のframe0に `role_binding` と `duplicate_character` を8Bで実行（`results/ref_variants_relation_check_S12-C3.json`）:

| 版 | role_binding | duplicate_character | hand_ownership(既存) | 所見 |
|---|---|---|---|---|
| v1 (`s02`) | **no**（赤いドレスで黄色袖でない） | no | no | 衣装違い＋手の不一致 |
| v2 (`v2s02`) | yes | no | **no** | **矛盾**（同一人物の手=yes / 子どもの手=no）→要仲裁 |
| v3 (`v3s02`) | yes | no | **no** | 同上 |
| v4 (`v4s02`) | yes | no | **no** | 同上 |

- S12-C1 v2s01 は `role_binding=yes`・`duplicate_character=no`・`hand_ownership=yes` で一貫。
- 教訓: 8Bは「黄色袖で同じ少女」とは認めるが「手が大人サイズ」とも判定する**質問間矛盾**を起こす。単一質問のpassで採用せず、**矛盾→32B仲裁/人間確認**のルールが必要。
- 人手の見立て（ユーザー指摘）「奥にもうひとり女の子が写っている」は、8Bの `duplicate_character=no` では拾えない**構図・映像文法の問題**。検品では**人間ゲートの「同じ人物に見えるか」チェック**を必須にし、生成側は over-the-shoulder/腕の接続を明示する構図へ変更する。
- **v5（over-the-shoulder＋連続する黄色袖の腕＋小さな子どもの手）で解消を確認（2026-12-24）**: S12-C3 v5s01 は `hand_ownership 3/3`・`role_binding 3/3`・`duplicate_character 0/3 clean`・script/identity/outfit pass（残りはref_compositionのみ）、ArtiMuse 48.24→52.21。**矛盾検知→構図変更→再検品**のループが機能した。以後の部分描写カットも同様に「同一人物の体の一部が連続して見える構図」を優先する。
- **参照は独立素材のみ（2026-12-24、v6の失敗から）**: 生成済みの完成フレーム（複合画像）をR2V参照に追加すると、全シードがその構図をコピーしカットごとの自由な構図が失われる（v6で発生→無効撤回）。参照はキャラクター/小物/手など**独立したdesign sheet**に限定し、構図はプロンプトで記述して各カット・各シードに自由に構成させる。**8Bの `arm_connection=yes` は構図ロックを検出できない**（v6でも3/3 yes）ため、参照セットの段階で複合画像が混入していないかを人が確認する。
- **v7（独立素材のみ＋自由構図）**: S12-C3 v7s01〜s03 は `hand_ownership 3/3`・`arm_connection 3/3`・`role_binding 3/3`・`duplicate clean`・script/outfit pass（残りはref_compositionと部分クロップのgirl identity）。参照に複合フレームを含めずに腕の連続性を維持できたことを確認（`results/ref_variants_v7_frame_vlm_8b.json`、比較シート `S12-C3_v1_v2_v3_v4_v5_v6_v7.jpg`）。
- **全カットループ（2026-12-24、v8/v9/v10）**: 独立素材のみ＋自由構図で全28カット×3シード（v8、clean_nonref 22/84）→クリーン0の16カットをv9修正（48本、clean 3/48）→S12-C1は独立した手＋しずく素材参照のv2レシピをv3再検証し追加シード（v10）。**ポジティブプロンプトでは「never dark-blue / never orange / pastel sunset」等の否定色語を避け、望む色を肯定的に記述する**（否定語が逆に色を誘導する例を確認）。詳細・推奨 `qa/STAGE1_ALL_CUTS_LOOP_REVIEW.md`、選定 `results/ref_variants_stage1_final3_manifest.json`。Stage 1 は 2026-12-24 に人間承認で確定（24カット×3パターン＋4カット×推奨1＝76本承認、`results/ref_variants_stage1_approved_manifest.json`）。Stage 2 は未着手。

## 7. 版管理・更新ルール

- チェックリスト: `script_checklist_v2`（relations追加）。質問文や期待回答を変えたら `RUBRIC` とキャッシュを更新する。
- 検品結果のJSON/レビューは `results/`・`qa/` に保存し、`multi_layer_report.py` で `vlm_consistency` を確認する。
- 生成側の修正はプロンプト/参照/構図の変更履歴（v2/v3/v4…）と一緒に `qa/REF_VARIANTS_LOOP1_REVIEW.md` に記録する。

## 8. 参照画像の複製検品（ref_replica、2026-12-25追加）

参照画像を2種類に分けて扱う。定義は `projects/3min_silent_film/prompts/shared/reference_policy.json`。

| 区分 | 対象 | 扱い |
|---|---|---|
| **no_replica**（そのまま出してはNG） | `characters/c01_girl_watercolor.png`, `c02_boy_watercolor.png`, `c10_dragon_watercolor.png`, `loop3/girl_head_bob.png`, `loop3/girl_small_hands.png` | キャラクターの同一性参照としてのみ使う。**設定シートの絵・ポーズ（正面立ち・手を胸の前で組む等）や白紙背景のまま画面に出すのはNG**。 |
| **anchor_ok**（ほとんどそのままを出してOK） | `characters/whale_main.png`, `backgrounds/bg1/bg2/bg3`, `props/prop1_rainbow_drop.png` | 場面・モチーフのアンカーとして近い再現を許容する。 |

- **検出**: `scripts/check_ref_replica.py --manifest results/<stage>_manifest.json --stage <stage>`
  - 各候補の6フレームと、そのカットが使う no_replica 参照を比較（96×54 正規化グレー相関 `g`、構図 `l`、エッジ `e`）。
  - フラグ条件: `(g>=0.50 and e>=0.50) or (l>=0.75 and e>=0.50) or g>=0.85` → `ref_replica:<ref>`。
  - 出力: `results/<stage>_ref_replica.json`。`select_stage2_candidates.py` が自動で読み込み、`ref_replica:*` を非参照フラグ（ハード側）としてランキングに反映する。
- **リテイク規則**: `ref_replica` が付いた候補は、他の検品項目がすべて合格でも**不合格（リテイク必須）**。再生成時はプロンプトに「設定シートをそのまま出すな（正面立ち・手組み・白紙背景を描かない、後ろ姿で歩く等）」を明記する。
- **校正（2026-12-25）**: Stage 4 Wave 2 の24候補で、S5-C1 の3候補のみが c01 複製で検出（g=0.54/0.90/0.71）。他21候補は最大 g=0.37 で検出0。Stage 2/3 でも検出0。
- **初回適用例（S5-C1）**: Loop1 は初期フレームが c01 設定シート（正面立ち・手を胸の前で組む・白紙背景）を再現 → NG。Loop2 で「子どもは後ろ姿で坂を歩く／設定シートのポーズ・白紙背景を描かない」に修正 → `S5-C1__s4v2s01` は複製 g=0.009、32B yes/yes。
