# 03. リラ（LYRA-07）— Lyra

> **「発見。盗人サン、追跡します。」** — 空を飛ぶ、真面目なからくり少女。追うたびに「人間」になっていく

- 共通ルール・H3運用： [../Characters.md](../Characters.md)
- 検討メモ： [メモ.md](メモ.md)
- 参照画像プロンプト： [ref/参照画像プロンプト.md](ref/参照画像プロンプト.md)
- H3クリップ用プロンプト： [clips/プロンプト集.md](clips/プロンプト集.md)

---

## 基本情報

| 項目 | 内容 |
|---|---|
| 名前 | リラ（Lyra）／型式 LYRA-07 |
| 年齢 | 外見18歳ほど |
| 身長 | 158cm |
| 役割 | 博士が作った女性型アンドロイド。盗賊ゼフを追う。背中の翼で飛べる |
| 名前の由来 | 夜空に輝く琴座（Lyra）。夜の星のように光る |
| 形言語 | 左右対称の翼（広がる台形）＋卵形の顔 |
| 主色 | 磁器ホワイト＋金＋シアン発光 |

---

## 魅力の核

- **ギャップ**：感情がないはずのアンドロイドなのに、真面目すぎてちょっと天然。真顔でズレたことを言う。追跡中に猫を見つけると、つい「……猫です。かわいい。」と足を止めてしまう（**プログラム外の反応**）。
- **変化**：感情が高ぶると、胸のコアが明滅する。嬉しいとふわっと明るく、戸惑うとチカチカ。**コアの光＝心のバロメーター**。感情が限界を超えると、目尻から白い蒸気が「プシュッ」と漏れる（からくり式の涙）。
- **愛らしさ**：翼を閉じると白いマントのように背中に垂れる。ふわりと着地するたび、白い蒸気がふわっと広がる。

## 癖・口癖

- 口癖：「〜です」「〜します」「お父様」
- ゼフを最初は「盗人サン」→ 途中から「ゼフ」と呼ぶ。
- 猫を見つけると追跡を忘れて止まってしまう。

## 決めゼリフ集（確定）

| シーン | セリフ | 声の演出 | 対応クリップ |
|---|---|---|---|
| 発見・追跡開始 | 「発見。盗人サン、追跡します。」 | 静かに、淡々と | ①テストクリップ |
| 猫を見つけて | 「……猫です。かわいい。」 | 追跡の途中なのに、ぽつりと | ③猫を見つけて止まる |
| 感情のバグ | 「……胸が、あたたかいです。これは、なんですか。」 | 戸惑い、声が少し震える | ④感情のバグ（蒸気の涙） |
| 報告 | 「……お父様。あの人は、予測できません。」 | 少し困ったように | ⑤報告：お父様へ |
| 警告（未クリップ） | 「盗人サン、止まりなさい。……止まれ、と言っています。」 | 丁寧だが、有無を言わせない | — |
| 照れ・否定（未クリップ） | 「わ、わたしは、バグってなんか、ないです。」 | 早口で焦って否定 | — |
| ラスト（未クリップ） | 「ゼフ。……返しなさい。返したく、ない、です。」 | 初めて名前を呼ぶ、小さな声 | — |

※ H3では1ショット1セリフ・短く。上のセリフは4〜5秒のクリップに収まる長さ。

## 欲求と恐れ

- 欲求：お父様の役に立つこと。本当は「胸のこの光が何なのか」を知りたい。
- 恐れ：使命を果たせないこと。そして、感情が「バグ」なのではないかということ。

## 関係性

- **博士**：大好きな「お父様」。でもたまに工具を差し出されて戸惑う。
- **ゼフ**：初めて出会った「予測できない相手」。追ううちに興味が湧いていく。
- **カンテラ**：猫。見つけると追跡を忘れる。

---

## デザイン仕様

- **形**：左右対称の翼（広がる台形）＋卵形の顔。すらりとした細い体。シルエットは「翼＋白いワンピース」。
- **顔**：外見18歳ほどの少女。銀白の短いボブ、穏やかで澄んだ**青く光る瞳**。口は小さく表情は控えめ（リップシンクも控えめで済む）。
- **体**：磁器のような白い肌。関節は**肘と膝に金のリング**（それだけ）。胸に**手のひら大の青く光るコア**（＝ステームハートの小型の分身）。
- **衣装**：白い膝丈のAライン・ワンピース（金の縁取りと金のベルト）。白いブーツ。
- **翼**：背中に**硬い真鍮の骨組みの翼2枚**。パネルは不透明の白、縁がシアンに発光。畳むと白いマント状になり、飛ぶときだけ大きく開く。

### カラーパレット
| 用途 | 色 | HEX |
|---|---|---|
| 肌・ドレス | 磁器白 | `#F4F0E6` |
| 金具・関節・翼の骨組み | 真鍮金 | `#C9972E` |
| コア・翼の縁・瞳の発光 | シアン | `#46E0FF` |

### コアの光パターン（確定）— 感情のバロメーター
| 感情・状態 | コアの光 | H3プロンプト表現 |
|---|---|---|
| 通常 | 静かにゆっくり脈打つ | the cyan core pulses softly and slowly |
| 興味・うれしい | ふわっと明るくなる | the cyan core glows a little brighter |
| 戸惑い | チカチカと不規則に瞬く | the core flickers rapidly and unevenly |
| 感情が限界（涙） | 強く明滅して、目尻から白い蒸気がプシュッ | the core flickers rapidly … a small puff of white steam escapes from the corner of one eye |
| 使命モード（追跡） | 一度キュッと強く光って、一定に保つ | the cyan core flashes once brightly, then holds steady |

### 翼の状態パターン（確定）
| シーン | 翼 | H3プロンプト表現 |
|---|---|---|
| 普段 | 閉じて白いマント状に垂れる | folded downward like a white cape |
| 展開 | カチッと開いて左右に広がる | unfold and open wide with a light metallic click |
| 滑空 | 大きく広げて風を受ける | spread wide, gliding |
| 着地・収納 | ゆっくり閉じてマントに戻る | slowly fold back into a cape |
| 驚き・うれしい | 翼がピクッと小さく動く | the wings twitch slightly |

※ 大原則：**1ショットにつきコアの変化は1つ、翼の状態変化は1つ**。

### 表情・仕草のチャームポイント
| シーン | 仕草 |
|---|---|
| 通常 | 真顔でまっすぐ見る。瞬きが少ない |
| 戸惑い | 小首をかしげる＋眉をわずかにひそめる |
| 興味・好奇心 | 瞳がきらりと明るくなる＋少し身を乗り出す |
| 蒸気の涙 | 胸に手を当てる＋目尻から白い蒸気が「プシュッ」 |
| 猫を見つけた時 | 動きがピタッと止まって、じっと見つめる |
| 照れ・否定 | 早口になる＋視線が泳ぐ（未クリップ） |

### 音の署名
- 声：静かで丁寧な少女の声、一定のテンポ。
- 効果音：コアの澄んだハム音、翼の「カチッ」という展開音、蒸気ジェット「シューッ」。

### 動き・早送りポイント
- ふわりと浮く→ジェット噴射で一直線に滑空→着地。早送りでも翼のシルエットが保てる。
- 地上では滑るようなステップ。
- 横移動の滑空素材は `clips/プロンプト集.md` ②。

### H3での見せ方
- 顔はアップ〜中景。飛行は全身〜中景で翼のシルエットを見せる。
- 夜の空に白＋シアン発光で最も目立つ。
- 感情の見せ場＝**コアの明滅**（1ショット1変化として使える）。

---

## 素材・プロンプト一覧

| 種類 | 内容 | ファイル |
|---|---|---|
| 参照画像 | 全身3/4・顔アップのプロンプト＋生成チェック | [ref/参照画像プロンプト.md](ref/参照画像プロンプト.md) |
| H3クリップ | ①翼展開→上昇（テスト）／②滑空（早送り素材）／③猫を見つけて止まる／④感情のバグ（蒸気の涙）／⑤報告：お父様へ | [clips/プロンプト集.md](clips/プロンプト集.md) |

### 参照画像プロンプト（全身3/4・要約）

```
[STYLE] 2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy, clean bold line art, painterly lighting, warm color accents, plain light grey background

Character reference image of Lyra (LYRA-07), a gentle female android who looks like an 18-year-old girl, slender, smooth porcelain-white skin, short silver-white bob hair, calm glowing cyan eyes, small mouth, a palm-sized glowing cyan core set in her chest, gold ring joints only at her elbows and knees. She wears a simple white knee-length A-line dress with gold trim and a gold belt, white boots. On her back two large rigid brass wings with opaque white panels and glowing cyan edges, folded downward like a white cape. Color palette: porcelain white, brass gold, glowing cyan. Full body, three-quarter view facing the camera, neutral standing pose, arms relaxed, entire body visible from head to toe, plain light grey background, no other characters, no text
```

※ 顔アップ版は [ref/参照画像プロンプト.md](ref/参照画像プロンプト.md) ②参照。

## H3 Identity lock（毎回のプロンプトに入れる固定文）

```
slender young woman android, porcelain-white skin, short silver-white bob, glowing cyan eyes, glowing cyan core on chest, simple white knee-length dress with gold trim, gold ring joints at elbows and knees, white boots, two rigid brass wings with white panels and glowing cyan edges
```
