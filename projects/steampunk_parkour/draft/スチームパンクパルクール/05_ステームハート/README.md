# 05. ステームハート — 蒸気式永動機関

> 博士が「わが子」と呼ぶ、蒸気の心臓。盗まれるアイテム（マクガフィン）

- 共通ルール・H3運用： [../Characters.md](../Characters.md)
- 検討メモ： [メモ.md](メモ.md)
- 参照画像プロンプト： [ref/参照画像プロンプト.md](ref/参照画像プロンプト.md)
- H3クリップ用プロンプト： [clips/プロンプト集.md](clips/プロンプト集.md)

---

## 基本情報

| 項目 | 内容 |
|---|---|
| 正式名 | 蒸気式永動機関「ステームハート」 |
| 通称 | ステームハート／博士は「わが子」と呼ぶ |
| 所有者 | パフィントン博士 |
| 大きさ | 手のひら大の丸い球 |
| 物語上の役割 | 盗まれるアイテム。ゼフが盗み、リラに追われ、最後にカンテラがさらっていく |
| 名前の由来 | 蒸気で動く「心臓」。リラの胸のコアの原型 |
| 形言語 | 丸い球（シンプルな1つのシルエット） |
| 主色 | 真鍮金＋シアン発光 |

## 物語上の魅力

- **見た目が「心臓」**：真鍮の丸い球のなかで、青い光が脈打つように明滅する。
- **リラとのつながり**：リラの胸のコアと同じシアンの光。リラのコアは、このステームハートを小型化した「妹分」。だからリラがコアの光に引き寄せられるのは、家族を探すようなもの。**近づくとふたつのコアが同じリズムで明滅する**（→ `clips/プロンプト集.md` ③）。
- **裏切り者を照らす光**：最後、カンテラがくわえて去るとき、青い光が暗い屋根の上でぽつんと灯る。
- **博士の愛情**：ただの発明品ではなく「わが子」。盗んだゼフも、その光の美しさに一目で惹かれる。

---

## デザイン仕様

- **形**：手のひら大の丸い真鍮の球。シンプルな1つのシルエット。
- **ディテール**：シンプルな刻印の帯が一周。丸い窓から**シアンに光るコア**がのぞく。上の小さな弁から細い白い蒸気が1筋立ちのぼる。
- **発光**：脈打つように明滅する。

### カラーパレット
| 用途 | 色 | HEX |
|---|---|---|
| 外殻 | 真鍮金 | `#C9972E` |
| コアの発光 | シアン | `#46E0FF`（リラのコアと同色） |
| 影 | 銅 | `#9A6A2A` |

### 発光パターン（確定）— ステームハートの「感情」
| 状態 | 光り方 | 音 | H3プロンプト表現 |
|---|---|---|---|
| 通常（台座に載っている） | ゆっくり脈打つように明滅 | 澄んだハム音、小さな「トクン、トクン」 | the cyan core pulses softly and slowly like a heartbeat |
| 近づかれる・触れられる | ぐっと明るく、安定して光る | ハム音が少し高く大きくなる | the light swells and glows brighter and steadier |
| ゼフに抱えられて移動 | 明るく揺らめく | ハム音＋蒸気の「シュー」 | the cyan glow lights his face as it is carried |
| 博士が掲げて自慢 | 誇らしげに明るく | 澄んだハム音 | the cyan core glows brighter |
| リラのコアと同調 | 同じリズムで明滅し、一緒に明るくなる | 2つのハム音が重なって和音になる | the two cyan lights pulse in sync and glow in unison |
| カンテラにくわえられる | 青い光が白いマズルと鈴・柵を照らす | 鈴の音といっしょに | the orb's cyan glow lights his white muzzle |

※ 大原則：**1ショットにつき光の変化は1つ**。

### 蒸気の筋
| 状態 | 蒸気 | H3プロンプト表現 |
|---|---|---|
| 通常 | 細い白い筋が1筋、まっすぐ立ちのぼる | a thin wisp of white steam rises steadily from the tiny valve |
| 反応（光が強まる） | 「プシュッ」と1回ふくらんで高くなる | the thin wisp of steam puffs once and rises a little higher |

### 音の署名
- 澄んだハム音（リラのコアと同じ音）。
- かすかな蒸気の「シュー」。
- 脈打つような小さな「トクン、トクン」。

### 動き
- 置いてあるときは、コアがゆっくり明滅する。
- 持ち上げられると、光が少し強くなる。
- くわえられると、猫の口元を青く照らす。

### H3での見せ方
- 単品の参照画像を1枚用意（`ref/ステームハート.png`）。
- 登場カットでは `<Subject 1>` などとして参照画像を割り当てる。
- 発光は「1ショット1変化」（明滅→強くなる、など）に留める。
- 置いてあるカットでも、台座・屋根などの環境画像を別途渡す（アイテム単体の参照だけでは夜の環境は出ない）。

---

## 素材・プロンプト一覧

| 種類 | 内容 | ファイル |
|---|---|---|
| 参照画像 | 単品のプロンプト＋生成チェック | [ref/参照画像プロンプト.md](ref/参照画像プロンプト.md) |
| H3クリップ | ①台座に載って光る（テスト）／②光が強まる（挿入カット）／③リラとの呼応 | [clips/プロンプト集.md](clips/プロンプト集.md) |
| H3クリップ（他キャラ） | 登場カット一覧（博士②・ゼフ④・カンテラ①③⑤） | [clips/プロンプト集.md](clips/プロンプト集.md) の「登場カット一覧」 |

### 参照画像プロンプト（単品・要約）

```
[STYLE] 2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy, clean bold line art, painterly lighting, plain light grey background

Item reference image of the Steam Heart, a palm-sized steampunk orb: a round brass sphere with simple engraved bands, a glowing cyan core shining through round openings, and a thin wisp of white steam rising from a tiny valve on top. Simple iconic round silhouette. Three-quarter view, centered, plain light grey background, no other objects, no hands, no text
```

## H3 Identity lock（毎回のプロンプトに入れる固定文）

```
palm-sized round brass sphere, simple engraved bands, glowing cyan core shining through round openings, thin wisp of white steam from a tiny valve on top
```
