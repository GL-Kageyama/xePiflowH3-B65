# 全体検品（Film Audit）汎用化計画 — 別作品でも使い回せる検品基盤

**状態: A0–A3 実装済み（2027-01-01）** — `audit_common.py`・`film_audit.py`・`structure_audit.py`（config 駆動）を追加し、v2 の回帰で数値を再現。
使い方は [`FILM_AUDIT_ja.md`](FILM_AUDIT_ja.md)。残り: A4（別作品 3min_silent_film での試運転）・A5 追補。

作成: 2027-01-01 ／ 対象: `~/xePiflowH3-B65/scripts/`（汎用ツール）・`docs/tools/`
背景: STEAM HEART v2 の**全体検品（L1–L8）で使った 13 本のスクリプト**を、**他作品でも 1 コマンドで回る**形に整備する。

---

## 0. いま何ができていて、何が汎用化されていないか

### できていること（STEAM HEART で実際に稼働・成果あり）
| 層 | スクリプト | 出力 |
|---|---|---|
| L1–L3 モーション | `motion_audit.py` / `motion_vlm.py` / `motion_calibrate.py` / `motion_grade.py` / `motion_compare.py` | 全フレーム指標・12 コマ密シート・VLM mc/sb/sg・校正・合否・T1/T2 比較 |
| L4 つながり | `boundary_audit.py` | 境界 PSNR（I2V ペア ≥22 dB 判定） |
| L5 感情 | `emotion_vlm.py` | カット別 感情/強度/可読性 |
| L6 リズム | `rhythm_audit.py` | テンション曲線・落差指標・設計 targets との PASS/FAIL |
| L7 強度ティア | `intensity_grade.py` | S/A/B の強度スコア合否 |
| **L8 構成** | `beat_audit.py` / `film_review_vlm.py` / `clip_consistency.py` / `structure_audit.py` | ビート表・全体レビュー（8B/32B）・CLIP 一貫性・構造集計と自動問題検出 |
| 手順書 | `MOTION_AUDIT_ja.md` | L1–L7 の使い方 |

### 汎用化を妨げている「作品固有」の箇所（今回の実装を点検して洗い出し）
| # | 箇所 | 何が固定か |
|---|---|---|
| 1 | 入力スキーマ | EDL は `edit_sp_v2.EDL_V2` を dump した `results/edit_v2/edl_v2.json` のみ対応。作品ごとに形が違う |
| 2 | `structure_audit.py` | `CHARS`（zeff/dr_puffington/lyra/candela）と小物 `orb` がハードコード。`--acts` は手入力 |
| 3 | `beat_audit.py` | キャラ候補リストが固定。**`cat`→`candela` の別名正規化がない**（P10 の誤集計の原因） |
| 4 | `film_review_vlm.py` | プロンプトに STEAM HEART のあらすじが埋め込み |
| 5 | `emotion_vlm.py` | 感情ラベル 11 語が固定（作品ごとに変えられない） |
| 6 | `rhythm_audit.py` / `intensity_grade.py` | 設計 JSON（`rhythm_design_v2.json`・`intensity_tiers_v2.json`）を別途用意する前提。targets が作品ごとの手書き |
| 7 | `boundary_audit.py` | I2V ペアを `--i2v "A,B;..."` で手入力 |
| 8 | `clip_consistency.py` | CLIP のみ（今回の実測で「誰か」の判別は粗いと判明：期待キャラ一致 10/17） |
| 9 | VLM ローダ | モデルパス・**sdnq パス**（32B に必須）・停止手順がスクリプトごとにバラバラ |
| 10 | 出力規約 | 出力先が 3 通り（`results/`・`qa/`・`qa/motion/`）。ファイル名も作品ごと |
| 11 | 校正 | `motion_calibrate.py` は既知 good/bad を渡す設計だが、**作品ごとの校正手順が文書化されていない** |
| 12 | 参照アンカー | VLM の絶対スコアは圧縮される（10 検証）→ 作品を跨いだ比較には**基準作品のアンカー**が必要だが未整備 |

---

## 1. 目標（G1〜G7）

| # | 目標 | 合格の目安 |
|---|---|---|
| **G1** | **1 コマンドで全層** | `python3 scripts/film_audit.py --project projects/<name>` で L1–L8 を順に実行し、`qa/audit/summary.md`（PASS/FAIL 表）を出す |
| **G2** | **作品固有は 1 ファイルだけ** | `audit_config.json`（キャラ・別名・小物・感情ラベル・あらすじ・幕の範囲・targets・参照画像・使用モデル）に集約。スクリプトは無改修で他作品へ |

| **G3** | **スキーマ統一＋検証** | `edl.json`（カット表）と `manifest.json`（カット説明）を JSON Schema で定義し、`--validate` で検査 |
| **G4** | **合否の自動化** | targets を config に書き、`checks` を評価して PASS/FAIL を表で出す（v3 の S1–S10 がそのまま第 1 例） |
| **G5** | **回帰＋別作品での試運転** | STEAM HEART **v1・v2 で同一結果を再現**（回帰テスト）／`projects/3min_silent_film`（既存 EDL マニフェストあり）で smoke test |
| **G6** | **手順書** | `docs/tools/FILM_AUDIT_ja.md`（使い方・スキーマ・校正・拡張・既知の限界）。`MOTION_AUDIT_ja.md` は L1–L7 の詳細として残す |
| **G7** | **既存 CLI を壊さない** | 13 本のスクリプトは今の引数でも動く（`film_audit.py` はオーケストレータ） |

---

## 2. 設計

### 2-1. プロジェクト内の規約ディレクトリ（作品ごとに同じ形）
```
projects/<name>/
  audit_config.json          ← 作品固有はここだけ（G2）
  results/edl.json           ← カット表（正本。編集スクリプトが書き出す）
  results/manifest.json      ← カット説明（name → desc / characters / prop / dialogue / refs）
  results/audit/             ← 検品の生データ（layer ごとの json）
  qa/audit/                  ← 検品レポート（summary.md・layer ごとの md・シート png）
  qa/strips/<name>.png       ← 4 コマ進行シート（無ければ film_audit が EDL から自動生成）
  assets/                    ← 参照画像（ref_* / env_*）
```
※ 既存作品は既存の置き場所を `audit_config.json` のパス指定で吸収する（ファイル移動不要）。

### 2-2. `audit_config.json`（作品固有の唯一のファイル・案）
```json
{
  "title": "STEAM HEART",
  "film": "results/steamheart_105s_v3.mp4",
  "edl": "results/edl.json",
  "manifest": "results/manifest.json",
  "strips_dir": "qa/strips",
  "refs_dir": "assets",
  "out_dir": "qa/audit",
  "raw_dir": "results/audit",

  "characters": ["zeff", "dr_puffington", "lyra", "candela"],
  "character_aliases": {"cat": "candela", "thief": "zeff", "inventor": "dr_puffington",
                        "android": "lyra", "girl": "lyra"},
  "props": ["orb"],
  "prop_aliases": {"steam heart": "orb", "steamheart": "orb", "glowing orb": "orb"},
  "refs_map": {"zeff": "ref_zeff_full.png", "dr_puffington": "ref_dr_full.png",
               "lyra": "ref_lyra_full.png", "candela": "ref_candela_full.png",
               "orb": "ref_heart_full.png"},

  "emotion_labels": ["cocky","panic","sheepish","defeated_acceptance","pride_affection",
                     "anger","curiosity","puzzled","contentment","determination","neutral"],
  "story": "夜の蒸気都市。少年が発明家から光る球を盗み、飛行アンドロイドに追われ、滑って落とし、猫に取られる。",

  "acts": [{"name": "ACT1", "from": 0, "to": 9}, {"name": "ACT2", "from": 10, "to": 21},
           {"name": "ACT3", "from": 22, "to": 28}, {"name": "ACT4", "from": 29, "to": 35}],

  "models": {"vlm_fast": "/home/kage/models/Qwen3-VL-8B-Instruct",
             "vlm_final": "/home/kage/models/Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32",
             "clip": "/home/kage/models/clip-vit-base-patch32",
             "dino": "facebook/dinov2-small"},
  "sdnq_path": "/home/kage/models/sdnq_pkg",

  "calibration": {"good_glob": "…/pk_mv_*.mp4", "bad_glob": "…/rd_f5_birds_flurry_00001_.mp4",
                  "thresholds": "qa/motion/thresholds.json"},

  "targets": [
    {"id": "S1", "layer": "L8", "metric": "prop_absent_run_max", "op": "<=", "value": 2},
    {"id": "S2", "layer": "L8", "metric": "n_cuts_with_character", "op": ">=", "value": 1,
     "filter": {"character": "zeff", "before_act": "ACT2"}},
    {"id": "S3", "layer": "L8", "metric": "first_appearance_pct", "op": "<=", "value": 0.45,
     "filter": {"character": "candela"}},
    {"id": "S4", "layer": "L8", "metric": "dialogue_max_gap_s", "op": "<=", "value": 20},
    {"id": "S5", "layer": "L8", "metric": "urgency_range", "op": ">=", "value": 3},
    {"id": "S6", "layer": "L8", "metric": "character_arc_steps", "op": ">=", "value": 2},
    {"id": "S7", "layer": "L8", "metric": "screen_share", "op": ">=", "value": 0.25,
     "filter": {"character": "zeff"}},
    {"id": "S8", "layer": "L6", "metric": "camera_repeat_ratio", "op": "<=", "value": 0.35},
    {"id": "S9", "layer": "L8", "metric": "dialogue_keyword_present", "op": ">=", "value": 1,
     "filter": {"keyword": "世界にたったひとつ"}},
    {"id": "S10", "layer": "L8", "metric": "last_cut_has_prop", "op": "==", "value": true},
    {"id": "R1", "layer": "L8vlm", "metric": "review_score", "op": ">=", "value": 6},
    {"id": "R2", "layer": "L8vlm", "metric": "setup_payoff", "op": ">=", "value": 4},
    {"id": "R3", "layer": "L8vlm", "metric": "ending", "op": ">=", "value": 3}
  ]
}
```

### 2-3. `results/edl.json`（カット表の統一スキーマ）
```json
{"total": 118.0,
 "cuts": [{"idx": 0, "clip": "sp32_city_establish", "start": 0.0, "end": 6.0,
           "dur": 6.0, "speed": 0.6, "type": "calm",
           "i2v": false, "ramp": false, "mute": true, "jl": 0.0,
           "characters_expected": ["zeff"], "dialogue": false}]}
```
- `type`: `calm` / `intense`（任意・リズム検品用）
- `i2v`: 前カットからの継続（`boundary_audit` の自動判定に使用）
- `characters_expected`: EDL 側の想定（**beat の VLM ラベルと突合して正規化**する材料）
- `dialogue`: 台詞の有無（ASR 結果と突合）

### 2-4. `results/manifest.json`（カット説明の統一スキーマ）
```json
{"cuts": [{"name": "sp33_dr_pride", "desc": "博士が orb を掲げて自慢", "characters": ["dr_puffington"],
           "props": ["orb"], "dialogue": true, "refs": ["ref_dr_full.png", "ref_heart_full.png", "env_roof_lab.png"],
           "elements": ["D1", "D3", "D4"], "tier": "B"}]}
```
- `desc` は VLM の採点用（beat/emotion/review の文脈）。
- `characters` / `props` は**期待値**で、VLM ラベルとの突合に使う（食い違いは issue として報告）。
- `tier`（S/A/B）は `intensity_grade` に渡す。

### 2-5. targets の語彙（作品非依存にした指標名）
| 指標 | 意味 |
|---|---|
| `prop_absent_run_max` / `prop_visible_cuts` | 小物が映らない最長連続／可視カット数 |
| `first_appearance_pct` | キャラの初登場位置（0–1） |
| `screen_share` | キャラの画面時間比率 |
| `dialogue_max_gap_s` / `dialogue_head_gap_s` / `dialogue_tail_gap_s` | 台詞の最大空白 |
| `dialogue_keyword_present` | 指定キーワードが台詞（ASR）に含まれるか |
| `urgency_range` / `urgency_flat_run_max` | 切迫度（VLM）の振幅・平坦 |
| `character_arc_steps` | キャラの感情ラベル種類数（弧の段数） |
| `calm_run_max` / `intense_run_max` | 静・動の最長連続 |
| `camera_repeat_ratio` | 同種カメラの連続率 |
| `boundary_i2v_mean` / `boundary_mean` | 境界 PSNR（L4） |
| `rhythm_energy_ratio` / `rhythm_loudness_gap_db` / `rhythm_silence_count` | 落差（L6） |
| `tier_pass_pct` | 強度ティア合格率（L7） |
| `review_score` / `setup_payoff` / `ending` / `clarity` / `pacing` | VLM 全体レビュー（L8vlm） |

### 2-6. 実行フロー（`film_audit.py`）
```
0) config/EDL/manifest を読む → 検証（--validate）
1) L1/L2 motion_audit（全カット。--no-sheets は strips 既存時）
2) L2b strips 自動生成（strips が無いカットのみ）
3) L3 motion_vlm（必要なカット）→ motion_grade（thresholds は calibration から）
4) L4 boundary_audit（EDL の i2v=true から自動）
5) L5 emotion_vlm（全カット）
6) L6 rhythm_audit（EDL の type/dur/speed から。targets は config）
7) L7 intensity_grade（manifest の tier から）
8) L8 beat_audit → structure_audit（--targets で PASS/FAIL）→ film_review_vlm（fast のみ／final は --deep）
9) L8c clip_consistency（DINOv2＋CLIP）
10) summary.md / audit.json を出力（PASS/FAIL 表・issues・アンカー比較）
```
- **VLM 実行前に H3/ComfyUI を止める**（`--stop-comfy` で自動）。`--skip-vlm` で機械層のみ。
- 再開可能：`--layers L4,L6` など層指定、既存出力を再利用（`--force` で再計算）。

---

## 3. ツール改修リスト（既存 CLI は維持）

| 対象 | 変更 |
|---|---|
| **`scripts/audit_common.py`（新）** | config 読込・EDL/manifest 解決・**キャラ/小物の別名正規化**・VLM ローダ（**sdnq パス自動**・モデル切替）・シート生成・JSON Schema 検証 |
| **`scripts/film_audit.py`（新）** | オーケストレータ（§2-6）。`--project --layers --deep --skip-vlm --validate --force` |
| `beat_audit.py` | `--config`（characters/props/aliases）対応、**VLM ラベルを正規化**、`characters_expected` と突合して `mismatch` を記録 |
| `structure_audit.py` | `--config` 化（CHARS/PROPS/acts/targets）。issues を `checks`（PASS/FAIL）へ。`camera_repeat_ratio` 等を算出 |
| `film_review_vlm.py` | あらすじ・尺・カット数を config から。`--deep` で 32B 追加。**sdnq 自動**（実装済み） |
| `emotion_vlm.py` | ラベルを config から（既定は現行 11 語） |
| `clip_consistency.py` | **DINOv2（構造）＋CLIP（色）** の 2 本立て、refs は `refs_map` から。顔クロップオプション |
| `boundary_audit.py` | `--edl` から i2v ペアを自動（`--i2v` 手入力は残す） |
| `rhythm_audit.py` / `intensity_grade.py` | `--edl` から type/dur/speed を導出（design json を不要に。互換のため `--design` は残す）。targets を config から |
| `motion_audit.py` / `motion_vlm.py` / `motion_grade.py` | `film_audit` から呼べるよう `--out-dir` を引数化（現状ほぼ可） |
| `docs/tools/MOTION_AUDIT_ja.md` | L1–L7 のまま。**FILM_AUDIT_ja.md から参照**する形に整理 |

---

## 4. 検証計画（汎用化が本当に効いたかの確認）

### 4-1. 回帰テスト（STEAM HEART v1・v2 で同一結果）
| 対象 | 期待 |
|---|---|
| v1（75 秒・21 カット） | `structure_audit` の集計値・issues・`film_review_vlm` 8B のスコアが**現行出力と一致**（v1 の基準値は今回の整備時に採取して記録する） |
| v2（108.5 秒・33 カット） | **同一の issues 7 件**（calm_run=4・intense_run=8・no_character_run=5・orb_absent_run=6・dialogue_mid_gap=47.1s・urgency_flat_run=10・camera_repeat=0.38）と **review score 3/10（8B）・4/10（32B）** を再現 |
- 実施：`film_audit.py --project projects/steampunk_parkour --config qa/audit_config_v2.json --skip-vlm`（機械層）＋ VLM 層は別途。

### 4-2. 別作品での試運転（`projects/3min_silent_film`）
- 既存の EDL（`results/stage*_edit_manifest.json`）を `edl.json` スキーマへ**コンバータ**（`scripts/edl_convert.py`・新）で変換し、`audit_config.json` を 1 枚書くだけで回ることを確認。
- その作品には無い要素（台詞・orb など）は `targets` に書かなければ無視される（＝**不要な検査は自動でスキップ**）。
- 目的：**キャラ名・小物・幕・targets を差し替えるだけで他作品に載る**ことの実証。

### 4-3. アンカー（作品を跨いだ比較の基準）
- VLM のスコアは絶対スケールが圧縮される（10 検証・今回も 3–4/10 と辛め）→ **基準作品をアンカーとして保存**（`docs/tools/anchors/` に v1・v2 の review JSON を置く）。新作品は「アンカー比 ±」で読む。
- `film_audit.py` は `--anchor <name>` を付けると summary にアンカー比較列を出す。

### 4-4. スキーマ検証
- `--validate` で EDL / manifest / config を検査（必須キー・型・参照ファイルの存在・カット idx の連番・start/end の整合）。

---

## 5. 工程（A0〜A6）と所要

| 段 | 作業 | 所要 |
|---|---|---|
| **A0** | スキーマ確定（`docs/tools/FILM_AUDIT_SCHEMA_ja.md`）＋ `audit_common.py`（config/正規化/VLM ローダ） | 40 分 |
| **A1** | `film_audit.py` オーケストレータ（層の実行・再開・summary 生成） | 60 分 |
| **A2** | 既存 8 本の改修（beat/structure/film_review/emotion/clip/boundary/rhythm/intensity に `--config` を通す） | 90 分 |
| **A3** | 回帰テスト（v1・v2 で現行値と一致）＋差分修正 | 40 分 |
| **A4** | 別作品（3min_silent_film）で試運転（`edl_convert.py`＋config 1 枚）→ 出た issues を確認 | 60 分 |
| **A5** | `docs/tools/FILM_AUDIT_ja.md`（使い方・スキーマ・校正・拡張・限界）／`MOTION_AUDIT_ja.md` を参照化 | 40 分 |
| **A6** | commit/push、`PLAN_v3_ja.md` の P0 に組み込み | 15 分 |
| 合計 | | **約 5〜6 時間** |

> v3 の実行（`PLAN_v3_ja.md`）は本整備の**後**に開始する（v3 の P0 が本計画 A0–A3 を兼ねる）。

---

## 6. 受け入れ条件

1. `python3 scripts/film_audit.py --project projects/steampunk_parkour --config qa/audit_config_v2.json` が**最後まで走り**、`qa/audit/summary.md` に **L1–L8 の PASS/FAIL 表**が出る
2. **回帰**：v2 の issues 7 件・review score（8B 3／32B 4）が再現（許容 ±1）
3. **別作品**：3min_silent_film で `--validate` → 機械層が完走（VLM 層は 1 作品目のみ確認で可）
4. **作品固有は config 1 枚**：スクリプト本体に作品名・キャラ名・小説あらすじの直書きが無い（grep で確認）
5. 既存 13 スクリプトの CLI（旧引数）が壊れていない
6. 手順書 2 本（`FILM_AUDIT_ja.md`・`MOTION_AUDIT_ja.md`）が揃い、README から辿れる

## 7. リスクと対策

| リスク | 対策 |
|---|---|
| 既存スクリプト改修で回帰を壊す | 旧 CLI 互換を維持・A3 の回帰テストで数値一致を確認 |
| VLM スコアの作品差 | アンカー方式（§4-3）＋絶対値は補助 |
| 別作品の EDL 形式が違う | `edl_convert.py` で吸収（3min_silent_film で実証） |
| 32B / sdnq の環境差 | `audit_common` で sdnq パス自動・無ければ fast のみにフォールバック |
| VLM 実行中の VRAM 競合 | `--stop-comfy` で H3 を停止・`--skip-vlm` で層分け |
| 実行時間 | 層指定・再開・`--skip-vlm`。VLM は fast（8B）優先、final（32B）は `--deep` |

## 8. 参照

- 現行手順書: `docs/tools/MOTION_AUDIT_ja.md`（L1–L7）
- STEAM HEART の実例: `projects/steampunk_parkour/qa/STRUCTURE_AUDIT_v2_ja.md`・`qa/{structure_v2,beat,review,consistency}.md`
- v3 計画（本整備の適用先）: `projects/steampunk_parkour/PLAN_v3_ja.md`



