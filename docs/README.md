# Documentation index

このリポジトリのドキュメントは、**B65 フォークの成果**と**上流 B60 由来の参考資料**に分けています。

## 構成（フォルダ）

| フォルダ | 内容 |
|---|---|
| [`verification/`](verification/) | B65 の検証（計画・結果・マトリクス）。**実証フェーズ別のサブフォルダ**（番号は `workflows/` に対応）。索引: [`verification/README.md`](verification/README.md) |
| [`b65/`](b65/) | B65 フォーク独自のドキュメント（観測モデル台帳・VLM 検証） |
| [`upstream_b60/`](upstream_b60/) | 上流 `shi3z/xePiflowH3`（Arc Pro B60）由来の参考資料（来歴保存・読み取り専用扱い） |
| [`assets/`](assets/) | ドキュメント用画像（`pih3_gpu_comparison.png`） |

## B65 verification（`verification/`）

Intel Arc Pro B65 上で実施した検証の計画・結果・マトリクス（日本語）。索引: [`verification/README.md`](verification/README.md)

- `verification/00_base/` — `PLAN_ja.md`（セットアップ計画・環境・実測・GUI 手順）、`VERIFY_MATRIX_ja.md`（16 ケース検証マトリクス 16/16 success）
- `verification/01_long_duration/` — `DURATION_RESEARCH_ja.md`（15 秒上限の調査と 17k+5 フレームグリッド）、`LONG_DURATION_PLAN_ja.md` / `LONG_DURATION_RESULTS_ja.md`（長尺・I2V 継続 25.4秒 / 30.5秒）
- `verification/02_expressiveness/` — `EXPRESSIVENESS_PLAN_ja.md` / `EXPRESSIVENESS_RESEARCH_ja.md` / `EXPRESSIVENESS_RESULTS_ja.md`（表現の幅 Stage 0–2、95/95 success）、`LORA_MATRIX_ja.md`（LoRA 別検証マトリクス）※workflows 02〜04 に対応
- `verification/05_anime_acting/` — `ANIME_ACTING_PLAN_ja.md` / `ANIME_ACTING_RESULTS_ja.md`（Phase 0–2 98/98 成功、Phase 3–5 は保留）
- `verification/06_multi_character/` — `MULTI_CHARACTER_PLAN_ja.md` / `MULTI_CHARACTER_RESULTS_ja.md`（Phase 0–5 78/78 成功）
- `verification/07_3min_silent_film/` — `H3_VAE_GRID_NOTE_ja.md`（16px 格子の知見）、`INSPECTION_METHOD_ja.md`（検品方法の標準手順・L0〜L5）、`MULTILAYER_INSPECTION_ja.md`（多層検品 13.2〜13.5）
- `verification/08_thirdparty_ext/` — `THIRD_PARTY_EXT_PLAN_ja.md`、`THIRD_PARTY_EXT_RESULTS_ja.md`（第三者拡張の検証。A0 完了 2026-12-29）、`FAST_MOTION_PLAN_ja.md` / `FAST_MOTION_RESULTS_ja.md`（A2 高速モーション 45 シナリオ 2026-12-30 完了）
- `verification/09_fast_motion_short/` — `FAST_MOTION_SHORT_PLAN_ja.md` / `FAST_MOTION_SHORT_RESULTS_ja.md`（高速モーション短編の検証素材カタログ: 世界観3・キャラ6・混在3方式・動き6・カメラ6・起承転結3型＝36クリップ＋I2V継続3。**完了 2026-12-30・自走**、rubric 全 pass、WF 12本。**本編はキャラ・舞台をゼロベース刷新**）
- `verification/10_shot_direction/` — `SHOT_DIRECTION_PLAN_ja.md` / `SHOT_DIRECTION_RESULTS_ja.md`（演出深度の高いカット 24 本: 2段カメラ＋出現/反応/insert/前景。**完了 2026-12-30・自走**、参照級 3 本＋参照−1 3 本、連続性 28.7–31.2dB、WF 6 本。**§14 本編への引き継ぎ: キャラ・舞台は完全ゼロベース刷新／引き継ぐのは作り方のみ**）

## B65 独自ドキュメント（`b65/`）

- [`b65/OBSERVATION_MODELS_ja.md`](b65/OBSERVATION_MODELS_ja.md) — **観測モデル台帳**（このマシンに導入済みの VLM・美学評価・埋め込み・検出器、および 32B 4bit 候補）
- [`b65/VLM_MODEL_VERIFICATION.md`](b65/VLM_MODEL_VERIFICATION.md) — VLM モデル検証（Qwen3-VL 4B/8B/32B、ArtiMuse-8B、2 層の検品層）

## Upstream B60（`upstream_b60/`、上流由来の参考資料）

- [`upstream_b60/UPSTREAM_B60.md`](upstream_b60/UPSTREAM_B60.md) — 上流 `shi3z/xePiflowH3`（Arc Pro B60 向け）のベースライン・最適化・B60 実測値・再現手順の要約。**B65 の実測値ではない**。
- `upstream_b60/` の各ファイル（15 md ＋ profiler 出力 27 = 計43ファイル）: `PARETO_1214.md`、`DEPTH_1214.md`、`GPU_RESETS.md`、`RECORDS.md`、`ATTN_ISA_1210.md` などの最適化・調査メモと、`.txt` / `.jsonl` / `.json` の計測出力。**上流 B60 由来の来歴保存**であり、B65 の検証結果ではない。
- `samples/` の B60 比較動画、`bench/`・`xfa/`・`custom_nodes/` の最適化コードも上流 B60 由来です。

## その他の案内

- ワークフローの分類・管理方針: [`../workflows/README.md`](../workflows/README.md)
- スクリプト一覧: [`../scripts/README.md`](../scripts/README.md)
- マシン全体の運用メモ: `/home/kage/ComfyUI/RUNBOOK.md`
