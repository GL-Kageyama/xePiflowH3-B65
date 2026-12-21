# キャラクター設定監査

- 設定正本: `assets/characters/CHARACTER_SETTINGS.md`
- 監査対象: `assets/cuts/S1-C1/ref_01.png` 〜 `S12-C3/ref_01.png`（28カット）
- 監査方法: Qwen3-VL-4B-Instruct のキャプション＋yes/no属性監査（`scripts/audit_cut_assets.py`）とコンタクトシート目視（`scripts/make_cut_contacts.py`）。旧SmolVLM-500Mの結果は `results/smolvlm500/` に退避
- 記録: `results/cut_assets_vlm_captions.json`、`results/cut_assets_vlm_audit.json`、`results/cut_assets_manifest.json`（qc / supplement_refs / qc_note）
- 詳細な一覧・再生成履歴: `qa/CUT_ASSET_REVIEW.md`

## キャラクター設定正本化後のループ

キャラクター設定との不一致を検出し、**7巡の検証→レビュー→再生成**を実施しました。

- Pass 1（seed base 11001）: 22カット再生成
- Pass 2（seed base 12001）: 16カット再生成
- Pass 3（seed base 13001）: 9カット再生成
- Pass 4（seed base 14001）: 6カット再生成
- Pass 5（seed base 15001）: 2カット再生成
- Pass 6（seed base 16001）: 8カット再生成（S3-C2, S6-C2, S6-C3, S7-C1, S7-C2, S11-C1, S12-C1, S12-C3）
- Pass 7（seed base 17001）: 3カット再生成（S7-C1, S12-C1, S12-C3）。S7-C1 を全身の青緑ドラゴンへ改善、S12-C1/C3 は旧版へ復元
- 旧版へ復元: S4-C2, S12-C1, S12-C3（理由は `qa/CUT_ASSET_REVIEW.md`）

## 主な検出と対応

- S1-C1: 当初クジラが青一色 → 再生成し whale=Yes / rainbow_body=Yes（追加質問で体に purple を確認）
- S2-C1: 立ち姿・深い水の誤生成 → しゃがみ・手を伸ばす構図へ再生成
- S2-C2: 抽象的な球体の誤生成 → 水面の空反射・波紋の構図へ再生成
- S3-C2: 長髪・少女の指さし・余分な人物 → ボブカット・二人・余分な人物なしへ再生成
- S4-C1: 三人の子ども → 二人の子どもに再生成
- S6-C1: ドラゴンが描かれない → 二人の子どものカットとして採用し、ドラゴンは `c10_dragon_watercolor.png` で補完
- S6-C2: ドラゴン＋クジラの同時描写が不安定 → Pass 6版（青緑の単体ドラゴン＋虹色の雲）を採用し、クジラは `whale_main.png` で補完
- S6-C3: 旧版は大型・蛇体の青いドラゴン → Pass 6版（少年・少女）へ変更し、ドラゴンは `c10_dragon_watercolor.png` で補完
- S7-C1: 2匹のドラゴン・頭のみ → Pass 7版で全身の小型青緑ドラゴン（dragon=Yes / dragon_young=Yes / dragon_teal=Blue-green / dragon_single=Yes / dragon_fullbody=Yes）に改善
- S7-C2: VLMがdolphin表記 → Pass 6版で whale=Yes / rainbow_body=Yes に改善。ドラゴン・子どもは共通参照で補完
- S8-C1: クジラ主体のカットを採用し、ドラゴン・子どもは共通参照で補完
- S10-C2: 「手をつなぐ」誤生成 → 手を上げる・手を振る構図へ再生成
- S11-C1: 少女の翼・大人の男性化・座り/長ズボン → Pass 6版（立ち姿・二人の子ども・短パン）へ改善。ドラゴン・クジラは共通参照で補完
- S12-C1 / S12-C3: 虹色しずくの再生成は人物・花・手洗いの誤生成になったため Pass 1版（手＋単体しずく）を採用し、虹色・水面は PROP1 / BG1 で補完

## キャラクター別の最終確認

- **少女**: 黄色いワンピース・短い茶色の髪・黄色いヘアリボン／ヘアバンド。主要カットで確認。赤いバンダナ・帽子・羽根・長髪はネガティブで抑制。
- **少年**: 青いTシャツ・ベージュ〜薄茶の短パン・短い黒髪。主要カットで確認。大人・少年の過剰な背丈・長ズボンはネガティブで抑制。
- **ドラゴン**: 青緑（ティール）の鱗・大きめの淡い翼・短い角・小型。1カット1匹。大人ドラゴン・別生物（鳥・コウモリ）はネガティブで抑制。
- **クジラ**: 大型・淡い虹色（青い頭部＋虹色グラデーション）。主要カットで whale=Yes / rainbow_body=Yes。VLMが `dolphin` / `fish` と表記する場合は形状・色・構図から判断。
- **小道具・手**: しずくは単体1個。手のひらのしずくは子どもの手を想定。ヤシの葉・植物・複数水滴はネガティブで抑制。

## 補完参照の運用

カット内に登場しないキャラクターは、`results/cut_assets_manifest.json` の `supplement_refs` に従って共通参照で補います。

- `characters/c01_girl_watercolor.png` / `c02_boy_watercolor.png` / `c10_dragon_watercolor.png` / `whale_main.png`
- `backgrounds/bg1_waterside_puddle.png` 〜 `bg3_sky_cumulonimbus.png`
- `props/prop1_rainbow_drop.png`

## 追加アセット（ref_02.png）

カット内で不足するキャラクター・視点・動作を補うため、24カット分の追加アセットを試行し、15カット分を採用しました（`results/cut_assets_manifest.json` の `extra_assets`）。生成・監査は seed base 18001 / 20001 / 22001 / 24001 / 26001 / 28001 / 30001 / 32001 / 34001 / 36001 / 38001 / 40001 / 43001 / 45001 / 47001 / 49001 / 51001 / 53001 で試行しています。加えて過去生成画像から5件を再採用しています（下記「過去生成画像からの採用」参照）。S6-C3 / S8-C1 の追加参照は条件を満たせず削除しました（共通参照で補完）。

| Cut | File | 採用理由・監査要点 |
|---|---|---|
| S1-C2 | ref_02.png | 瞳のアップ（eye_closeup=Yes / whale_reflection=No）。反射は未確認のためクジラは `ref_01`＋`whale_main.png` で補完 |
| S2-C1 | ref_02.png | 少女がしゃがみ、水面へ手を伸ばす（girl_crouching=Crouching / reaching_water=Yes / girl=Yes）。S2-C1 の「寸前で止める」動作を補完（VLMキャプションは sitting 表記） |
| S3-C1 | ref_02.png | 過去生成から再採用（seed 33003）。二人が走り、少女は短髪（boy_running=Yes / children_running=Yes / girl_long_hair=No / ages boy 10-12・girl 8-10） |
| S3-C2 | ref_02.png | 少年単独の指さし（boy_pointing=Yes / boy=Yes / boy_shorts=Yes）。少女は `ref_01`＋`c01_girl_watercolor.png` で補完 |
| S4-C1 | ref_02.png | 過去生成から新規採用（seed 33005）。二人が走る（children_running=Yes / ages 6-8 / フラグなし）。クジラは `whale_main.png` で補完 |
| S4-C2 | ref_02.png | 再生成（seed 66008）。少女＋少年が並んで空を見上げる（girl=Yes / boy=Yes / girl_long_hair=No / boy_adult=No / children_small=Yes / ages boy 8-10・girl 6-8） |
| S5-C2 | ref_02.png | 少女＋少年が丘で空を見上げる（looking_up=Yes / girl=Yes / boy=Yes / boy_shorts=Yes）。S5-C2 の見上げる動作を補完 |
| S6-C1 | ref_02.png | 岩陰からドラゴンが顔を出す（Qwen: dragon=Yes / young=Yes / teal=Yes / single=Yes / fullbody=Yes / dragon_peeking=Yes）。キャプションは岩の上・長い体のため、造形は `c10` で補完 |
| S6-C2 | ref_02.png | 小型青緑ドラゴン（dragon=Yes / young=Yes / teal=Blue-green / single=Yes / fullbody=Yes）。クジラは `whale_main.png` 併用 |
| S7-C2 | ref_02.png | 小型青緑ドラゴン（dragon=Yes / young=Yes / teal=Green / single=Yes / fullbody=Yes） |
| S8-C2 | ref_02.png | 少女＋少年が手を上げる（girl_hand_forward=Yes / hand_reaching=No）。単手の到達は `ref_01` で補完 |
| S9-C3 | ref_02.png | ドラゴンが地上にいる（Qwen: dragon_on_ground=Yes / young=Yes / teal=Yes / single=Yes / fullbody=Yes）。キャプションは歩行/走行 |
| S10-C1 | ref_02.png | 丘に立つ少女＋少年（girl=Yes / boy=Yes / boy_shorts=Yes）。ドラゴンは `c10_dragon_watercolor.png` 併用 |
| S11-C1 | ref_02.png | 丘に立つ少女＋少年（girl=Yes / boy=Yes / boy_shorts=Yes）。ドラゴン／クジラは `c10_dragon_watercolor.png` / `whale_main.png` 併用 |
| S12-C1 | ref_02.png | 過去生成から再採用（seed 21010）。両手のひら＋teardrop型の単体虹しずく（single_drop=Yes / hand_child=Yes / drop_rainbow=Yes） |

不採用（生成・監査の結果、キャラ設定に合わなかったもの）:
- S1-C1: 水しぶき単体がイルカ状・クラゲ状の抽象になり、クジラの跳躍と紛らわしい（`ref_01`＋BG1/BG3 で補完）
- S2-C2: 水面とクジラの尾の反射、尾の単体シルエットとも安定して生成できず、再試行では全身クジラになった（ref_01 の水面反射＋BG1＋`whale_main.png`（尾あり監査済み）＋`cuts/S1-C1/ref_01.png` で対応）
- S6-C3: 追加参照候補を複数再生成したが、少女・少年が正しくてもドラゴンが大型／2匹／蛇状になる、または子どもの設定が崩れるため追加参照を削除（`ref_01`＋`c10_dragon_watercolor.png`＋`whale_main.png` で補完）
- S8-C1: 追加参照候補を再生成したが、蛇状・大型ドラゴン、少女長髪、少年の年齢フラグ、またはドラゴン欠落が解消せず追加参照を削除（`ref_01`＋`c01`＋`c02`＋`c10` で補完）
- S9-C2: 追加アセット候補は不採用だが、主参照を過去生成（seed 9219、rainbow whale）へ差し替え。追走ドラゴンは `c10_dragon_watercolor.png` / `cuts/S6-C2/ref_02.png` で補完
- S10-C2: 二人＋ドラゴンで手を振る生成でドラゴン欠落（`ref_01` の二人＋`c10_dragon_watercolor.png` で補完）
- S11-C2: 光の粒の単体生成が空のみになる（ref_01 の空＋`props/prop1_rainbow_drop.png` で補完）
- S12-C2: 少女＋虹色しずくの生成で単体しずく未達（少年版は少年欠落・虹色未達）。`ref_01`・`prop1_rainbow_drop.png`・`cuts/S12-C1/ref_02.png` で補完
- S12-C3: 手なしの単体しずく＋水面は空のみ・ガラス球になり、水たまりアップ単体も空のみになる（ref_01 と `prop1_rainbow_drop.png` / BG1 / `cuts/S12-C1/ref_02.png` で対応）

## 過去生成画像からの採用（2026-12-21）

- `/tmp/cuts_before_*` の過去生成＋現行 assets の重複除去 **94枚** をQwen3-VLで共通監査し、`results/ref_ranking.json` で順位付け（`qa/REF_CANDIDATE_RANKING.md`）。
- 評価・採用スクリプト: `scripts/evaluate_ref_candidates.py`、`scripts/rank_ref_candidates.py`、`scripts/adopt_history_selection.py`
- 採用画像はPNG埋め込みのComfyUIメタデータから seed / prompt / negative を復元し、マニフェストへ反映。
- 採用5件:
  - **S2-C1/ref_01.png** ← 過去 pass12（seed 33001）: しゃがみ＋水面へ手、黄色リボン、`extra_people=No`。現行主参照の `extra_people=Yes` を解消
  - **S3-C1/ref_02.png** ← 過去 pass12（seed 33003）: 二人走行・少女短髪（`girl_long_hair=No`）、フラグなし。現行の `girl_long_hair=Yes` を解消
  - **S4-C1/ref_02.png** ← 過去 pass12（seed 33005）: 二人走行（`children_running=Yes`、年齢6-8）。新規追加
  - **S9-C2/ref_01.png** ← 過去 charpass（seed 9219）: `whale=Yes` / `rainbow_body=Yes`。現行主参照の `whale=No` を解消
  - **S12-C1/ref_02.png** ← 過去 pass8（seed 21010）: teardrop型の単体虹しずく＋子どもの手（`single_drop=Yes` / `hand_child=Yes` / `drop_rainbow=Yes`）。現行のシャボン玉判定を解消
- 過去候補のうち、スコアは高くても没にしたもの: S4-C1主参照（bad_accessory）、S8-C1主参照（クジラ欠落）、S3-C2主参照（少女長髪・seedなし）など。理由は `qa/REF_CANDIDATE_RANKING.md` に全候補の順位を記録。
- 採用結果は `results/history_selection.json`、一覧は `qa/HISTORY_SELECTION.md`。バンドル再検証は **28/28 pass**（当時189参照、追加修正後185参照）。

## VLM更新（Qwen3-VL-4B-Instruct）による再監査（2026-12-21）

- 監査VLMを `HuggingFaceTB/SmolVLM-500M-Instruct` から `Qwen3-VL-4B-Instruct`（`/home/kage/models/Qwen3-VL-4B-Instruct`、8.3GB、XPU/bf16）へ更新。旧監査は `results/smolvlm500/` に退避。
- 全28カット＋追加16枚＋共通素材をQwen3-VLで再監査。詳細キャプションで従来の見落としを検出。
- 再監査で対応した追加アセット:
  - S1-C2: `ref_02` は瞳のアップ（`eye_closeup=Yes`）。`whale_reflection=No` のため反射は未確認とし、クジラは `ref_01`＋`whale_main.png` で補完。
  - S3-C2: `ref_02` を少年単独の指さしに再生成。`boy_pointing=Yes` / `boy=Yes` / `boy_shorts=Yes`。少女は `ref_01`＋`c01_girl_watercolor.png` で補完。
  - S6-C1: `ref_02` を岩陰のドラゴンに再生成。`dragon=Yes` / `young=Yes` / `teal=Yes` / `single=Yes` / `fullbody=Yes` / `dragon_peeking=Yes`。キャプションは岩の上・長い体のため、造形は `c10_dragon_watercolor.png` と `cuts/S6-C3/ref_02.png` で補完。
  - S9-C3: 必須アクションを `dragon_on_ground` に整理し、`ref_02` で `dragon_on_ground=Yes`（歩行/走行ポーズ）。
  - S4-C1: `cuts/S5-C1/ref_01.png` の `children_running=Yes` で走行を補完。
  - S9-C2: 主参照の `whale=No` 判定を受け、`characters/whale_main.png` を補完参照に追加。
- 主参照で新たに検出された不一致（補完参照で対応）:
  - S3-C1: 少女が肩までの髪（`girl_long_hair=Yes`）→ `ref_02` は少年走行参照、少女は設定正本と共通参照で補完。
  - S3-C2: 主参照は少女が指さし、少年は `ref_02` で補完。
  - S6-C1: 主参照に大きなドラゴン（`young=No`）→ 小型・コンパクト造形は `c10`＋`cuts/S6-C3/ref_02.png` で補完。
  - S6-C2 / S10-C1: 主参照の `rainbow_body=No` → `whale_main.png` の虹色で補完。
  - S12-C1 / S12-C3: 主参照の `single_drop=No`（球体）→ `prop1_rainbow_drop.png` の teardrop で補完。
- 共通素材監査: `whale_main.png` は whale/rainbow_body/whale_tail_visible=Yes、c01/c02/c10/prop1 も設定どおり確認。
- バンドル再検証: **28/28 pass**（185参照、SHA256欠落0）。

## 追加修正（年齢・キャラ設定、2026-12-21）

- **S1-C2/ref_01** ← 再生成 seed 68002: 子ども（6-8）・短髪茶髪・黄色リボン・白襟・赤リボン/青襟なし（`girl=Yes / girl_long_hair=No / bad_accessory=No / red_blue=No`）。クジラは `whale_main.png` の虹色で補完。
- **S4-C2/ref_02** ← 再生成 seed 66008: 少女6-8・少年8-10、短髪、`children_small=Yes`、`boy_adult/girl_adult=No`、空を見上げる。
- **S6-C3/ref_02**：追加参照を削除。再生成候補は「子どもは正しいがドラゴンが大型／2匹／蛇状」または「子ども設定が崩れる」ため不採用。`ref_01`＋`c10_dragon_watercolor.png`＋`whale_main.png` で補完。
- **S8-C1/ref_02**：追加参照を削除。再生成候補は「蛇状・大型ドラゴン」「少女長髪」「少年の年齢フラグ」「ドラゴン欠落」のいずれかが残るため不採用。`ref_01`＋`c01`＋`c02`＋`c10` で補完。
- **S10-C1/ref_01** ← 再生成 seed 69021: クジラ＋虹の輪のみのワイド（人物なし、`whale=Yes / rainbow_body=Yes`）。子どもは `ref_02`（boy 6-8 / girl 8-10）で補完。
- 追加修正の選定候補・評価は `/tmp/fix_assets5/eval.json`（作業ログ）および `results/age_fix_selection.json` に記録。
- **S3-C2/ref_01** ← ユーザー選定 `S3-C2_00013_.png`（ComfyUI output、seed 29002）を採用。少女＋少年が並んで空を見上げる（girl=Yes / boy=Yes / ages 10-12 / girl_long_hair=No / boy_adult=No / girl_adult=No / boy_shorts=Yes / フラグなし）。指さしは `ref_02`（少年単独）で補完。旧版は `/tmp/selection_before_s3c2/S3-C2_ref_01_before.png` に退避。

## 年齢チェック（Qwen3-VL-4B-Instruct、2026-12-21）

- 対象: 通常28カット＋追加15枚＋共通キャラクター3点（計46枚）
- 分類（children / teenagers / adults / not applicable）: **children 22・child 1・not applicable 23**。teenagers/adults 判定は0。
- `teen_or_adult=Yes` 判定: S8-C2/ref_01 のみ（抽象的な手のアップで顔がなく判定不能の誤検出）
- 年齢フラグ（`boy_adult` / `girl_adult` / `any_teen_adult`）の残存: なし
- 年齢修正:
  - S5-C1/ref_01: 子ども明示プロンプトで再生成（seed 62009）→ girl 6-8 / boy 6-8
  - S1-C2/ref_01: seed 68002 → girl 6-8
  - S4-C2/ref_02: seed 66008 → boy 8-10 / girl 6-8
  - S10-C1/ref_01: 人物なし（whale-only）に変更、子どもは ref_02（boy 6-8 / girl 8-10）
- 過去採用後の年齢: S2-C1/ref_01 girl 6-8、S3-C1/ref_02 boy 10-12・girl 8-10、S4-C1/ref_02 6-8、S9-C2/ref_01 人物なし、S12-C1/ref_02 人物なし。
- 記録: `results/age_check_qwen3vl.json`（Yes/No＋推定年齢）、`results/age_class_qwen3vl.json`（分類）、`results/age_fix_selection.json`、スクリプト `scripts/check_age.py` / `scripts/apply_age_fix.py`

## 残課題・注意

- VLMのyes/no監査は細部（少年の有無、余分な人物、虹色の付き方）で不安定な項目があるため、キャプション・監査・プロンプト・補完参照を併用して判定しています。
- 監査質問の表現（少年の髪色・短パン色の許容、背景人物の聞き方、ドラゴンの全身確認）は Pass 7 で見直し、キャラクター設定の許容範囲に合わせています。
- 複数キャラクターの同時描写はモデルが片方を落とすことがあるため、1枚に全員を入れることに固執せず、共通参照で補完する方針です。
- アクション細部（指さしの確定、走行の有無など）は本生成時のプロンプト・条件付けで補います。
- S12-C1/C3 のしずくの虹色は、再生成で人物・花になるため、手＋単体しずくのカットを採用し、虹色は `props/prop1_rainbow_drop.png` で補完しています。
- 必要なら各カットに `ref_02.png` 以降を追加可能（枚数制限なし）。
