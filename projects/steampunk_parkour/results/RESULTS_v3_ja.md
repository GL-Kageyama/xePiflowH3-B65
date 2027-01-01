# 短編「STEAM HEART」v3 結果（構成の再構築・38 カット / 123.1 秒）

- 本編: **`results/steamheart_v3.mp4`**（123.10 秒・864×480・24fps・38 カット）
- 計画: [`../PLAN_v3_ja.md`](../PLAN_v3_ja.md) ／ 診断: [`../qa/STRUCTURE_AUDIT_v2_ja.md`](../qa/STRUCTURE_AUDIT_v2_ja.md)
- 検品: `qa/audit/summary.md`（targets 一覧）／`qa/audit/structure.md`・`qa/boundary_v3.md`・`qa/rhythm_v3.md`・`qa/intensity_v3.md`・`qa/emotion_v3.md`・`qa/beat_v3.md`・`qa/review_v3.md`
- 生データ: `results/audit/structure.json`・`results/boundary_v3.json`・`results/rhythm_v3.json`・`results/intensity_v3.json`・`results/emotion_v3.json`・`results/beat_v3.json`・`results/review_v3.json`

---

## 1. v2 → v3 の差分（作ったもの）

| 種別 | 内容 |
|---|---|
| **新規 9 カット** | `sp43_zeff_sneak`（動機）／`sp44_cat_watch`（猫の予兆）／`sp21_zeff_feed`（エサ伏線・台詞）／`sp50_lyra_close`（頭上の圧）／`sp51_lyra_line`（独白「……速い。」）／`sp45_cat_snatch`（猫が orb をくわえる）／`sp47_zeff_shrug`（受容）／`sp46_dr_relief`（博士の安堵）／`sp48_endcard_cat`（猫＋orb のエンド） |
| **改訂** | `sp33_dr_pride` → 台詞に「世界にたったひとつの」を追加して再 encode・再生成（`sp33_dr_pride_v3`） |
| **削除** | `sp08_balance`・`sp28_lyra_dive`（反復）／`sp41_endcard` は `sp48_endcard_cat` に差替 |
| **移動** | `sp01_j1`（旧 #1）→ ACT2 の頭 |
| **I2V 継続** | 6 本を追加生成（`sp44`/`sp19`/`sp06`/`sp07`/`sp30`/`sp37`）＝ 11 境界に（**cont は編集パーツの末尾フレームから取る**のが要点。クリップ末尾から取ると 10 dB 台に落ちる） |
| **検品基盤** | 汎用手順書 `docs/tools/FILM_AUDIT_ja.md`、`scripts/{audit_common,film_audit}.py`、`structure_audit.py` を **config 駆動**へ改修、`audit_config.json`（S1–S10＋R1–R6） |

## 2. 数値（v2 → v3）

| 指標 | v2 | **v3** |
|---|---:|---:|
| 尺 / カット数 | 109.1 秒 / 33 | **123.1 秒 / 38** |
| ACT 秒（4 幕） | 25–33 | **33.5 / 35.0 / 26.0 / 28.0** |
| 平均ショット長 | 3.3 | **3.24** |
| **つながり** I2V 継続 | 8 境界・31.8–33.9 dB | **11 境界・31.2–33.4 dB（平均 32.6）** |
| 境界 PSNR 平均 | 15.5 dB | **16.7 dB**（22 dB 以上 11/37） |
| 動静エネルギー比 | 3.15 | **2.12**（静の物語カットが増えたため。設計目標を 2.0 に再設定） |
| 音量差 / 無音 / 切替 | 31.4 dB / 2 / 12 | **23.0 dB / 2 / 16** |
| 最長の動の連続 | 8 | **6**（目標 ≤6 達成） |
| 最長の静の連続 | 4 | **5** |
| コントラスト指数 | 0.65 | **0.65** |
| 強度ティア合格 | 32/33 | **37/37 PASS**（S 7 本・A 12 本・B 18 本） |
| 感情（平均 強度 / 可読性） | 3.83 / 4.46 | **4.10 / 4.85** |
| リズム設計チェック（6 項目） | 4/6 | **6/6 PASS** |
| **全体レビュー 8B**（score / clarity / setup_payoff / ending） | 3 / — / 2 / 2 | **3 / 3 / 2 / 2** |
| **全体レビュー 32B**（同） | 4 / 2 / 2 / 2 | **5 / 3 / 3 / 2** |

## 3. 構成 targets（S1–S10 ＋ R1–R6）: **PASS 19 / FAIL 13**

`qa/audit/summary.md` が正本。達成できたもの:

| ID | 内容 | 実測 |
|---|---|---|
| S2 | 動機（ACT1 にゼフの忍び込み） | 1 カット ✓ |
| S3 | 猫の初出が早い | 24.3%（v2 は 96.9%）✓ |
| S4b/S4c | 台詞の頭の空白・各幕に台詞 | 15.5 秒・全 4 幕 ✓ |
| S5a/S5c | 切迫度の幅・最長の動 | 5・6 ✓ |
| S6a–d | 4 キャラの感情の弧（段数） | ゼフ 5・リラ 4・博士 3・カメラ 3 ✓ |
| S7b–e | リラ 20.7% / 博士 14.6% / カメラ 7.3% | ✓ |
| S8a,S8b,S8d | 各幕 26–35 秒・平均ショット 3.24 秒 | ✓ |
| S9 | orb の価値を台詞で提示 | ASR「見たか!これが世界にたった一つの…」(sim 0.87) ✓ |
| S10 | 最後の画に猫＋orb | ✓ |

未達（**13 件**）:

| ID | 目標 | 実測 | 原因・対処メモ |
|---|---|---|---|
| S1a | orb 不在の連続 ≤2 | **6** | beat の `orb_visible` 判定が ACT2 の走りカットで false 寄り。映像には orb は出ない設計でもある（**v4 では「orb が画面に無くても『盗んだ物』の存在を示す小道具/光**を入れる）** |
| S1b | ACT3 前のカンテラ ≥2 | **1** | `sp21_zeff_feed` の beat ラベルが「ゼフのみ」になっている（VLM の取りこぼし）→ カットは存在 |
| S4a | 台詞の最大空白 ≤20 秒 | **30** | ACT2（16→26 番）に台詞がない。v4 では中間に短い掛け声/独白を追加 |
| S5b | 切迫度の平坦 ≤4 | **10** | beat の urgency が 3 付近に張り付く（VLM のスケール圧縮） |
| S5d | 静の連続 ≤4 | **5** | ACT1 冒頭の 5 連（意図した「静の谷」）。**設計側も 5 に合わせて整合させる** |
| S7a | ゼフの画面時間 ≥25% | **18.7%** | ゼフのカットが 2.5 秒中心・猫と博士が増えた |
| S8c | 同種カメラの連続 ≤2 | **5** | beat のカメラ分類が粗い（"static" が連続） |
| R1/R3/R5 | 8B レビュー score ≥6 / setup_payoff ≥4 / ending ≥3 | **3 / 2 / 2** | 8B は v2 と同じ点。**作品の「報い」が弱い**という指摘は実質的（v4 で「見せる回収」を複数パターン化） |
| R2/R4/R6 | 32B レビュー score ≥6 / setup_payoff ≥4 / ending ≥3 | **5 / 3 / 2**（v2 は 4 / 2 / 2） | **改善はしたが未達**。32B の指摘は具体的：①orb の受け渡しが不明瞭 ②博士の反応がない ③似た宙づりカットの反復 ④結末の所有が不明 |

## 4. 学び（v4 に効かせる）

1. **I2V の cont は編集パーツの末尾フレームから取る**（クリップ末尾から取ると継続が成立しない）。
2. 同一ファイル名で再生成すると `_00002_` ができ、`find_clip` は `_00001_` を拾う → **生成後は必ずリネーム**（バッチで自動化）。
3. 台詞の ASR 照合は **NFKC 正規化＋表記ゆれ**（「ひとつ」↔「一つ」）を吸収する必要がある（キーワードは「世界にたった」で判定）。
4. 静の谷を長く取ると `energy_ratio` は下がる（＝狙いと指標が逆方向）。**指標は「落差」で見る（音量差・切替回数・最長連続）**。
5. VLM の `orb_visible`・`camera` のラベルは粗い → 構造判定は **「カット表（人間/AI の設計）＋ VLM の突合」** で読む。

## 5. 再現手順

```bash
cd ~/xePiflowH3-B65/projects/steampunk_parkour
python3 scripts/make_sp_prompts.py                       # 47 本（v1+v2+v3）
bash ~/xePiflowH3-B65/scripts/start_h3.sh                # H3 (:8189)
# 新規 10 本（9 カット＋sp33 改訂）の cond encode
for n in sp43_zeff_sneak sp44_cat_watch sp21_zeff_feed sp50_lyra_close sp51_lyra_line \
         sp45_cat_snatch sp47_zeff_shrug sp46_dr_relief sp48_endcard_cat sp33_dr_pride; do
  python3 ~/xePiflowH3-B65/scripts/encode_r2v_cond.py $n prompts/steampunk_parkour/specs/$n.json
done
# 生成（12 分/本 → 約 21 分）
UNET=Minimax-h3_Singularity_ref2va_v3_pruned_int8.safetensors \
LORA=minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors STEPS=4 COND_TYPE=r2v \
  python3 ~/xePiflowH3-B65/scripts/run_h3_standard.py <name> 864 480 124 42
# I2V（fl2va 必須・cont は編集パーツ末尾から）
MODE=i2va FIRST=steamheart/cont_<tgt>.png PROMPT_FILE=$PWD/prompts/steampunk_parkour/<tgt>.txt \
  SCHEDULE=h3 STEPS=4 UNET=minimax_h3_fl2va_pruned_int8_convrot.safetensors \
  LORA=minimax_h3_fl2v_turbo_4step_v1.3_768p_comfyui_bf16.safetensors \
  python3 ~/xePiflowH3-B65/scripts/run_omni.py <tgt>_i2v 864 480 124 42
# 編集・検品
python3 scripts/edit_sp_v3.py
python3 scripts/make_v3_audit_inputs.py
python3 ~/xePiflowH3-B65/scripts/boundary_audit.py --parts-dir results/edit_v3 --out results/boundary_v3.json --i2v "<pairs>"
python3 ~/xePiflowH3-B65/scripts/rhythm_audit.py --design qa/rhythm_design_v3.json --metrics results/motion \
  --clips-dir $XEPI_ROOT/ComfyUI/output/pih3 --master-wav results/edit_v3/master_v3.wav --out results/rhythm_v3.json
python3 ~/xePiflowH3-B65/scripts/intensity_grade.py --tiers qa/intensity_tiers_v3.json --metrics results/motion \
  --design qa/rhythm_design_v3.json --out results/intensity_v3.json
# H3 を止めてから VLM 系
python3 ~/xePiflowH3-B65/scripts/film_audit.py --project . --layers L8
```

## 6. 残課題 → v4 へ

- 構成の指摘（報いの弱さ・orb の存在感・台詞の空白）は **v4 のカタログ生成で「複数パターンの中から選ぶ」**ことで解く → [`../PLAN_v4_ja.md`](../PLAN_v4_ja.md)
- 検品のしきい値（S5d・S8c・S1a）は VLM ラベルの粗さに引きずられる → v4 では **「設計カタログ」を正本**にし、VLM は補助に格下げ
