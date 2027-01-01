# 進捗（PROGRESS） — STEAM HEART

実行日: 2027-01-01（自律実行）
計画: [`../PLAN_ja.md`](../PLAN_ja.md) ／ 台本: [`../screenplay/README.md`](../screenplay/README.md) ／ 絵コンテ: [`../storyboard/README.md`](../storyboard/README.md)

## フェーズ状況

| 段 | 状態 | 内容・結果 |
|---|---|---|
| **P0** | **完了** | `assets/` 22 枚（キャラ 9：full/face、環境 7、W3 パネル 6）＋KV。VLM 検査で全 9 キャラ clean（文字なし・単一パネル）、環境詳細は railing に W3 見出しが写ったため上限を詰めて再切り出し → clean 確認。`input/steamheart/` へコピー済み |
| **P1** | **完了** | `scripts/make_sp_prompts.py` → **25 本**（本編 20＋チェイス 3＋比較/代替 5）。`prompts/steampunk_parkour/*.txt`（25）＋`specs/*.json`（25）＋`sp_manifest.json`。演出要素 D1〜D6・カメラ・台詞を英語プロンプトに組み込み |
| **P2** | **完了** | cond encode **25/25**（`$XEPI_ROOT/cond_r2v/sp*.pt`）。初回 243 秒（TE ロード込み）＋以降 8〜10 秒/本。設計バグ 2 件を修正：`prompt_file` の相対パス（`projects/steampunk_parkour/...`）／参照 `ref_steamheart`→`ref_heart_full` |
| **P3** | **完了（分岐 A）** | パイロット 7 本すべて PASS（VLM: S=1 / B=1 / A=5/5、appeal 4〜5）。**R1 絵柄OK**（style_integrity 4–5・blended なし）／**R2 台詞**：whisper-small が日本語として認識（sp02 =「…わしの…かえせ!」sim 0.42、静止版 0.28）→ **台詞ありで続行**（人間の聴取確認は残る）／**R5 急寄り**：push-in 版・静止版とも PASS → 設計どおり push-in 採用／**R6 2人＋飛行**（sp30）**: `who/action/place` OK・appeal 4 → **採用**／**R7 パルクール×2段カメラ**（sp09）: PASS → **2段版を採用**（静止版も保存） |
| **P4** | **完了** | 残り 15 本生成（117〜126 s/本）→ **20/20 PASS**（1 本もリトライ不要・代替未使用）。生成合計 22 本（比較版 2 含む）2964 s・mean 134 s |
| **P5** | **完了** | `eval_sp.py`（strips 20＋指標）→ H3 停止 → `vlm_sp.py`（Qwen3-VL-8B・20 本）→ `asr_sp.py`（whisper-small・4 本）→ `grade_sp.py`。**全 20 カット pass**（S=1/B=1、A 3–5/5、appeal 4–5）。`qa/SP_QA.md`・`qa/SP_contact_sheet.png` 生成 |
| **P6** | **完了** | `edit_sp.py` で EDL 21 カットを ffmpeg 組版 → **`results/steamheart_75s_v1.mp4`（75.04 s・864×480・24fps・h264+aac・24.9MB）**。タイトル「STEAM HEART」を 0.5〜3.8 秒に重ね（VLM で表示確認） |
| **P8** | **完了（2027-01-01 追加）** | **高速モーション検品**：汎用ツール `scripts/motion_{audit,vlm,calibrate,grade,compare}.py` を整備（手順書 `docs/tools/MOTION_AUDIT_ja.md`）。既知データ（合格 15・破綻 1）で校正 → 激しい動き 12 本を検品＝**PASS 9 / CHECK 3 / NG 0**。`sp07_slide` は T2 で PASS → 採用、`sp10_wallkick_foot` は T2・T3（プロンプト修正）も CHECK → T1 維持、`sp12_drop` は T2 も CHECK（VLM pass）→ T1 維持。`adopted.json` を `edit_sp.py` が参照し本編を再出力（75.04 秒） |
| **P7** | **完了** | `results/RESULTS_ja.md`・`results/NEEDS_REVIEW.md`・`qa/SP_QA.md`・`qa/SP_contact_sheet.png` を追加し commit/push。**総時間 約 1 時間 25 分**（05:40→07:05） |

## 使用コマンド（実測メモ）

- 生成: `UNET=Minimax-h3_Singularity_ref2va_v3_pruned_int8.safetensors LORA=minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors STEPS=4 COND_TYPE=r2v COND_NAME=<name> python3 scripts/run_h3_standard.py <out> 864 480 124 <seed>`
  - ※ `UNET=Singularity` の短縮名はこのスクリプトでは通らない（フルファイル名が必要）
- 観測: `scripts/eval_sp.py`（strips＋指標）→ H3 停止 → `scripts/vlm_sp.py`（Qwen3-VL 採点）／`scripts/asr_sp.py`（whisper 台詞）

## 観測ログ

| 段 | 対象 | 結果 |
|---|---|---|
| P3 | パイロット 7 本（`sp02_dr_angry` / `sp01_j1` / `sp17_candela` / `sp30_chase_2shot` / `sp09_gapjump` / `sp02_dr_angry_static` / `sp09_gapjump_static`） | 7/7 pass（T1 のみ・リトライ 0） |
| P4 | 残り 15 本（`sp03`〜`sp16_orb_roll`） | 15/15 pass（T1 のみ・リトライ 0） |
| P5 | 全 20 本の VLM＋ASR | 20/20 pass・ASR 4 本（sim 0.41〜1.00） |

※ 観測ループ（PLAN §6）の T2〜T5 は**一度も発動せず**（初回テイクで全カット PASS）。
※ AI 側の画像目視は本セッションで画像表示が不安定だったため、**主判定は VLM＋客観指標**、目視は人間にお願いする（`NEEDS_REVIEW.md`）。

---

## v2 進捗（2027-01-01・PLAN_v2_ja.md）

**状態：完遂**（11:30 に PC 誤シャットダウンから再開 → 12:20 完了）

| 段 | 状態 | 内容 |
|---|---|---|
| P0 | 完了 | 既存資産確認（cond 26・クリップ 26） |
| P1 | 完了 | v2 新規 13 カットのプロンプト/spec 追加（`make_sp_prompts.py`、計 38 本） |
| P2 | 完了 | 13 本の cond encode（初回 245 秒＋5–11 秒/本） |
| P3 | 完了 | パイロット 3 本（`sp33_dr_pride` / `sp36_lyra_interest` / `sp34_steal`）**3/3 PASS**、ASR「見たかこれがわしの…ステームハートじゃ」 |
| P4 | 完了 | 残り 10 本生成 → eval/audit |
| P5 | 完了 | **I2V 継続 8 本** — 当初 ref2va で PSNR 11–19 dB（不成立）→ **fl2va モデル + fl2v turbo LoRA に変更して 31.8–33.9 dB**。cont は編集後パーツの最終フレームから抽出 |
| P6 | 完了 | VLM（3 軸・モーション）・ASR（`sp22`/`sp33`）・感情検品（35 カット・平均強度 3.83/可読性 4.46） |
| P7 | 完了 | `edit_sp_v2.py`（EDL 33 カット・J/L 5・無音 3・hold 0.6s・ランプ 2・タイトル/エンド）→ **108.5 秒** |
| P8 | 完了 | 検品 6 層：境界 PSNR **平均 15.5・I2V 8 境界 32.2–33.9**、リズム **全項目 PASS**（動静比 3.15・音量差 31.4dB・長さ比 0.58・無音 2・最長静 4・切替 12）、**強度ティア 32/32 PASS** |
| P9 | 完了 | `results/RESULTS_v2_ja.md`、PLAN_v2/README/PROGRESS 更新、commit/push |

**v2 の修正履歴**：ref2va で I2V が効かない → fl2va へ／`sp39` の B ティア超過 → 尺 3.5→4.5 秒（0.6 倍速）／`sp35_lyra_boot` の 3 軸 fix（VLM appeal 2）→ プロンプト書き直し・再生成。

## v3（構成の再構築・2027-01-01）完了

- P0: 全体検品の汎用化（`scripts/audit_common.py`・`scripts/film_audit.py`・`structure_audit.py` を config 駆動へ・`audit_config.json`・`docs/tools/FILM_AUDIT_ja.md`）。v2 回帰で数値再現（cat→candela 正規化）。
- P1: 新規 9 カット＋sp33 台詞改訂のプロンプト（47 本）・cond encode 10 本（初回 248 秒＋8–12 秒/本）。
- P2/P3: 10 本生成（118–167 秒/本）。**ハマり**: `restart_local.sh` 直呼びは Triton 融合カーネルが C コンパイラを要求して失敗 → `start_h3.sh`（`XPU_INT8_FUSED=0`,`RMSROPE=0`）を使う。
- P4: I2V 継続 6 本（fl2va）。**ハマり**: cont はクリップ末尾ではなく**編集パーツの末尾フレーム**から取る／再生成は `_00002_` になるので即リネーム。→ 11 境界 31.2–33.4 dB。
- P5: `edit_sp_v3.py`（38 カット・123.1 秒・J/L 10 箇所・無音 2）。
- P6: L1–L8 検品（境界 16.7 dB・リズム 6/6・強度 37/37・感情 4.10/4.85・構成 targets 19 PASS / 13 FAIL・8B 3 / 32B 5）。
- P7: `results/RESULTS_v3_ja.md`・README 更新。
- 次: **v4（カタログ大量生成→人間が選別）** — [`PLAN_v4_ja.md`](../PLAN_v4_ja.md)

## v4（カタログ大量生成→人間が選別・2027-01-01）完了

- P0: `scripts/make_sp_v4_catalog.py` でカタログ定義（60 本：P1 別演出 18 / P2 長尺 10 / P3 新機軸 8 / **対決 24**）→ `prompts/steampunk_parkour_v4/{*.txt,specs/*.json,catalog_v4.json}`。
- P2: cond encode **60/60 成功**（初回 240 秒＋8–12 秒/本）。
- P3: 生成 **60/60 成功**（ng 0）。124f=118–136 秒、209f=228–256 秒、277f=350–436 秒、294f=387 秒。
  - 事故①: `v4_p2_drop_roll_long`(277f) で GPU `DEVICE_LOST` → バッチ停止・7 分待機・再起動 → 再開して成功。
  - 事故②: **PC クラッシュ**（46 本時点）→ HDD 再マウント・残り 14 本のみ再実行（1 本ごと 15 秒休止・失敗時 768×448 フォールバック）→ 14/14 成功。
- P4: `scripts/v4_audit_vlm.py`（1 カット 1 問・参照 2 枚）で 60 本採点 → **破綻 0・人物一致 平均 4.75・迫力 平均 4.53**、判定 **OK 55 / CHECK 4 / NG 1**（NG 率 1.7%）。
- P5: `scripts/build_v4_catalog.py` → `qa/catalog/index.md` ＋ `{duel,p1,p2,p3}.png`（人間の選別シート）。
- P6: NG 1 本は seed 43 で再生成（T2 も match=2 → プロンプト起因と判断し NG のまま記録）。
- 次: **人間が `qa/catalog/index.md` で採用カットを選ぶ** → EDL 差し替えで v4 本編を編集。

## v5（AI動画でしか実現できない極端な演出・2027-01-02）打ち切り

- 計画: `PLAN_v5_ja.md`（14 シーン × 3 パターン = 42 本・8.7/11.5/12.25 秒・X1〜X10 の語彙・板野サーカス）
- カタログ: `scripts/make_sp_v5_catalog.py` → `prompts/steampunk_parkour_v5/`（42 本の txt/spec・`catalog_v5.json`）
- cond encode: **42/42 成功**（初回 240 秒＋10 秒/本）
- 生成: **36/42 本**（`cs01`〜`cs12` 完了）。途中 2 回の PC クラッシュと 1 回のハング（`cs11_c_slip` 277f → kill して 768×448/seed43 で再試行し成功）を挟み、05:25 に依頼により打ち切り。
- 未実行: `cs13`（対決）・`cs14`（エンド）の 6 本、および検品（`scripts/v5_audit_vlm.py`・`build_v5_catalog.py`）
- 次: **v6（音）** — [`PLAN_v6_ja.md`](../PLAN_v6_ja.md)
