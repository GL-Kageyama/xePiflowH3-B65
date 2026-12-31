# GPT Image 2.6 キャラシート用プロンプト — リラ（LYRA-07）

下のコードブロックを**そのまま1回で貼り付けて**生成する（追加の指示は不要）。

- 出力：横長 3:2（1536×1024 など）。キャラシート1枚＝全身3/4＋三面図（FRONT/SIDE/BACK）＋翼を開いた背面＋顔アップ＋表情4種＋カラーパレット＋ラベル
- 生成後の切り出し（H3の参照画像にする）：
  - 左の全身3/4パネル → `ref/リラ_全身.png`（`<Picture 1>`）
  - 右上の顔アップ → `ref/リラ_顔アップ.png`（`<Picture 2>`）
- ラベルの文字が多少崩れても、キャラの絵が仕様どおりならOK（H3には切り出したパネルだけ渡す）。

## プロンプト（そのままコピペ）

```text
Create one professional anime character design sheet (model sheet) in a clean, organized layout, landscape 3:2 aspect ratio (1536x1024), on a plain light grey background (#EAEAE8).

ART STYLE (use in every panel): 2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy, clean bold line art, painterly lighting, warm color accents.

CHARACTER: Lyra (LYRA-07), a gentle female android who looks like an 18-year-old girl. Slender figure. Smooth porcelain-white skin; short silver-white bob hair; calm glowing cyan eyes; a small mouth; a palm-sized glowing cyan core set in her chest; gold ring joints ONLY at her elbows and knees. She wears a simple white knee-length A-line dress with gold trim and a gold belt, and white boots. On her back: two large rigid brass wings with opaque white panels and glowing cyan edges; the wings are folded downward like a white cape. Color palette: porcelain white, brass gold, glowing cyan.

SHEET LAYOUT:
- LEFT (largest panel): full-body THREE-QUARTER view of Lyra standing in a neutral pose, facing the viewer, entire body visible from head to toe, wings folded like a white cape.
- CENTER: three smaller full-body turnaround views of the same character at the same height, side by side: FRONT view, SIDE profile view, BACK view (the back view clearly shows the folded brass wings hanging like a white cape with glowing cyan edges).
- BOTTOM CENTER (small extra panel): the same character seen from behind with her two brass wings spread wide open, the opaque white panels and glowing cyan edges fully visible.
- TOP RIGHT: head-and-shoulders close-up portrait of her, three-quarter view, looking at the camera, serene neutral expression.
- MIDDLE RIGHT: four small head-only expressions in a row, labeled "NEUTRAL" (calm, blank), "CURIOUS" (slight head tilt, bright eyes), "PUZZLED" (brows drawn together, flustered), "GENTLE SMILE" (a small warm smile).
- BOTTOM RIGHT: three color swatches (small rounded squares) with hex codes underneath: PORCELAIN #F4F0E6, BRASS GOLD #C9972E, CYAN #46E0FF.
- TEXT: title "LYRA  LYRA-07" in the top-left corner; view labels "FRONT", "SIDE", "BACK" under the turnaround views; "WINGS OPEN" under the spread-wing panel; "FACE" under the portrait; the four expression labels under the heads; hex codes under the swatches. Clean bold sans-serif lettering, small, dark grey. Spell every label exactly as written; no other text anywhere.

CONSISTENCY: the face, hair, dress, core, wings, colors and proportions must be identical in every panel. Do not add anything not described. Avoid: translucent or feathery wings, angel wings, extra gears, jewelry, revealing clothes, extra characters, watermark, logo, 3D render, photorealistic, any text other than the labels listed.
```
