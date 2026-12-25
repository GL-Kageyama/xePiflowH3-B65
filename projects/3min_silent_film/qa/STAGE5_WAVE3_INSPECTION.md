# Stage 5 Wave 3 検品サマリー（2026-12-25）

対象: Wave 3 = S9-C1, S9-C2, S9-C3 (209f), S10-C1, S10-C2, S10-C3, S11-C1, S11-C2, S12-C2 の9カット
生成: R2V（Ref2VA + Turbo4step + 独立素材参照、`workflows/07_3min_silent_film/s5_wave3*/api/`）、`prompts/cuts_s5*/`
**確定（2026-12-26 人間承認済み）**: 下記9本を `$XEPI_ROOT/verify_film/stages/05_wave3/approved/` に保存
（`S9-C1_8001_s5s01.mp4` / `S9-C2_10002_s5s03.mp4` / `S9-C3_8003_s5v3s01.mp4` / `S10-C1_9004_s5s02.mp4` /
`S10-C2_8005_s5v2s01.mp4` / `S10-C3_8006_s5s01.mp4` / `S11-C1_8007_s5v3s01.mp4` / `S11-C2_8008_s5v2s01.mp4` /
`S12-C2_8009_s5s01.mp4`）。`results/stage5_wave3_final_selection.json` に承認記録、`results/cut_status.json` に
`stage5_wave3` セクション追加、レポート `results/stage5_wave3_stage_report.json` / `verify_film/stages/05_wave3/stage_report.json`。
シートは `05_wave3/sheets/`（18枚）。

## 0. 人間ゲート結果と最終選好

- **人間ゲート（2026-12-26）**: 8カット（S9-C1/S9-C2/S9-C3/S10-C1/S10-C2/S10-C3/S11-C2/S12-C2）は提案どおりOK。
  **S11-C1 のみ採用を `S11-C1__s5v3s02` → `S11-C1__s5v3s01` に差し替え**（ユーザー指定）。
  差し替え候補の32B単一フレーム再確認（2問・221.8秒、`results/stage5_wave3_v3_arbitration_32b_frames_s11c1s01.json`）:
  f2 no（開始時はクジラが大きい・翼が未折りたたみ）/ **f4 yes**（手を上げ・少年の手を半分下ろし・翼を畳み・遠いクジラ）—
  s5v3s02 と同じ「後半フレームで成立」パターン。s5v3s01 は Tier0 OK・mech フラグなし・ref_replica ok（0.0）・ArtiMuse 47.19

| Cut | 候補 | Loop | seed | 32B単一フレーム | ArtiMuse | ref_replica | mech |
|---|---|---|---:|---|---:|---|---|
| S9-C1 | `S9-C1__s5s01` | Loop1 | 8001 | yes | 51.07 | ok | なし |
| S9-C2 | `S9-C2__s5s03` | Loop1 | 10002 | yes（後半フレーム） | 48.13 | ok | なし |
| S9-C3 | `S9-C3__s5v3s01` | **Loop3** | 8003 | yes / yes | 51.75 | ok | なし |
| S10-C1 | `S10-C1__s5s02` | Loop1 | 9004 | yes | 46.67 | ok | なし |
| S10-C2 | `S10-C2__s5v2s01` | **Loop2** | 8005 | yes / yes | 51.39 | ok | なし |
| S10-C3 | `S10-C3__s5s01` | Loop1 | 8006 | yes / yes | 42.31 | ok | なし |
| S11-C1 | **`S11-C1__s5v3s01`**（人間ゲート差し替え） | **Loop3** | 8007 | yes（後半フレーム） | 47.19 | ok | なし |
| S11-C2 | `S11-C2__s5v2s01` | **Loop2** | 8008 | yes（後半フレーム） | 44.20 | ok | なし |
| S12-C2 | `S12-C2__s5s01` | Loop1 | 8009 | yes（後半フレーム） | 51.59 | ok | `identity_low:clip:dragon:0.55`（軽微） |

- 集約: `results/stage5_wave3_final_selection.json`（承認済み）、`results/stage5_wave3_stage_report.json`
- 差し替え時のシート再生成用選好: `results/stage5_wave3_v3_selection_final.json`（S11-C1 を s5v3s01 に差し替え）→ `stage5_wave3_v3/human_review/S11-C1__s5v3s01.jpg` を生成し `stage5_wave3_final/human_review/S11-C1.jpg` / `05_wave3/sheets/S11-C1_human_review.jpg` に反映
- 人間ゲートシート: `$XEPI_ROOT/verify_film/stages/stage5_wave3_final/human_review/<Cut>.jpg`（9枚。S11-C1 は人間ゲート差し替え後の `s5v3s01` シートに更新済み、`05_wave3/sheets/S11-C1_human_review.jpg` も同内容）
- 比較シート: `.../stage5_wave3_final/compare/<Cut>_candidates.jpg`（9枚、採用Loopの比較シート）
- 最終選好は **Loop1（5カット）+ Loop2（2カット: S10-C2/S11-C2）+ Loop3（2カット: S9-C3/S11-C1）** の混成
- 32B検証: 直接 yes 5問（S9-C1/S9-C3×2/S10-C1/S10-C2×2/S10-C3×2）と後半フレーム yes 4件
  （S9-C2/S11-C1/S11-C2/S12-C2）。全候補で ref_replica フラグなし、生成ファイルは0バイトなし

## 1. Loop 1（9カット×3シード = 27候補、stage5_wave3）

- 生成: 27/27 success（`results/stage5_wave3_generate_results.jsonl`）
- Tier0: **27/27 OK** / mech: **27/27（フラグなし）** / ref_replica: **0/27**
- 8B 1問1答 6f×27本（4,587.6秒）`results/stage5_wave3_frame_vlm_8b.json`、ArtiMuse参考 `results/stage5_wave3_artimuse.json`
- ランキング: `results/stage5_wave3_selection.json`、`qa/STAGE5_WAVE3_CANDIDATES.md`、`qa/STAGE5_WAVE3_MULTILAYER.md`
- **32B単一原寸フレーム仲裁（10問・969.7秒）: 4/10 yes** `results/stage5_wave3_arbitration_32b_frames.json`
  - no: S9-C2 (f2), S9-C3 (f2), S10-C2 (f1), S11-C1 (f2), S11-C2 (f2), S12-C2 (f2)
- **後半フレーム再確認（4問・394.9秒）** `results/stage5_wave3_arbitration_32b_frames_late.json`
  - S9-C2 f4 **yes** / S12-C2 f4 **yes** → 時間経過で成立（採用）
  - S10-C2 f3 no / S11-C1 f4 no → 未解決
- → **Loop2 対象: S9-C3（クジラが大きい）、S10-C2（クジラの胴体が映る）、S11-C1（pos・翼）、S11-C2（クジラが鮮明・光の粒なし）** の4カット

## 2. Loop 2（4カット×3シード = 12候補、stage5_wave3_v2）

- プロンプト: `prompts/cuts_s5_v2/`（`scripts/build_stage5_wave3_v2.py`）、cond `s5w3v2_*`
- 生成: 12/12 success（`results/stage5_wave3_v2_generate_results.jsonl`）
- Tier0: 12/12 OK / mech: 12/12 フラグなし / ref_replica: 0/12
- 8B 6f×12本（2,163.7秒）、ArtiMuse参考、ランキング `qa/STAGE5_WAVE3_V2_CANDIDATES.md`
- **32B単一フレーム 7問（708.3秒）** `results/stage5_wave3_v2_arbitration_32b_frames.json`
  - **S10-C2 s5v2s01: f2 yes / f4 yes** — 修正成功（両手を振る＋クジラ非表示）→ **採用**
  - **S11-C2 s5v2s01: f2 no（クジラが鮮明）/ f4 yes（淡い虹色の光＋光の粒が落下）** — 粒子は出現、後半で成立 → **採用**
  - S9-C3 s5v2s03: no（クジラが大きく近いまま）— 未解決
  - S11-C1 s5v2s01: f2 no（クジラが大きい）/ f4 no（手のポーズ・翼が折りたたまれていない）— 未解決
- → **Loop3 対象: S9-C3, S11-C1**（2カット）

## 3. Loop 3（2カット×3シード = 6候補、stage5_wave3_v3）

- 変更点（`scripts/build_stage5_wave3_v3.py`、`prompts/cuts_s5_v3/`、cond `s5w3v3_*`）:
  - 遠景クジラの2カットでは **`whale_main` 参照を外す**（大きなクジラの参照がスケールを引っ張ると判断）
  - 参照リストから抜いた分を `<Picture N>` の再採番でプロンプトに反映（S9-C3: 6→5枚、S11-C1: 7→6枚）
  - 「TINY / far, far away」「クジラを大きく近くに描かない」を明示、S11-C1は手・翼のポーズを再記述
  - 参照ポリシーに反する複製は出ていない（ref_replica 0/6）
- 生成: 6/6 success（S11-C1 ×3: 358/317/183秒、S9-C3 ×3: 384/367/358秒）
- Tier0 6/6 OK / mech 6/6 フラグなし / ref_replica 0/6
- 8B 6f×6本（1,087.5秒）、ArtiMuse参考、ランキング `qa/STAGE5_WAVE3_V3_CANDIDATES.md`
- **32B単一フレーム 4問（481.9秒）** `results/stage5_wave3_v3_arbitration_32b_frames.json`
  - **S9-C3 s5v3s01: f2 yes / f4 yes**（淡い虹色のクジラが雲の彼方に小さく、丘の2人とドラゴンは小さく下に）— **修正成功**
  - **S11-C1 s5v3s02: f2 no（開始時は手を胸の前で合わせている）/ f4 yes**（少女は手を上げ、少年は手を半分下ろし、ドラゴンは翼を畳み、クジラは小さく遠い）— **後半フレームで成立**
- S9-C3 の選好は s5v3s01（ArtiMuse 51.75、Loop2 44.8→47.1→51.8）、S11-C1 は当初 s5v3s02（47.47）を提案 →
  人間ゲートで **s5v3s01 に差し替え**（追加32B: f2 no / f4 yes、ArtiMuse 47.19）。最終選好は s5v3s01

## 4. 既知の注意・運用メモ

- **8B `script_fidelity` は1フレーム設問**のためフル尺では低く出やすい（Stage 2〜4と同じ）。Loop1の S9-C3/S11-C1 は 8B script 0/6 だが、32B単一フレームで「クジラが小さい」が no と判定され、Loop2/Loop3 で修正した
- **参照画像のスケール影響**: `whale_main`（大きく跳ねるクジラの参照）は「小さく遠いクジラ」を求めるカットではサイズを引っ張る。遠景クジラのカットでは外すと再現が改善（S9-C3/S11-C1）
- **32Bは単一原寸フレームのみ**有効（モンタージュはタイル#1しか見ない）。時間経過で成立するビート（S9-C2/S11-C1/S11-C2/S12-C2）は**後半フレーム再確認**で判定
- **マシン再起動・クラッシュ（2026-12-25）**: 14:09 と 16:39 にカーネルクラッシュ（`/var/crash/202612251408`, `202612251638` に vmcore 保存、16:38は `kdump` 起動）。いずれも H3 生成中で、HDDが未マウントになり0バイトmp4が残った（削除して再生成）。**209fの S9-C3 は1候補ごとに H3 を再起動**して生成し、3/3 完走した。再発時は `mountpoint -q` 確認→`udisksctl mount -b /dev/sdb`→0バイトmp4削除→`*_generate_results.jsonl` のNUL除去→再生成
- S12-C2 `s5s01` は mech の軽微フラグ `identity_low:clip:dragon:0.55` が1件。8Bは script_fidelity のみ、32B後半フレーム yes、ArtiMuse 51.59（Loop1最高）。人間ゲートでドラゴンを確認
- S10-C2/ S11-C2 の Loop2 は 8B の nonref 数が減った（S10-C2: クジラ指摘が消え f5 は script yes）。S11-C2 は Loop2 で「光の粒」が出現し f4 で 32B yes

## 5. 成果物

- 選好・検品: `results/stage5_wave3_final_selection.json`、`results/stage5_wave3_{selection,metrics,mech_checks,ref_replica,frame_vlm_8b,artimuse,multilayer,arbitration_32b_frames,arbitration_32b_frames_late}.json`、`results/stage5_wave3_v2_*`、`results/stage5_wave3_v3_*`
- QA: `qa/STAGE5_WAVE3_CANDIDATES.md`、`qa/STAGE5_WAVE3_V2_CANDIDATES.md`、`qa/STAGE5_WAVE3_V3_CANDIDATES.md`、`qa/STAGE5_WAVE3_MULTILAYER.md`（Loop1）、`qa/STAGE5_WAVE3_INSPECTION.md`（本ファイル）
- 生成・スクリプト: `scripts/build_stage5_wave3.py` / `_v2.py` / `_v3.py`、`scripts/generate_cuts.py`、`scripts/qwen32b_stage5_frames.py`（`--targets main|late|v3`）、`scripts/qwen32b_stage5_v2_frames.py`、`scripts/finalize_stage5_wave3.py`
- 承認後: `scripts/approve_stage5_wave3.py` で `$XEPI_ROOT/verify_film/stages/05_wave3/approved/<Cut>_<seed>_<variant>.mp4` に保存し、`results/cut_status.json`（`stage5_wave3`）・`results/stage5_wave3_stage_report.json` に記録（2026-12-26 実行済み）

