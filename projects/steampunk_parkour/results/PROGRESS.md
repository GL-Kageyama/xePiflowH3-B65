# 進捗（PROGRESS） — STEAM HEART

実行日: 2027-01-01（自律実行）
計画: [`../PLAN_ja.md`](../PLAN_ja.md) ／ 台本: [`../screenplay/README.md`](../screenplay/README.md) ／ 絵コンテ: [`../storyboard/README.md`](../storyboard/README.md)

## フェーズ状況

| 段 | 状態 | 内容・結果 |
|---|---|---|
| **P0** | **完了** | `assets/` 22 枚（キャラ 9：full/face、環境 7、W3 パネル 6）＋KV。VLM 検査で全 9 キャラ clean（文字なし・単一パネル）、環境詳細は railing に W3 見出しが写ったため上限を詰めて再切り出し → clean 確認。`input/steamheart/` へコピー済み |
| **P1** | **完了** | `scripts/make_sp_prompts.py` → **25 本**（本編 20＋チェイス 3＋比較/代替 5）。`prompts/steampunk_parkour/*.txt`（25）＋`specs/*.json`（25）＋`sp_manifest.json`。演出要素 D1〜D6・カメラ・台詞を英語プロンプトに組み込み |
| **P2** | **完了** | cond encode **25/25**（`$XEPI_ROOT/cond_r2v/sp*.pt`）。初回 243 秒（TE ロード込み）＋以降 8〜10 秒/本。設計バグ 2 件を修正：`prompt_file` の相対パス（`projects/steampunk_parkour/...`）／参照 `ref_steamheart`→`ref_heart_full` |
| **P3** | 実行中 | パイロット 7 本（`sp02_dr_angry`・`sp01_j1`・`sp17_candela`・`sp30_chase_2shot`・`sp09_gapjump`・`sp02_dr_angry_static`・`sp09_gapjump_static`）。1 本目 sp02 = 340 秒（DiT ロード込み） |
| P4 | 未 | 残りカット生成＋観測ループ |
| P5 | 未 | QA（strips / VLM / ASR / 世界観チェック） |
| P6 | 未 | 編集（75 秒版） |
| P7 | 未 | 記録・commit |

## 使用コマンド（実測メモ）

- 生成: `UNET=Minimax-h3_Singularity_ref2va_v3_pruned_int8.safetensors LORA=minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors STEPS=4 COND_TYPE=r2v COND_NAME=<name> python3 scripts/run_h3_standard.py <out> 864 480 124 <seed>`
  - ※ `UNET=Singularity` の短縮名はこのスクリプトでは通らない（フルファイル名が必要）
- 観測: `scripts/eval_sp.py`（strips＋指標）→ H3 停止 → `scripts/vlm_sp.py`（Qwen3-VL 採点）／`scripts/asr_sp.py`（whisper 台詞）

## 観測ログ

（テイクごとに追記）
