# docs/verification — 検証ドキュメント索引（実証フェーズ別）

Intel Arc Pro B65 上で実施した MiniMax H3 の検証ドキュメント。**実証フェーズごとにサブフォルダで管理**する。
フォルダ番号は `workflows/` のフェーズ番号に対応（`02_expressiveness` は workflows の `02_express_s0` / `03_express_s1` / `04_express_s2` を1キャンペーンとして扱う）。

| フォルダ | 対応 `workflows/` | ドキュメント | 内容 / 状態 |
|---|---|---|---|
| `00_base/` | `00_base/` | `PLAN_ja.md`、`VERIFY_MATRIX_ja.md` | セットアップ計画・環境・実測・GUI手順／16ケース検証マトリクス（16/16） |
| `01_long_duration/` | `01_long_duration/` | `DURATION_RESEARCH_ja.md`、`LONG_DURATION_PLAN_ja.md`、`LONG_DURATION_RESULTS_ja.md` | 尺の上限調査・長尺（15s）・I2V継続（25.4s / 30.5s） |
| `02_expressiveness/` | `02_express_s0_prompt_matrix/`、`03_express_s1/`、`04_express_s2/` | `EXPRESSIVENESS_PLAN_ja.md`、`EXPRESSIVENESS_RESEARCH_ja.md`、`EXPRESSIVENESS_RESULTS_ja.md`、`LORA_MATRIX_ja.md` | 表現の幅 Stage 0–2（95/95）／LoRA 別検証マトリクス |
| `05_anime_acting/` | `05_anime_acting/` | `ANIME_ACTING_PLAN_ja.md`、`ANIME_ACTING_RESULTS_ja.md` | アニメ演技 Phase 0–2 完了（98/98）。Phase 3–5 は保留 |
| `06_multi_character/` | `06_multi_character/` | `MULTI_CHARACTER_PLAN_ja.md`、`MULTI_CHARACTER_RESULTS_ja.md` | 複数人シーン Phase 0–5 完了（78/78） |
| `07_3min_silent_film/` | `07_3min_silent_film/` | `H3_VAE_GRID_NOTE_ja.md`、`INSPECTION_METHOD_ja.md`、`MULTILAYER_INSPECTION_ja.md` | 3分映画プロジェクト由来の知見（16px格子・検品方法・多層検品） |
| `08_thirdparty_ext/` | `08_thirdparty_ext/` | `THIRD_PARTY_EXT_PLAN_ja.md`、`THIRD_PARTY_EXT_RESULTS_ja.md`、`FAST_MOTION_PLAN_ja.md`、`FAST_MOTION_RESULTS_ja.md` | 第三者拡張（X等で話題）の検証。A0（2026-12-29）: 採用 Character Swap v1.1・LMS r64、Singularity V3 は style 系・高速動きとも高評価（§9.6 判定修正）、upscaler は 1296×720 で成功。A1（同日深夜・自走）: EverWorld-Omni-1.0 は E0-E2/E5 合格・E3 条件付き・E4 LoRA 不合格・E6 未実施（results §9/§10）。**A2 fast-motion（12-30 未明・自走）完了**: Singularity V3 45 シナリオで pass 36/conditional 9/fail 0、WF 8本追加。V1〜V6 は未着手 |
| `09_fast_motion_short/` | `09_fast_motion_short/`（12本） | `FAST_MOTION_SHORT_PLAN_ja.md`、`FAST_MOTION_SHORT_RESULTS_ja.md` | **高速モーション短編の検証素材（カタログ型・作品は固めない）** 計画（rev2）。背景実写＋人物アニメ、世界観3（背景10）・キャラ6・混在方式3・動き6・カメラ6（急激な寄り含む）・起承転結3型×4ビート・キャラ×世界6＝**36検証クリップ**＋I2V継続3。**完了（2026-12-30・自走）**: 39/39 success・rubric 36/36 pass、`style_separation`=5・急寄り2種 pass・I2V継続 PSNR 28–29dB（ハードカット 7–11dB）、**WF 代表12本**（`09_fast_motion_short/h3_pk_*.json`）。詳細は RESULTS。**本編はキャラ・舞台をゼロベース刷新（10 RESULTS §14）** |
| `10_shot_direction/` | `10_shot_direction/`（6本） | `SHOT_DIRECTION_PLAN_ja.md`、`SHOT_DIRECTION_RESULTS_ja.md` | **演出深度の高いカットのバリエーション**（09 の `pk_cont_sb1_c3`/`c4` 級を別の型で）。R 出現＋反応6・I insert＋視線6・F 前景レイヤー6・C I2V継続3×2＝**24 カット**。**完了（2026-12-30・自走）**: 24/24 success、**参照級 3 本**（r1/r5/r6, depth 6）＋参照−1 3 本、連続性 28.7–31.2dB、**WF 6 本**。VLM ペア比較は位置バイアスで使用不可（参照アンカー自身 6/5 点で絶対スケールも圧縮）→ 詳細 RESULTS §3。**本編方針: キャラ・舞台はゼロベース刷新（検証デザインは使わない／作り方のみ継承）= RESULTS §14** |

## 追加・変更のルール

1. **フォルダ**: `workflows/` のフェーズフォルダと同じ番号・同じ名前で作る（例: `09_<phase>/`）。対応する workflows フォルダが無い場合は、作る前に `workflows/README.md` の分類表を更新する。
2. **ファイル名**: 既存の命名を維持する（`<PHASE>_PLAN_ja.md` / `_RESULTS_ja.md` / `_RESEARCH_ja.md` / `_NOTE_ja.md` / `_MATRIX_ja.md`、`00_base/` は `PLAN_ja.md`・`VERIFY_MATRIX_ja.md`）。結果の追記は既存ファイルへ行い、ファイル名は変更しない。
3. **参照**: 他ドキュメントからは `docs/verification/<folder>/<file>` の形で参照する（同一フォルダ内はファイル名のみ可）。
4. **索引**: フォルダ・ファイルを追加したら、この README の表と `docs/README.md`・ルート `README.md` のドキュメント一覧を更新する。

## 関連

- ワークフロー側の分類: [`../../workflows/README.md`](../../workflows/README.md)
- スクリプト一覧: [`../../scripts/README.md`](../../scripts/README.md)
- マシン全体の運用メモ: `/home/kage/ComfyUI/RUNBOOK.md`
