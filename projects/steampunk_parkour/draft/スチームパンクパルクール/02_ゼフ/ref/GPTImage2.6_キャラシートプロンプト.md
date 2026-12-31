# GPT Image 2.6 キャラシート用プロンプト — ゼフ

下のコードブロックを**そのまま1回で貼り付けて**生成する（追加の指示は不要）。

- 出力：横長 3:2（1536×1024 など）。キャラシート1枚＝全身3/4＋三面図（FRONT/SIDE/BACK）＋顔アップ＋表情4種＋カラーパレット＋ラベル
- 生成後の切り出し（H3の参照画像にする）：
  - 左の全身3/4パネル → `ref/ゼフ_全身.png`（`<Picture 1>`）
  - 右上の顔アップ → `ref/ゼフ_顔アップ.png`（`<Picture 2>`）
- ラベルの文字が多少崩れても、キャラの絵が仕様どおりならOK（H3には切り出したパネルだけ渡す）。

## プロンプト（そのままコピペ）

```text
Create one professional anime character design sheet (model sheet) in a clean, organized layout, landscape 3:2 aspect ratio (1536x1024), on a plain light grey background (#EAEAE8).

ART STYLE (use in every panel): 2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy, clean bold line art, painterly lighting, warm color accents.

CHARACTER: Zeff, a 17-year-old street thief and parkour runner. Slim, wiry, athletic build with long limbs. Messy windblown chestnut-brown hair; bright amber eyes; light freckles across his nose and cheeks; a cocky lopsided grin showing one tiny fang. He wears a cropped deep-teal hooded jacket with the hood down, a thick long crimson-red scarf wrapped around his neck with both ends hanging down, cream-colored gloves, brown trousers, a single small leather pouch on his hip, and cream-and-brown lightweight boots with brass toe caps. No goggles, no weapons. Color palette: crimson red, deep teal, cream, warm brown.

SHEET LAYOUT:
- LEFT (largest panel): full-body THREE-QUARTER view of Zeff standing in a neutral pose, facing the viewer, entire body visible from head to toe.
- CENTER: three smaller full-body turnaround views of the same character at the same height, side by side: FRONT view, SIDE profile view, BACK view (the back view clearly shows the long crimson scarf hanging down his back).
- TOP RIGHT: head-and-shoulders close-up portrait of him, three-quarter view, looking at the camera, cocky lopsided grin with the tiny fang.
- MIDDLE RIGHT: four small head-only expressions in a row, labeled "COCKY" (smug lopsided grin), "SURPRISED" (wide eyes), "SHEEPISH" (embarrassed grin, eyes glancing away), "SOFT" (gentle warm smile, softened eyes).
- BOTTOM RIGHT: four color swatches (small rounded squares) with hex codes underneath: CRIMSON #D0312D, TEAL #14555E, CREAM #EFE3CC, CHESTNUT #6B4226.
- TEXT: title "ZEFF" in the top-left corner; view labels "FRONT", "SIDE", "BACK" under the turnaround views; "FACE" under the portrait; the four expression labels under the heads; hex codes under the swatches. Clean bold sans-serif lettering, small, dark grey. Spell every label exactly as written; no other text anywhere.

CONSISTENCY: the face, hair, scarf, outfit, colors and proportions must be identical in every panel. Do not add anything not described. Avoid: goggles, weapons, extra characters, watermark, logo, 3D render, photorealistic, any text other than the labels listed.
```
