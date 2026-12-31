# GPT Image 2.6 世界観コンセプト用プロンプト v2（ずらし版）

下のコードブロックを**そのまま1回で貼り付けて**生成する（追加の指示は不要）。
生成した画像は `images/` に保存する。

**ずらしの核**：夜、低い通りは**蒸気の海**に沈み、**緑青の銅板屋根**が島になる。灯りはガス灯ではなく、ガラス玉の中で光る蒸気の**蒸気灯**。月は蒸気越しに滲む。歯車は描かない（管・弁・ガラス玉）。

| # | 内容 | アスペクト | 保存ファイル名 |
|---|---|---|---|
| W1 | 街の全景（タイトル／OP用） | 16:9 | `images/env_city_panorama.png` |
| W2 | 屋上パルクールコース全景 | 21:9（無理なら16:9） | `images/env_course_panorama.png` |
| W3 | 屋上ディテール設定シート（6パネル・ラベル付き） | 3:2（1536×1024） | `images/env_detail_sheet.png` → 6枚に切り出し |
| W4 | 夜の空と滲む月 | 16:9 | `images/env_night_sky.png` |
| W5 | 博士の屋上ラボ | 16:9 | `images/env_roof_lab.png` |
| W6 | 蒸気の海に沈んだ通り | 16:9 | `images/env_steam_sea_street.png` |
| W7 | 蒸気灯（ヴェイパーランプ）デザイン | 3:2（1536×1024） | `images/env_vapor_lamp.png` |

共通のスタイル：`2D anime film style, cel-shaded anime illustration, painterly background art, steampunk Victorian fantasy, clean bold line art, night lighting`

共通の色：藍 `#101B2E`／緑青 `#4F8578` `#3C6E64`／蒸気 `#CFE3E6` `#7FB6BD`／琥珀 `#FFB65C` `#F2A03D`／真鍮 `#C9972E`／銅 `#B06A3B`／レンガ `#7A3E32`／鉄 `#3A4048`／滲む月 `#E6EEF5`

---

## W1. 街の全景（タイトル／OP用）

```
Create one anime background concept art image in landscape 16:9, in 2D anime film style: cel-shaded anime illustration with painterly background art, steampunk Victorian fantasy, clean bold line art, rich night lighting.

Scene: a wide panoramic view of the night city "Steamveil", seen from a high rooftop. In the foreground and middle distance, clusters of rooftops and upper floors rise like islands above a sea of thick white steam that fills the lower streets — the night steam tide. The rooftops are mostly verdigris-green oxidized copper with brass seams, dotted with red brick chimneys, curling copper pipes, iron railings and iron footbridges linking the rooftops. The lower city is hidden under the rolling steam sea; warm amber light from the sunken streets and vapor lamps glows up through the steam, so the city seems to float on glowing mist. Vapor lamps — small glass globes filled with softly glowing amber vapor — line the roofs and walls. Deep indigo night sky; a large pale hazy moon diffused by the steam, with a soft halo; a few faint stars. Distant landmarks as silhouettes rising above the steam: a clock tower, a water tower, factory chimneys, an iron arch bridge. Color palette: deep indigo #101B2E, verdigris copper green #4F8578 and #3C6E64, steam white #CFE3E6, steam teal #7FB6BD, warm amber #FFB65C and #F2A03D, brass #C9972E, brick #7A3E32. No exposed gears, no airships, no people, no characters, no modern buildings, no readable text, no watermark, no logo.
```

---

## W2. 屋上パルクールコース全景

```
Create one anime environment concept art image in a very wide landscape 21:9 (or the widest available), in 2D anime film style: cel-shaded anime illustration with painterly background art, steampunk Victorian fantasy, clean bold line art, rich night lighting. Side view, camera at rooftop eye level, composition read from left to right like a side-scrolling parkour course.

Scene: the rooftop parkour route of the night city "Steamveil", rooftops rising like islands above a sea of thick white steam. On the far left: a small inventor's rooftop workshop corner with a round stone pedestal. Then, in order toward the right: a long ridge of verdigris-green copper roof with brass seams; a thick black iron railing; a low brass steam pipe venting white steam; a narrow iron beam spanning a gap above the glowing steam sea; a gap between two buildings, the steam sea glowing warm amber from the sunken street lights far below; a red brick wall with warm lit windows; a tall brick-and-copper chimney puffing white steam; a lower copper rooftop; and a final separate rooftop in the distance against a large pale hazy moon with a soft halo. Vapor lamps (small glass globes of glowing amber vapor) glow on the walls and roof edges; thick white steam drifts everywhere; deep indigo night sky. Color palette: deep indigo #101B2E, verdigris copper green #4F8578 and #3C6E64, steam white #CFE3E6, steam teal #7FB6BD, warm amber #FFB65C and #F2A03D, brass #C9972E, brick #7A3E32. No exposed gears, no airships, no characters, no people, no text, no watermark, no logo.
```

---

## W3. 屋上ディテール設定シート（6パネル・ラベル付き）

```
Create one anime environment prop design sheet in landscape 3:2 (1536x1024), on a plain light grey background (#EAEAE8), in 2D anime film style: cel-shaded anime illustration, steampunk Victorian fantasy, clean bold line art, night lighting on each object.

The sheet shows six separate rooftop elements for a steampunk parkour course, arranged in a 2-row × 3-column grid, each in its own clean panel with a small label underneath:
1. "IRON RAILING" — a thick black iron railing on a copper roof edge, with a small glass-globe vapor lamp glowing amber beside it.
2. "STEAM PIPE" — a thick low brass steam pipe running along a copper roof, white steam puffing from a round valve.
3. "IRON BEAM" — a narrow iron beam spanning a gap above a sea of glowing white steam.
4. "BRICK WALL" — a red brick wall with a ledge and warm lit windows.
5. "CHIMNEY" — a tall brick chimney with copper bands, puffing white steam.
6. "COPPER ROOF" — a verdigris-green copper roof edge with brass seams and a low stone parapet.
Color palette: verdigris green #4F8578 and #3C6E64, brick #7A3E32, brass #C9972E, copper #B06A3B, iron #3A4048, deep indigo shadows #101B2E, warm amber highlights #FFB65C, steam white #CFE3E6. Top-left corner title "ROOFTOP ELEMENTS" in clean bold sans-serif dark grey lettering; the six labels in clean bold sans-serif dark grey lettering, spelled exactly as written. No exposed gears, no characters, no people, no text other than the title and the six labels, no watermark, no logo.
```

**切り出し**：6パネルを切り出し、`env_detail_railing.png` / `env_detail_steam_pipe.png` / `env_detail_iron_beam.png` / `env_detail_brick_wall.png` / `env_detail_chimney.png` / `env_detail_copper_roof.png` として保存。

---

## W4. 夜の空と滲む月

```
Create one anime background concept art image in landscape 16:9, in 2D anime film style: cel-shaded anime illustration with painterly background art, steampunk Victorian fantasy, clean bold line art, night lighting.

Scene: the night sky over the city Steamveil, seen from high above the rooftops. A deep indigo sky (#101B2E) with a large pale moon (#E6EEF5) diffused by drifting steam and veiled clouds — its edge is soft and blurry, surrounded by a wide hazy halo of light. Thick white steam clouds (#CFE3E6, #7FB6BD) rise from below and curl upward. Along the very bottom edge of the frame, warm amber glow (#FFB65C) from a sea of steam far below, like city lights shining up through the mist. A few faint stars. No buildings in detail, no airships, no characters, no people, no text, no watermark, no logo.
```

---

## W5. 博士の屋上ラボ

```
Create one anime background concept art image in landscape 16:9, in 2D anime film style: cel-shaded anime illustration with painterly background art, steampunk Victorian fantasy, clean bold line art, night lighting.

Scene: a small eccentric inventor's rooftop workshop on a high rooftop at night, empty of people. The roof is verdigris-green copper with brass seams, with a low stone parapet and a thick iron railing; beyond the roof edge lies a sea of thick white steam with warm amber light glowing up through it from far below. In the foreground near the roof edge stands a round stone pedestal with nothing on it. Around it: a wooden workbench with scattered tools, copper pots, a small round copper boiler with one short smokestack puffing a wisp of white steam, a vapor lantern (a glass globe filled with softly glowing amber vapor) on the bench, coils of brass pipe, a pressure gauge, a chalkboard with sketches (no readable text), a wooden stool, and a small round window glowing warm amber. Behind it spreads the night city: copper rooftops like islands in the steam sea, vapor lamps glowing amber, brick chimneys, a large pale hazy moon with a soft halo in a deep indigo sky. Cozy warm light on the clutter against the cool indigo night. Color palette: deep indigo #101B2E, amber #FFB65C, cream #F5EBDD, copper #B06A3B, brass #C9972E, verdigris green #4F8578. No exposed gears, no characters, no people, no readable text, no watermark, no logo.
```

---

## W6. 蒸気の海に沈んだ通り

```
Create one anime background concept art image in landscape 16:9, in 2D anime film style: cel-shaded anime illustration with painterly background art, steampunk Victorian fantasy, clean bold line art, night lighting.

Scene: an empty cobblestone street in the Victorian steampunk city Steamveil at night, sunk under the night steam tide. Thick white steam fills the street up to about knee height and drifts in slow rolling waves; the lower windows and doors of red brick shopfronts are half-hidden in the steam. Round glass globes of vapor lamps, each filled with softly glowing amber vapor, stand on black iron posts and glow beneath the steam, turning the steam sea warm amber near the ground. Cobblestones peek through the steam in patches, slightly glossy, reflecting the amber light. Warm lit upper windows; hanging shop signs only as silhouettes (no readable text); copper pipes running along the brick walls; verdigris-green copper roofs above; a distant clock tower silhouette; a large pale hazy moon with a soft halo in a deep indigo sky. No exposed gears, no flames, no people, no characters, no readable text, no watermark, no logo.
```

---

## W7. 蒸気灯（ヴェイパーランプ）デザイン

```
Create one anime prop design sheet in landscape 3:2 (1536x1024), on a plain light grey background (#EAEAE8), in 2D anime film style: cel-shaded anime illustration, steampunk Victorian fantasy, clean bold line art, night lighting.

The sheet shows the "VAPOR LAMP" of the city Steamveil in three views side by side — FRONT view, SIDE view, and DETAIL close-up of the globe:
- A small round glass globe filled with softly glowing amber vapor (#FFB65C) that swirls slowly inside like a tiny cloud; no flame, no filament.
- The globe sits in a simple ornate brass cradle on a short brass neck with a tiny round valve wheel.
- Mounted on a black iron post with a gentle curve; warm amber light spills from the globe onto the metal.
Color palette: brass #C9972E, copper #B06A3B, amber #FFB65C, iron #3A4048, glass highlights #E6EEF5. Top-left corner title "VAPOR LAMP" in clean bold sans-serif dark grey lettering; view labels "FRONT", "SIDE", "DETAIL" in clean bold sans-serif dark grey lettering, spelled exactly as written. No exposed gears, no flames, no text other than the title and the three labels, no watermark, no logo.
```

---

## 生成後の共通チェック

- [ ] **蒸気の海・緑青の銅板屋根・琥珀の蒸気灯・深い藍・滲む月**が入っているか
- [ ] ガス灯（炎・ランタンの火）や歯車が主役になっていないか（灯りは「光る蒸気のガラス玉」）
- [ ] キャラのシグネチャ色（シアン `#46E0FF`、クリムゾン `#D0312D`）が背景に使われていないか
- [ ] 人が写り込んでいないか／読める文字・看板が写り込んでいないか（W3・W7のラベルを除く）
- [ ] 3D・実写っぽくなっていないか
- [ ] 月が「滲んだ白い円＋光の輪」になっているか（くっきりした満月になっていないか）
- [ ] 遠景に飛行船が入っていないか
