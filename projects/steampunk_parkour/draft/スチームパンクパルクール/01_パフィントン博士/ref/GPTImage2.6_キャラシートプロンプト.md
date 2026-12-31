# GPT Image 2.6 キャラシート用プロンプト — パフィントン博士

下のコードブロックを**そのまま1回で貼り付けて**生成する（追加の指示は不要）。

- 出力：横長 3:2（1536×1024 など）。キャラシート1枚＝全身3/4＋三面図（FRONT/SIDE/BACK）＋顔アップ＋表情4種＋カラーパレット＋ラベル
- 生成後の切り出し（H3の参照画像にする）：
  - 左の全身3/4パネル → `ref/博士_全身.png`（`<Picture 1>`）
  - 右上の顔アップ → `ref/博士_顔アップ.png`（`<Picture 2>`）
- ラベルの文字が多少崩れても、キャラの絵が仕様どおりならOK（H3には切り出したパネルだけ渡す）。

## プロンプト（そのままコピペ）

```text
Create one professional anime character design sheet (model sheet) in a clean, organized layout, landscape 3:2 aspect ratio (1536x1024), on a plain light grey background (#EAEAE8).

ART STYLE (use in every panel): 2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy, clean bold line art, painterly lighting, warm color accents.

CHARACTER: Dr. Augustus Puffington, a 68-year-old eccentric inventor. Short, round, slightly stooped body with a round belly. Wild fluffy white hair; a huge fluffy cloud-like white mustache that curls outward and leaves his mouth clearly visible; bushy white eyebrows; small round bright eyes; a round nose; light soot smudges on his cheeks; large brass goggles pushed up on his forehead. He wears a burnt-brown leather apron with one big pocket over a cream shirt with rolled-up sleeves, brown trousers, and big brown boots. On his back: a round copper boiler backpack with ONE short smokestack puffing a wisp of white steam. In the full-body view he holds a wooden-and-brass cane with a wrench-shaped handle in one hand. Color palette: cream white, burnt brown, copper orange.

SHEET LAYOUT:
- LEFT (largest panel): full-body THREE-QUARTER view of Dr. Puffington standing in a neutral pose, facing the viewer, entire body visible from head to toe.
- CENTER: three smaller full-body turnaround views of the same character at the same height, side by side: FRONT view, SIDE profile view, BACK view (the back view clearly shows the round copper boiler backpack with its single short smokestack).
- TOP RIGHT: head-and-shoulders close-up portrait of him, three-quarter view, looking at the camera, warm cheerful grin with his mouth visible.
- MIDDLE RIGHT: four small head-only expressions in a row, labeled "ANGRY" (mustache puffed up, face red, puffing steam), "PROUD" (smug, chest out, mustache curled up), "SAD" (mustache drooping, dejected), "EMBARRASSED" (flustered, goggles pulled down over his eyes).
- BOTTOM RIGHT: four color swatches (small rounded squares) with hex codes underneath: CREAM #F5EBDD, BROWN #6B4A2F, COPPER #C4692D, ORANGE #FF9A3C.
- TEXT: title "DR. PUFFINGTON" in the top-left corner; view labels "FRONT", "SIDE", "BACK" under the turnaround views; "FACE" under the portrait; the four expression labels under the heads; hex codes under the swatches. Clean bold sans-serif lettering, small, dark grey. Spell every label exactly as written; no other text anywhere.

CONSISTENCY: the face, hair, mustache, goggles, outfit, colors and proportions must be identical in every panel. Do not add anything not described. Avoid: extra characters, monocle, tool belt, watermark, logo, 3D render, photorealistic, any text other than the labels listed.
```
