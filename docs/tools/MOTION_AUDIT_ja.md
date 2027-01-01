# 高速モーション検品（Motion Audit）— 汎用ツールと手順

最終更新: 2027-01-01 / 実装: リポジトリ直下 `scripts/motion_*.py`（**作品非依存**）
初出: 短編「STEAM HEART」(`projects/steampunk_parkour/`) の激しい動き検品。**他作品でも同じ 4 コマンドで使える。**

---

## 1. 目的（なぜ通常 QA では足りないか）

通常の観測（4 コマ strips＋VLM＋全体指標）は**激しい動きの破綻を見逃す**：
- 速度ピーク（跳躍の頂点・回転の中間・whip pan）がコマの間に落ちる
- 破綻は 1〜2 フレームの一瞬（手足の溶け・二重像・スメア）
- 全体指標（輝度 std・平均動き量）は「激しい」ことは示すが**正しいか**は見ない
→ 10 検証で唯一の破綻 `rd_f5_birds_flurry`（鳥が画面を埋め smear=3）を確実に拾うため、
**全フレーム解析＋密シート＋VLM の 3 層**を作った。

## 2. 3 層の構成

| 層 | スクリプト | 内容 |
|---|---|---|
| **L1** 全フレーム解析 | `scripts/motion_audit.py` | 全フレーム（既定 432px 幅に縮小）から時系列指標を計算 |
| **L2** 密シート | 同上 | 12 コマ（3×4・等間隔）の `<name>_dense.png` と差分シート `<name>_diff.png` |
| **L3** VLM 判定 | `scripts/motion_vlm.py` | 12 コマ密シートを Qwen3-VL に渡し `mc/sb/sg/dir_ok/one_action/verdict` を採点 |
| 校正 | `scripts/motion_calibrate.py` | 既知の合格群・破綻群から `thresholds.json` を作る |
| 判定 | `scripts/motion_grade.py` | 指標＋VLM を統合して PASS / CHECK / NG |

### L1 の指標
| 指標 | 向き | 意味 |
|---|---|---|
| `motion_energy_mean/peak`, `motion_peak_pos` | — | 動き量・ピーク位置 |
| `flow_div_p95` | higher_worse | フロー発散 `|∇·flow|` 上位 5%（ワープ・引き伸ばし） |
| `flow_coherence_mean` | higher_better | フロー方向の一貫性 |
| `dir_flip_count` | higher_worse | 主方向の反転回数 |
| `edge_iou_p05/min/mean` | higher_better | Canny エッジ一致率（**スメア・ゴースト**） |
| `flicker_max` | higher_worse | 差分の二次差分スパイク（1 フレーム異常） |
| `area_spike_max` | higher_worse | 動き領域面積／中央値（**脚増殖・ブレ**） |
| `centroid_jump_max` | higher_worse | 動き領域重心の最大移動（テレポート） |
| `peak_stability` | higher_better | ピーク±2 フレームのエッジ一致率／中央値 |

## 3. 使い方（4 コマンド）

```bash
# 1) 校正（既知の合格群・破綻群から閾値を作る）
python3 scripts/motion_audit.py --glob "$XEPI_ROOT/ComfyUI/output/pih3/pk_*.mp4" \
    --no-sheets --metrics-out /tmp/cal/good --sheets-out /tmp/cal/sheets
python3 scripts/motion_audit.py --clips "$XEPI_ROOT/ComfyUI/output/pih3/rd_f5_birds_flurry_00001_.mp4" \
    --no-sheets --metrics-out /tmp/cal/bad --sheets-out /tmp/cal/sheets
python3 scripts/motion_calibrate.py --good-dir /tmp/cal/good --bad-dir /tmp/cal/bad \
    --out qa/motion/thresholds.json --md qa/motion/CALIBRATION.md

# 2) 検品したい作品のクリップを解析（L1/L2）
python3 scripts/motion_audit.py --clips a_00001_.mp4 b_00001_.mp4 \
    --metrics-out results/motion --sheets-out qa/motion

# 3) VLM 判定（L3）。説明は JSON で渡す（作品非依存）
#    {"a": {"desc": "屋根の上を左から右へ走る", "direction": "left to right"}}
python3 scripts/motion_vlm.py --sheets qa/motion --names a b \
    --desc-json desc.json --out results/motion/vlm_motion.json

# 4) 判定（PASS / CHECK / NG）
python3 scripts/motion_grade.py --metrics results/motion --vlm results/motion/vlm_motion.json \
    --thresholds qa/motion/thresholds.json --out results/motion/verdicts_motion.json \
    --md qa/motion/MOTION_QA.md --names a b
```

- **注意**：L3（VLM）は **H3/ComfyUI を停止してから**（VRAM 競合）。**ペア比較は使わない**（Qwen3-VL は位置バイアス 48/48 の実績）。
- L1 は CPU のみ（OpenCV）。1 本 15〜25 秒（124 フレーム・432px）。
- ファイル名の `_00001_` は自動で落として `<name>` にする（複数テイクは `_t2` などを付ける）。

## 4. 判定ルール（2027-01-01 の校正で確定）

1. VLM `sb ≥ 2` または `sg ≥ 2` → **NG**（再生成）
2. VLM `dir_ok=false` / `one_action=false` → **NG**
3. VLM `verdict=fallback` → **NG**（代替カットへ）
4. VLM が無い場合：指標違反があれば **CHECK**、無ければ PASS
5. VLM が pass でも指標違反が **2 つ以上** → **CHECK**（要目視・再生成候補）
6. それ以外 → **PASS**（指標違反は advisory として記録のみ）

**校正で分かった重要な注意**：**カメラ自体が速い合格カットは指標が悪く出る**（`pk_cam_pushin` は coherence 0.43、`pk_cam_whip` は div_p95 0.45）。したがって**指標単独で NG にしない**（＝指標はスクリーニング、VLM が確定）。

## 4-2. 追加レイヤー（L6 リズム検品 / L7 強度ティア検品）— 2027-01-01 追加

激しいシーンの「制御」と「落差」を機械で見るための 2 本。

| ツール | 役割 |
|---|---|
| `scripts/rhythm_audit.py` | **L6**：編集後の全カットについて **モーションエネルギー（クリップ指標）＋音量（`ffmpeg volumedetect`）＋画面秒** を並べ、**テンション曲線**と**落差指標**を算出。設計 JSON（`type: calm/intense`＋`targets`）と比較して PASS/FAIL |
| `scripts/intensity_grade.py` | **L7**：カットを **S（最大）/A（中）/B（静）** に割り当て、**強度スコア**（動き・カット長・速度・音量の合成 0–4）で期待どおりか判定。`S なのに静か`／`B なのに動いている` を検出 |

```bash
# L6（設計 JSON と比較。設計なしなら --design none でカーブのみ）
python3 scripts/rhythm_audit.py --design qa/rhythm_design_v2.json \
  --metrics results/motion --clips-dir "$XEPI_ROOT/ComfyUI/output/pih3" \
  --out results/rhythm_v2.json --md qa/rhythm_v2.md
# L7
python3 scripts/intensity_grade.py --tiers qa/intensity_tiers_v1.json \
  --metrics results/motion --vlm results/motion/vlm_motion_all.json \
  --design qa/rhythm_v1_baseline.json --clips-dir "$XEPI_ROOT/ComfyUI/output/pih3" \
  --out results/intensity_v1.json --md qa/intensity_v1.md
```

- **強度スコア** = `clamp(energy/0.05) + clamp((4.5−秒)/2.5) + clamp((速度−1)/0.5) + clamp((音量+28)/12)`（0–4）。
  ティア基準：**S ≥ 2.4／A ≥ 1.4／B ≤ 1.1**。
- 設計側で決めるのは「どのカットが S/A/B か」と「秒・速度」。**生成時の制約**（1 アクション・no flip・連続制限・予算）は `PLAN_v2` §6-2。
- 実測例（v1）：**B ティア合格 0/5**（静のカットが存在しない）、動/静エネルギー比 **1.05**、無音 0 → 「落差がない」を数値で検出できた。

## 4-3. L4 つながり検品 / L5 感情検品 と I2V の要点（2027-01-01 追加）

| ツール | 役割 |
|---|---|
| `scripts/boundary_audit.py` | **L4**：カット境界の PSNR（編集パーツの最終フレーム vs 次の頭フレーム）。`--i2v "A,B;..."` で継続ペアを指定し **≥22 dB** を合否に |
| `scripts/emotion_vlm.py` | **L5**：各カットの 4 コマ strip から感情ラベル・強度・可読性を VLM 採点（`--all` で全カット） |

**I2V 継続の必須条件（STEAM HEART v2 で判明）**
- **`fl2va` モデルを使う**：`MODE=i2va UNET=minimax_h3_fl2va_pruned_int8_convrot.safetensors LORA=minimax_h3_fl2v_turbo_4step_v1.3_768p_comfyui_bf16.safetensors SCHEDULE=h3 STEPS=4`
  - `ref2va`（Singularity 等）で `MODE=i2va` を回すと**先頭フレームが固定されない**（cont 画像との PSNR **11–19 dB**）。
  - fl2va なら **32.5 dB**（8 境界で **31.8–33.9 dB**）。
- **cont 画像は「編集後パーツ」の最終フレームから**取る（トリム/速度で前カットの見える末尾が変わるため）。連鎖（A→B→C）は A の i2v 生成 → 再編集 → B の cont 抽出 → B の i2v の順。
- 検品は `boundary_audit.py --parts-dir results/edit_v2`（編集後パーツ）で行う。元クリップ同士で測ると編集で変化した境界を見誤る。

**v2 の実測（参考値）**：境界 32：平均 15.5 dB（I2V 8 境界 32.2–33.9／他は 7–12）・リズム全項目 PASS・強度ティア 32/32 PASS・感情 平均強度 3.83・可読性 4.46。

## 5. 校正結果（2027-01-01）

- 合格群 15 本：`pk_mv_*`（09 パルクール 6 技）／`pk_cam_*`（09 カメラ 6 種）／`rd_r1,rd_r5,rd_r6`（10 参照級）
- 破綻群 1 本：`rd_f5_birds_flurry`（smear=3）
- 分離が明確（separation=ok）：`flow_coherence_mean`（閾値 0.518・bad 0.438）／`flow_div_p95`（閾値 0.430・bad 0.714）
- 分離が弱い（weak）：`edge_iou_p05/min`・`peak_stability`・`flicker_max`・`area_spike_max`・`centroid_jump_max`・`dir_flip_count`
- 破綻サンプルが 1 本だけなので**閾値は暫定**。作品ごとに 3〜5 本の破綻サンプルを追加して再校正するのが望ましい（`motion_calibrate.py` は複数 bad 対応済み）。

## 6. 出力物

| 種別 | パス |
|---|---|
| 指標（時系列＋集約） | `<metrics-out>/<name>.json` |
| 12 コマ密シート／差分シート | `<sheets-out>/<name>_dense.png` ／ `<name>_diff.png` |
| VLM 判定 | `<out>.json` |
| 合否 | `<verdicts>.json` と `MOTION_QA.md`（表） |
| 校正 | `thresholds.json` と `CALIBRATION.md` |

## 7. 限界と今後の拡張

- 破綻サンプル不足（1 本）→ 閾値は暫定。他作品の NG を `bad` に足して再校正する。
- 指標は「カメラ運動」と「破綻」を区別できない（上記 4 節）。カメラ種別（静止/急寄り/whip）で閾値を分けるのは次の改良。
- VLM は 12 コマの静止列から動きを推定するので、**動きの途中の 1 フレーム破綻**は取りこぼす可能性。L1 の `flicker_max` と `edge_iou_min` がその保険。
- 音（効果音・台詞）は対象外（`scripts/asr_sp.py` など別系統で確認）。

## 8. 実績

- 2027-01-01：**STEAM HEART** の激しい動き 12 本を検品（`projects/steampunk_parkour/qa/motion/MOTION_QA.md`）。
  - T1 12 本：**PASS 9 / CHECK 3 / NG 0**。
  - 再生成：`sp07_slide` → T2 で PASS（採用）、`sp10_wallkick_foot` → T2・T3（プロンプト修正）も CHECK のまま → T1 維持、`sp12_drop` → T2 も CHECK（VLM pass）→ T1 維持。
  - 採用テイクは `results/motion/adopted.json`（`{"sp07_slide": "_t2"}`）に記録し、編集ツールが自動参照。
  - 学習：**CHECK の多くは蒸気・粉塵・落下など「動き領域の面積/重心が物理的に大きく動く」カット**で出る。指標はスクリーニングとして使い、VLM の sb/sg で確定する 2 段階が正しい運用（4 節）。
- 他作品で使う場合のチェックリスト：
  1. 対象カット（激しい動き）を列挙 → `motion_audit.py --clips ...`
  2. 説明 JSON（`desc`, `direction`）を用意 → `motion_vlm.py`
  3. 作品の合格群・破綻群で `motion_calibrate.py`（破綻サンプルは 3〜5 本集めると安定）
  4. `motion_grade.py` で PASS/CHECK/NG → NG は再生成梯子（T2 seed→T3 prompt→T5 代替）
  5. 複数テイクは `motion_compare.py` で採用を決め `adopted.json` に記録
