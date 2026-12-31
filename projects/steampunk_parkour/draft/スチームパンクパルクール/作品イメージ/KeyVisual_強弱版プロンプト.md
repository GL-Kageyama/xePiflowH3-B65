# 作品イメージ 強弱（メリハリ）バージョン — 短編「STEAM HEART」

> 通常版 [KeyVisual_プロンプト.md](KeyVisual_プロンプト.md) は「全員を分かりやすく並べる」版。
> こちらは**キャラの大きさに強い差をつける**版。**出ないキャラがいてもOK**。
> 参照画像の添付順は通常版と同じ（Image 1 博士／2 ゼフ／3 リラ／4 カンテラ／5 ステームハート／6 任意で世界観）。

## 大きさの設計（画面高に対する割合の目安）

| キャラ | 生成済みの通常版（現状） | **強弱版A「遠近三段」** | **強弱版B「大景＋シルエット」** |
|---|---|---|---|
| ゼフ（主役） | 約75%（最大） | **約55%**（最大・最もシャープ） | **約10%**（空のシルエット・でも焦点） |
| カンテラ | 約36% | **約30%**（手前・画面端で切れる・ややボケ） | **約25%**（手前・下端・ややボケ） |
| リラ | 約43% | **約12%**（空の奥） | 出さない |
| パフィントン博士 | 約37% | **約6%**（遠景の屋上・簡略）または省略 | 出さない |
| ステームハート | ゼフが抱える | ゼフが抱える | ゼフの胸元の青い点 |

- **どちらも「ゼフ＋ステームハート」は必須**。混み合ったら **博士 → リラ** の順に小さくする／省略する（プロンプトに明記済み）。
- 強弱の作り方：①画面高の割合を数値で指定 ②手前はボケ＋画面端で切る ③遠景は小さく・簡単に・青く霞ませる（空気遠近）④主役だけ最もシャープ。

---

## 強弱版A「遠近三段」— ゼフは大きく、カンテラは手前に大きく（ボケ）、リラは小さく、博士は極小

ゼフ最大・カンテラ手前・リラ小・博士極小の4段。全員出したい場合はこちら。

```text
Create one anime movie key visual (a single poster illustration) in landscape 16:9 that captures the whole short film in one frame, with a STRONG sense of scale hierarchy and depth: one huge hero, one large near-foreground figure, one small sky figure, and one tiny distant figure.

ART STYLE: 2D anime film style, cel-shaded anime illustration with painterly background art, steampunk Victorian fantasy, clean bold line art, rich night lighting, high production value anime key visual.

CHARACTER REFERENCES (attached images): use the attached character sheets ONLY as appearance references for the characters. Ignore all text, labels, color swatches, grid lines and multi-view layouts on the sheets, and draw each character as a single figure in the scene.
- Image 1: Dr. Augustus Puffington — short round old inventor, big cloud-like white mustache, bushy white eyebrows, large brass goggles pushed up on his forehead, burnt-brown leather apron with one big pocket, cream shirt, round copper boiler backpack with one short smokestack, wrench-shaped cane.
- Image 2: Zeff — slim 17-year-old thief, messy chestnut-brown hair, amber eyes, cocky grin with a tiny fang, cropped deep-teal hooded jacket, thick long crimson-red scarf, cream gloves, cream-and-brown boots.
- Image 3: Lyra (LYRA-07) — gentle female android, porcelain-white skin, short silver-white bob hair, glowing cyan eyes, glowing cyan core on her chest, simple white knee-length dress with gold trim, gold ring joints at elbows and knees, white boots, two rigid brass wings with white panels and glowing cyan edges.
- Image 4: Candela — small chubby tuxedo cat, black fur, white muzzle, white chest and white paws, big emerald-green eyes, brown leather collar with a large brass bell.
- Image 5: the Steam Heart — a palm-sized round brass orb with a glowing cyan core shining through round openings, and a tiny valve on top with a thin wisp of white steam.
- If Image 6 is attached: it is a style reference for the night city. Use only its art style, lighting and color palette, not its composition.

SCENE — the night city "Steamveil", a steampunk world with one twist: the lower streets are sunk under a sea of thick white steam at night, and verdigris-green copper rooftops rise like islands above the steam sea. The warm amber light of vapor lamps (small glass globes filled with softly glowing amber vapor) glows up through the steam from below. Deep indigo night sky with a large pale hazy moon diffused by the steam, with a soft halo. Iron footbridges, brick chimneys puffing white steam, copper pipes with round valves and pressure gauges (no exposed gears), distant silhouettes of a clock tower and a water tower.

COMPOSITION — STRICT SIZE HIERARCHY (heights are relative to the whole image height):
1. HERO — ZEFF (about 55% of the frame height, sharpest focus, the largest and most detailed figure): he is caught mid-leap, flying from a verdigris-green copper rooftop on the left toward the right, body stretched in a dynamic low-angle parkour jump with one knee raised; his thick crimson-red scarf traces one huge graceful arc across the upper-left sky; he cradles the glowing Steam Heart against his chest, the cyan glow lighting his grinning face (cocky grin with a tiny fang). He is the clear focal point.
2. NEAR FOREGROUND — CANDELA (about 30% of the frame height, closer to the camera: cropped by the bottom-right edge of the frame and slightly out of focus): she sits on a black iron railing in the near foreground, her upper body and head visible, big emerald-green eyes reflecting the cyan glow, a large brass bell on her collar, looking toward the Steam Heart.
3. SKY — LYRA (small, about 12% of the frame height, flying in the upper-right sky in front of the hazy moon): her brass wings spread wide with glowing cyan edges, white steam jetting behind her, looking down toward Zeff.
4. FAR DISTANCE — DR. PUFFINGTON (tiny, about 6% of the frame height, on a far rooftop at the lower-left, painted simply with atmospheric haze): he shakes his tiny wrench-shaped cane, a small white puff of steam rising from his copper backpack.
PRIORITY: if the image gets crowded, first shrink or omit Dr. Puffington, then Lyra. Never omit Zeff or the Steam Heart. Exactly these characters only — no extra people, no duplicate characters.

ENVIRONMENT DETAILS: the sea of white steam glowing warm amber from the sunken streets below; vapor lamps on the rooftops and walls; verdigris-green copper roofs with brass seams; an iron railing and an iron footbridge; thick white steam drifting; a few faint stars.

COLOR PALETTE: deep indigo #101B2E, verdigris copper green #4F8578 and #3C6E64, steam white #CFE3E6, steam teal #7FB6BD, warm amber #FFB65C and #F2A03D, brass #C9972E, copper #B06A3B, brick #7A3E32. The cyan glow (#46E0FF) and the crimson scarf (#D0312D) belong only to Zeff, Lyra and the Steam Heart.

CONSTRAINTS: strong atmospheric perspective — the farther a figure is, the smaller, simpler and hazier it is drawn. No airships, no exposed gears, no flames, no modern buildings, no text, no labels, no watermark, no logo, no 3D or photorealistic rendering. Keep every character's face, hair, outfit, colors and proportions exactly as in the reference sheets.
```

---

## 強弱版B「大景＋シルエット」— 世界が大きく、ゼフは月の前の小さなシルエット。出るのはゼフとカンテラだけ

極端な対比：画面の9割は夜空・月・蒸気の海・街。ゼフは画面高の1割ほどのシルエットなのに、赤いスカーフの弧と青い光の点で一目で主役と分かる。リラと博士は出さない。

```text
Create one anime movie key visual (a single poster illustration) in landscape 16:9 with an EXTREME contrast of scale: a vast night cityscape fills the frame, and the hero is a small silhouette in the sky — the world is huge and the character is tiny, yet he is the clear focal point thanks to his crimson scarf arc and the glowing cyan orb.

ART STYLE: 2D anime film style, cel-shaded anime illustration with painterly background art, steampunk Victorian fantasy, clean bold line art, rich night lighting, high production value anime key visual.

CHARACTER REFERENCES (attached images): use the attached character sheets ONLY as appearance references for the characters. Ignore all text, labels, color swatches, grid lines and multi-view layouts on the sheets.
- Image 2: Zeff — slim 17-year-old thief, messy chestnut-brown hair, cropped deep-teal hooded jacket, thick long crimson-red scarf, cream gloves, cream-and-brown boots.
- Image 4: Candela — chubby tuxedo cat, black fur, white muzzle, white chest and white paws, big emerald-green eyes, brown leather collar with a large brass bell.
- Image 5: the Steam Heart — a palm-sized round brass orb with a glowing cyan core and a tiny valve with a thin wisp of white steam.
- Dr. Puffington (Image 1) and Lyra (Image 3) do NOT appear in this composition, even if their reference images are attached.

SCENE — the night city "Steamveil", seen in a wide, sweeping panorama: verdigris-green copper rooftops rise like islands above a sea of thick white steam that hides the lower streets; the warm amber light of vapor lamps (small glass globes of glowing amber vapor) glows up through the steam from below. A huge pale hazy moon with a soft halo hangs in the deep indigo sky and takes about one-fourth of the frame. Iron footbridges, brick chimneys puffing white steam, copper pipes with round valves (no exposed gears), distant silhouettes of a clock tower and a water tower, drifting steam, a few faint stars.

COMPOSITION — EXTREME SCALE CONTRAST:
- THE WORLD (about 90% of the image): the vast deep indigo sky, the huge hazy moon, the glowing sea of steam, the islands of verdigris-green copper rooftops and the faraway city silhouettes, all richly painted.
- TINY HERO — ZEFF (only about 10% of the frame height): far away, in mid-air between two rooftops, silhouetted against the huge moon at the center-right of the frame — his body stretched in a clean parkour leap, a long crimson-red scarf arc clearly readable as one bright sweeping line, and a small glowing cyan dot (the Steam Heart) held at his chest. He is tiny but the only figure in the sky and the clear focal point.
- LARGE NEAR FOREGROUND — CANDELA (about 25% of the frame height, very close to the camera at the lower-left corner, cropped by the frame edge and slightly out of focus): she sits on a dark iron railing in the near foreground, lit mainly by rim light; her white chest, big emerald-green eyes and brass bell catch the light as she watches the tiny glowing dot in the sky.
- Dr. Puffington and Lyra do NOT appear.

COLOR PALETTE: deep indigo #101B2E, verdigris copper green #4F8578 and #3C6E64, steam white #CFE3E6, steam teal #7FB6BD, warm amber #FFB65C and #F2A03D, brass #C9972E, copper #B06A3B, brick #7A3E32. The cyan glow (#46E0FF) and crimson (#D0312D) belong only to Zeff, the Steam Heart and the light catching Candela's collar.

CONSTRAINTS: strong atmospheric perspective — the distant city is simpler and hazier. Exactly two characters appear (Zeff and Candela) plus the orb. No extra people, no duplicate characters, no airships, no exposed gears, no flames, no modern buildings, no text, no labels, no watermark, no logo, no 3D or photorealistic rendering.
```

---

## 生成後のチェック（強弱）

- [ ] ひと目で「主役 → 準主役 → 遠景」の順に目が行くか（大きさ・シャープさ・明るさの3つで差がついているか）
- [ ] 主役（ゼフ）が最も大きく、最もシャープか
- [ ] 手前のカンテラが「画面端で切れている・ややボケている」か（同じピントで並んでいないか）
- [ ] 遠景（リラ・博士）が小さく、霞んで、細部が簡略化されているか
- [ ] 強弱版B：ゼフが画面高の1割ほどでも、赤いスカーフの弧と青い光の点で主役と分かるか
- [ ] キャラシートの文字・ラベル・多面図が混ざっていないか
- [ ] 世界観のずらし（蒸気の海・緑青の銅板屋根・蒸気灯・滲む月・歯車なし）が出ているか

## 崩れたときの直し方

| 症状 | 直す行 |
|---|---|
| また全員が同じ大きさになる | `COMPOSITION — STRICT SIZE HIERARCHY` の各行の `about ○% of the frame height` の数値を強める（例：博士を 4% に、リラを 8% に） |
| リラ・博士が大きくなりすぎる | その段落を丸ごと削除（PRIORITYの「omit」が効く）。強弱版Bならそもそも出さない |
| カンテラが手前に見えない | `cropped by the bottom-right edge of the frame and slightly out of focus` を `large in the very front, cropped by the frame edge, soft focus` に強める（Bは `lower-left corner`） |
| ゼフが小さすぎて主役に見えない（B） | `only about 10%` を `about 15%` に、`the only figure in the sky` を残す |
| 主役と手前の区別がつかない | `sharpest focus`（ゼフ）と `slightly out of focus`（カンテラ）を両方残す |
