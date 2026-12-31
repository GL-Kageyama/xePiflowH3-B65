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
