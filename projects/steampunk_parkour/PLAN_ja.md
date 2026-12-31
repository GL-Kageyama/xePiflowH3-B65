# 実行計画書 — 短編「STEAM HEART」（steampunk_parkour）

最終更新: 2027-01-01 / 対象: `~/xePiflowH3-B65/projects/steampunk_parkour/`
関連文書: [`screenplay/README.md`](screenplay/README.md)（台本 v4＋§12 チェイス・レイヤー）／[`storyboard/README.md`](storyboard/README.md)（絵コンテ v1＋付録 D）／`draft/スチームパンクパルクール/`（キャラ・世界観・元台本）

---

## 0. 目的とゴール

| 項目 | 内容 |
|---|---|
| 作品 | スチームパンク・パルクール・アクションコメディ短編「STEAM HEART」（仮題） |
| 尺 | **75 秒**（18 カット＋チェイス挿入 3 本）／**77 秒**（＋`sp29`）／66 秒（チェイス無し版） |
| 形式 | 864×480 / 24fps / 音声付き mp4（H3 の 5.17 秒クリップを編集でつなぐ） |
| ゴール | ① 生成済みクリップ 20 本前後 ② 編集済み 75 秒の本編 mp4 ③ QA 記録 ④ 再現手順（プロンプト・spec・cond・スクリプト）がリポジトリに揃っている |
| 主役 | パルクールの演出（物語は付随）。追跡（ゼフ×リラ）は**挿入カット**で見せる |

---

## 1. 前提環境（毎回確認）

| 項目 | 確認コマンド / 値 |
|---|---|
| HDD マウント | `mountpoint -q /run/media/kage/f05ae347-9db3-4565-a855-b77216515df2 \|\| udisksctl mount -b /dev/sdb` |
| H3 ComfyUI 起動 | `~/xePiflowH3-B65/scripts/start_h3.sh`（**port 8189**、ready まで 25〜35 秒） |
| H3 ComfyUI 停止 | `pkill -f 'main.py --listen 127.0.0.1 --port 8189'` |
| **8188 と同時起動しない** | メイン ComfyUI（8188）はデザイン再生成時のみ使う。使う前に H3 を止める |
| 出力先 | `$XEPI_ROOT/ComfyUI/output/pih3/`（`$XEPI_ROOT=/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow`） |
| cond 保存先 | `$XEPI_ROOT/cond_r2v/sp*.pt`（**消さない**） |
| 参照画像の置き場 | `$XEPI_ROOT/ComfyUI/input/steamheart/`（spec の `images` は input からの相対パス） |
| ffmpeg | 8.0.1（`/usr/bin/ffmpeg`）— 編集・タイトル・BGM・聴取用の切り出しに使用 |
| VLM（QA 用） | `Qwen3-VL-8B-Instruct`（`/home/kage/models/`）は**H3 を止めてから**実行（VRAM 競合） |
| GPU エラー時 | 10 分待って `scripts/restart_local.sh`／`XF_IGNORE_RECENT=1 bash scripts/start_h3.sh` |

---

## 2. ディレクトリの役割（何を入れるか）

| フォルダ | 中身 |
|---|---|
| `screenplay/` | 台本 v4（**済**） |
| `storyboard/` | 絵コンテ v1＋`sp_storyboard_v1.png`＋`build_sp_storyboard.py`（**済**） |
| `scene_design/` | 世界観 v2 の正本（`draft/.../世界観イメージ/` への参照）＋ `env_*` の命名表＋ W1–W7 のクロップ定義 |
| `assets/` | 参照画像の実体（`ref_zeff_full.png` … `env_*` … `kv_steamheart.png`）。`input/steamheart/` へコピーして使う |
| `prompts/` | `steampunk_parkour/<name>.txt`（自然言語1本）＋ `steampunk_parkour/specs/<name>.json`（1 cond = 1 json） |
| `scripts/` | `make_sp_prompts.py`（prompt/spec 生成）／`encode_sp_cond.py`（薄いラッパ）／`run_sp.py`（生成キュー）／`eval_sp.py`（strips・指標）／`grade_sp.py`（合否）／`edit_sp.py`（ffmpeg 編集）／`build_sp_storyboard.py`（**済**） |
| `results/` | 生成ログ・壁時計記録・採点・**編集済み本編 mp4**・`PROGRESS.md`（進捗） |
| `qa/` | strips（各カットの代表フレーム）・VLM 判定 json・聴取メモ・コンタクトシート |
| `draft/` | 元ネタ（キャラ5・世界観・元台本・KV）。**編集しない**（参照専用） |

---

## 3. フェーズと所要時間（合計 約 4〜5.5 時間）

| 段 | 内容 | 所要 | ゲート（次へ進む条件） |
|---|---|---|---|
| **P0** | 参照画像の準備（キャラ切り出し/再生成・W3 6パネル・`env_*` 命名・KV） | 20–30 分 | `assets/` に 5 キャラ×2＋環境 9＋KV＝**20 枚前後**が揃い、文字・他キャラの写り込みがない |
| **P1** | プロンプト（17 本＋チェイス3 本）と spec 生成 | 30–40 分 | txt/json が各 20 本、参照 ≤3 枚、Identity lock 入り |
| **P2** | cond encode（R2V） | 20–30 分 | `cond_r2v/sp*.pt` が 20 本前後、encode ログに error なし |
| **P3** | **パイロット**（`sp02` 静止/急寄り・`sp01`・`sp17`・`sp30`・`sp09` 2段）＋判定 | 25–30 分 | **R1〜R7 の判定**（§5）。分岐 A/B/C/D を決める |
| **P4** | 残り生成（14 本＋代替 `sp24`–`sp26`）＋**観測ループ（§6）** | 60–90 分 | 全 20 本 success（fail 0）＋全カット PASS（S1–S4／B2・B3 なし／A 3/5 以上） |
| **P5** | QA（strips・VLM・聴取・世界観チェック） | 30 分 | 全カットが「4点＋α」チェック合格、または代替に差し替え済み |
| **P6** | 編集（トリム・速度・タイトル・BGM・音声・書き出し） | 60–90 分 | **75 秒の本編 mp4** が `results/` に完成 |
| **P7** | 記録・WF 化・commit/push | 30 分 | `results/PROGRESS.md`・README 更新・commit 済み |

> P0〜P2 は 1 セッションで可能。P3 の判定結果で P4 以降の内容が変わるので、**P3 で一度止めて確認する**（自律実行の場合は P3 の結果を報告したうえで分岐 A/B/C/D のどれを採ったかを明記して継続してよい。人間の確認待ちは `results/NEEDS_REVIEW.md` に積む）。

---

## 4. 各フェーズの作業

### P0 参照画像（`assets/`）
1. キャラシート（`draft/.../0X_*/ref/*.png`、1536×1024・多パネル＋英字ラベル）から **hero 全身**と**顔アップ**を切り出す。
   - 切り出しで文字が残る／汚い場合は、`draft/.../ref/参照画像プロンプト.md` のプロンプトで**再生成**（メイン ComfyUI 8188 の Z-Image-Turbo か Qwen-Image 2.1 透過。**H3 は止めてから**）。
2. W3（屋上エレメント集）を **6 パネルに切り出し** → `env_detail_railing.png` / `env_detail_steam_pipe.png` / `env_detail_iron_beam.png` / `env_detail_brick_wall.png` / `env_detail_chimney.png` / `env_detail_copper_roof.png`
   - 切り出し座標は `scripts/build_sp_storyboard.py` の `W3_X` / `W3_Y` が基準（`x=(0.02,0.325)|(0.34,0.645)|(0.66,0.975)`、`y=(0.05,0.44)|(0.50,0.92)`）。
3. W1/W2/W4/W5/W6/W7 → `env_city_panorama.png` / `env_course_panorama.png` / `env_night_sky.png` / `env_roof_lab.png` / `env_steam_sea_street.png` / `env_vapor_lamp.png`
   - 環境は 16:9 にクロップ（864×480 と同比率）で揃える。W2 は 2.33:1 なので左右どちらかを切る。
4. `kv_steamheart.png` ← `draft/.../作品イメージ/蒸気都市の月夜大冒険.png`（I2V・集合用）。
5. `cp assets/*.png "$XEPI_ROOT/ComfyUI/input/steamheart/"`

**P0 完了条件**：`assets/` に 20 枚前後、`scene_design/ENV_MAP.md` に「ファイル ↔ 元画像 ↔ 使うカット」の対応表。

### P1 プロンプト＋spec（`prompts/`）
- 1 カット = 1 txt（英語・自然言語 1 段落）。絵コンテの「プロンプト要点」を土台に **Identity lock 文・世界観語彙・カメラ指示（`static camera` / `snap zoom`）・台詞** を入れる。
- spec json 例（`prompts/steampunk_parkour/specs/sp02_dr_angry.json`）:
  ```json
  {"name": "sp02_dr_angry",
   "prompt_file": "prompts/steampunk_parkour/sp02_dr_angry.txt",
   "width": 864, "height": 480, "length": 124, "ref_image_size": "match",
   "images": ["steamheart/ref_dr_full.png", "steamheart/ref_dr_face.png", "steamheart/env_roof_lab.png"],
   "guides": []}
  ```
- 参照は **≤3 枚**（`sp17` は 4 枚になるので 3 枚に絞ってから試す）。
- 台詞は `sp02` と `sp03`、`sp04`、`sp15` の 4 本。台詞ありの txt は `he says in a raspy, high-pitched old man's voice, "泥棒め！わしの子を返せーっ！"` のように**日本語をそのまま**書く（NG なら台詞を削って再 encode）。

### P2 cond encode（R2V）
```bash
python3 ~/xePiflowH3-B65/scripts/encode_r2v_cond.py <name> \
  prompts/steampunk_parkour/specs/<name>.json
```
- 1 本 4〜34 秒（**初回のみ 265 秒前後**＝TE のロード込み）。**encode 後はサーバーを再起動**すると生成が速い（TE が VRAM に残るため）。
- 失敗時は `cond_r2v/<name>.pt` が無い／サイズ 0 を確認。

### P3 パイロット（5〜6 本）
| 対象 | 目的 |
|---|---|
| `sp02_dr_angry`（**静止版**） | R1（アニメ背景×アニメキャラの同一性）＋R2（日本語台詞） |
| `sp02_dr_angry_zoom`（**急寄り版**） | R5（snap zoom＋台詞の同時） |
| `sp01_j1` | 基準カット（絵柄・スケール・シルエット） |
| `sp17_candela` | R3（口＋小物）＋R5 |
| `sp30_chase_2shot` | **2 人＋飛行の同時画面**（未検証） |
| `sp09_gapjump`（2段カメラ版） | **R7：パルクール × 2段カメラ（D1）** — 09 の動き（`mc`=5）と 10 の演出（`cam`=4）の合成。スケール変化 1.5 倍以上が出るか |

生成コマンド（1 本）:
```bash
UNET=Singularity LORA=ref2v_turbo_4step STEPS=4 COND_TYPE=r2v COND_NAME=<name> \
  python3 ~/xePiflowH3-B65/scripts/run_h3_standard.py <outname> 864 480 124 42
```

---

## 5. P3 の判定基準と分岐（ここが本計画の要）

| ID | リスク | 合格の目安 | NG のとき |
|---|---|---|---|
| **R1** | アニメ背景×アニメキャラで同一性が落ちる | 顔・髪・衣装・色が参照どおり／背景に溶けない／`full+face` と `full のみ` を比較して有利な方を採用 | 背景を少し落ち着かせる（彩度↓・暗め）／`ref_face` を必ず入れる／背景参照を外して `env` を文章で指定 |
| **R2** | 日本語台詞の明瞭度・口パク | 聞き取れる＋口が合う | ①声 OK・口だけ NG → 台詞入りで作画し、口元は寄りに差し替え ②完全 NG → **台詞なしで生成**＋後付け音声（TTS/収録）＋字幕 |
| **R3** | 手＋orb／口＋orb の接触 | 形が崩れない・腕と一体化しない | `sp04`/`sp14` は「抱える」→「脇に挟む」、`sp14` は `sp26`（ハートなし）、`sp17` は一旦 orb なしで猫だけ |
| **R4** | 前転・接地 | 体が崩れない | `sp13`→`sp25`（着地クラウチング） |
| **R5** | 急寄り＋台詞の同時 | 寄りで顔が崩れない・台詞が続く | 静止版を採用（急寄りは `sp02`/`sp17` のみの演出なので、落としても成立） |
| **R6** | 2 人＋飛行（`sp30`） | 2 人が別々に読める・奥のリラが小さくても判別可 | `sp30` を落とし、`sp19`＋`sp28`＋`sp29` の**ソロ挿入**に切替（+8秒＝74秒） |
| **R7** | **パルクール × 2段カメラ（D1）** ＝ 09（動き）と 10（演出）の要素の合成 | `sp09` 2段版で、跳躍の体が崩れず・スケール変化（1.5倍以上）が付く | パルクール区間は D1 を落として D2/D4/D6 のみ（静止プロフィール）で構成 |

### 分岐（P3 の結果で決める）
- **分岐 A（全部合格）** → 75 秒版で P4 へ。`sp30` と急寄り 2 本を採用。
- **分岐 B（台詞 NG）** → **音声は後付け**に変更。`sp02`/`sp03`/`sp04`/`sp15` を台詞なしで再 encode（encode は 4〜34 秒で安い）→ 75 秒版続行。
- **分岐 C（`sp30` NG）** → `sp30` を落として 74 秒版（`sp19`＋`sp28`＋`sp29`）。
- **分岐 D（R1 NG）** → 背景を実写寄りに落とす or 背景参照を外す。世界観の「絵柄」判断は要相談。

---

## 6. 観測ループ（QA ループ）— 2027-01-01 追加

**方針**：生成したら必ず観測し、**脚本に則っていない／「画」に魅力・迫力がない／絵柄が破綻している** と判定したら、**一つ前の生成段からやり直す**。1 カットごとにこのループを回してから次へ進む。

### 6-1. 基本サイクル
```
P0 素材 → P1 prompt/spec → P2 encode → 生成 → 観測(3軸) → 判定
                                              ▲              │
   PASS  ←────────────────────────────────────┘              │
   T2 再生成（同 cond・seed+1）            ← 乱数起因 ────────┤
   T3 prompt 1行修正 → 再 encode（P1 へ1段戻る） ← 内容起因 ───┤
   T4 参照変更 → 再 encode（P0 へ1段戻る）      ← 同一性/背景 ──┤
   T5 代替カットへ差し替え（sp24–26 / 台詞なし版）──────────────┘
```
- **「一つ前の生成からやり直す」の具体化**：原因が乱数なら **seed 変更で再生成**（124 秒）。原因がプロンプト・参照なら **P1（prompt）または P0（refs）へ 1 段戻して再 encode**（+4〜34 秒）してから再生成。
- 判定は毎テイク必ず記録（下記 6-4）。PASS するまで次カットへ進まない。

### 6-2. 観測 3 軸と PASS 条件

**演出の前提（09/10 検証の適用）**：1 カット = 主動作 1 つ ＋ **演出要素 2〜4 つ**（**D1** 2段カメラ／**D2** 新要素出現／**D3** 反応演技／**D4** 前景レイヤー／**D5** insert・視線／**D6** 前カット継続 ＋ 09 のカメラ6種 P/SZ/WP/TU/LT/OH・パルクール6技）。割当表は `storyboard/README.md`「演出設計」章が正本。**軸 A は「その演出要素が実際に効いているか」を見る**（＝「魅力・迫力がない」を D 要素の欠落として具体化）。参照級狙いの 8 カット：**#2 / #3 / #9 / #9b / #14 / #15 / #16 / #18**。

**軸 S：脚本整合（絵コンテ／台本に則っているか）**
| 項目 | 見るもの |
|---|---|
| S1 誰が | 出ているキャラが正しい（ゼフ／博士／リラ／カンテラ／ハート） |
| S2 何を | 絵コンテの**1 動作**と一致（例：`sp06` は手すりを片手で押して跳び越える） |
| S3 どこで | 環境が該当 `env_*`（緑青屋根／屋上ラボ／レンガ壁／煙突…） |
| S4 カメラ・方向 | A＝真横・左→右／A'＝正面〜3/4／B'＝急寄り。`no flip` 遵守 |
| S5 台詞 | 台詞付きカット（sp02/03/04/15）で口が動き、行が該当カット |
| S6 世界観規約 | 緑青の屋根／蒸気灯（炎なし）／蒸気の海／滲む月／歯車なし／背景にシアン・クリムゾンなし |

**軸 A：魅力・迫力（客観代理指標＋VLM）**
| 指標 | 合格の目安 |
|---|---|
| A1 被写体スケール変化 | 冒頭→末尾で人物の画面占有が **1.5 倍以上**に変わる（10 検証の depth 条件）※A' の寄りカットは 1.2 倍で可 |
| A2 新要素・前景 | 画面に 2 つ目の要素（リラ／orb／小物／前景レイヤー）が入る |
| A3 コントラスト | 輝度 std ≧ 45（平板な画を弾く） |
| A4 動き | フレーム間差分の動きピクセル比 ≧ 5%（静止しすぎを弾く） |
| A5 配色 | 主要色がパレット（緑青 `#4F8578`／琥珀 `#FFB65C`／藍 `#101B2E`／白蒸気）に乗る |
| A6 VLM「迫力」5 段 | 参照アンカー比較で 3 以上（絶対スケールは圧縮されるので過信しない） |

→ **A1〜A5 の 5 項目中 3 項目以上**を満たすこと。満たさない場合、`もっと寄る／もっと広い俯瞰にする／前景や第2要素を足す` の**どれか 1 文をプロンプトに足して T3**（1 回だけ）。

**軸 B：絵柄・形状の破綻**
| 項目 | 破綻の例 |
|---|---|
| B1 同一性 | 顔・髪・衣装・スカーフ・翼・鈴が参照と違う／色が変わる |
| B2 人体・形状 | 手足の増殖・溶け・胴体の崩れ・orb の変形・翼の消失 |
| B3 アーティファクト | 文字化け・不要な文字・透け・二重像・フリッカー |
| B4 背景との分離 | キャラが背景に溶けて輪郭が読めない |
| B5 余計な要素 | 武器・ゴーグル・小物の混入、キャラ以外の人物 |

→ **B2・B3 が 1 つでも明確なら不合格**（T2 で seed 変更）。**B1・B4 は T4**（`ref_face` 追加／env 参照を外す／env を彩度↓・暗めに加工）。B5 は T3（プロンプトに `no ...` を 1 文）。

**PASS 条件（全部満たす）**：S1–S4 が成立 ／ B2・B3 なし ／ A が 3/5 以上。1 つでも欠ければ次段へ進まない。

### 6-3. ループ予算（1 カット）と全体上限
| 段 | 内容 | コスト |
|---|---|---|
| **T1** | 既定：seed 42 | 124 秒 |
| **T2** | seed 43（同 cond） | 124 秒 |
| **T3** | prompt 1 行修正 → 再 encode → seed 44 | 134 秒 |
| **T4** | 参照変更（face 追加 / env 外し / env 加工）→ 再 encode → seed 45 | 134 秒 |
| **T5** | 代替カット（`sp24`–`sp26`）または台詞なし版へ差し替え | 124 秒 |

- 通常は **T1 で PASS**。最悪 5 テイク ≒ 11 分/カット。
- **全体上限 100 テイク（約 3.5 時間）**。上限に達したら以降は **T1–T2 のみ**に制限し、`results/NEEDS_REVIEW.md` に理由付きで列挙して継続。
- ループは **P3（パイロット）でしきい値を校正**してから P4 で本運用する（参照アンカー：`eval/*_strip_*.png`）。

### 6-4. 観測の実装と記録
- 観測者は 3 つ併用：
  1. **私（画像実見）**：テイクの代表フレーム（大きい画像は 800〜1000px に縮小して読む）
  2. **`Qwen3-VL-8B`**：フレームシート採点（`projects/3min_silent_film/scripts/vlm_audit.py` の方式を流用、**絶対評価のみ**。※ペア比較は位置バイアス 48/48 のため**使用禁止**）
  3. **客観指標**：PIL/numpy で輝度 std・フレーム差分・色ヒストグラム・人物領域（A1〜A5）
- 記録：
  - `results/loops/sp##_attempts.jsonl` — 1 行 = 1 テイク（`seed`, `cond`, `prompt_sha1`, `S1..S6`, `A1..A6`, `B1..B5`, `verdict`, `reason`, `next`）
  - `qa/loops/sp##_sheet.png` — 全テイクのコンタクトシート（採用が一目で分かる）
  - `results/PROGRESS.md` — 表：カット／テイク数／最終判定／採用ファイル
  - `results/NEEDS_REVIEW.md` — T5 到達・人の判断待ちの一覧

### 6-5b. 高速モーション検品（Motion Audit）— 2027-01-01 追加

**なぜ**：通常の観測（4 コマ strips＋VLM＋全体指標）は**激しい動きの破綻を見逃す**。速度ピークがコマ間で落ち、手足の溶け・二重像・スメアは 1〜2 フレームの一瞬で起きる（10 検証で唯一の破綻 `f5_birds_flurry` は鳥が画面を埋めて smear=3）。→ **激しい動き専用の 3 層検品**を回す。

**汎用ツール（他作品でも再利用可・作品非依存）** — リポジトリ直下 `scripts/` に置く：
| スクリプト | 役割 |
|---|---|
| `scripts/motion_audit.py` | **L1 フレーム密解析＋L2 密シート**：全フレームから指標時系列を計算し、12 コマの密シートと差分シートを出力 |
| `scripts/motion_vlm.py` | **L3 VLM 判定**：密シートを Qwen3-VL に渡し mc / sb / sg / dir / one_action を採点（`--desc-json` で説明を渡す） |
| `scripts/motion_calibrate.py` | 既知の合格群・破綻群から**閾値**を計算（`thresholds.json`） |
| `scripts/motion_grade.py` | 指標＋VLM を閾値で判定 → `verdicts.json` |
使い方：`docs/tools/MOTION_AUDIT_ja.md`（設計・指標の定義・校正手順・他作品での使い方）。

**L1 の指標（すべて数値・時系列）**
| 指標 | 意味 | 破綻のサイン |
|---|---|---|
| `motion_energy(t)` | フレーム間差分の平均 | 動きのタイミング・ピーク位置 |
| `flow_div_p95` | オプティカルフローの発散（|∇·flow|）上位 5% | 絵が引き伸ばされる／ワープ |
| `flow_coherence(t)` | フロー方向の一貫性 | 破綻（体の一部だけ別方向） |
| `dir_flip_count` | フレーム間の主方向反転回数 | 予期しない方向反転 |
| `edge_iou_p05` / `edge_iou_min` | Canny エッジのフレーム間一致率の下位 | **スメア・ゴースト**（輪郭が消える） |
| `flicker_max` | 差分の二次差分スパイク | 1 フレームだけの異常（コマ落ち・貫通） |
| `area_spike_max` | 動き領域面積／中央値 の最大比 | **脚増殖・ブレ**（面積が急増） |
| `centroid_jump_max` | 動き領域重心の最大移動（画面幅比） | テレポート・飛び |
| `peak_stability` | 動きピーク±2 フレームのエッジ一致率／全体中央値 | **ピークで構造が崩れる** |

**L3 の VLM 指標**：`mc`（動きの正しさ 0–5）／`sb`（構造破綻）／`sg`（スメア・ゴースト）／`dir_ok`（左→右・no flip）／`one_action`（1 動作で完遂）／`verdict`。

**閾値は既知データで校正**（新規の決め打ちをしない）
- 合格群：`pk_mv_*`（09 パルクール 6 技・mc=5）、`pk_cam_*`（09 カメラ 6 種）、`rd_r1/r5/r6`（10 参照級）
- 破綻群：`rd_f5_birds_flurry`（10 で smear=3）
→ 合格群の p05（“高いほど良い”指標）／p95（“高いほど悪い”指標）を基準に余裕係数を掛けて閾値を決定し、`qa/motion/CALIBRATION.md` に分布と閾値を記録。

**NG 条件（いずれか）**
1. VLM `sb ≥ 2` または `sg ≥ 2`
2. `edge_iou_p05` < 閾値（スメア）
3. `area_spike_max` > 閾値（脚増殖・ブレ）
4. `centroid_jump_max` > 閾値（飛び）
5. `flicker_max` > 閾値
6. `peak_stability` < 閾値（ピークで崩れる）
7. VLM `dir_ok=false` または `one_action=false`

**再生成の梯子**：T2 seed+1 → T3 プロンプト修正（動きを小分け／`no flip` 明記／カメラ速度↓）→ T5 代替（`sp25_land_crouch` 等）。
**予算**：1 カット最大 2 リトライ、全体 8 テイク上限。差し替えたカットだけ EDL 再出力（`edit_sp.py` は `_t2` 等の自動採用に対応済み）。

**対象（激しい動き 12 本）**：`sp05_zeff_sprint` / `sp19_lyra_glide` / `sp06_vault` / `sp07_slide` / `sp08_balance` / `sp28_lyra_dive` / `sp09_gapjump` / `sp30_chase_2shot` / `sp10_wallkick_foot` / `sp11_wallkick_leap` / `sp12_drop` / `sp13_roll`（任意で `sp15_slip` / `sp16_orb_roll` / `sp02_dr_angry` の push-in も）。

**出力**：`qa/motion/<name>_dense.png`（12 コマ）・`<name>_diff.png`（差分）・`results/motion/<name>.json`・`qa/motion/MOTION_QA.md`・`qa/motion/CALIBRATION.md`。
**コスト**：L1 は 1 本 15〜25 秒（CPU）／L3 は 12 本で約 6〜8 分（H3 停止・VLM）。**主判定は機械指標、VLM は従**（VLM のペア比較は使わない）。

**実測（2027-01-01）**：12 本 → **PASS 9 / CHECK 3 / NG 0**。校正で「速いカメラ（push-in / whip）は指標が悪く出る」と分かったため **指標＝スクリーニング／VLM の sb・sg が確定**に改訂（`scripts/motion_grade.py`）。
再生成：`sp07_slide` は T2（seed 43）で PASS → 採用（`results/motion/adopted.json`）、`sp10_wallkick_foot` は T2・T3（プロンプト修正）も CHECK（sg=1 残存）→ T1 維持、`sp12_drop` は T2 も CHECK（VLM pass）→ T1 維持。詳細は `qa/motion/MOTION_QA.md`・`qa/motion/CALIBRATION.md`。

### 6-5. 停止・エスカレーション
| 条件 | 動作 |
|---|---|
| 同一カットで T5 到達 | 代替を採用し、`NEEDS_REVIEW.md` に追記して**継続** |
| **2 カット連続で T3/T4 に到達** | パイプラインを一時停止し報告（絵柄・世界観の根本問題の疑い） |
| GPU エラー 3 回連続 | 10 分待機 → `restart_local.sh` → 再開。4 回目で停止報告 |
| 全体 100 テイク超過 | T1–T2 のみに縮退し、残りを `NEEDS_REVIEW.md` に |

> 実測知見：VLM の絶対スケールは圧縮される（10 検証で参照アンカー自身が 6/5 点）。**主判定は「私の実見＋客観指標」、VLM は補助**。VLM ペア比較は使わない。

---

## 7. P4〜P7 の作業

### P4 残り生成（**§6 観測ループを各カットに適用**）
- 対象：`sp03`, `sp04`, `sp05`–`sp13`, `sp14`, `sp15`, `sp16`（+ チェイス `sp19`, `sp28`, `sp30`）＋ 代替 `sp24`, `sp25`, `sp26`
- 1 本 124〜130 秒（ウォーム）。**20 本で 45〜60 分**（＋観測ループで 60〜90 分）。
- 各カットは **生成 → 観測（S/A/B の 3 軸）→ PASS で次へ**／不合格は **T2 seed 変更 → T3 prompt 修正 → T4 参照変更 → T5 代替** の順で戻る（§6-3）。テイクごとに `results/loops/sp##_attempts.jsonl` へ記録。
- 逐次実行のログを `results/gen_<date>.log` に残す（`Prompt executed in ...` の行を集計）。
- GPU エラー（`UR_RESULT_ERROR_DEVICE_LOST` / xe reset）が出たら：**10 分待つ → `scripts/restart_local.sh`**。連続で落ちるときは 1 本ごとに待つ。

### P5 QA
1. **strips**：各カットの先頭／中間／末尾の 3〜4 フレームを 1 枚に（`qa/strips/sp*.png`）。
2. **4 点＋α チェック**（絵コンテ付録 B）：同一性／動作完遂／口・台詞／つながり／世界観／破綻。
3. **VLM 判定**（`Qwen3-VL-8B`、**H3 停止後**）：各カットの 1 フレームで「キャラ・色・世界観」の記述一致を見る。※**ペア比較は使わない**（位置バイアスで 48/48 誤答した実績）。
4. **聴取**：`ffmpeg -ss <t> -t 5 -i <mp4> -vn out.wav` で音声を切り出し、台詞 4 本を確認（人が聞く）。
5. 結果を `qa/SP_QA.md` に表で記録。NG は代替に差し替え。

### P6 編集（`results/edit/`）
- カット表（台本 §3＋§12）どおりに並べる。**75 秒版**：
  `#1 4s / #2 5s / #3 5s / #4 5s / #5 3s / #5b 3s / #6 3s / #7 3s / #8 3s / #8b 3s / #9 4s / #9b 3s / #10 2s / #11 2s / #12 4s / #13 3s / #14 4s / #15 4s / #16 5s / #17 3s / #18 4s`
- 各カットは **5.17 秒素材 → 上記の秒数にトリム**。速さは台本の「編集」列（1.3 倍など）。
- タイトル「STEAM HEART」を #1 に重ねる（フォントは `~/.local/share/fonts/manga/`）。
- BGM なし → 必要なら 1 曲だけ後載せ（環境音とぶつけない）。
- 書き出し：864×480 / 24fps / H.264 + AAC（`ffmpeg -c:v libx264 -crf 18 -c:a aac -b:a 192k`）。
- 進捗は `results/PROGRESS.md` に「どこまで編集したか」を書く。

### P7 記録・WF 化
- `results/RESULTS_ja.md`：実測（生成時間・採用/不採用・分岐の結果）を残す。
- 採用カットのワークフロー JSON（`workflows/steampunk_parkour/` 等、WF 化する場合）と cond 名の対応表。
- 参照画像・cond・出力の置き場を `RESULTS_ja.md` に明記（**cond は消さない**）。
- commit（指示があれば push）。

---

## 8. まとめて使うコマンド

```bash
# 0) 環境
mountpoint -q /run/media/kage/f05ae347-9db3-4565-a855-b77216515df2 || udisksctl mount -b /dev/sdb
~/xePiflowH3-B65/scripts/start_h3.sh
pgrep -af 'main.py --listen 127.0.0.1 --port 8189'

# 1) 参照画像を配置
cp ~/xePiflowH3-B65/projects/steampunk_parkour/assets/*.png "$XEPI_ROOT/ComfyUI/input/steamheart/"

# 2) cond encode（例：sp02）
python3 ~/xePiflowH3-B65/scripts/encode_r2v_cond.py sp02_dr_angry \
  ~/xePiflowH3-B65/projects/steampunk_parkour/prompts/steampunk_parkour/specs/sp02_dr_angry.json

# 3) 生成（例：sp02）
UNET=Singularity LORA=ref2v_turbo_4step STEPS=4 COND_TYPE=r2v COND_NAME=sp02_dr_angry \
  python3 ~/xePiflowH3-B65/scripts/run_h3_standard.py sp02_dr_angry 864 480 124 42

# 4) 出力確認
ls -l "$XEPI_ROOT/ComfyUI/output/pih3/sp02_dr_angry_00001_.mp4"

# 5) 音声チェック（台詞）
ffmpeg -ss 1 -t 5 -i "$XEPI_ROOT/ComfyUI/output/pih3/sp02_dr_angry_00001_.mp4" -vn /tmp/sp02.wav

# 6) 停止（VLM を使う前・作業終了時）
pkill -f 'main.py --listen 127.0.0.1 --port 8189'
```

---

## 9. リスク一覧（運用）

| リスク | 兆候 | 対処 |
|---|---|---|
| VRAM/RAM 競合 | 生成が極端に遅い／プロセスが落ちる | H3 のみ起動（8188・VLM を止める）。`free -g` 確認 |
| GPU リセット | `UR_RESULT_ERROR_DEVICE_LOST`・xe reset | 10 分待つ → `scripts/restart_local.sh` |
| TE が残って生成が遅い | 1 本 250 秒超 | encode 後はサーバー再起動 |
| cond が壊れる/消える | 生成時に cond エラー | `cond_r2v/sp*.pt` を消さない。消えたら P2 から再 encode（数分） |
| 背景に溶ける | キャラの輪郭が消える | `ref_face` 追加／背景の彩度を下げる／背景参照を外す |
| 台詞が聞き取れない | 別言語・無音 | 分岐 B（台詞なし＋後付け音声） |
| 進捗が分からなくなる | — | `results/PROGRESS.md` に 1 行ずつ追記 |

---

## 10. 中断・再開の手順

1. `pgrep -af 'main.py'` で残留プロセスを確認 → あれば停止。
2. HDD のマウントを確認（未マウントなら生成物も cond も見えない）。
3. `results/PROGRESS.md` を見て、最後に完了したフェーズを特定。
4. cond encode 済みなら P2 はスキップ（`ls $XEPI_ROOT/cond_r2v/sp*.pt`）。
5. 生成済みなら `ls $XEPI_ROOT/ComfyUI/output/pih3/sp*.mp4` で欠番だけ生成。

---

## 11. 完成品の仕様（P6 の受け入れ）

| 項目 | 値 |
|---|---|
| 尺 | 75 秒（±0.5 秒） |
| 解像度 / fps | 864×480 / 24fps |
| 音声 | 48kHz（または 32kHz）ステレオ AAC、台詞 4 本＋環境音 |
| カット数 | 21（#1–#18 ＋ #5b/#8b/#9b） |
| ファイル | `results/steamheart_75s_v1.mp4` |
| 付随物 | `results/edit/cuts.md`（EDL：使用ファイル・in/out・速度） |

---

## 12. 参照

- 台本 v4＋チェイス：`screenplay/README.md`
- 絵コンテ v1：`storyboard/README.md`、シート `storyboard/sp_storyboard_v1.png`
- キャラ／世界観／元台本：`draft/スチームパンクパルクール/`
- 検証エビデンス：`~/xePiflowH3-B65/docs/verification/09_fast_motion_short/`、`.../10_shot_direction/`、`.../08_thirdparty_ext/`
- 環境メモ：`~/ComfyUI/RUNBOOK.md`（H3 の起動・停止・注意）
