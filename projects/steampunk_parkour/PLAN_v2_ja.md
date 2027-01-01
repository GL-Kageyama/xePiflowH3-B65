# v2 計画書 — 短編「STEAM HEART」約 105 秒版（v1 の拡張）

**状態：完了（2027-01-01）** — `results/steamheart_105s_v2.mp4`（**108.5 秒・33 カット**）。結果は [`results/RESULTS_v2_ja.md`](results/RESULTS_v2_ja.md)。
達成：I2V 継続 8 境界（**31.8–33.9 dB**・fl2va 必須）／動静エネルギー比 **1.05→3.15**・音量差 31.4dB・無音 2・切替 12・最長静 4／強度ティア **32/32 PASS**（S 2.9・A 2.3・B 0.6）／感情 平均強度 3.83・可読性 4.46／J/L カット 5。
未達：全体平均 PSNR 15.5（目標 20 → I2V をさらに 10〜14 境界）／最長の動の連続 8（目標 ≤6）。

作成: 2027-01-01 ／ 対象: `~/xePiflowH3-B65/projects/steampunk_parkour/`
v1 の成果物：`results/steamheart_75s_v1.mp4`（75.04 秒・21 カット）— **v1 はこのまま「第 1 版」として固定・保存**し、v2 は別ファイル（`results/steamheart_105s_v2.mp4`）として作る。
関連: [`PLAN_ja.md`](PLAN_ja.md)（v1 の実行計画・§6 観測ループ・§6-5b モーション検品）／[`screenplay/README.md`](screenplay/README.md)／[`storyboard/README.md`](storyboard/README.md)／[`results/RESULTS_ja.md`](results/RESULTS_ja.md)

---

## 0. v1 の自己評価（数字で見る問題）

視聴所見：**「話がぶつぎりで唐突」「激しい動きはできているが、感情表現・観客を魅了する演出論に届いていない」**。原因を実測で分解した。

| 症状 | 実測（v1） | 原因 |
|---|---|---|
| **ぶつ切り** | カット境界 **20/20 がハードカット**（境界 PSNR 平均 **10.7 dB**・最大 13.5・20dB 超 0 本。I2V 継続なら 28〜31 dB 出る検証済み） | 全カットを R2V 単独生成にした（`PLAN §6-5b` 以前の設計）。カット間に**画の連続性がゼロ** |
| テンポが単調 | 平均ショット長 **3.57 秒**（最短 2.0／最長 5.0）、**11/21 本が 1.3〜1.5 倍速**、スピードランプ未使用 | 速い・短いの一辺倒。**緩急（間）がない** |
| **話が唐突** | 導入カット **0 本**（いきなり跳躍 → 博士の怒り → リラ登場）。盗みの場面・動機・「なぜ追うか」の説明がない | v3.1 台本の圧縮で **プロローグを削った** |
| 感情が乗らない | **反応ショットは 10 本あるが、単発**（次のカットで誰も反応しない）。リラの内面（興味・戸惑い）は 0 カット | 追跡が「宣言 → 3 本の挿入」だけで、**関係が変化しない** |
| 音 | BGM なし・環境音のみ、**J/L カット（音の橋渡し）0 本**、無音の設計なし | 編集で音を設計していない |
| 終わり | カンテラのドヤ顔で即終了（**エンドカード・余韻 0 秒**） | 余韻の設計なし |

> v1 の**良かった点は維持**する：技術品質（20/20 PASS・破綻 0・NG 0）、1 カット複数演出（D1〜D6）、パルクール 6 技・急寄り・2 人カット・台詞（日本語）の実証、モーション検品 NG 0。

---

## 1. v2 の目標（受け入れ基準・測定可能）

| # | 目標 | 指標（v1 → v2） |
|---|---|---|
| G1 | **つながりを自然にする** | 境界 PSNR 平均 10.7 dB → **≥ 20 dB**（I2V 継続を **8 境界以上**で使用、継続ペアは ≥25 dB）。「唐突」と感じる境界 0（人間の通し視聴） |
| G2 | **緩急をつける** | 平均ショット長 3.57 → **3.9〜4.3 秒**、**4〜7 秒の「間」カット ≥ 4**、連続早送りは **2 本まで**、スピードランプ ≥ 3 箇所 |
| G3 | **話の筋を通す** | プロローグ 4 カット＋エピローグ 3 カットを追加（盗みの理由・怒りの理由・追跡の終わり方を明示） |
| G4 | **感情を描く** | 感情ビートを 4 幕に配置（§3）。**反応ショット ≥ 8 本**（うち 1 秒ホールド ≥ 6）・**視線のリレー ≥ 4 組**・**光（シアン）の感情利用 ≥ 3 回** |
| G5 | **音で繋ぐ** | J/L カット **≥ 8**、無音の「間」**≥ 2 箇所**、BGM は「無し」または最小限のベッド（§5） |
| G6 | **尺** | 75 秒 → **約 105 秒（±5 秒）**、カット数 21 → **33〜35** |
| G7 | 品質維持 | 検品（3 軸＋モーション検品）で **NG 0**、既存 21 カットは再利用（差し替え ≤ 2） |

---

## 2. 物語 v2（4 幕・約 105 秒）

```
ACT1 導入（0:00–0:24）: 夜の街 → 博士の屋上ラボ → ステームハートの光 → 盗み → 気づく博士 → リラ起動
ACT2 追跡（0:24–0:56）: 逃走 → パルクール6技（既存）＋ リラの追跡（既存）＋ 感情の芽生え（新規2）
ACT3 崩壊（0:56–1:16）: 決めポーズ → ズッコケ → ハートが転がる → リラが追いつく → 猫が横取り
ACT4 収束（1:16–1:45）: ゼフとリラの無言の共犯 → カンテラのドヤ顔 → リラが猫に惚けて追跡放棄 → エンドカード
```

### ビート表（新規 / 既存を明記）

| 幕 | # | 内容 | 素材 | 感情の狙い |
|---|---|---|---|---|
| 1 | 0 | **新** 街の俯瞰（蒸気の海・滲む月・時計塔）＋タイトル「STEAM HEART」 | `sp32_city_establish` | 世界への没入 |
| 1 | 1 | 既存 `sp01_j1` 大ジャンプ（シルエット） → タイトル明けのフック | 既存 | 期待 |
| 1 | 2 | **新** 屋上ラボ：台座のステームハートが脈打つ／博士が「わが子」を掲げる | `sp18_heart_glow` ＋ **`sp33_dr_pride`**（自慢） | 愛着（盗まれる理由） |
| 1 | 3 | **新** ゼフが台座からハートを掴む（手と光のインサート） | `sp34_steal` | 緊張（盗みの瞬間） |
| 1 | 4 | 既存 `sp02_dr_angry` 博士激怒（台詞） | 既存 | 怒り＝愛着の裏返し |
| 1 | 5 | **新** リラ起動：目が開き、コアが灯る（insert）→ 既存 `sp03_lyra_rise` | **`sp35_lyra_boot`** ＋ 既存 | 無機→意志 |
| 2 | 6 | 既存 `sp04_zeff_run`（台詞） | 既存 | 強がり |
| 2 | 7–14 | 既存パルクール＋チェイス（`sp05`,`sp19`,`sp06`,`sp07`,`sp08`,`sp28`,`sp09`,`sp30`） | 既存 | 高揚・圧迫 |
| 2 | 15 | **新** リラの目（コアの反射にゼフが映る）＝「予測不能」への興味 | `sp36_lyra_interest` | 好奇心 |
| 2 | 16 | **新** ゼフの振り返り（肩越し・焦り） | `sp29_zeff_glance`（計画済み・未生成） | 焦り |
| 2 | 17–20 | 既存 `sp10`,`sp11`,`sp12`,`sp13` | 既存 | 消耗 |
| 3 | 21 | 既存 `sp01_j1` 再（クライマックス） | 既存 | 最高潮 |
| 3 | 22 | 既存 `sp14_pose`（決めポーズ） | 既存 | 慢心 |
| 3 | 23 | 既存 `sp15_slip`（ズッコケ・台詞） | 既存 | 瓦解 |
| 3 | 24 | 既存 `sp16_orb_roll`（ハートが転がる） | 既存 | 喪失 |
| 3 | 25 | **新** リラが手を伸ばす／届く直前で止まる | `sp37_lyra_hand` | 惜（おしい） |
| 3 | 26 | 既存 `sp17_candela`（猫がくわえて振り返る） | 既存 | 逆転 |
| 4 | 27 | **新** ゼフ→リラの視線（無言の共犯①：ゼフ） | `sp38_zeff_look` | 照れ・敗北の受容 |
| 4 | 28 | **新** リラ→ゼフ（②：リラ、微かに首をかしげる） | `sp39_lyra_look` | 人間味 |
| 4 | 29 | **新** リラ③ 猫を見つけて止まる（台詞「……猫です。かわいい。」）＝追跡放棄 | `sp22_lyra_cat`（計画済み・未生成） | 解毒・笑い |
| 4 | 30 | 既存 `sp17_candela` を短く再利用 or **新** `sp20_candela_away`（後ろ姿で去る） | 既存／`sp20` | 余韻 |
| 4 | 31 | **新** エンドカード：ステームハートの光が淡く灯り「STEAM HEART」 | `sp41_endcard` | 余韻・反復 |

**新規生成は 11 本**：`sp32_city_establish` / `sp18_heart_glow` / `sp33_dr_pride` / `sp34_steal` / `sp35_lyra_boot` / `sp36_lyra_interest` / `sp29_zeff_glance` / `sp37_lyra_hand` / `sp38_zeff_look` / `sp39_lyra_look` / `sp22_lyra_cat`（＋任意で `sp20_candela_away` / `sp41_endcard`）。既存 21 本は基本そのまま再利用。

---

## 2-2. 緩急設計（コンセプト：**「静の谷」と「動の山」を交互に詰め込む**）— 2027-01-01 改訂

**狙い**：1 分の平坦な連続をやめ、**長い「間」（静）**と**短く速い「山」（動）**を交互に置く。落差そのものを快感にする。

### 2-2-1. 静と動の定義（編集・生成の両方で拘束）
| 種別 | 画面秒 | カメラ | 速度 | 音 | 生成上の制約 |
|---|---|---|---|---|---|
| **静（谷）** | **4.0〜6.0 秒**（長い静は 6 秒） | 静止 or **ごくゆっくり寄る** | 等速のみ | 環境音のみ／**無音**（台詞は `sp33`・`sp22` の 2 本だけ） | 動作 1 つ、人物は小さく、**新要素は入れない**、速いカメラ禁止 |
| **動（山）** | **2.0〜2.5 秒** | 急寄り／whip／縦追従／俯瞰 | **1.3〜1.5 倍速**＋スピードランプ | 足音・風・打撃音（大） | 動作 1 つ、**no flip**、`1 カット = 1 アクション` |

### 2-2-2. 構成（約 110 秒・33 カット＝静 13／動 20）
```
0:00 ─── ACT1 静の谷（34s） ───┤ 0:34 ── ACT2 動の山（32s） ──┤ 1:06 ─ ACT3 交代（28s） ─┤ 1:34 ─ ACT4 静（20s） ─ 1:54?→ 調整
```
| # | 素材 | 種別 | 秒 | 速度 | カメラ | 役割 |
|---:|---|---|---:|---:|---|---|
| 0 | `sp32_city_establish` | **静** | 6.0 | 1.0 | ゆっくり寄る | 世界への没入＋タイトル。**環境音のみ** |
| 1 | `sp01_j1` | 動 | 3.5 | 1.0 | 横・シルエット | タイトル明けの小フック |
| 2 | `sp18_heart_glow` | **静** | 4.0 | 1.0 | 静止 | orb の脈（予兆） |
| 3 | `sp33_dr_pride` | **静** | 5.0 | 1.0 | ゆっくり寄る | 博士の自慢（**台詞**）＝愛着 |
| 4 | `sp34_steal` | 動 | 2.5 | 1.0 | insert→ティルト | 盗みの瞬間 |
| 5 | `sp02_dr_angry` | 動 | 5.0 | 1.0 | **push-in** | 怒り（**台詞**） |
| 6 | `sp35_lyra_boot` | **静** | 2.5 | 1.0 | ゆっくり寄る | 起動（目とコア）※静の短い挿し込み |
| 7 | `sp03_lyra_rise` | 動 | 5.0 | 1.0 | 縦追従 | 宣言（**台詞**）＋上昇 |
| 8 | `sp04_zeff_run` | 動 | 5.0 | 1.0 | 低角バック | 逃走（**台詞**） |
| 9 | `sp05_zeff_sprint` | 動 | 2.5 | 1.3 | 低角トラック | 山の開始 |
| 10 | `sp19_lyra_glide` | 動 | 2.5 | 1.3 | 横 | 追跡 |
| 11 | `sp06_vault` | 動 | 2.5 | 1.3 | 横 | vault |
| 12 | `sp07_slide` | 動 | 2.5 | 1.3 | 低い横 | slide |
| 13 | `sp08_balance` | 動 | 2.5 | 1.3 | 俯瞰 | balance |
| 14 | `sp28_lyra_dive` | 動 | 2.5 | 1.3 | 俯瞰→寄り | 距離が詰まる |
| 15 | **`sp36_lyra_interest`** | **静** | 4.0 | 1.0 | ゆっくり寄る | **山の中の谷**（リラの興味＝感情の核） |
| 16 | `sp09_gapjump` | 動 | 3.0 | **ランプ** | 俯瞰→横 | 最大の跳躍 |
| 17 | `sp30_chase_2shot` | 動 | 2.5 | 1.3 | 横 | 2 ショット |
| 18 | `sp29_zeff_glance` | 動 | 2.5 | 1.0 | push-in | 焦り（振り返り） |
| 19 | `sp10_wallkick_foot` | 動 | 2.0 | 1.5 | 寄り | 壁キック |
| 20 | `sp11_wallkick_leap` | 動 | 2.0 | 1.5 | whip | 跳躍 |
| 21 | `sp12_drop` | 動 | 3.0 | 1.0 | ティルト down | 落下 |
| 22 | `sp13_roll` | 動 | 2.5 | 1.3 | 横 | roll |
| 23 | `sp01_j1` 再 | 動 | 3.5 | **ランプ** | 横 | クライマックス |
| 24 | `sp14_pose` | **静** | 4.0 | 1.0 | 静止 | **大きな間**（決めポーズ） |
| 25 | `sp15_slip` | 動 | 4.5 | 1.0 | push-in | ズッコケ（**台詞**） |
| 26 | `sp16_orb_roll` | **静** | 4.0 | 1.0 | ローアングル | 静けさ（転がる orb） |
| 27 | `sp37_lyra_hand` | **静** | 3.0 | 1.0 | 静止 | 届かない手 |
| 28 | `sp17_candela` | **静** | 4.0 | 1.0 | 静止→SZ | 猫のドヤ顔 |
| 29 | `sp38_zeff_look` | **静** | 3.0 | 1.0 | ゆっくり寄る | 敗北の受容 |
| 30 | `sp39_lyra_look` | **静** | 3.0 | 1.0 | ゆっくり寄る | 人間味 |
| 31 | `sp22_lyra_cat` | **静** | 5.0 | 1.0 | 静止 | 追跡放棄（**台詞**） |
| 32 | `sp41_endcard` | **静** | 4.0 | 1.0 | ゆっくり寄る | エンド（orb の光） |

**合計 ≒ 108 秒**（静 13 カット＝44.5 秒／動 20 カット＝63.5 秒）。**交互数 ≧ 10**（静→動 or 動→静の切り替え）。ACT2 は**動 6 連続（15 秒）**のあとに**静 4 秒**を挟む。

### 2-2-3. 落差の数値目標（検品で測る）
| 指標 | 目標 |
|---|---|
| 動の平均モーションエネルギー ÷ 静の平均 | **≥ 3.0 倍** |
| 動の平均音量 − 静の平均音量 | **≥ 8 dB** |
| 平均ショット長 動 ／ 静 | **≤ 0.6**（動 2.3 秒・静 4.3 秒 → 0.53） |
| 無音（-45 dB 未満）のカット | **≥ 2**（例：`sp32` 冒頭の一瞬、`sp14` 前） |
| 最長の静の連続 | **≥ 3 カット**（ACT4 の 5 連） |
| 最長の動の連続 | **3〜6 カット**（6 まで許容） |
| 切り替え回数 | **≥ 10** |

### 2-2-4. v1 の実測ベースライン（新ツールで測った「落差ゼロ」の証拠）

`scripts/rhythm_audit.py`（L6）＋ `scripts/intensity_grade.py`（L7）を v1 に適用した結果（`qa/rhythm_v1.md`・`qa/intensity_v1.md`・`results/rhythm_v1.json`・`results/intensity_v1.json`）：

| 指標 | v1 実測 | v2 目標 | 判定 |
|---|---:|---:|---|
| 動/静の平均モーションエネルギー比 | **1.05** | ≥3.0 | ✗ 落差ゼロ |
| 動−静の平均音量差 | **0.0 dB** | ≥8 dB | ✗ |
| 平均ショット長 動/静 | 0.80 | ≤0.60 | ✗ |
| 無音カット（−45dB 未満） | **0** | ≥2 | ✗ |
| 最長の動の連続 | **14** | ≤6 | ✗ 山が長すぎ |
| 最長の静の連続 | 2 | ≥3 | ✗ 谷が短い／薄い |
| 切り替え回数 | 5 | ≥10 | ✗ |
| 全体 contrast_index（隣接カットのエネルギー差/平均） | 0.489 | ≥0.8 | ✗ 平坦 |
| B（静）ティア合格 | **0/5**（sp02=1.75, sp03=1.66, sp14=1.44, sp16=2.47, sp17=1.80／上限 1.1） | 5/5 | ✗ **静のカットが存在しない** |
| S ティア合格 | 4/6（sp09 2.14・sp01 2.20 が 2.4 未満：v1 は 4 秒で等速だった） | 6/6 | △ 尺と速度で改善可 |
| A ティア合格 | 6/8（sp12_drop 1.28） | 8/8 | △ |

**結論**：v1 は「全部が中強度で平坦」——ご指摘の「ぶつ切り」「緩急がない」は数値で裏づけられた。v2 は上の目標を**検品で機械判定**する。

---

## 3. 演出論 v2 — 「つなぐ」と「感情」

### 3-1. つなぎの 5 原則（ぶつ切り対策・すべて検証済み技術）
| 記号 | 手法 | 実装 | 根拠 |
|---|---|---|---|
| **C1** | **I2V 継続**：前カットの最終フレームを次カットの頭にする | `run_omni.py MODE=i2va FIRST=cont_<id>.png SCHEDULE=h3` | 09/10 で **PSNR 28.2–31.2 dB**（ハードカット 7–11 dB）。**8 境界以上**で使用 |
| **C2** | **マッチカット**：同形・同色の置き換え（orb の光 → orb、赤スカーフ → 赤スカーフ、手 → 手） | 編集で並べる／頭末尾を 0.2–0.4 秒重ねる | `i2_key_grab` の 3 ビート型 |
| **C3** | **視線のリレー**（eyeline match）：A が見る → B を見せる | 新規 `sp36/sp38/sp39` で実装 | 10 の insert／視線（D5） |
| **C4** | **音の J/L カット**：次カットの音を 0.3–0.7 秒先行（J）、前の音を残す（L） | `ffmpeg` の `adelay` / `atrim` で実装 | 音のリレー（台本 §5） |
| **C5** | **間（ま）**：見せ場の直前に 0.5–1.0 秒の静寂、台詞の前に 0.3 秒のタメ | 無音設計＋速度ランプ | 10 の「反応は 1 秒以上」 |

### 3-2. 魅了するための 4 原則
| 記号 | 手法 | v2 での具体 |
|---|---|---|
| **E1** | **予兆 → 回収**（setup / payoff） | orb の光：台座（0:10）→ 掲げる（0:12）→ 盗まれる（0:16）→ 落ちる（1:04）→ 猫が持つ（1:10）→ エンドで再び灯る（1:40）。**光のリレーで 4 回反復** |
| **E2** | **キャラの感情変化を 1 幕 1 回以上（無言で）** | ゼフ：強がり→焦り→照れ→敗北の受容／博士：愛着→怒り／リラ：義務→興味→戸惑い→人間味／カンテラ：観察→横取り→満足 |
| **E3** | **光と色で感情を語る** | シアン＝純粋な発光蒸気（特別なもの）。リラのコアが興味で明るくなる（`sp36`）、ゼフの顔を照らす（既存 `sp04`）、猫の口元で灯る（既存 `sp17`） |
| **E4** | **緩急のリズム** | ACT1 4–5 秒で落ち着き → ACT2 2–3 秒＋1.3 倍速 → ACT3 崩壊 → ACT4 4–5 秒＋静けさ |

### 3-3. 感情設計表
| キャラ | ACT1 | ACT2 | ACT3 | ACT4 | 見せ方 |
|---|---|---|---|---|---|
| **ゼフ** | 生意気（盗む前のニヤリ） | 強がり＋焦り（`sp29`） | 慢心→瓦解（`sp14`→`sp15`） | 照れ・敗北の受容（`sp38`） | 顔 1 秒ホールド＋急寄り（P/SZ） |
| **博士** | **愛着**（`sp33` 自慢）→ 怒り（`sp02`） | —（声のみ） | — | — | 台詞＋蒸気の感情表現 |
| **リラ** | 起動（`sp35`）→ 宣言 | **興味**（`sp36`） | 惜（`sp37` 手が届かない） | **人間味**（`sp39` 首かしげ・`sp22` 猫） | コアの明滅＋insert（目/コア） |
| **カンテラ** | （予兆：影だけ） | — | 横取り（`sp17`） | 満足・去る（`sp20` 任意） | 光の反射＋鈴の音 |

---

## 4. 追加カットの仕様（新規 11 本）

| ID | 内容 | 秒 | 参照 | D 要素 | プロンプト要点（英語・たたき台） |
|---|---|---|---|---|---|
| `sp32_city_establish` | 夜の街の俯瞰（蒸気の海・滲む月・時計塔・屋根の島々／人物なし） | 4.0 | `env_city_panorama`＋`env_course_panorama` | D1（ゆっくり寄る） | `high wide shot of the steam city at night, the sea of white steam glowing amber between verdigris-green copper roofs, a big softened moon with a halo, distant clock tower, vapor lamps glowing, slow push-in, no characters` |
| `sp18_heart_glow` | 台座のステームハートが脈打つ（既計画の再掲） | 3.5 | `ref_heart_full`＋`env_roof_lab` | D2（光が強まる） | `close-up of the round brass orb with glowing cyan cores resting on a stone pedestal at night, its core pulses like a heartbeat, a thin wisp of white steam rises, warm lab window behind` |
| `sp33_dr_pride` | 博士が orb を掲げて自慢（台詞「見たか！これがわしの最新作、ステームハートじゃ！」） | 4.0 | `ref_dr_full`＋`ref_dr_face`＋`ref_heart_full`＋`env_roof_lab` | D1,D3,D4 | `medium shot, the short round old inventor proudly raises the glowing brass orb at eye level, chest puffed, round puffs of white steam from his backpack, smug mustache; he says proudly: ...; gentle push-in` |
| `sp34_steal` | 手が台座から orb を掴む（insert） | 2.5 | `ref_zeff_full`＋`ref_heart_full`＋`env_roof_lab` | D5,D2 | `close-up, a cream-gloved hand snatches a round brass orb with glowing cyan cores from a stone pedestal; cyan light spills on the glove and stone; quick tilt up as the hand lifts it away` |
| `sp35_lyra_boot` | リラ起動：目が開きコアが灯る | 2.5 | `ref_lyra_full`＋`ref_lyra_face` | D5,D3 | `extreme close-up of the porcelain-white android girl's face in darkness, her cyan eyes open and the cyan core on her chest lights up, a soft mechanical hum, slow push-in` |
| `sp36_lyra_interest` | 目にゼフと光が映る／コアが明るく | 3.0 | `ref_lyra_face`＋`ref_lyra_full` | D5,D3 | `close-up of the android girl's face, cyan eyes tracking a tiny running figure reflected in them, her chest core brightens with curiosity, a tiny head tilt, no dialogue` |
| `sp29_zeff_glance` | 走りながら肩越しに振り返る（焦り） | 2.5 | `ref_zeff_full`＋`ref_zeff_face`＋`env_course_panorama` | D6,D3 | `medium shot, the slim thief runs left to right and glances back over his shoulder with a worried grin, scarf whipping, then faces forward, quick push-in` |
| `sp37_lyra_hand` | 手が orb へ伸びる／届く直前で止まる | 3.0 | `ref_lyra_full`＋`ref_heart_full`＋`env_course_panorama` | D5,D3 | `close-up, a white hand reaches toward a glowing brass orb rolling on copper roof panels, the fingers stop just short of it, cyan glow lights the fingertips, static camera` |
| `sp38_zeff_look` | ゼフがリラを見上げる（照れ・敗北の受容） | 3.0 | `ref_zeff_full`＋`ref_zeff_face`＋`env_course_panorama` | D3,D1 | `medium close-up, the slim thief on the roof looks up over his shoulder with a sheepish defeated grin and a small shrug, scarf settling, sea of white steam behind, slow push-in` |
| `sp39_lyra_look` | リラがゼフを見て首をかしげる（人間味） | 3.0 | `ref_lyra_full`＋`ref_lyra_face`＋`env_course_panorama` | D3,D1 | `medium close-up, the android girl hovers above the roof and tilts her head slightly toward the thief, her cyan core pulses softly, a faint puzzled but gentle expression, slow push-in` |
| `sp22_lyra_cat` | リラ③ 猫を見つけて止まる（「……猫です。かわいい。」） | 4.0 | `ref_lyra_full`＋`ref_lyra_face`＋`ref_candela_full`＋`env_course_panorama` | D3,D2 | `medium shot, the android girl lands softly and goes perfectly still staring at the black-and-white cat on the railing; her eyes brighten and she tilts her head; she says quietly: "……猫です。かわいい。"` |
| `sp20_candela_away`（任意） | 猫が orb をくわえて去る後ろ姿 | 4.0 | `ref_candela_full`＋`ref_heart_full`＋`env_detail_railing` | D6 | `medium shot from behind, the chubby black-and-white cat walks away along the iron railing holding a glowing brass orb in his mouth, tail high, never looking back` |
| `sp41_endcard`（任意） | エンドカード：orb の光だけが暗転に残る | 4.0 | `ref_heart_full` | D1 | `close-up of the round brass orb glowing softly in darkness, a thin wisp of steam rising, slow fade, no characters` |

**共通**：`STYLE`・`Identity lock`・世界観 v2 語彙は v1 の `scripts/make_sp_prompts.py` と同じ。`sp33` は台詞あり。

---

## 5. 音響設計（v2 の要：音でつなぐ）

| 手法 | 内容 | 実装 |
|---|---|---|
| **J/L カット** | 次カットの環境音・足音を 0.3–0.7 秒先行（J）、前カットの蒸気音を 0.3 秒残す（L） | `ffmpeg` の `adelay` / `atrim` + `amix` で各パートの音をずらして連結 |
| **無音の間** | ACT3 の `sp15`（ズッコケ）直前、ACT4 の頭に 0.5–0.8 秒の無音 or 環境音のみ | 該当パートの音声を `-an` にして無音を挿入 |
| **音のモチーフ** | ①蒸気の「シュー」＝博士 ②スカーフ/足音＝ゼフ ③コアのハム＋翼の開閉＝リラ ④鈴＝カンテラ ⑤orb の澄んだハム | 既存クリップの音を再利用（`sp03` の翼音・`sp17` の鈴・`sp02` の蒸気） |
| **BGM** | **既定は無し**（v1 と同じ）。任意で①H3 生成音のみ、②numpy 合成の低いドローン（40–60Hz＋倍音、-30dB）をベッドに | ②は `results/audio/bgm_v2.wav` を合成し `amix` で -28〜-32 dB |

---

## 6. 編集方針 v2（EDL）

1. **I2V 継続の境界（8 箇所）**：`sp04`→`sp05`、`sp05`→`sp19`、`sp10`→`sp11`、`sp12`→`sp13`、`sp13`→`sp01`(再)、`sp15`→`sp16`、`sp38`→`sp39`（視線の反復）、`sp22`→`sp17`(再)。
2. **マッチカット（C2）**：`sp18`（orb の光）→ `sp34`（手が掴む）→ `sp02`（博士の怒り）を orb の光でつなぐ。`sp16`（orb 転がる）→ `sp17`（猫がくわえる）。
3. **速度**：ACT2 のみ 1.3 倍速、他は等速。`sp09` と `sp01` 再は**スピードランプ**（助走 1.2× → 頂点 0.6× → 着地 1.0×）を区間適用で実装。
4. **EDL**：`scripts/edit_sp.py` に `EDL_V2` を追加し `--version v2` で切替 → `results/steamheart_105s_v2.mp4`。
5. **タイトル**：`sp32`（0–4 秒）に「STEAM HEART」を重ねる（v1 の drawtext を流用）。エンドは `sp41` に小さく「STEAM HEART」。

---

## 6-2. 激しいシーンのコントロール（生成時の制御）— 確立

激しい動きは「運任せ」にせず、**強度ティア（S/A/B）で生成条件を固定し、検品で合否を機械的に決める**。

| ティア | 用途 | 画面秒 | カメラ | 速度 | プロンプト規約（必須） | 検品の合格線 |
|---|---|---|---|---|---|---|
| **S（最大）** | クライマックス（`sp09`,`sp01`,`sp10`,`sp11`,`sp30`） | 2.0–3.0 | 急寄り/whip/俯瞰（1 カット 1 カメラ） | 1.3–1.5×＋ランプ | `single action, no flip, one camera move, static ... / whip pan` を明示。**新要素は 1 つまで** | VLM `mc≥4`・`sb=0`・`sg≤1`、`flow_coherence ≥0.55`、`edge_iou_p05 ≥0.30`、`flicker ≤0.06` |
| **A（中）** | パルクール中盤（`sp05`,`sp06`,`sp07`,`sp08`,`sp12`,`sp13`,`sp19`） | 2.5–3.0 | トラッキング/俯瞰 | 1.3× | `single action, no flip`。手・物体の接触は一瞬 | VLM `mc≥3`・`sb=0`・`sg≤1`、`edge_iou_p05 ≥0.25` |
| **B（静）** | 谷（`sp32`,`sp18`,`sp33`,`sp35`,`sp36`,`sp14`,`sp16`,`sp37`,`sp17`,`sp38`,`sp39`,`sp22`,`sp41`） | 3.0–6.0 | 静止 or **ごくゆっくり寄る** | 等速 | `very slow push-in` / `static camera`、**新要素なし**、`no fast movement` | VLM `sb=0`・`sg=0`、`motion_energy ≤0.05`（静であること） |

**制御ルール（生成時に守る）**
1. **モーションバジェット**：1 カット = 1 アクション＋1 カメラ動作まで。2 つ以上の動作を入れない。
2. **接触の回避**：手・足・口と物体の接触は「一瞬」か「画面外」。接触が主役のカットは 1 テイクで決めず必ず T2 を持つ。
3. **連続の制限**：速いカメラ（push-in/whip）は**連続 2 カットまで**。3 カット目は静 or 俯瞰に落とす。
4. **シード管理**：S/A ティアは seed 42→43→44 の順で T2/T3 を取り、`adopted.json` に採用理由を残す。
5. **予算**：S ティアは最大 3 テイク、A は 2、B は 1（静は破綻が少ない）。

**検品の確立（4 → 6 層に拡張）**

| 層 | スクリプト | 内容 | 合否 |
|---|---|---|---|
| L1/L2/L3 | `scripts/motion_audit.py` / `motion_vlm.py` | 全フレーム指標＋12 コマ密シート＋VLM（mc/sb/sg） | ティア別の合格線（上表） |
| **L6 リズム検品** | **`scripts/rhythm_audit.py`（新規）** | 編集後の全カットについて **モーションエネルギー（クリップ）＋音量（`ffmpeg volumedetect`）＋画面秒** を並べ、**テンション曲線**と**落差指標**（動/静のエネルギー比・音量差・長さ比・切り替え回数・最長連続・無音数）を算出。設計 JSON（`qa/rhythm_design_v2.json`）と比較 | §2-2-3 の数値目標 |
| **L7 強度ティア検品** | `scripts/intensity_grade.py`（`motion_grade.py` の拡張でも可） | 各カットを S/A/B に割り当て、**ティア別合格線**で PASS/CHECK/NG。**S ティアなのに静か（energy 低い）／B ティアなのに動いている** を「ティア違反」として検出 | ティア違反 0 |

> 既存の **L4 つながり検品（境界 PSNR）・L5 感情検品（VLM 感情ラベル）** と合わせ、v2 は **6 層検品**（3 軸 / モーション / つながり / 感情 / リズム / ティア）で合否を出す。

---

## 7. 検品（v1 の 3 層 ＋ 2 層を追加）

| 層 | 内容 | 合否 |
|---|---|---|
| 既存 | 3 軸（S 脚本整合／A 魅力・迫力／B 絵柄破綻）＋ VLM ＋ ASR | v1 と同じ（NG 0 維持） |
| 既存 | 高速モーション検品（`scripts/motion_*.py`） | NG 0 維持（新規 11 本も同じ閾値） |
| **新規 L4 つながり検品** | 全境界の PSNR を計算（`scripts/boundary_audit.py` に昇格）。**I2V 継続ペア ≥22 dB**、全体平均 **≥20 dB** | 目標 G1 |
| **新規 L5 感情検品** | VLM に各カットの感情ラベル（強がり/焦り/照れ/敗北/愛着/怒り/好奇心/戸惑い/満足）と「表情が読めるか」0–5 を採点。**感情ビートが 4 幕すべてに存在**・反応ショット ≥8・視線リレー ≥4 | 目標 G4 |

---

## 8. 工程（P0〜P9）と所要

| 段 | 作業 | 所要 |
|---|---|---|
| P0 | 既存資産の確認（cond 26・クリップ 26・`input/steamheart`） | 10 分 |
| P1 | 新規 11 本のプロンプト/spec 追加（`make_sp_prompts.py` に追記） | 30 分 |
| P2 | cond encode（新規 11 本）＋ **I2V 継続フレーム**の抽出（前カット最終フレーム → `input/steamheart/cont_*.png`） | 20 分 |
| P3 | **パイロット 3 本**：`sp33_dr_pride`（台詞＋光）／`sp36_lyra_interest`（目・コア＝感情）／`sp34_steal`（手＋orb 接触）→ 観測・判定 | 20 分 |
| P4 | 残り 8 本＋観測ループ（不合格は T2/T3） | 40〜60 分 |
| P5 | **I2V 継続 8 本**を生成（`run_omni.py MODE=i2va`／`run_pih3_i2v_cached.py`、1 本 389–511 秒） | 60 分 |
| P6 | 検品 4 層（3 軸・モーション・つながり PSNR・感情） | 30 分 |
| P7 | 編集 v2（EDL 34 カット・J/L カット・無音・速度ランプ・タイトル・エンド） | 60〜90 分 |
| P8 | 音（BGM 合成は任意）・最終書き出し | 20 分 |
| P9 | 記録・commit/push（v1 は不変・v2 を追加） | 20 分 |
| 合計 | | **約 5〜6 時間** |

---

## 9. リスクと対策

| リスク | 対策 |
|---|---|
| I2V 継続で絵柄ドリフト | 継続は 8 箇所に限定、**2 段以上の連鎖は 2 箇所まで**。他はハードカット＋マッチカット |
| 新規 11 本でキャラがぶれる | v1 と同じ参照（full/face）＋世界観語彙。パイロットで同一性確認 |
| 手＋orb（`sp34`）の接触破綻 | 代替 `sp37`（手が届かない）を用意。破綻時は「orb が光って持ち上がる」表現に置換 |
| 台詞が 1 行増える（`sp33`） | ASR で検証、NG は台詞なし＋字幕 |
| 尺が伸びすぎる | 各カット秒数を EDL で管理（合計 105±5） |
| BGM が無く寂しい | 合成ドローンを任意で追加（-30dB）。既定は無音＋環境音 |

---

## 10. v1 の扱い

- v1（`results/steamheart_75s_v1.mp4`・75.04 秒・21 カット）は**第 1 版として固定**。上書きしない。
- v2 は別ファイル・別 EDL（`results/steamheart_105s_v2.mp4`）とし、`results/RESULTS_v2_ja.md` に記録。差分（追加カット・継続・PSNR 改善）を表で残す。
- v1 で残っている人間確認（台詞 4 本の聴取・`sp10` の軽微スメア）は v2 で再生成するカットには引き継がない（`sp10` は v1 のまま使う場合は継続）。

## 11. 参照

- v1 計画: [`PLAN_ja.md`](PLAN_ja.md)（§6 観測ループ・§6-5b モーション検品）
- v1 結果: [`results/RESULTS_ja.md`](results/RESULTS_ja.md)・[`qa/SP_QA.md`](qa/SP_QA.md)・[`qa/motion/MOTION_QA.md`](qa/motion/MOTION_QA.md)
- 09/10 検証（I2V 継続 PSNR・反応演技・演出深度）: `~/xePiflowH3-B65/docs/verification/09_fast_motion_short/`・`.../10_shot_direction/`
- 汎用検品: `~/xePiflowH3-B65/docs/tools/MOTION_AUDIT_ja.md`


