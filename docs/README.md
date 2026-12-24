# Documentation index

このリポジトリのドキュメントは、**B65 フォークの検証成果**と**上流 B60 由来の参考資料**に分けています。

## B65 verification（このフォークの成果）

`docs/verification/` — Intel Arc Pro B65 上で実施した検証の計画・結果・マトリクス（日本語）

- `PLAN_ja.md` — B65 セットアップ計画・環境・実測・GUI 手順
- `VERIFY_MATRIX_ja.md` — 16 ケース検証マトリクス（16/16 success）
- `DURATION_RESEARCH_ja.md` — 15 秒上限の調査と 17k+5 フレームグリッド
- `LONG_DURATION_PLAN_ja.md` / `LONG_DURATION_RESULTS_ja.md` — 長尺（15秒）・I2V 継続（25.4秒 / 30.5秒）検証
- `EXPRESSIVENESS_PLAN_ja.md` / `EXPRESSIVENESS_RESEARCH_ja.md` / `EXPRESSIVENESS_RESULTS_ja.md` — 表現の幅 Stage 0–2（95/95 success）
- `LORA_MATRIX_ja.md` — LoRA 別検証マトリクス
- `ANIME_ACTING_PLAN_ja.md` / `ANIME_ACTING_RESULTS_ja.md` — アニメ演技検証（Phase 0–2 98/98 成功、Phase 3–5 は保留）
- `MULTI_CHARACTER_PLAN_ja.md` / `MULTI_CHARACTER_RESULTS_ja.md` — 複数人シーン検証（Phase 0–5 78/78 成功）

## Upstream B60（上流由来の参考資料）

- `UPSTREAM_B60.md` — 上流 `shi3z/xePiflowH3`（Arc Pro B60 向け）のベースライン・最適化・B60 実測値・再現手順の要約。**B65 の実測値ではない**。
- `docs/` 直下の `PARETO_1214.md`、`DEPTH_1214.md`、`GPU_RESETS.md`、`RECORDS.md`、`ATTN_ISA_1210.md` など、および profiler 出力（`.txt` / `.jsonl` / `.json`）は上流 B60 由来の最適化・調査資産です。
- `samples/` の B60 比較動画、`bench/`・`xfa/`・`custom_nodes/` の最適化コードも上流 B60 由来です。

## その他の案内

- `docs/OBSERVATION_MODELS_ja.md` — **観測モデル台帳**（このマシンに導入済みのVLM・美学評価・埋め込み・検出器、および32B 4bit候補）
- `docs/VLM_MODEL_VERIFICATION.md` — VLMモデル検証（Qwen3-VL 4B/8B/32B、ArtiMuse-8B、2層の検品層）
- `docs/verification/MULTILAYER_INSPECTION_ja.md` — 多層検品（13.2〜13.5）の実装・実測メモ
- `docs/verification/INSPECTION_METHOD_ja.md` — **検品方法の標準手順**（L0脚本コンテキスト〜L5人間ゲート、矛盾・仲裁ルール、ネガティブプロンプトの扱い）
- `docs/assets/` — ドキュメント用画像（`pih3_gpu_comparison.png`、上流 B60 比較図）
- ワークフローの分類・管理方針: [`../workflows/README.md`](../workflows/README.md)
- スクリプト一覧: [`../scripts/README.md`](../scripts/README.md)
- マシン全体の運用メモ: `/home/kage/ComfyUI/RUNBOOK.md`
