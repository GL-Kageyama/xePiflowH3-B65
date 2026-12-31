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
| P4 | 実行中 | 残り 15 本を生成（1 本あたり 122〜127 秒、初回ロード込み 250〜340 秒）→ 全 20 本を eval → VLM → ASR → grade |
| P5 | 未 | QA（strips / VLM / ASR / 世界観チェック） |
| P6 | 未 | 編集（75 秒版） |
| P7 | 未 | 記録・commit |

## 使用コマンド（実測メモ）

- 生成: `UNET=Minimax-h3_Singularity_ref2va_v3_pruned_int8.safetensors LORA=minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors STEPS=4 COND_TYPE=r2v COND_NAME=<name> python3 scripts/run_h3_standard.py <out> 864 480 124 <seed>`
  - ※ `UNET=Singularity` の短縮名はこのスクリプトでは通らない（フルファイル名が必要）
- 観測: `scripts/eval_sp.py`（strips＋指標）→ H3 停止 → `scripts/vlm_sp.py`（Qwen3-VL 採点）／`scripts/asr_sp.py`（whisper 台詞）

## 観測ログ

（テイクごとに追記）
