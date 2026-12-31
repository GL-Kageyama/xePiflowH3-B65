# QA — STEAM HEART（P5）

観測: `scripts/eval_sp.py`（strips＋指標）→ `scripts/vlm_sp.py`（Qwen3-VL-8B・絶対評価のみ）→ `scripts/asr_sp.py`（whisper-small）→ `scripts/grade_sp.py`（PLAN §6 の 3 軸ルール）

## 1. カット別の判定

| # | 素材 | 判定 | S | B | A | appeal | 輝度std | 動き | パレット | VLM メモ |
|---|---|---|---|---|---:|---:|---:|---:|---:|---|
| 1 | `sp01_j1` | **pass** | 1 | 1 | 5/5 | 4 | 47.7 | 0.816 | 0.773 | Red scarf, steam, rooftops, clear motion progression |
| 2 | `sp02_dr_angry` | **pass** | 1 | 1 | 5/5 | 4 | 59.8 | 0.826 | 0.668 | Good push-in, clear reaction, consistent steampunk setting |
| 3 | `sp03_lyra_rise` | **pass** | 1 | 1 | 5/5 | 5 | 64.2 | 0.63 | 0.848 | Glowing wings, clear progression, cinematic appeal |
| 4 | `sp04_zeff_run` | **pass** | 1 | 1 | 5/5 | 4 | 49.9 | 0.752 | 0.841 | Good motion, clear reaction, consistent steampunk setting |
| 5 | `sp05_zeff_sprint` | **pass** | 1 | 1 | 4/5 | 5 | 54.4 | 0.777 | 0.617 | Strong cinematic tracking, consistent steampunk details |
| 5b | `sp19_lyra_glide` | **pass** | 1 | 1 | 5/5 | 5 | 45.5 | 0.807 | 0.916 | Glowing wings, steam, cityscape, dynamic camera, clean anatomy |
| 6 | `sp06_vault` | **pass** | 1 | 1 | 4/5 | 4 | 47.5 | 0.796 | 0.835 | Good motion, consistent steampunk setting, no artifacts. |
| 7 | `sp07_slide` | **pass** | 1 | 1 | 5/5 | 4 | 51.6 | 0.732 | 0.956 | Smooth slide, steam, scale change, no artifacts |
| 8 | `sp08_balance` | **pass** | 1 | 1 | 4/5 | 4 | 47.5 | 0.798 | 0.575 | Good motion, scale, reaction. Minor style drift. |
| 8b | `sp28_lyra_dive` | **pass** | 1 | 1 | 5/5 | 4 | 53.4 | 0.88 | 0.797 | Glowing wings, scale change, reaction acting, no artifacts |
| 9 | `sp09_gapjump` | **pass** | 1 | 1 | 5/5 | 4 | 48.8 | 0.848 | 0.825 | Good motion, clear scale change, no artifacts. |
| 9b | `sp30_chase_2shot` | **pass** | 1 | 1 | 5/5 | 4 | 55.8 | 0.71 | 0.766 | Good chase sequence with clear camera and reaction. |
| 10 | `sp10_wallkick_foot` | **pass** | 1 | 1 | 4/5 | 4 | 48.6 | 0.708 | 0.694 | Solid wall kick, clean transitions, strong cinematic appeal |
| 11 | `sp11_wallkick_leap` | **pass** | 1 | 1 | 4/5 | 4 | 32.8 | 0.696 | 0.884 | Character jumps across rooftops, scarf flares, camera zooms in. |
| 12 | `sp12_drop` | **pass** | 1 | 1 | 4/5 | 4 | 36.6 | 0.571 | 0.695 | Clear drop, scale change, new element, no artifacts |
| 13 | `sp13_roll` | **pass** | 1 | 1 | 4/5 | 5 | 47.6 | 0.704 | 0.826 | Perfect execution of roll, camera, and character reaction. |
| 15 | `sp14_pose` | **pass** | 1 | 1 | 3/5 | 5 | 40.9 | 0.639 | 0.862 | Strong cinematic zoom, clear reaction, consistent steampunk setting |
| 16 | `sp15_slip` | **pass** | 1 | 1 | 5/5 | 5 | 45.5 | 0.633 | 0.937 | Strong cinematic push-in with clear reaction and scale change. |
| 17 | `sp16_orb_roll` | **pass** | 1 | 1 | 4/5 | 5 | 43.5 | 0.626 | 0.879 | Cat's paw appears, camera zooms in, brass orb rolls |
| 18 | `sp17_candela` | **pass** | 1 | 1 | 5/5 | 5 | 59.9 | 0.712 | 0.802 | Cat holds orb, zooms in, steam city backdrop |

## 2. 台詞（ASR: whisper-small・言語 ja）

| 素材 | 台本 | 文字起こし | 類似度 |
|---|---|---|---:|
| `sp02_dr_angry_static` | 泥棒め！わしの子を返せーっ！ | さぁさぁ!2本目! わしのコーンを変えぜ! | 0.28 |
| `sp03_lyra_rise` | 発見。盗人サン、追跡します。 | 発見 相忍さん 追跡します | 0.64 |
| `sp04_zeff_run` | 悪いな、博士。借りるだけさ！ | 悪いな、ほかせ、カリルだけさ!カリルだけさ! | 0.41 |
| `sp15_slip` | ……見なかったことにしてくれ。 | 見なかったことにしてくれ | 1.00 |
| `sp02_dr_angry` | 泥棒め！わしの子を返せーっ！ | 2号目! わしのココをかえせ! | 0.42 |

※ whisper-small はカタカナ・固有名詞を誤聴きする（例：博士→ほかせ、盗人サン→相忍さん）。**発話が日本語で行われていることは確認できる**が、最終的な聞き取りは人間の確認が必要（`results/NEEDS_REVIEW.md`）。

## 3. 世界観チェック（VLM の place_ok 全件 true より）

- 緑青の銅板屋根／蒸気灯（琥珀のガラス玉）／蒸気の海／滲む月：全 20 カットで YES
- 歯車の描き込み・背景へのシアン/クリムゾン混入：指摘なし
- 参照外の人物・武器・ゴーグルの混入（extra_subjects）：全カット false

## 4. 生成後の 4 点＋α（絵コンテ付録 B）

- 同一性：全カット who_ok=true、style_integrity 4–5
- 動作の完遂：全カット action_ok=true
- 口・台詞：ASR 参照（上表）。口の動きは VLM では判定不能 → 人間確認
- つながり：継続（D6）は #5→#6 / #10→#11 / #12→#13 を設計（本版は R2V 単独生成）
- 破綻：anatomy_ok=true / artifacts=false / blended=false 全件

