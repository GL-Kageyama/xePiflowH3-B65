# GPT Image 2.6 キャラシート用プロンプト — カンテラ（Candela）

下のコードブロックを**そのまま1回で貼り付けて**生成する（追加の指示は不要）。

- 出力：横長 3:2（1536×1024 など）。キャラシート1枚＝全身3/4＋三面図（FRONT/SIDE/BACK）＋顔アップ＋表情4種＋カラーパレット＋ラベル
- 生成後の切り出し（H3の参照画像にする）：
  - 左の全身3/4パネル → `ref/カンテラ_全身.png`（`<Picture 1>`）
  - 右上の顔アップ → `ref/カンテラ_顔アップ.png`（`<Picture 2>`）
- ラベルの文字が多少崩れても、キャラの絵が仕様どおりならOK（H3には切り出したパネルだけ渡す）。

## プロンプト（そのままコピペ）

```text
Create one professional anime character design sheet (model sheet) in a clean, organized layout, landscape 3:2 aspect ratio (1536x1024), on a plain light grey background (#EAEAE8).

ART STYLE (use in every panel): 2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy, clean bold line art, painterly lighting, warm color accents.

CHARACTER: Candela, a small chubby tuxedo cat. Black fur with a white muzzle, a white chest, a white belly and white paws (white socks). Big round emerald-green eyes; a smug, clever expression; a brown leather collar with a large round brass bell. Fluffy black tail. No orange or calico patches. Color palette: black, white, emerald green, brass.

SHEET LAYOUT:
- LEFT (largest panel): full-body THREE-QUARTER view of Candela sitting neatly in a neutral pose, entire body visible, smug face.
- CENTER: three smaller full-body views of the same cat, side by side: FRONT view (sitting), SIDE profile view (walking, tail held high), BACK view (walking away, tail held high, showing the back of the collar).
- TOP RIGHT: close-up portrait of the cat's face and chest, three-quarter view, looking at the camera, big emerald-green eyes, smug expression, the large brass bell clearly visible.
- MIDDLE RIGHT: four small head-only expressions in a row, labeled "SMUG" (eyes narrowed, chin up), "CURIOUS" (huge round pupils), "HISSING" (ears flat, mouth open showing small teeth), "CONTENT" (eyes closed happily).
- BOTTOM RIGHT: four color swatches (small rounded squares) with hex codes underneath: BLACK #1E1E1E, WHITE #F2EFE6, EMERALD #3FE08A, BRASS #C9972E.
- TEXT: title "CANDELA" in the top-left corner; view labels "FRONT", "SIDE", "BACK" under the turnaround views; "FACE" under the portrait; the four expression labels under the heads; hex codes under the swatches. Clean bold sans-serif lettering, small, dark grey. Spell every label exactly as written; no other text anywhere.

CONSISTENCY: the fur pattern, eye color, collar, bell, colors and body shape must be identical in every panel. Do not add anything not described. Avoid: orange patches, calico, dogs, extra cats, extra legs or tails, extra characters, watermark, logo, 3D render, photorealistic, any text other than the labels listed.
```
