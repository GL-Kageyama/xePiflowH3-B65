# 絵コンテ v1 — 短編「STEAM HEART」／18カット

> 台本：[`../screenplay/README.md`](../screenplay/README.md)（v4）／ キャラ：[`../draft/スチームパンクパルクール/Characters.md`](../draft/スチームパンクパルクール/Characters.md)／ 世界観：[`../draft/スチームパンクパルクール/世界観イメージ/README.md`](../draft/スチームパンクパルクール/世界観イメージ/README.md)
> 参照ベースの絵コンテシート：`sp_storyboard_v1.png`（プレースホルダ。本生成の後に実フレームへ差し替え）
> **カメラ記号**：`A`＝静止プロフィール（左→右・no flip）／`A'`＝静止（正面〜3/4）／`B'`＝静止→急寄り（snap zoom）
> **共通**：864×480・124f（5.17秒）・24fps・4step・seed42。全カット**空を1/3以上**、屋根は**緑青の銅板**、灯りは**琥珀の蒸気灯**、月は**滲んだ白い円＋ハロー**。シアンとクリムゾンは背景に置かない。

## サマリ

| # | 画面 | 秒 | 素材 | ワンアイデア（構図） | カメラ | 参照 |
|---|---|---|---|---|---|---|
| 1 | 0:00–0:04 | 4 | sp01 | 月を背に屋根から屋根へ跳ぶ**シルエット**。画面下に蒸気の海 | A | zeff+sky |
| 2 | 0:04–0:09 | 5 | sp02 | 屋上ラボ前の**中景**。杖を振り、煙突からトゲトゲ蒸気 | B' | dr+lab |
| 3 | 0:09–0:14 | 5 | sp03 | 屋根の縁に立つ**全身**。翼が開き、ジェットで上昇 | A' | lyra+sky |
| 4 | 0:14–0:19 | 5 | sp04 | 胸に光る orb を抱えて**正面寄りに走る**。顔が青く照らされる | A' | zeff+heart+roofs |
| 5 | 0:19–0:22 | 3 | sp05 | 屋根の尾根を**真横**に疾走。スカーフは真後ろ | A | zeff+roofs |
| 6 | 0:22–0:25 | 3 | sp06 | 鉄の手すりを片手で押して**跳び越える** | A | zeff+railing |
| 7 | 0:25–0:28 | 3 | sp07 | 太い蒸気配管の下を**上体を反らして**くぐる。蒸気が噴く | A | zeff+pipe |
| 8 | 0:28–0:31 | 3 | sp08 | 細い鉄骨の上を**両腕を広げて歩く**。下は蒸気の海 | A | zeff+beam |
| 9 | 0:31–0:35 | 4 | sp09 | 屋根の隙間を**助走→踏切→空中**。下に海の灯り（着地は描かない） | A | zeff+roofs |
| 10 | 0:35–0:37 | 2 | sp10 | レンガ壁を蹴る**ブーツのアップ**＋白い粉塵（顔なし） | A' | zeff+brick |
| 11 | 0:37–0:39 | 2 | sp11 | 壁から向かいの足場へ**斜めに跳ぶ**（回転なし） | A | zeff+brick |
| 12 | 0:39–0:43 | 4 | sp12 | 煙突の上から飛び降り、**屋根の陰に消える** | A | zeff+chimney |
| 13 | 0:43–0:46 | 3 | sp13 | 着地して**前転→立ち上がる**（挑戦枠） | A | zeff+roofs |
| 14 | 0:46–0:50 | 4 | sp01 再 | #1 と同じ素材を**スピードランプ**で（クライマックス） | A | （#1 と同じ） |
| 15 | 0:50–0:54 | 4 | sp14 | 着地→立ち上がり、**orb を脇に抱えて**スカーフを払いニヤリ | A' | zeff+heart+roofs |
| 16 | 0:54–0:59 | 5 | sp15 | 足が滑り**腕を風車**に回してズッコケ。照れ笑い | A' | zeff+roofs |
| 17 | 0:59–1:02 | 3 | sp16 | 転がる orb の**ローアングル**。手前の**白い前足**の前で止まる | A' | heart+candela+roof |
| 18 | 1:02–1:06 | 4 | sp17 | 柵の上を歩き、止まって**振り返るドヤ顔**（急寄り） | B' | candela+heart+railing |

---

## カット別

### #1 0:00–0:04（4秒）— sp01「J1 大ジャンプ」・A
- **構図**：真横（プロフィール）。屋根の端（左）から屋根の端（右）へ跳ぶ**シルエット**。画面下 1/3 は**蒸気の海**（下から琥珀の灯り）、上 1/3 は深い藍＋**滲む月**。人物は画面高の 1/3 程度。
- **光**：逆光。胸の orb のシアンの点だけが前に出る。スカーフの弧が速度を示す。
- **参照**：`ref_zeff_full` ＋ `env_night_sky`
- **プロンプト要点**：`side view, silhouette of the slim thief with a long crimson scarf leaps across a gap between verdigris-green copper rooftops, a glowing cyan orb at his chest, single leap, no flip, the sea of white steam far below glowing amber, a big softened moon with a halo, static camera`
- **演出メモ**：**顔は見せない**。#14 で同じ素材を再使用するので**両方に使える構図**（左右に余白）にする。タイトルは編集で重ねる。

### #2 0:04–0:09（5秒）— sp02「博士① 怒る」・B'
- **構図**：屋上ラボ（W5）の前。**広めの中景**で博士を左寄せ、右に開いた空と蒸気。杖を振り、煙突からトゲトゲの白い蒸気。
- **光**：琥珀の蒸気灯が横から。髭（暖かい白）が光る。空は藍。
- **参照**：`ref_dr_full` ＋ `ref_dr_face` ＋ `env_roof_lab`
- **プロンプト要点**：`medium wide shot, the short round old inventor stands in front of his rooftop workshop, shakes his wrench-shaped cane, spiky jets of white steam burst from the copper boiler on his back, his white mustache puffs up as he shouts, camera pushes in quickly to a close-up of his angry face, vapor lamps glow amber`
- **演出メモ**：台詞「泥棒め！わしの子を返せーっ！」。**静止版と急寄り版の 2 本を比較**（R5 検証）。寄りは**最後の 1/3**で顔へ。
- **代替**：静止のみ（`the camera is static`）。

### #3 0:09–0:14（5秒）— sp03「リラ① 翼展開→上昇」・A'
- **構図**：屋根の縁に立つ**全身**（3/4）。背中の翼が白いマント状 → 開く → 蒸気ジェットで上昇。上半分は夜空と蒸気の雲。
- **光**：胸のコアが明るくなる。翼の縁がシアンに光る（背景には置かない）。
- **参照**：`ref_lyra_full` ＋ `ref_lyra_face` ＋ `env_night_sky`
- **プロンプト要点**：`medium shot, porcelain-white android girl with silver-white bob and white dress stands on a rooftop edge, her brass wings unfold wide with a soft click, the cyan core on her chest glows brighter, she speaks one short line calmly, then lifts off and hovers with white steam jetting down, camera tilts up slightly, night sky with a softened moon`
- **演出メモ**：台詞「発見。盗人サン、追跡します。」。**カメラはわずかなティルトアップのみ**。
- **代替**：上昇なし（翼展開＋台詞のみ）。

### #4 0:14–0:19（5秒）— sp04「ゼフ④ 盗品を抱えて走る」・A'
- **構図**：正面寄り（3/4）で**カメラが後退**しながら、屋根を走るゼフ。胸に orb、顔は青く照らされる。背景に屋根の列＋蒸気の海。
- **光**：orb のシアンが顔と口元を下から照らす。背景は藍＋琥珀。
- **参照**：`ref_zeff_full` ＋ `ref_steamheart` ＋ `env_course_panorama`（顔参照は full で代替）
- **プロンプト要点**：`medium shot tracking backward in front of the slim thief as he runs along verdigris copper rooftops at night, he hugs a round brass orb with a glowing cyan core to his chest, the cyan glow lights his face and grin, his long crimson scarf streams straight behind him, he says one short line, the sea of white steam far below`
- **演出メモ**：台詞「悪いな、博士。借りるだけさ！」。**手＋orb の接触がリスク**（R3）。崩れたら「胸に抱える」→「脇に挟む」に言い換え。
- **代替**：orb を抱えず走る（台詞のみ）。

### #5 0:19–0:22（3秒）— sp05「① スプリント」・A
- **構図**：**真横**。屋根の尾根を左→右に疾走。画面下に屋根の稜線、奥に街の灯りと蒸気の海。
- **光**：夜空の藍＋屋根の緑青の鈍い反射。琥珀の窓。
- **参照**：`ref_zeff_full` ＋ `env_course_panorama`
- **プロンプト要点**：`medium wide side shot in profile, the slim thief sprints along the ridge of verdigris copper roofs from left to right, leaning forward with arms pumping, his long crimson scarf streaming straight behind him, static camera, distant clock tower and steam`
- **演出メモ**：編集で **1.3 倍速**。足音は瓦の連打。

### #6 0:22–0:25（3秒）— sp06「② レールヴォルト」・A
- **構図**：**真横**。太い鉄の手すり（`env_detail_railing`）が画面下 1/3。ゼフが片手を一瞬ついて跳び越え、そのまま走り続ける。
- **光**：手すりの鉄の鈍い光。向こうに蒸気灯。
- **参照**：`ref_zeff_full` ＋ `env_detail_railing`
- **プロンプト要点**：`medium side shot, the thief runs left to right and plants one hand briefly on a thick iron rooftop railing, vaults over it and keeps running, static camera, verdigris copper roof and amber vapor lamps, steam drifting`
- **演出メモ**：**手のタッチは一瞬**。手元アップは入れない。失敗時は「手を触れないハードル跳び」に変更。

### #7 0:25–0:28（3秒）— sp07「③ スライド」・A
- **構図**：**低い位置からの真横**。太い真鍮の蒸気配管が画面の上辺を横切る。ゼフが上体を反らし脚を前でくぐる。接地は蒸気で隠す。
- **光**：配管の真鍮のハイライト。噴く蒸気は白。
- **参照**：`ref_zeff_full` ＋ `env_detail_steam_pipe`
- **プロンプト要点**：`low side view, the thief slides under a thick brass steam pipe, leaning far back with his legs forward, a puff of white steam bursts from the pipe as he passes, left to right, static camera, verdigris copper roof`
- **演出メモ**：**姿勢は単純化**（上体を反らす＋脚を前）。配管は太く。編集で蒸気ワイプ。

### #8 0:28–0:31（3秒）— sp08「④ レールバランス」・A
- **構図**：やや引きの**真横**。細い鉄骨が画面下 1/4 を横切る。両腕を広げて**歩く**（走らない）。下は蒸気の海、奥に街。
- **光**：鉄骨のシルエット、下からの琥珀の照り返し。
- **参照**：`ref_zeff_full` ＋ `env_detail_iron_beam`
- **プロンプト要点**：`medium wide side shot, the thief walks carefully along a narrow iron beam with both arms stretched out for balance, thick steam rising far below the sea of white steam glowing amber, left to right, static camera`
- **演出メモ**：**歩く**。足元は蒸気で隠す。

### #9 0:31–0:35（4秒）— sp09「⑤ ギャップジャンプ」・A
- **構図**：**真横**。屋根の隙間（下に海の灯り）。助走→踏切→**空中で終わる**。向こうの屋根は画面右端に少し入れる。
- **光**：踏切で蒸気が舞う。月のハロー。
- **参照**：`ref_zeff_full` ＋ `env_course_panorama`
- **プロンプト要点**：`side profile, the thief runs and leaps across a gap between verdigris copper rooftops, body stretched mid-air, ends mid-air over the opposite roof, the sea of white steam far below glowing amber, left to right, static camera`
- **演出メモ**：**着地を描かない**（空中で終わる）。編集でスピードランプ（助走速め→頂点スロー）。

### #10 0:35–0:37（2秒）— sp10「⑥a 壁キック（足元）」・A'
- **構図**：**アップ**。クリーム×茶のブーツ（真鍮のつま先）が赤レンガ壁を蹴る。白い粉塵。**顔も全身も写さない**。
- **光**：レンガに夜の冷たい光＋蒸気灯の暖色。
- **参照**：`ref_zeff_full`（ブーツ）＋ `env_detail_brick_wall`
- **プロンプト要点**：`extreme close-up of a cream-and-brown boot with a brass toe cap kicking hard off a red brick wall, a small puff of brick dust, night lighting, static camera, no face, no full body`
- **演出メモ**：2秒にトリム（または 2 倍速）。`sp11` とセットで「蹴った→跳んだ」を編集で作る。

### #11 0:37–0:39（2秒）— sp11「⑥b 壁から跳ぶ」・A
- **構図**：**真横**。壁は画面左端に少しだけ。ゼフが右下の足場へ**斜めに跳ぶ**。回転なし。
- **光**：壁の影、向こうに街の灯り。
- **参照**：`ref_zeff_full` ＋ `env_detail_brick_wall`
- **プロンプト要点**：`side view, the thief leaps diagonally from the left edge of the frame across to a rooftop ledge on the right, body stretched, no flip, red scarf streaming, static camera, red brick wall at the left edge`
- **演出メモ**：2秒にトリム。**`no flip` を明記**。

### #12 0:39–0:43（4秒）— sp12「⑦ ドロップ」・A
- **構図**：**真横**。高い煙突（`env_detail_chimney`）の上から低い屋根へ飛び降りる。スカーフが上へなびく。**屋根の陰に消える**ところで終わる。
- **光**：煙突のシルエット、下の蒸気の海が琥珀。
- **参照**：`ref_zeff_full` ＋ `env_detail_chimney`
- **プロンプト要点**：`side view, the thief jumps down from the top of a tall brick chimney toward a lower roof, his scarf streams upward, he drops behind the roof edge and disappears from view, verdigris copper roof, the sea of white steam below, static camera`
- **演出メモ**：**着地を見せない**。編集でスピードランプ（落ち始めスロー→加速）。

### #13 0:43–0:46（3秒）— sp13「⑧ ランディングロール」・A【挑戦枠】
- **構図**：**真横**。屋根に着地し、前転して流れるように立ち上がる。背景に街の灯りと蒸気の海。
- **光**：着地で蒸気が舞う。月のハロー。
- **参照**：`ref_zeff_full` ＋ `env_course_panorama`
- **プロンプト要点**：`side view, the thief lands on a verdigris copper rooftop, tucks into a forward shoulder roll and rises smoothly to his feet in one fluid motion, left to right, static camera, steam and amber lamps behind`
- **演出メモ**：前転は**手足の交差・胴体の崩れ**が出やすい。1.3 倍速で一瞬で見せる。
- **代替**：`sp25` 着地クラウチング（`lands in a low crouch, then slowly stands up`）。

### #14 0:46–0:50（4秒）— sp01 再（#1 と同じ素材）・A
- **構図**：#1 と同じ（シルエットの大ジャンプ）。**編集でクライマックスに**：助走を速く、頂点でスロー。
- **光**：同じ（逆光＋orb のシアン＋スカーフの弧）。
- **参照**：（#1 と同じ。再エンコード不要）
- **演出メモ**：BGM が上がる位置。**#1 と同一素材なので、#1 の尺を短く・#14 を長く**使うとリフレインになる。
- **代替**：`sp19` リラ②滑空に差し替えも可（ただし主役が変わる）。

### #15 0:50–0:54（4秒）— sp14「ゼフ② 決めポーズ」・A'【挑戦枠】
- **構図**：**中景**（3/4）。低く沈んだ姿勢から立ち上がり、**orb を左腕に抱えたまま**右手でスカーフをバサッと払い、親指で直してニヤリ。背景は屋根＋蒸気の海。
- **光**：orb のシアンが脇と胸元を照らす。夜空は藍。
- **参照**：`ref_zeff_full` ＋ `ref_zeff_face` ＋ `ref_steamheart`（余裕があれば `env_course_panorama` で 4 枚は避け、3 枚で試す）
- **プロンプト要点**：`medium shot, the thief rises from a low crouch on a verdigris copper rooftop, cradling a round brass orb with a glowing cyan core under his left arm, he flicks one end of his long crimson scarf with his free hand and flashes a cocky grin with a tiny fang, static camera, the sea of white steam far below`
- **演出メモ**：orb の形状保持がリスク（**R3**）。腕と一体化するなら `sp26`（orb なし版）へ。**#15→#16 の 3 秒後ズッコケ**がギャグの核。
- **代替**：`sp26` ゼフ②（heart なし）。

### #16 0:54–0:59（5秒）— sp15「ゼフ③ ズッコケ」・A'
- **構図**：**中景**（3/4）。足が滑り、**腕を風車のように回して**バランスを崩し、こらえて気まずい姿勢で固まる。スカーフの端が屋根に垂れて引きずる。照れ笑い。
- **光**：夜空の藍＋屋根の緑青。琥珀の窓。
- **参照**：`ref_zeff_full` ＋ `ref_zeff_face` ＋ `env_course_panorama`
- **プロンプト要点**：`medium shot, the thief slips on a loose copper roof panel, wobbles with his arms windmilling, barely catches his balance and freezes in a stiff awkward stance, one end of his crimson scarf droops and drags on the roof, he grins sheepishly and says one short line, static camera`
- **演出メモ**：台詞「……見なかったことにしてくれ。」。**照れ笑いの反応を 1 秒ホールド**（10 検証の「反応が読める」条件）。
- **代替**：台詞なし（字幕）。

### #17 0:59–1:02（3秒）— sp16「E1 転がるハート＋白い前足」・A'
- **構図**：**ローアングル**のアップ。緑青の銅板屋根を orb が左→右に転がり、**画面手前の白い前足**の前で止まる。青い光が白い毛を照らす。**前足だけ**が写る。
- **光**：orb のシアンが主光源。屋根の銅板に反射。
- **参照**：`ref_steamheart` ＋ `ref_candela_full`（前足）＋ `env_detail_copper_roof`
- **プロンプト要点**：`close-up, low angle, a round brass orb with a glowing cyan core rolls across verdigris copper roof panels from left to right, wobbles to a stop in front of two white cat paws in the foreground, the cyan glow lights the white fur, only the paws are visible, static camera`
- **演出メモ**：転がり→停止→静寂→鈴「チリン」（#18 へ）。前足が崩れたら `sp24`（ハートのみ）。
- **代替**：`sp24` E1a。

### #18 1:02–1:06（4秒）— sp17「カンテラ① くわえて振り返る」・B'
- **構図**：**近景**。鉄の柵（`env_detail_railing`）の上を、orb を口にくわえて左→右へ歩く。止まって頭をカメラへ向け、**大きな緑の目でドヤ顔**。急寄りで顔へ。背景は夜の街と蒸気の海。
- **光**：orb のシアンが**白いマズルと真鍮の鈴**を照らす。琥珀の灯りが遠景。
- **参照**：`ref_candela_full` ＋ `ref_candela_face` ＋ `ref_steamheart`（＋ `env_detail_railing`）
- **プロンプト要点**：`close-up, the chubby black-and-white tuxedo cat walks along an iron railing at night holding a round brass orb with a glowing cyan core gently in his mouth, the cyan glow lights his white muzzle and brass bell, he stops and turns his head to the camera with big green eyes and a smug face, camera snaps in quickly to his face at the end, vapor lamps and steam behind`
- **演出メモ**：鳴き声「ニャッ」＋鈴「チリン」。**急寄り版と静止版を比較**（R5）。**ここで終わり**（余韻を残す）。
- **代替**：静止のみ。オプションで `sp20` カンテラ⑤（去っていく）を足す。

---

## 付録 D. チェイス・レイヤー（追跡の挿入カット・台本 §12）

パルクール区間は**ゼフのソロのまま**、間に**リラの追跡カットを挿す**（+9秒 → 75秒版）。番号は挿入位置に `b` を付ける。

| 挿入 | ID | 内容 | 秒 | カメラ | 参照 | シートの絵 |
|---|---|---|---|---|---|---|
| #5 の後 | **#5b** `sp19` | リラ②滑空：夜空を左→右へ一直線。翼全開、白い蒸気を引く | 3 | A（真横・静止） | lyra_full ／ env_night_sky | W4 夜空 |
| #8 の後 | **#8b** `sp28` | リラ降下・接近：屋根の後方へ降りてきて宙で止まる。**距離が詰まる** | 3 | A'（やや俯瞰） | lyra_full＋lyra_face ／ env_course_panorama | W2 屋上（寄り） |
| #9 の後 | **#9b** `sp30` | 2ショット追走：**手前**を走るゼフ＋**奥の上空**にリラ（小さく）。ゼフが一瞬振り返る | 3 | A（やや引き・静止） | zeff_full＋lyra_full ／ env_course_panorama | KV（4人ポスター） |
| （任意）#12 の後 | `sp29` | ゼフの振り返り（肩越しに後ろを見て前へ） | 2 | A' | zeff_full＋zeff_face ／ env_course_panorama | — |
| （任意）#18 の後 | `sp22` | リラ③猫を見つけて止まる（「……猫です。かわいい。」）＝追跡の決着 | 4 | A' | lyra_full＋lyra_face＋candela_full ／ env_course_panorama | — |

### #5b 0:22–0:25（3秒）— sp19「リラ② 滑空」・A
- **構図**：**真横**。夜空を左→右へ滑空するリラ。翼を広げ、背後に白い蒸気の筋。画面下に蒸気の海と琥珀の街灯、右上に滲む月。
- **光**：翼の縁とコアがシアン。白いドレスは月明かりで明るく、藍空に対して**シルエット気味**に読ませる。
- **参照**：`ref_lyra_full` ＋ `env_night_sky`
- **プロンプト要点**：`medium wide shot, the porcelain-white android girl glides through the night sky above the steam city from left to right, her large brass wings spread wide with glowing cyan edges, thin white steam jets trailing behind her, silver-white bob and dress hem streaming back, calm focused face, the sea of white steam and amber city lights far below, a big softened moon, static camera`
- **演出メモ**：1.3 倍速で 3 秒。**ゼフと同じ左→右**（同じコース上にいることを示す）。追い抜き・横切りは入れない。

### #8b 0:34–0:37（3秒）— sp28「リラ 降下・接近」・A'
- **構図**：やや俯瞰。夜空から屋根の後方へ**降りてくる**リラ。翼は開いたまま、蒸気を下へ噴いて屋根の上で止まる。
- **光**：コアと翼のシアンが屋根の緑青に映る。下の蒸気の海は琥珀。
- **参照**：`ref_lyra_full` ＋ `ref_lyra_face` ＋ `env_course_panorama`
- **プロンプト要点**：`medium shot, the android girl descends from the night sky toward a verdigris-green copper rooftop, her brass wings spread and glowing cyan edges, white steam jetting downward, she hovers just above the roof and looks down at the roof ahead of her, the sea of white steam below glowing amber, slightly high angle, static camera`
- **演出メモ**：**#5b より近い**（エスカレーション）。ここで「次は捕まる」という圧を出す。

### #9b 0:41–0:44（3秒）— sp30「2ショット追走」・A
- **構図**：やや引きの**真横**。**手前（中景）**を走るゼフ、**奥の上空**に小さくリラ。ゼフが一瞬**肩越しに振り返る**。下に蒸気の海、月。
- **光**：ゼフの orb のシアンと、リラの翼のシアンが**対角**に置かれる（同じ色＝同じ「純粋な発光蒸気」）。
- **参照**：`ref_zeff_full` ＋ `ref_lyra_full` ＋ `env_course_panorama`（**2人＝3枚**）
- **プロンプト要点**：`wide side shot, in the foreground the slim thief in a long crimson scarf runs left to right along verdigris copper rooftops holding a glowing cyan orb at his chest, far behind him in the night sky the winged android girl glides after him as a small white-and-cyan figure, he glances back over his shoulder for a moment, the sea of white steam below, a big softened moon with a halo, static camera`
- **演出メモ**：**未検証の組み合わせ**（2人＋飛行）。崩れたら `sp30` を落として `#5b`＋`#8b`＋`sp29` に切替。

---

## 付録 A. 絵コンテシート

- `sp_storyboard_v1.png` — **4×6 グリッド（表題＋#1–#18＋チェイス3本 #5b/#8b/#9b＋凡例＋チェイス説明）**。**参照画像ベースのプレースホルダ**（各パネルは対応する環境画像 W1–W7／KV のクロップ。人物は入っていない）。
  - チェイスのパネルは**番号チップがクリムゾン**（#5b/#8b/#9b）。#9b は 2 ショットなので KV（4人ポスター）をプレースホルダに使用。
  - #1 と #14 は**同一素材（sp01）なので同じ絵**（意図的）。#3 は同じ夜空画像のクロップ位置を変えて重複感を避けている。
  - W3（エレメント集）は 6 パネルに切り出して #6 railing / #7 pipe / #8 beam / #10・#11 brick / #12 chimney / #17 copper roof / #18 railing に割り当て。
- 生成スクリプト：`../scripts/build_sp_storyboard.py`（`python3 scripts/build_sp_storyboard.py` で再生成。`--out` で出力先変更）
- 本生成の後、各カットの**代表フレーム（strips）で差し替えた v2** を作る（CUTS の画像キーを差し替えて再実行）。

## 付録 B. 生成後のチェック（全カット共通・4点＋α）

1. **同一性**：顔・髪・衣装・スカーフ・翼・鈴が参照どおりか（色・形が背景に溶けていないか）
2. **動作の完遂**：1 動作が最後まで完了したか（途中で止まらない）
3. **口・台詞**：口の動きが台詞と合っているか／聞き取れるか（#2, #3, #4, #16）
4. **つながり**：最終フレームが次カットに繋がるか（#13→#15、#17→#18 は特に）
5. **世界観**：緑青の屋根／蒸気灯（炎なし）／蒸気の海／滲む月／歯車なし／背景にシアン・クリムゾンなし
6. **破綻**：手＋orb、接地、前転、脚の増殖、顔のドリフト

## 付録 C. この段階の TODO（P0 以降）

- [ ] `assets/` に参照画像を用意（キャラ 5 種・環境 9 種・KV 1 種）。**キャラシートは多パネル＋英字ラベル入りなので、そのままでは参照に使えない** → hero 全身と顔アップを切り出し、または `ref/参照画像プロンプト.md` で再生成
- [ ] W3（屋上エレメント集）を **6 パネルに切り出し** → `env_detail_railing` / `env_detail_steam_pipe` / `env_detail_iron_beam` / `env_detail_brick_wall` / `env_detail_chimney` / `env_detail_copper_roof`
- [ ] W7 → `env_vapor_lamp.png`、W1/W2/W4/W5/W6 → `env_city_panorama` / `env_course_panorama` / `env_night_sky` / `env_roof_lab` / `env_steam_sea_street`（必要なら 16:9 にクロップ）
- [ ] `prompts/steampunk_parkour/<name>.txt`（自然言語 1 本・17 本）と `prompts/steampunk_parkour/specs/<name>.json` を作る（本絵コンテの「プロンプト要点」を土台に、台詞・`no flip`・`static camera` を加筆）
- [ ] `assets/*.png` を `$XEPI_ROOT/ComfyUI/input/steamheart/` にコピー（spec の `images` は input からの相対パス：`steamheart/ref_zeff_full.png` など）
- [ ] cond 名は `sp01_j1` … `sp17_candela`（台本 §11 の表）。cond は `$XEPI_ROOT/cond_r2v/sp*.pt`（**消さない**）
- [ ] パイロット 3 本（`sp02` 静止版／急寄り版、`sp01`、`sp17`）→ R1〜R5 判定
- [ ] 判定後に残り 14 本＋代替（`sp24`–`sp26`）を生成




