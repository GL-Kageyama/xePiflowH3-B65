# 台本 v4 — 短編「STEAM HEART」（仮題）／66秒・18カット

> **目的**：v3.1（`../draft/スチームパンクパルクール/ストーリー/README.md`）を、**ローカル環境 xePiflowH3-B65（Intel Arc Pro B65 / Singularity V3 + `ref2v_turbo_4step`）で実際に回せる形**に改訂した制作台本。
> **キャラ・世界観は本作の新規デザイン**（2026-12-30 決定「本編はキャラ・舞台をゼロベースで刷新」に対応。検証 09/10 のデザイン `film_steam` は使わない）。
> 参照：`../draft/スチームパンクパルクール/Characters.md`（キャラ）、`../draft/スチームパンクパルクール/世界観イメージ/README.md`（世界観 v2）、`../storyboard/README.md`（絵コンテ）

---

## 0. v3.1 → v4 の差分（要点）

| # | v3.1 | **v4** | 理由 |
|---|---|---|---|
| 1 | 「既存6本＋新規10本＋改訂1本＝17本」 | **17本すべて新規生成**（`sp01`–`sp17`）。台本の中身は同じ | `clips/` は空で、既存クリップは存在しない（デスクトップ版にも無し） |
| 2 | 4秒／5秒クリップ前提 | **124f = 5.17秒固定**（864×480・24fps）で生成し、編集で 2〜5秒にトリム | ローカル H3 の検証済み格子（17k+5 / 124f） |
| 3 | `<Picture 1..4>` ＋ 6段書式（subject_definitions 等） | **自然言語1本のプロンプト＋R2V参照 1〜3枚**（キャラ1〜2＋環境1） | ローカルは Stage0〜10 でこの形式で実証済み |
| 4 | `slate rooftops` / `gas lamps` / `streets far below` | **緑青銅板の屋根 / 蒸気灯 / 蒸気の海**（世界観 v2） | デザイン刷新に伴う読み替え（§7） |
| 5 | 全カット静止カメラ | **ハイブリッド**：A＝静止プロフィール（パルクール区間）／B＝2段カメラ・急寄り（演出カット #2, #18） | 10 検証の depth 6 条件（広い→新要素→反応→ドアップ） |
| 6 | 日本語セリフは当然出る前提 | **挑戦枠**。パイロットで聴取・口パクを確認 → 不可なら「台詞なし生成＋後付け音声」に切替 | Stage0 で台詞の聴取確認は未実施（未検証） |
| 7 | 集合カットは KV を開始フレーム固定 | 同方針（**I2V は検証済み**・先頭一致 PSNR 32.9dB） | 10 / A1 検証 |
| 8 | 66秒（＋リラ滑空で 69秒） | 66秒（同じ）＋**オプション先頭に `sp18` ステームハート①（+4秒＝70秒）** | アイテム紹介の導入を追加候補に |

---

## 1. 作品概要

| 項目 | 内容 |
|---|---|
| 尺 | **66秒・18カット**（オプションで 69 / 70 / 75秒） |
| 形式 | ローカル H3 の 5.17秒クリップ（864×480・24fps・音声同時生成）を編集でつなぐ（トリム・1.3倍速・スピードランプ） |
| 舞台 | **夜の蒸気都市「スチームヴェイル」**。低い通りは蒸気の海に沈み、屋根は島。街灯は蒸気灯（琥珀）、屋根は緑青の銅板、月は蒸気越しに滲む |
| ジャンル | スチームパンク・パルクール・アクションコメディ |
| キャッチコピー | **「盗まれたハートは、猫のもの。」** |
| 主役 | パルクールの演出（物語は付随） |

### ログライン
夜の蒸気都市。発明家パフィントン博士の最高傑作「ステームハート」を盗んだ少年ゼフは、博士の作った飛行アンドロイド・リラに追われ、夜の屋根という屋根を駆け抜ける。決めポーズを決めて逃げ切る——はずが、足を滑らせてハートを落としてしまう。転がったハートを拾って、ドヤ顔で去っていくのは、街の黒白猫カンテラだった。

### 物語の骨
盗む（#1〜#4）→ 屋根を駆け抜ける（#5〜#14）→ 決めポーズ→ズッコケ（#15〜#16）→ 猫に横取り（#17〜#18）。

---

## 2. 制作仕様（ローカル実測ベース）

| 項目 | 値 |
|---|---|
| 解像度 / フレーム | **864×480**（1.8:1）／**124f = 5.17秒**／24fps |
| 生成設定 | Singularity V3（`Minimax-h3_Singularity_ref2va_v3_pruned_int8.safetensors`）＋ LoRA `ref2v_turbo_4step` / **4step** / seed 42 |
| モード | **R2V**（参照画像 1〜3枚＋テキスト）＝基本／**I2V**（前カットの最終フレームを開始フレームに）＝集合・継続 |
| 条件付け | `cond_r2v/sp*.pt`（**消さない**）。1本あたり encode 4〜34秒（初回のみ 265秒前後） |
| 音声 | 映像と同時生成（AAC 32kHz ステレオ）。BGM は入れない（編集で） |
| 1カット実測 | **ウォーム 124〜130秒**／サーバー再起動後の初回は 250〜340秒（DiTロード込み） |
| 実行 | `scripts/run_h3_standard.py`（`UNET=Singularity LORA=ref2v_turbo_4step STEPS=4 COND_TYPE=r2v`） |
| 参照画像 | キャラは「全身」＋（必要なカットのみ）「顔アップ」、環境は対応する `env_*` 1枚。**最大3枚**（キャラ2＋環境1） |
| 絵柄 | アニメ（セル調）。※**アニメ背景×アニメキャラの R2V は未検証**（09/10 は実写背景×アニメ人物）→ パイロットで確認 |

### 参照ファイル名（`../assets/` に置く予定）
| 用途 | ファイル |
|---|---|
| 博士 | `ref_dr_full.png` / `ref_dr_face.png` |
| ゼフ | `ref_zeff_full.png` / `ref_zeff_face.png` |
| リラ | `ref_lyra_full.png` / `ref_lyra_face.png` |
| カンテラ | `ref_candela_full.png` / `ref_candela_face.png` |
| ステームハート | `ref_steamheart.png` |
| 環境 | `env_city_panorama.png`(W1) / `env_course_panorama.png`(W2) / `env_detail_railing.png` ほか 5枚(W3 切り出し) / `env_vapor_lamp.png`(W7) / `env_night_sky.png`(W4) / `env_roof_lab.png`(W5) / `env_steam_sea_street.png`(W6) |
| 集合KV | `kv_steamheart.png`（`作品イメージ/蒸気都市の月夜大冒険.png`） |

---

## 3. カット表 v4（18カット／合計 66 秒）

**カメラ記号**：`A` = 静止プロフィール（左→右、no flip）／`A'` = 静止（正面〜3/4、中景〜近景）／`B` = 2段カメラ（広い→寄り）／`B'` = 静止→急寄り（snap zoom）
**素材**：`sp01`〜`sp17`（すべて新規生成・5.17秒）。`sp01` のみ 2 回使用。

| # | 画面 | 秒 | 素材 | 内容 | 台詞／音 | カメラ | 編集 | 参照（キャラ／環境） |
|---|---|---|---|---|---|---|---|---|
| 1 | 0:00–0:04 | 4 | **sp01** J1 | 【COLD OPEN】月と蒸気を背に、ゼフが屋根から屋根へ跳ぶシルエット。胸のハートの青い光、赤いスカーフの弧。**タイトル「STEAM HEART」** | 風切り、スカーフ、遠い蒸気 | A（逆光シルエット） | 等速 4.0s | zeff_full ／ env_night_sky |
| 2 | 0:04–0:09 | 5 | **sp02** 博士①怒る | 屋上ラボの前で激怒。杖を振り回し、煙突からトゲトゲの蒸気 | 博士「泥棒め！わしの子を返せーっ！」 | **B'**（広め中景→顔へ急寄り／代替は静止） | 等速 5.0s | dr_full＋dr_face ／ env_roof_lab |
| 3 | 0:09–0:14 | 5 | **sp03** リラ① | 翼が開きコアが明るくなる。宣言→蒸気ジェットで上昇 | リラ「発見。盗人サン、追跡します。」 | A'＋わずかにティルトアップ | 等速 5.0s | lyra_full＋lyra_face ／ env_night_sky |
| 4 | 0:14–0:19 | 5 | **sp04** ゼフ④ | ハートを胸に抱えて屋根を駆ける。青い光が顔を照らす。スカーフは真後ろ | ゼフ「悪いな、博士。借りるだけさ！」 | A'（前をバックトラック） | 等速 5.0s | zeff_full＋zeff_face＋steamheart ／ env_course_panorama |
| 5 | 0:19–0:22 | 3 | **sp05** ゼフ⑥ | ① スプリント：屋根の尾根を左→右へ疾走 | 瓦の足音連打、スカーフ | A | 1.3倍速 | zeff_full ／ env_course_panorama |
| 6 | 0:22–0:25 | 3 | **sp06** P1 | ② レールヴォルト：手すりを片手で押して跳び越え、走り続ける | 「ガン」と金属音 | A | 1.3倍速 | zeff_full ／ env_detail_railing |
| 7 | 0:25–0:28 | 3 | **sp07** P2 | ③ スライド：低い蒸気配管の下を上体を反らしてくぐる | 「プシュー」、靴底の擦れ | A（低い位置から真横） | 1.3倍速。蒸気で次カットへワイプ | zeff_full ／ env_detail_steam_pipe |
| 8 | 0:28–0:31 | 3 | **sp08** P3 | ④ レールバランス：細い鉄骨の上を両腕を広げて歩く。下は蒸気の海 | 鉄骨の「カン、カン」、下の蒸気 | A（やや引き） | 1.3倍速 | zeff_full ／ env_detail_iron_beam |
| 9 | 0:31–0:35 | 4 | **sp09** P4 | ⑤ ギャップジャンプ：屋根の隙間（下に海の灯り）を助走→踏切→跳躍。**着地は描かない** | 踏切「ドン」、風 | A | スピードランプ（助走速め→頂点スロー） | zeff_full ／ env_course_panorama |
| 10 | 0:35–0:37 | 2 | **sp10** P5a | ⑥a ウォールキック（足元）：クリームのブーツがレンガ壁を蹴る＋白い粉塵。顔なし | 壁を蹴る「バン」 | A'（アップ） | 2秒にトリム（または2倍速） | zeff_full（ブーツ）／ env_detail_brick_wall |
| 11 | 0:37–0:39 | 2 | **sp11** P5b | ⑥b ウォールキック（跳躍）：壁から向かいの足場へ斜めに跳ぶ。回転なし | 風切り、粉塵 | A | 2秒にトリム（または2倍速） | zeff_full ／ env_detail_brick_wall |
| 12 | 0:39–0:43 | 4 | **sp12** P6 | ⑦ ドロップ：煙突の上から低い屋根へ飛び降りる。スカーフが上へ。**屋根の陰に消える** | 風切り「ヒュー」 | A | スピードランプ（落ち始めスロー→加速） | zeff_full ／ env_detail_chimney |
| 13 | 0:43–0:46 | 3 | **sp13** P7【挑戦枠】 | ⑧ ランディングロール：着地して前転、流れるように立ち上がる | 着地「ドスン」、瓦の擦れ | A | 1.3倍速（失敗時は着地クラウチング `sp25` に差し替え） | zeff_full ／ env_course_panorama |
| 14 | 0:46–0:50 | 4 | **sp01** 再 | ⑨ 大ジャンプ（クライマックス）：**#1 と同じ素材を再使用**。青い光と赤いスカーフの弧 | 風切り、スカーフ。BGM が上がる | A | スピードランプ（頂点スロー） | （#1 と同じ） |
| 15 | 0:50–0:54 | 4 | **sp14** ゼフ②【挑戦枠】 | 着地。低く沈んで立ち上がり、**ハートを脇に抱えたまま**右手でスカーフを払い、親指で直してニヤリ | スカーフ「バサッ」 | A'（中景） | 等速 4.0s（失敗時はハート無し版 `sp26`） | zeff_full＋zeff_face＋steamheart ／ env_course_panorama |
| 16 | 0:54–0:59 | 5 | **sp15** ゼフ③ | 足が滑ってズッコケ。腕を風車のように回してバランスを崩し、照れ笑い。スカーフが垂れる | ゼフ「……見なかったことにしてくれ。」／瓦の「キュッ」 | A' | 等速 5.0s | zeff_full＋zeff_face ／ env_course_panorama |
| 17 | 0:59–1:02 | 3 | **sp16** E1 | 転がるハートのアップ。屋根をカラカラ転がり、画面手前の**白い前足**の前で止まる。青い光が白い毛を照らす | 「コロコロ…コロ…」→ 静寂 → 鈴「チリン」 | A'（ローアングル） | 1.3倍速（失敗時は `sp24` ハートのみ） | steamheart＋candela（前足のみ）／ env_detail_copper_roof |
| 18 | 1:02–1:06 | 4 | **sp17** カンテラ① | ハートをくわえて柵の上を歩き、止まってカメラを振り返るドヤ顔。青い光が白いマズルと鈴を照らす | 「ニャッ」／鈴「チリン」 | **B'**（歩き→止まった瞬間に急寄り／代替は静止） | 等速 4.0s。**ここで終わり** | candela_full＋candela_face＋steamheart ／ env_detail_railing |

**合計 66 秒**（#1〜#18）。`sp01` は #1 と #14 で再利用するので**生成本数は 17 本**、うち挑戦枠 2 本（`sp13`, `sp14`）＋代替 2 本（`sp24`, `sp25`, `sp26`）。

### 3-1. 演出要素（09/10 検証の適用・1カット複数演出）

**基本**：1カット = **主動作 1つ ＋ 演出要素 2〜4つ**。語彙は 09/10 の検証済みのみ（10: D1 2段カメラ／D2 新要素出現／D3 反応演技／D4 前景レイヤー／D5 insert・視線／D6 前カット継続、09: 急寄り P・SZ／WP／TU／LT／OH、パルクール6技、I2V 継続）。

- **参照級の条件（10 検証）**：①開始が広い（人物 ≦ 画面の 1/4）→ 終盤ドアップ（スケール比 4 倍以上）②新要素が中盤に入る ③反応が 1 秒以上読める ④3 要素以上（4 要素は `r5` が 6 点）。前景は 1 回だけ・画面を覆わない。
- **割当は絵コンテ側の表が正本**：`../storyboard/README.md` の「演出設計」章（21 カット分の D1〜D6／カメラ／技／参照級狙い）。
- 参照級狙い（◎）8 カット：**#2 / #3 / #9 / #9b / #14 / #15 / #16 / #18**。
- **v4 からの読み替え**：§3 カット表のカメラ記号（A=静止プロフィール／A'=静止正面／B'=急寄り）は**「主動作の型」**を示す。演出としては上の D1〜D6・09 カメラ語彙を重ねる（例：#2 は A' + **P**、#18 は A' + **SZ**、#5/#7/#9 は **LT/OH**）。
- **新規の組み合わせ（要パイロット）**：パルクール × D1（2段カメラ）＝ 09 と 10 の要素の合成なので P3 で `sp09` により検証（PLAN §5 の **R7**）。

### 状態数の内訳
| 区分 | 本数 | 素材 |
|---|---|---|
| パルクール区間（A・静止プロフィール） | 10 | sp01, sp05, sp06, sp07, sp08, sp09, sp10, sp11, sp12, sp13 ※sp10 はアップ |
| キャラ演出（A'/B'） | 7 | sp02, sp03, sp04, sp14, sp15, sp16, sp17 |

---

## 4. セリフ（5行）＋台詞の扱い

| # | 素材 | 話者 | セリフ | 声色・間 |
|---|---|---|---|---|
| 2 | sp02 | 博士 | 泥棒め！わしの子を返せーっ！ | 甲高く裏返る。「返せーっ」の語尾を伸ばす |
| 3 | sp03 | リラ | 発見。盗人サン、追跡します。 | 静か、淡々と、一定のテンポ |
| 4 | sp04 | ゼフ | 悪いな、博士。借りるだけさ！ | 明るく、生意気に |
| 16 | sp15 | ゼフ | ……見なかったことにしてくれ。 | ごまかすように小さく、照れ |
| 18 | sp17 | カンテラ | （鳴き声）ニャッ | 短く1回。ドヤ顔と同時に |

### 台詞の扱い（挑戦枠・重要）
- ローカル H3 は**音声を映像と同時生成**するが、**日本語セリフの明瞭度・口パクの一致は未検証**（Stage0 は「聴取確認は未実施」、09/10 は音声の中身を未評価）。
- **パイロット（sp02）で必ず確認**し、次の 3 段階で判定：
  1. **OK**：聞き取れて口が合う → 台詞入りで本生成（既定）。
  2. **声は OK・口が合わない** → 台詞入りで生成し、編集で口元を寄りの画に差し替え／台詞は残す。
  3. **NG（聞き取れない・別言語になる）** → **台詞なしで生成**（`(no dialogue, silent reaction only)`）し、**後付け音声**（TTS か収録）＋字幕で対応。台本の台詞は字幕として残す。
- 台詞は 1 カット 1 人 1 行・短く（上の 5 行で確定）。カンテラは鳴き声のみ。

---

## 5. 音のリレー（編集で活かす）

```
#2 博士の蒸気「シュコーッ！」
  → #3 翼の展開「カチッ」→ 蒸気ジェット「シューッ」
  → #4 ゼフの足音（走り出し）
  → #5 瓦の足音連打
  → #6 手すり「ガン」
  → #7 蒸気配管「プシュー」＋靴底の擦れ
  → #8 鉄骨「カン、カン」
  → #9 踏切「ドン」→ 風
  → #10 壁キック「バン」＋粉塵
  → #11 風切り
  → #12 風切り「ヒュー」
  → #13 着地「ドスン」＋瓦の擦れ
  → #14 風切り＋スカーフ（BGMクライマックス）
  → #15 スカーフ「バサッ」
  → #16 瓦の滑り「キュッ」
  → #17「コロコロ…コロ…」→ 静寂 → 鈴「チリン」
  → #18「ニャッ」→ 鈴「チリン」→ 終
```
- BGM は H3 では入れない（`non_diegetic_music: N/A` 相当）。**編集で後載せ**。
- 環境音の統一：蒸気の海の低いうねり／屋根の弁が刻むリズム／遠い蒸気笛。

---

## 6. 参照画像の割り当て（カット別・R2V は最大3枚）

| 素材 | 参照 1 | 参照 2 | 参照 3 | 備考 |
|---|---|---|---|---|
| sp01 J1 | `ref_zeff_full` | `env_night_sky` | — | 逆光シルエット。顔は見せない |
| sp02 博士① | `ref_dr_full` | `ref_dr_face` | `env_roof_lab` | 台詞あり。環境は**屋上ラボ前**に変更（世界観 v2 の推奨） |
| sp03 リラ① | `ref_lyra_full` | `ref_lyra_face` | `env_night_sky` | 翼展開→上昇 |
| sp04 ゼフ④ | `ref_zeff_full` | `ref_zeff_face` | `ref_steamheart`＋`env_course_panorama` | **4枚**になるので、まず 3 枚（full＋steamheart＋env）で試す。顔は full で代替可 |
| sp05 ゼフ⑥ | `ref_zeff_full` | `env_course_panorama` | — | プロフィール |
| sp06 P1 | `ref_zeff_full` | `env_detail_railing` | — | |
| sp07 P2 | `ref_zeff_full` | `env_detail_steam_pipe` | — | |
| sp08 P3 | `ref_zeff_full` | `env_detail_iron_beam` | — | |
| sp09 P4 | `ref_zeff_full` | `env_course_panorama` | — | |
| sp10 P5a | `ref_zeff_full` | `env_detail_brick_wall` | — | ブーツのアップ。顔なし |
| sp11 P5b | `ref_zeff_full` | `env_detail_brick_wall` | — | |
| sp12 P6 | `ref_zeff_full` | `env_detail_chimney` | — | |
| sp13 P7 | `ref_zeff_full` | `env_course_panorama` | — | |
| sp14 ゼフ② | `ref_zeff_full` | `ref_zeff_face` | `ref_steamheart`（＋env） | 3 枚で試し、ハートの形が崩れるなら `sp26`（ハート無し） |
| sp15 ゼフ③ | `ref_zeff_full` | `ref_zeff_face` | `env_course_panorama` | |
| sp16 E1 | `ref_steamheart` | `ref_candela_full` | `env_detail_copper_roof` | 前足のみ写す |
| sp17 カンテラ① | `ref_candela_full` | `ref_candela_face` | `ref_steamheart`（＋env） | 3 枚で試す |
| （集合・KV） | `kv_steamheart` | — | — | **I2V**（開始フレーム固定）で使う |

> 補足：`ref_*_face` は「顔を大きく見せるカット」でのみ使う。全身＋顔の 2 枚は 10 検証で有効だったが、**アニメ背景×アニメキャラ**では同一性が落ちる可能性があるため、パイロットで「full のみ」との比較も行う。

---

## 7. 読み替え語彙（v3.1 の英語プロンプト → v4）

| v3.1（旧） | v4（世界観 v2） |
|---|---|
| `slate rooftops` / `slate roof tiles` | **`verdigris-green copper rooftops` / `verdigris copper roof panels with brass seams`** |
| `gas lamps` / `gas-lit` | **`vapor lamps (glass globes filled with glowing amber vapor)`** |
| `cobblestone street` | **`the sunken street under the sea of white steam`**（通りは使わない：#2 は屋上ラボ前） |
| `streets far below` | **`the sea of white steam far below, glowing amber from the sunken streets`** |
| `full moon` / `clear night sky` | **`a big softened moon behind drifting steam, with a halo`** |
| `clock tower / water tower / factory chimneys / iron arch bridge` | そのまま（世界観 v2 のランドマーク） |
| 歯車の描写 | **書かない**（管・丸い弁・圧力計・ガラス玉の曲線で描く） |
| 背景の緑 | 彩度を落とした**緑青**（カンテラの瞳のエメラルド `#3FE08A` と分ける） |
| シアン `#46E0FF` / クリムゾン `#D0312D` | **背景に使わない**（キャラ・純粋な発光蒸気の専用色） |

**共通スタイルタグ（参照画像生成用）**
```
2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy, clean bold line art,
painterly lighting, verdigris-green copper roofs, vapor lamps with glowing amber vapor,
deep navy night sky, drifting white steam, a softened moon with a halo
```

**Identity lock 文（各カットのプロンプトに必ず入れる）**
| キャラ | 固定文 |
|---|---|
| 博士 | `short round old inventor, big cloud-like white mustache, brass goggles on his forehead, burnt-brown leather apron, round copper boiler backpack with one short smokestack, wrench-shaped cane` |
| ゼフ | `slim 17-year-old thief, messy chestnut-brown hair, amber eyes, cocky grin with a tiny fang, cropped deep-teal hooded jacket, thick long crimson-red scarf, cream gloves, cream-and-brown boots` |
| リラ | `porcelain-white android girl, short silver-white bob, white knee-length dress with gold trim, glowing cyan core on her chest, large brass wings with glowing cyan edges, white boots` |
| カンテラ | `chubby black-and-white tuxedo cat, big green eyes, white chest and muzzle and front paws, brass bell collar` |
| ステームハート | `round brass orb with glowing cyan cores and a small valve on top, thin wisp of white steam` |

---

## 8. 尺のバリエーション

| 調整 | 変化 | 合計 |
|---|---|---|
| **v4 基本（#1〜#18）** | — | **66秒** |
| **チェイス・レイヤー 3 本（§12：sp19 / sp28 / sp30）を挿入** | +9秒 | **75秒（推奨・追跡が映像に乗る）** |
| 上記＋`sp29`（振り返り） | +2秒 | 77秒 |
| 冒頭に `sp18` ステームハート①（台座で光る 4秒）を追加 | +4秒 | 70秒 |
| #7 と #8 の間に `sp19` リラ②滑空（1.3倍で3秒） | +3秒 | 69秒 |
| ラストに `sp20` カンテラ⑤去っていく（4秒） | +4秒 | 70秒 |
| 60秒に締める：`sp19` なし＋早送り 1.5 倍化＋#10/#11 を各2秒 | 約 −3秒 | 約63秒 |
| さらに #5〜#8 を 2 秒に短縮 | −4秒 | 約59秒 |

→ **おすすめは 66秒**（`sp18` の追加は好みで。アイテム紹介が入ると「盗まれた子」が伝わりやすい）。

---

## 9. オプション・拡張カット（生成は任意）

| ID | 内容 | 秒 | 置き場所 | 参照 | 備考 |
|---|---|---|---|---|---|
| `sp18` | ステームハート① 台座で脈打つように光る | 4 | 冒頭（#1 の前） | steamheart ／ env_roof_lab | 導入。台詞なし |
| `sp19` | リラ② 滑空（夜の空を一直線） | 3（1.3倍） | **#5 の後**（§12 チェイス） | lyra ／ env_night_sky | 追跡の実体。75秒版で採用 |
| `sp28` | リラ降下・接近（屋根の後方へ） | 3 | **#8 の後**（§12） | lyra＋lyra_face ／ env_course_panorama | 距離が詰まる＝エスカレーション |
| `sp29` | ゼフの振り返り（反応） | 2 | #12 の後（§12-2） | zeff＋zeff_face ／ env_course_panorama | `sp30` とどちらか一方でよい |
| `sp30` | 2ショット追走（手前ゼフ＋奥上空リラ） | 3 | **#9 の後**（§12） | zeff＋lyra ／ env_course_panorama | **未検証の2人構成**・パイロットで確認 |
| `sp20` | カンテラ⑤ 去っていく（後ろ姿） | 4 | #18 の後 | candela＋steamheart ／ env_detail_railing | オチの余韻 |
| `sp21` | ゼフ⑤ 猫にエサ（2人ショット） | 5 | 前半（#4 の後など） | zeff＋candela ／ env_course_panorama | **カンテラ横取りの伏線**（推奨） |
| `sp22` | リラ③ 猫を見つけて止まる（2人） | 5 | #11 の後など | lyra＋candela ／ env_course_panorama | ギャグ |
| `sp23` | 博士④ 早送り・走る | 3（1.3倍） | #2 の後 | dr ／ env_roof_lab | 追走のコミカル |
| `sp24` | E1a ハートだけ転がる（`sp16` の代替） | 3 | #17 代替 | steamheart ／ env_detail_copper_roof | 前足が崩れた時 |
| `sp25` | P7alt 着地クラウチング（`sp13` の代替） | 3 | #13 代替 | zeff ／ env_course_panorama | 前転が崩れた時 |
| `sp26` | ゼフ②（heart なし）（`sp14` の代替） | 4 | #15 代替 | zeff ／ env_course_panorama | ハートの接触が崩れた時 |
| `sp27` | ステームハート③ リラとの呼応 | 4 | 拡張（90秒版） | steamheart＋lyra ／ env_roof_lab | ドラマ拡張 |

---

## 10. 未検証リスクと検証計画（パイロット 3 本）

| リスク | 内容 | 検証方法 |
|---|---|---|
| **R1 絵柄** | **アニメ背景×アニメキャラ** の R2V は未検証（09/10 は実写背景×アニメ人物）。キャラが背景に溶ける／同一性が落ちる可能性 | パイロットで「full のみ」「full＋face」を比較 |
| **R2 台詞** | 日本語セリフの明瞭度・口パクが未検証 | `sp02`（博士の叫び）で聴取。NG なら台詞なし＋後付け |
| **R3 小物** | 手で抱える orb（`sp04` / `sp14`）、猫の口にくわえる orb（`sp17`）は接触が崩れやすい | パイロットに `sp17` を入れて確認（口＋小物） |
| **R4 回転・接地** | 前転（`sp13`）・着地は破綻しやすい | 代替 `sp25` を用意（設計済み） |
| **R5 カメラ** | 急寄り（`B'`）は 09/10 で成立したが、**台詞と同時**は未検証 | `sp02` で「静止」と「急寄り」の 2 案を比較 |

### パイロット 3 本（推奨）
| 素材 | 目的 | 参照 | 備考 |
|---|---|---|---|
| **sp02** 博士①怒る | R1＋R2＋R5（アニメ背景・日本語台詞・急寄り） | dr_full＋dr_face＋env_roof_lab | 静止版と急寄り版の 2 本 |
| **sp01** J1 大ジャンプ | 基準カット（絵柄・スケール・シルエット） | zeff_full＋env_night_sky | 台詞なし |
| **sp17** カンテラ① | R3＋R5（口＋小物・snap zoom・小動物） | candela_full＋candela_face＋steamheart＋env_detail_railing | 鳴き声のみ |

→ 3 本（＋比較版 2 本＝計 5 本）で約 12〜15 分（ウォーム）。ここで R1〜R5 を判定してから残り 12 本へ。

**追加（§12 チェイス）**：`sp30`（2ショット追走）も**パイロットに含める**（2人＋空を飛ぶ 1 人という未検証の組み合わせ。+1 本）。NG なら `sp30` を落として `#5b`＋`#8b`＋`sp29` のソロ挿入に切替。

---

## 11. 制作パイプライン（この順で進める）

| 段 | 内容 | 出力 |
|---|---|---|
| P0 | `assets/` に参照画像を用意（キャラシートから切り出し or 再生成、W3 を 6 パネルに切り出し、`env_*` 命名） | `assets/*.png` |
| P1 | プロンプト（自然言語 1 本）と manifest を作る | `prompts/sp_*.txt`, `prompts/sp_manifest.json` |
| P2 | cond エンコード（R2V） | `$XEPI_ROOT/cond_r2v/sp*.pt`（**消さない**） |
| P3 | パイロット 3 本＋比較版 → 判定 → 修正 | `results/` |
| P4 | 残り 14 本（＋代替）を生成 | `$XEPI_ROOT/ComfyUI/output/pih3/sp*.mp4` |
| P5 | 評価（strips・VLM・聴取） | `qa/` |
| P6 | 編集（トリム・速度・タイトル・BGM） | `results/` |
| P7 | WF 化・記録・commit | `../workflows/` など |

**実行コマンド（P2 以降・09/10 と同じ経路）**
```bash
# 参照画像は ComfyUI の input 配下に置く（spec の images は input からの相対パス）
mkdir -p "$XEPI_ROOT/ComfyUI/input/steamheart"
cp assets/*.png "$XEPI_ROOT/ComfyUI/input/steamheart/"

# spec（1 cond = 1 json）: prompts/steampunk_parkour/specs/sp02_dr_angry.json
#   {"name":"sp02_dr_angry","prompt_file":"prompts/steampunk_parkour/sp02_dr_angry.txt",
#    "width":864,"height":480,"length":124,"ref_image_size":"match",
#    "images":["steamheart/ref_dr_full.png","steamheart/ref_dr_face.png","steamheart/env_roof_lab.png"],
#    "guides":[]}

# cond エンコード（R2V）
python3 ~/xePiflowH3-B65/scripts/encode_r2v_cond.py sp02_dr_angry \
  prompts/steampunk_parkour/specs/sp02_dr_angry.json

# 生成（1本・864x480/124f/seed42）
UNET=Singularity LORA=ref2v_turbo_4step STEPS=4 COND_TYPE=r2v COND_NAME=sp02_dr_angry \
  python3 ~/xePiflowH3-B65/scripts/run_h3_standard.py sp02_dr_angry 864 480 124 42
```
- 出力：`$XEPI_ROOT/ComfyUI/output/pih3/sp02_dr_angry_00001_.mp4`
- cond：`$XEPI_ROOT/cond_r2v/sp02_dr_angry.pt`（**消さない**）
- 命名規約：`prompts/steampunk_parkour/<name>.txt`、`prompts/steampunk_parkour/specs/<name>.json`、`assets/*.png` → `input/steamheart/`、cond 名 `<name>`

### cond 名（案）
| cond 名 | 素材 | 参照数 |
|---|---|---|
| `sp01_j1` | J1 大ジャンプ | 2 |
| `sp02_dr_angry` | 博士①怒る | 3（静止版・急寄り版でプロンプト差し替え） |
| `sp03_lyra_rise` | リラ①翼展開→上昇 | 3 |
| `sp04_zeff_run` | ゼフ④抱えて走る | 3 |
| `sp05_zeff_sprint` | ① スプリント | 2 |
| `sp06_vault` | ② レールヴォルト | 2 |
| `sp07_slide` | ③ スライド | 2 |
| `sp08_balance` | ④ レールバランス | 2 |
| `sp09_gapjump` | ⑤ ギャップジャンプ | 2 |
| `sp10_wallkick_foot` | ⑥a 壁キック足元 | 2 |
| `sp11_wallkick_leap` | ⑥b 壁から跳ぶ | 2 |
| `sp12_drop` | ⑦ ドロップ | 2 |
| `sp13_roll` | ⑧ ランディングロール | 2 |
| `sp14_pose` | ゼフ②決めポーズ | 3 |
| `sp15_slip` | ゼフ③ズッコケ | 3 |
| `sp16_orb_roll` | E1 転がるハート＋前足 | 3 |
| `sp17_candela` | カンテラ①ドヤ顔 | 4→3 で試す |
| `sp18_heart_glow`（任意） | ステームハート① 台座 | 2 |
| `sp19_lyra_glide`（任意） | リラ②滑空 | 2 |
| `sp20_candela_away`（任意） | カンテラ⑤去っていく | 3 |
| `sp21_zeff_feed`（任意） | ゼフ⑤猫にエサ（2人） | 3 |
| `sp22_lyra_cat`（任意） | リラ③猫を見つける（2人） | 3 |
| `sp23_dr_run`（任意） | 博士④早送り・走る | 2 |
| `sp24_orb_only`（代替） | E1a ハートのみ | 2 |
| `sp25_land_crouch`（代替） | 着地クラウチング | 2 |
| `sp26_pose_noheart`（代替） | ゼフ②（ハートなし） | 2 |
| `sp27_heart_sync`（拡張） | ステームハート③ リラと呼応 | 3 |
| `sp28_lyra_dive`（チェイス） | リラ降下・接近 | 3 |
| `sp29_zeff_glance`（チェイス） | ゼフの振り返り | 3 |
| `sp30_chase_2shot`（チェイス） | 2ショット追走 | 2（**要パイロット**） |

---

## 12. チェイス・レイヤー（追跡の挿入案 v4.1）— 2027-01-01 追加

**問題**：v4 のパルクール区間（#5〜#13）は**ゼフのソロ 9 カット**で、リラは #3 の宣言で出るだけ。**「追われている」手応えが映像に乗らない**（台詞と BGM だけになる）。
**方針**：パルクール区間は**ゼフのソロを主役のまま**（1 カット 1 動作・真横・静止は維持）にして、**間に短い追跡カットを挿す**（挿入方式）。ゼフのカットにリラを混ぜないので、09/10 の検証済みの型を壊さない。

### 12-1. 挿入カット（3 本＝+9 秒 → **75 秒版**）

| 挿入位置 | ID | 内容 | 秒 | カメラ | 参照 | 演出の役目 |
|---|---|---|---|---|---|---|
| #5 の後 | **#5b `sp19`** リラ②滑空 | 夜空を一直線に滑空。翼を広げ、白い蒸気を引く。**左→右** | 3（1.3倍） | A（真横・静止） | lyra_full／env_night_sky | 追跡の宣言→**追跡の実体**へ。ゼフと同じ方向に飛ぶ＝同じコース上にいる |
| #8 の後 | **#8b `sp28`** リラ降下・接近 | 屋根の後方へ**降りてくる**／宙で止まる。翼は開いたまま、コアが明るい。**距離が詰まった**ことを示す | 3 | A'（やや俯瞰） | lyra_full＋lyra_face／env_course_panorama | **エスカレーション**（1 回目より近い）。パルクールの「次が危ない」という圧 |
| #9 の後 | **#9b `sp30`** 2ショット追走 | **手前**を走るゼフ（中景）＋**奥の上空**にリラ（小さく）。Zeff が一瞬だけ**振り返る** | 3 | A（静止・やや引き） | zeff_full＋lyra_full／env_course_panorama（**2人＝3枚**） | 追跡の**同時性**。10 検証の「新要素が画面に入る」型（depth の条件）に合致 |

**タイムライン（75 秒版）**
```
#1 0:00-0:04  #2 0:04-0:09  #3 0:09-0:14  #4 0:14-0:19
#5 0:19-0:22  スプリント
#5b 0:22-0:25 リラ滑空（sp19）      ← +3
#6 0:25-0:28  レールヴォルト
#7 0:28-0:31  スライド
#8 0:31-0:34  レールバランス
#8b 0:34-0:37 リラ降下（sp28）      ← +3
#9 0:37-0:41  ギャップジャンプ
#9b 0:41-0:44 2ショット追走（sp30） ← +3
#10 0:44-0:46 #11 0:46-0:48 #12 0:48-0:52 #13 0:52-0:55
#14 0:55-0:59 大ジャンプ（sp01再）
#15 0:59-1:03 決めポーズ
#16 1:03-1:08 ズッコケ
#17 1:08-1:11 転がるハート
#18 1:11-1:15 カンテラ（終）
```

### 12-2. 追加オプション（追跡の決着・+2〜+6 秒）

| 位置 | ID | 内容 | 秒 | 役目 |
|---|---|---|---|---|
| #12 の後 | `sp29` ゼフの**振り返り（反応）** | 走りながら肩越しに後ろを見て、前を向き直る | 2 | 追われている実感（反応の 1 ショット）。`sp30` とどちらか一方でよい |
| #18 の後 | `sp22` リラ③**猫を見つけて止まる**（既存プロンプト） | 「……猫です。かわいい。」で追跡を忘れる | 4 | **追跡の決着（オチの二段目）**。カンテラのドヤ顔→リラが猫に惚けて終わる |

### 12-3. 追加カットのプロンプト要点（英語・R2V 用の下書き）

- **#5b / `sp19` リラ②滑空**：`medium wide shot, the porcelain-white android girl glides through the night sky above the steam city from left to right, her large brass wings spread wide with glowing cyan edges, thin white steam jets trailing behind her, silver-white bob and dress hem streaming back, calm focused face, the sea of white steam and amber city lights far below, a big softened moon, static camera`
- **#8b / `sp28` リラ降下**：`medium shot, the android girl descends from the night sky toward a verdigris-green copper rooftop, her brass wings spread and glowing cyan edges, white steam jetting downward, she hovers just above the roof and looks down at the roof ahead of her, the sea of white steam below glowing amber, slightly high angle, static camera`
- **#9b / `sp30` 2ショット追走**：`wide side shot, in the foreground the slim thief in a long crimson scarf runs left to right along verdigris copper rooftops holding a glowing cyan orb at his chest, far behind him in the night sky the winged android girl glides after him as a small white-and-cyan figure, he glances back over his shoulder for a moment, the sea of white steam below, a big softened moon with a halo, static camera`

### 12-4. 注意・リスク

- **`sp30`（2人）は未検証の組み合わせ**（同一画面に 2 人＋空を飛ぶ 1 人。09 検証の 2人カット `f2_crossing` は同じ地面に立つ 2 人だった）。**パイロットに追加**して確認。崩れる場合は `sp30` をあきらめ、`#5b`＋`#8b`＋`sp29` の**ソロ挿入だけ**で追跡を成立させる（+8 秒）。
- 方向は全カット**左→右**を維持（リラも左から右へ。追い抜く/横切る動きは入れない）。
- リラの翼と蒸気は**背景の空に溶けやすい**（白＋シアン×藍空）。`sp19` はシルエット気味＋コアの光で読ませる。
- 既存 #3（宣言）→ #5b（滑空）→ #8b（降下）→ #9b（同時）→（`sp22` 決着）で**1 本の追跡線**になる。ゼフ側は #16 のズッコケで崩れる。

---

## 13. 決定事項・出典

- キャラ設定：`../draft/スチームパンクパルクール/Characters.md`（v3）
## v3 台本（構成の再構築・2027-01-01）

v2 の全体検品（`qa/STRUCTURE_AUDIT_v2_ja.md`）で見つかった構成の穴（動機の不在・猫の予兆ゼロ・
因果の飛躍・ACT2 の単調・台詞 47 秒空白・終盤の無音と報いの欠如・主人公の薄さ・博士の置き去り）を
埋めるため、**4 幕 38 カット・約 119 秒**に組み替えた。正本は [`../PLAN_v3_ja.md`](../PLAN_v3_ja.md) §3。

| 幕 | 内容（v3 の追加点は太字） |
|---|---|
| ACT1 忍び込み | 俯瞰 → **ゼフが屋根を這って忍び込む（動機）** → **物陰のカンテラ（予兆）** → orb の脈 → 博士の自慢（**「世界にたったひとつの…」**）→ 盗み → 激怒 → リラ起動 → 宣言 → **猫にエサ（伏線）** |
| ACT2 追跡 | 逃走 → 大ジャンプ（ACT1 から移動）→ 滑空 → vault → slide → **真上にリラの影** → **リラ「……速い。」** → gapjump → 2 ショット → 振り返り → 壁キック → ドロップ/ロール |
| ACT3 崩壊 | 大ジャンプ → 決めポーズ → ズッコケ → orb 転がる → **猫が orb をくわえる（因果の補完）** → リラの手 → ドラヤ顔 |
| ACT4 収束 | ゼフ視線 → **肩をすくめて笑う（受容）** → リラ首かしげ → リラが猫に止まる → **博士の安堵** → カンテラが去る → **猫＋orb のエンドカード** |

- 台詞 6 本（`sp33` 改訂・`sp51`・`sp21` 追加）。無音は 2 カット（`sp32`・`sp14`）のみ。
- 感情の弧：ゼフ（強がり→焦り→受容）／リラ（義務→興味→人間味）／博士（愛着→怒り→安堵）／カンテラ（観察→横取り→満足）。
- 削除：`sp08_balance`・`sp28_lyra_dive`（反復）／`sp41_endcard` は `sp48_endcard_cat` に差替。

---

- 世界観：`../draft/スチームパンクパルクール/世界観イメージ/README.md`（v2「スチームヴェイル」）
- 元台本：`../draft/スチームパンクパルクール/ストーリー/README.md`（v3.1）
- クリップ別プロンプト（v3.1 書式）：各キャラの `clips/プロンプト集.md`（本 v4 では自然言語に変換して `prompts/` へ）
- 検証エビデンス：`~/xePiflowH3-B65/docs/verification/09_fast_motion_short/`（パルクール・急寄り・I2V継続）、`.../10_shot_direction/`（演出深度・2段カメラ）、`.../08_thirdparty_ext/`（Singularity V3）
- **ゼロベース刷新の決定**：`docs/verification/10_shot_direction/SHOT_DIRECTION_RESULTS_ja.md` §14（2026-12-30）— 本作のキャラ・舞台は新規デザインであり、09/10 の検証素材（`film_steam`）は使わない。

