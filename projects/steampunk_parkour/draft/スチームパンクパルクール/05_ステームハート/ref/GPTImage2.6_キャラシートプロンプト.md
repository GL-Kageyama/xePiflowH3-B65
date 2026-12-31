# GPT Image 2.6 キャラシート用プロンプト — ステームハート（アイテム）

下のコードブロックを**そのまま1回で貼り付けて**生成する（追加の指示は不要）。

- 出力：横長 3:2（1536×1024 など）。アイテムシート1枚＝大きな3/4ヒーローカット＋三面図（FRONT/SIDE/BACK）＋コアのディテールアップ＋発光状態2種（SOFT GLOW／BRIGHT GLOW）＋カラーパレット＋ラベル
- 生成後の切り出し（H3の参照画像にする）：
  - 左の大きな3/4ヒーローカット → `ref/ステームハート.png`（`<Picture 1>`）
- ラベルの文字が多少崩れても、アイテムの絵が仕様どおりならOK（H3には切り出したパネルだけ渡す）。

## プロンプト（そのままコピペ）

```text
Create one professional anime prop design sheet (item model sheet) in a clean, organized layout, landscape 3:2 aspect ratio (1536x1024), on a plain light grey background (#EAEAE8).

ART STYLE (use in every panel): 2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy, clean bold line art, painterly lighting.

ITEM: the Steam Heart, a palm-sized steampunk orb: a round brass sphere with simple engraved bands, a glowing cyan core shining through round openings, and a tiny valve on top with a thin wisp of white steam rising from it. Simple iconic round silhouette, no extra gears, no levers, no hands. Color palette: brass gold, glowing cyan, dark copper.

SHEET LAYOUT:
- LEFT (largest panel): large THREE-QUARTER hero view of the orb, centered, with a soft cyan glow.
- CENTER: three smaller views of the same orb at the same size, side by side: FRONT view, SIDE view, BACK view.
- TOP RIGHT: close-up detail of the glowing cyan core visible through the round openings, with the tiny valve and the thin steam wisp on top.
- MIDDLE RIGHT: two small state thumbnails side by side, labeled "SOFT GLOW" (dim, slow cyan pulse) and "BRIGHT GLOW" (bright strong cyan light spilling onto the brass surface).
- BOTTOM RIGHT: three color swatches (small rounded squares) with hex codes underneath: BRASS #C9972E, CYAN #46E0FF, COPPER #9A6A2A.
- TEXT: title "STEAM HEART" in the top-left corner; view labels "FRONT", "SIDE", "BACK" under the views; "DETAIL" under the close-up; the two state labels under the thumbnails; hex codes under the swatches. Clean bold sans-serif lettering, small, dark grey. Spell every label exactly as written; no other text anywhere.

CONSISTENCY: the round shape, brass bands, cyan core and steam wisp must be identical in every panel. Do not add anything not described. Avoid: hands, pedestal, box, extra gears, complex engravings, multiple objects, watermark, logo, 3D render, photorealistic, any text other than the labels listed.
```
