# 作品イメージ（キービジュアル）用プロンプト — 短編「STEAM HEART」

作品のすべてを**一枚で表現するキービジュアル**を、キャラ参照画像つきで1回の入力から生成するためのプロンプト。
GPT Image 2.6 などの参照画像対応モデルに、下の参照画像を添付してプロンプトを1回貼り付ける。

保存先：`作品イメージ/STEAM_HEART_keyvisual.png`

- キャラの大きさに強弱をつけた版： [KeyVisual_強弱版プロンプト.md](KeyVisual_強弱版プロンプト.md)

---

## 0. 添付する参照画像（この順番で添付）

| 添付番号 | 画像 | ファイル |
|---|---|---|
| **Image 1** | パフィントン博士（キャラクターシート） | `01_パフィントン博士/ref/スチームパンク発明家キャラクターシート.png` |
| **Image 2** | ゼフ（キャラクターデザインシート） | `02_ゼフ/ref/ゼフ キャラクターデザインシート.png` |
| **Image 3** | リラ（設定画） | `03_リラ/ref/未来型アンドロイド天使リラ 設定画.png` |
| **Image 4** | カンテラ（キャラクターシート） | `04_カンテラ/ref/キャンデラ：タキシード猫のキャラクターシート.png` |
| **Image 5** | ステームハート（コンセプトシート） | `05_ステームハート/ref/蒸気ハートのコンセプトシート.png` |
| **Image 6**（任意） | 世界観のスタイル参照（夜の蒸気都市） | `世界観イメージ/images/W1_月明かりに浮かぶ蒸気都市.png` か `W2_月夜の蒸気都市ルーフトップ眺景.png` |

- キャラシートは**見た目の参照専用**。シート内の文字・ラベル・色見本・複数ビューの並びは無視して、1人につき1体のキャラクターとして描かせる（プロンプトに明記済み）。
- Image 6 は**絵柄・光・配色の参照専用**（構図は真似させない）。無くても可。

---

## 1. メインプロンプト（文字なし版・そのままコピペ）

```text
Create one anime movie key visual (a single poster illustration) in landscape 16:9 that captures the whole short film in one frame.

ART STYLE: 2D anime film style, cel-shaded anime illustration with painterly background art, steampunk Victorian fantasy, clean bold line art, rich night lighting, high production value anime key visual.

CHARACTER REFERENCES (attached images): use the attached character sheets ONLY as appearance references for the characters. Ignore all text, labels, color swatches, grid lines and multi-view layouts on the sheets, and draw each character as a single figure in the scene.
- Image 1: Dr. Augustus Puffington — short round old inventor, big cloud-like white mustache, bushy white eyebrows, large brass goggles pushed up on his forehead, burnt-brown leather apron with one big pocket, cream shirt, round copper boiler backpack with one short smokestack, wrench-shaped cane.
- Image 2: Zeff — slim 17-year-old thief, messy chestnut-brown hair, amber eyes, cocky grin with a tiny fang, cropped deep-teal hooded jacket, thick long crimson-red scarf, cream gloves, cream-and-brown boots.
- Image 3: Lyra (LYRA-07) — gentle female android, porcelain-white skin, short silver-white bob hair, glowing cyan eyes, glowing cyan core on her chest, simple white knee-length dress with gold trim, gold ring joints at elbows and knees, white boots, two rigid brass wings with white panels and glowing cyan edges.
- Image 4: Candela — small chubby tuxedo cat, black fur, white muzzle, white chest and white paws, big emerald-green eyes, brown leather collar with a large brass bell.
- Image 5: the Steam Heart — a palm-sized round brass orb with a glowing cyan core shining through round openings, and a tiny valve on top with a thin wisp of white steam.
- If Image 6 is attached: it is a style reference for the night city. Use only its art style, lighting and color palette, not its composition.

SCENE — the night city "Steamveil", a steampunk world with one twist: the lower streets are sunk under a sea of thick white steam at night, and verdigris-green copper rooftops rise like islands above the steam sea. The warm amber light of vapor lamps (small glass globes filled with softly glowing amber vapor) glows up through the steam from below. Deep indigo night sky with a large pale hazy moon diffused by the steam, with a soft halo. Iron footbridges, brick chimneys puffing white steam, copper pipes with round valves and pressure gauges (no exposed gears), distant silhouettes of a clock tower and a water tower.

COMPOSITION (one poster, clear silhouettes, each character clearly separated and fully readable):
- CENTER, MAIN ACTION: Zeff is caught mid-leap, flying from a verdigris-green copper rooftop on the left toward another rooftop on the right, body stretched in a dynamic, elegant parkour jump, seen from a slightly low three-quarter angle. His thick long crimson-red scarf traces one big graceful arc behind him. He cradles the Steam Heart against his chest with both arms; the orb's cyan glow lights his grinning face (cocky grin with a tiny fang) and the underside of his scarf.
- UPPER RIGHT, IN THE SKY: Lyra flies down after him, her two brass wings spread wide with glowing cyan edges, white steam jetting behind her, silver-white bob hair and white dress streaming; she is flying in front of the large hazy moon, looking toward Zeff with calm glowing cyan eyes.
- LOWER RIGHT, FOREGROUND: Candela sits on a black iron railing in the foreground, smug and watchful, her big emerald-green eyes reflecting the cyan glow, a large brass bell on her collar, black tail hanging down; she is looking toward the glowing Steam Heart in Zeff's arms.
- LOWER LEFT, MIDGROUND: Dr. Puffington stands on the rooftop behind Zeff, small but clearly recognizable, shaking his wrench-shaped cane in the air with an angry face; a spiky puff of white steam bursts from the smokestack of his copper backpack.
- ENVIRONMENT DETAILS: the sea of white steam glowing warm amber from the sunken streets below; vapor lamps on the rooftops and walls; verdigris-green copper roofs with brass seams; iron railing and an iron footbridge; thick white steam drifting; a few faint stars.

COLOR PALETTE: deep indigo #101B2E, verdigris copper green #4F8578 and #3C6E64, steam white #CFE3E6, steam teal #7FB6BD, warm amber #FFB65C and #F2A03D, brass #C9972E, copper #B06A3B, brick #7A3E32. The cyan glow (#46E0FF) and the crimson scarf (#D0312D) belong only to Zeff, Lyra and the Steam Heart.

CONSTRAINTS: exactly four characters and one glowing orb — no extra people, no duplicate characters, no airships, no exposed gears, no flames, no modern buildings, no text, no labels, no watermark, no logo, no 3D or photorealistic rendering. Keep every character's face, hair, outfit, colors and proportions exactly as in the reference sheets.
```

---

## 2. タイトル入り版（タイトル・キャッチコピーを絵に載せる場合）

上のメインプロンプトの末尾に、次の1段落を足して使う。

```text
TITLE TEXT: add the title "STEAM HEART" in large, clean, bold lettering in the upper-left area of the night sky, with a small tagline line beneath it reading "The stolen heart belongs to the cat." in smaller clean sans-serif lettering. Keep the lettering crisp and readable, spelled exactly as written; no other text anywhere.
```

- 日本語のキャッチコピーを入れたい場合は `The stolen heart belongs to the cat.` を `盗まれたハートは、猫のもの。` に差し替え（日本語の文字崩れが起きたら英語に戻す）。
- タイトルは仮題。タイトルを変えたら `STEAM HEART` の部分も差し替える。

---

## 3. 生成後のチェックリスト

- [ ] **4人＋ステームハート**が全員写っているか：跳ぶゼフ（中央）／空のリラ（右上）／柵のカンテラ（右下）／屋上の博士（左下）／ゼフが抱えた青く光るハート
- [ ] キャラシートの文字・ラベル・色見本・多面図が絵に混ざっていないか
- [ ] キャラの見た目が参照どおりか（博士の白髭と銅ボイラー、ゼフの赤スカーフと八重歯、リラの白いドレスと翼、カンテラの黒白タキシードと鈴）
- [ ] 世界観の「ずらし」が出ているか：**蒸気の海**／**緑青の銅板屋根**／**蒸気灯（ガラス玉の琥珀の光）**／**滲む月**／歯車なし
- [ ] シアン（`#46E0FF`）とクリムゾン（`#D0312D`）が背景に使われていないか
- [ ] 余計な人がいないか／キャラが重複していないか／飛行船・現代建築・炎がないか
- [ ] 文字なし版に、文字（看板・ラベル・サイン）が写り込んでいないか
- [ ] 2Dアニメ映画風（セルシェード＋水彩的な背景）になっているか

---

## 4. 崩れたときの直し方（1行だけ変える）

| 症状 | 直す行 |
|---|---|
| キャラがシートのまま（多面図・ラベル付き）で描かれる | `Ignore all text, labels, color swatches, grid lines and multi-view layouts on the sheets` を強調。または参照を各キャラの全身3/4パネル1枚だけに切り出して渡す |
| ゼフの顔が参照と違う | `Keep every character's face... exactly as in the reference sheets` を残しつつ、Image 2 を顔アップの切り出しに変更 |
| カンテラが小さい／消える | `LOWER RIGHT, FOREGROUND: Candela sits on a black iron railing in the foreground` の位置を「画面いっぱいの手前」に強め、`she is large in the foreground` を足す |
| 博士が目立たない | `LOWER LEFT, MIDGROUND` を `LOWER LEFT, FOREGROUND` に変え、`he is clearly visible` を足す |
| 月がくっきりしすぎる | `large pale hazy moon diffused by the steam, with a soft halo` を残し、`no crisp moon` を足す |
| 蒸気の海が出ない | `the lower streets are sunk under a sea of thick white steam` と `the warm amber light glows up through the steam` を先頭の SCENE に移動 |
| 文字が崩れる | 文字なし版（§1）に戻して、タイトルは編集で載せる |
