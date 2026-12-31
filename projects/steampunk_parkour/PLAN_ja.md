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
| **P3** | **パイロット**（`sp02` 静止/急寄り・`sp01`・`sp17`・`sp30`）＋判定 | 20–25 分 | **R1〜R5 の判定**（§5）。分岐 A/B/C を決める |
| **P4** | 残り生成（14 本＋代替 `sp24`–`sp26`） | 45–60 分 | 全 20 本 success（fail 0） |
| **P5** | QA（strips・VLM・聴取・世界観チェック） | 30 分 | 全カットが「4点＋α」チェック合格、または代替に差し替え済み |
| **P6** | 編集（トリム・速度・タイトル・BGM・音声・書き出し） | 60–90 分 | **75 秒の本編 mp4** が `results/` に完成 |
| **P7** | 記録・WF 化・commit/push | 30 分 | `results/PROGRESS.md`・README 更新・commit 済み |

> P0〜P2 は 1 セッションで可能。P3 の判定結果で P4 以降の内容が変わるので、**P3 で一度止めて確認する**。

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

### 分岐（P3 の結果で決める）
- **分岐 A（全部合格）** → 75 秒版で P4 へ。`sp30` と急寄り 2 本を採用。
- **分岐 B（台詞 NG）** → **音声は後付け**に変更。`sp02`/`sp03`/`sp04`/`sp15` を台詞なしで再 encode（encode は 4〜34 秒で安い）→ 75 秒版続行。
- **分岐 C（`sp30` NG）** → `sp30` を落として 74 秒版（`sp19`＋`sp28`＋`sp29`）。
- **分岐 D（R1 NG）** → 背景を実写寄りに落とす or 背景参照を外す。世界観の「絵柄」判断は要相談。

---

## 6. P4〜P7 の作業

### P4 残り生成
- 対象：`sp03`, `sp04`, `sp05`–`sp13`, `sp14`, `sp15`, `sp16`（+ チェイス `sp19`, `sp28`, `sp30`）＋ 代替 `sp24`, `sp25`, `sp26`
- 1 本 124〜130 秒（ウォーム）。**20 本で 45〜60 分**。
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

## 7. まとめて使うコマンド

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

## 8. リスク一覧（運用）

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

## 9. 中断・再開の手順

1. `pgrep -af 'main.py'` で残留プロセスを確認 → あれば停止。
2. HDD のマウントを確認（未マウントなら生成物も cond も見えない）。
3. `results/PROGRESS.md` を見て、最後に完了したフェーズを特定。
4. cond encode 済みなら P2 はスキップ（`ls $XEPI_ROOT/cond_r2v/sp*.pt`）。
5. 生成済みなら `ls $XEPI_ROOT/ComfyUI/output/pih3/sp*.mp4` で欠番だけ生成。

---

## 10. 完成品の仕様（P6 の受け入れ）

| 項目 | 値 |
|---|---|
| 尺 | 75 秒（±0.5 秒） |
| 解像度 / fps | 864×480 / 24fps |
| 音声 | 48kHz（または 32kHz）ステレオ AAC、台詞 4 本＋環境音 |
| カット数 | 21（#1–#18 ＋ #5b/#8b/#9b） |
| ファイル | `results/steamheart_75s_v1.mp4` |
| 付随物 | `results/edit/cuts.md`（EDL：使用ファイル・in/out・速度） |

---

## 11. 参照

- 台本 v4＋チェイス：`screenplay/README.md`
- 絵コンテ v1：`storyboard/README.md`、シート `storyboard/sp_storyboard_v1.png`
- キャラ／世界観／元台本：`draft/スチームパンクパルクール/`
- 検証エビデンス：`~/xePiflowH3-B65/docs/verification/09_fast_motion_short/`、`.../10_shot_direction/`、`.../08_thirdparty_ext/`
- 環境メモ：`~/ComfyUI/RUNBOOK.md`（H3 の起動・停止・注意）
