# 全体検品（FILM AUDIT）手順書 — どんな作品でも L1〜L8 を 1 コマンド化

対象: `~/xePiflowH3-B65/scripts/`（作品非依存）。作品固有の情報は **`audit_config.json` 1 枚**に閉じ込める。
（設計は [`FILM_AUDIT_PLAN_ja.md`](FILM_AUDIT_PLAN_ja.md)、モーション単体は [`MOTION_AUDIT_ja.md`](MOTION_AUDIT_ja.md)）

---

## 0. 前提（この機体）
| 項目 | 値 |
|---|---|
| Python | `/home/kage/ComfyUI/.venv/bin/python`（transformers・torch+xpu・PIL・numpy） |
| VLM | 8B: `/home/kage/models/Qwen3-VL-8B-Instruct`／32B: `…-SDNQ-uint4-svd-r32`（**sdnq は `/home/kage/models/sdnq_pkg` を sys.path に**・`audit_common.vlm_load` が自動処理） |
| 埋め込み | CLIP `/home/kage/models/clip-vit-base-patch32`／DINOv2 `facebook/dinov2-small` |
| **VRAM 競合** | VLM 実行前に **H3 ComfyUI(`:8189`) を停止**（`pkill -f 'main.py --listen 127.0.0.1 --port 8189'`） |
| 出力 | 生データ `results/audit/`（`summary.json`・各層 JSON）、レポート `qa/audit/`（`summary.md` ほか） |

## 1. 必要なファイル（作品ごと）
```
projects/<name>/
  audit_config.json          ← 作品固有はこれだけ（下に例）
  results/<film>.mp4         ← 完成フィルム
  results/edit_vN/edl_vN.json ← EDL（cuts: idx/clip/dur/start/end/type/speed/i2v/mute/jl/characters_expected）
  qa/strips/<clip>.png        ← 各カットの 4 コマシート（eval_*.py が生成）
  results/motion/<clip>.json  ← カット別モーション指標（motion_audit.py）
  results/{beat,emotion,boundary,rhythm,intensity,review}.json
```
`audit_config.json` の主要キー: `title` / `film` / `edl` / `inputs`（各層の JSON パス）/
`characters`・`character_aliases` / `props`・`prop_aliases` / `acts`（**幕のカット範囲**）/
`targets`（下記）。
**別名は必須**（例: `{"cat": "candela", "boy": "zeff"}`）。VLM は "cat" 等で返すため、これが無いと画面時間が誤集計される。

## 2. 1 コマンド実行
```bash
cd ~/xePiflowH3-B65
PY=/home/kage/ComfyUI/.venv/bin/python
$PY scripts/film_audit.py --project projects/<name> --validate          # 入力の整合チェックのみ
$PY scripts/film_audit.py --project projects/<name> --layers L4,L6,L8   # 層を走らせてから集計
$PY scripts/film_audit.py --project projects/<name>                     # 既存 JSON を集計して PASS/FAIL
```
出力: `qa/audit/summary.md`（targets の PASS/FAIL 表）と `results/audit/summary.json`、実行ログ `results/audit/film_audit.log`。
`--stop-comfy` で先に H3 を落とす。`--config` で別 config を指定可（v1/v2 の回帰に便利）。

## 3. 層と担当スクリプト
| 層 | スクリプト | 主な入力 | 出力 |
|---|---|---|---|
| L1–L3 モーション | `motion_audit.py` → `motion_vlm.py` → `motion_grade.py` | カット mp4 | `results/motion/*.json`、`qa/motion/*_dense.png` |
| L4 つながり | `boundary_audit.py --edl … --auto-i2v` | EDL＋パーツ | `boundary_*.json`（境界 PSNR） |
| L5 感情 | `emotion_vlm.py --strips … --all` | strips | `emotion_*.json` |
| L6 リズム | `rhythm_audit.py --edl … --metrics … --config audit_config.json` | EDL＋モーション指標 | `rhythm_*.json`（落差・テンポ） |
| L7 強度ティア | `intensity_grade.py --tiers … --metrics …` | tiers JSON | `intensity_*.json` |
| L8 構成 | `structure_audit.py --project …`（`film_audit --layers L8` が呼ぶ） | EDL＋beat＋emotion＋境界＋ASR | `results/audit/structure.json`・`qa/audit/structure.md` |
| L8VLM レビュー | `beat_audit.py` → `film_review_vlm.py`（8B/32B） | フィルム＋EDL | `beat_*.json`・`review_*.json` |
| L8c 一貫性 | `clip_consistency.py` | フィルム＋参照 | `consistency.json` |

## 4. targets（合否の語彙）
`audit_config.json` の `targets[]` は `{id, layer, metric, filter, op, value}`。
使える metric（L8）: `prop_absent_run_max`／`prop_visible_cuts`／`last_cut_has_prop`／`first_appearance_pct`／
`screen_share`／`character_arc_steps`（`filter.character` 必須）／`dialogue_cuts`／`dialogue_count`／
`dialogue_max_gap_s`／`dialogue_head_gap_s`／`dialogue_tail_gap_s`／`acts_missing_dialogue`／
`urgency_range`／`urgency_flat_run_max`／`calm_run_max`／`intense_run_max`／`camera_repeat_ratio`／
`camera_repeat_run_max`／`act_seconds_min`／`act_seconds_max`／`avg_shot_len`／
`boundary_i2v_mean`／`boundary_mean`／`n_cuts`／`total_seconds`／
`n_cuts_with_character`（`filter.character`＋`filter.before_act`）／`dialogue_keyword_present`（`filter.keyword`）。
L8 以外: `rhythm_*`（`rhythm_audit` の design_metrics）、`tier_pass_pct`、`fast_score`/`final_score`/`*_setup_payoff`/`*_ending`。
`layer` は `L8`（集計）／`L8VLM`（VLM レビュー）。
例（v3 の S1–S10 は `projects/steampunk_parkour/audit_config.json`、写しは `qa/structure_targets_v3.json`）。

## 5. 別作品に載せる手順（4 ステップ）
1. `audit_config.json` を書く（キャラ・別名・小物・幕の範囲・targets）。
2. EDL を `results/edit_*/edl_*.json` に用意（`--validate` で形を確認）。
3. 層を回す（strips → motion → beat/emotion → boundary → rhythm → intensity → review）。
4. `film_audit.py --project …` で集計。

## 6. 検証（2026-01-01・v3 整備時）
- **v2 回帰**: `qa/audit_config_v2.json` で v2 の数値を再現（`cat→candela` 正規化後: 画面時間 5.5 秒/5%・初出 96.9%・台詞 6 本・最大空白 47.1 秒・最長 orb 不在 6・切迫度範囲 5・平均 15.5dB）。
- 作品名・キャラ名の直書きが無いこと（`grep -n 'zeff\|candela\|steamheart' scripts/{audit_common,film_audit,structure_audit,rhythm_audit,intensity_grade,beat_audit}.py` で config 例のみ）。
- 既存 CLI は互換維持（引数なしの従来呼び出しも可）。

## 7. 注意
- VLM の絶対スコアはモデル間で比較不能（**同一作品内の相対**で読む）。
- ペア比較（A/B どちらが良いか）は位置バイアスで使えない → 単独評価のみ。
- 指標はスクリーニング、VLM の sb/sg（破綻）が確定（[`MOTION_AUDIT_ja.md`](MOTION_AUDIT_ja.md)）。
