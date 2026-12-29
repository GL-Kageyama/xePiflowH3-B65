# Stage 2 パイロット検品サマリー（2026-12-24）

**確定（2026-12-24 人間承認済み）**: 推奨6候補を `verify_film/stages/02_pilot/approved/` に保存
（`S1-C1_8501_s2s02.mp4` / `S2-C1_7502_s2s01.mp4` / `S3-C2_7503_s2s01.mp4` / `S6-C1_8504_s2s02.mp4` /
`S12-C1_8505_s2s02.mp4` / `S12-C3_7506_s2s01.mp4`）。`results/stage2_pilot_selection.json` に承認記録、
`results/cut_status.json` に `stage2_pilot` セクション追加、旧2026-12-23パイロットは `02_pilot/superseded/dec23_old_pilot/` に退避。
レポート: `results/stage2_pilot_stage_report.json` / `verify_film/stages/02_pilot/stage_report.json`。

対象: 6カット × 3シード = 18候補（`results/stage2_pilot_manifest.json`）
出力: `$XEPI_ROOT/ComfyUI/output/pih3/film_s2pilot/<Cut>_s2s0{1..3}_00001_.mp4`

## 1. 実行した検品層

| 層 | 内容 | 結果 | 出力 |
|---|---|---|---|
| Tier0 | ffprobe / motion / style | **18/18 OK**（864×480 / 24fps / 124f・209f / 尺） | `results/stage2_pilot_metrics.json` |
| L2 mech | CLIP/DINOv2・衣装色・構図・検出器（6f） | 18/18、flags は `composition_low` 3件（S12-C3 s02/s03, S2-C1 s03）のみ | `results/stage2_pilot_mech_checks.json` |
| L1 8B | Qwen3-VL-8B 原寸1問1答 6フレーム×18本（3,057秒） | 18/18、全候補になんらかのフラグ | `results/stage2_pilot_frame_vlm_8b.json` |
| L3 ArtiMuse | 美学スコア（参考・合否に使わない） | 18/18、mean 43.59〜55.89 | `results/stage2_pilot_artimuse.json` |
| ランキング | 8Bフラグ＋矛盾＋mech＋ArtiMuse で提案 | 6カット選好提案 | `results/stage2_pilot_selection.json`, `qa/STAGE2_PILOT_CANDIDATES.md` |
| 比較/人間ゲート | 3候補比較シート6枚、人間ゲートシート6枚 | 生成済み | `$XEPI_ROOT/verify_film/stages/stage2_pilot/{compare,human_review}/` |
| L4 32B | 6候補 × 6フレームシート × 2問（1,243秒） | 12問中 yes 4（下記注意） | `results/stage2_pilot_arbitration_32b_sheets.json` |

## 2. 選好提案（人間承認が必要）

| Cut | 推奨 | ArtiMuse | 実質フラグ（フレーム欠落を除く） |
|---|---|---|---|
| S1-C1 | `s2s02` | 49.82 | whale identity 2/6・outfit:whale・script（青いクジラ／淡い虹色でない、が再発） |
| S2-C1 | `s2s01` | 55.89 | script 1/6・whale identity 1/6（ほぼクリーン） |
| S3-C2 | `s2s01` | 45.70 | identity(girl/boy/whale)・outfit・hand/role/arm・script 多数 |
| S6-C1 | `s2s02` | 51.77 | girl/boy identity・script・whale 各1前後 |
| S12-C1 | `s2s02` | 50.79 | **hand_ownership（大人の手）と role_binding=yes の矛盾**、script 5/6 |
| S12-C3 | `s2s01` | 53.48 | script 1・girl identity 1・outfit:boy 1（hand/role/dup/arm は 6/6 クリーン） |

## 3. 本生成検品方法の知見（重要）

1. **フレーム単位アーティファクト**: 8Bのフラグの多くは「そのフレームに要素が写っていない」ことによるもの
   （例: S3-C2 は 23 フラグ中 19 が欠落起因、S12-C3 s2s01 は 4 フラグ中 3 が欠落起因）。
   → 各フレームの可視要素を先に判定し、写っている要素だけ identity/outfit/hand/role/arm を評価する
   （フレーム適応ルーブリック）必要がある。
2. **script_fidelity は1フレームでは判定不能**: 設問がカット全体のショットを問うため、フル尺の
   アクションカットでは構造的に 0/6 になる（S1-C1, S3-C2）。カット単位（6フレームシート）で問うのが正しい。
3. **32B に 6フレームモンタージュ（1728×640）を渡すと、タイル#1 のみを見て判定する傾向**（uint4量子化の影響と推定）。
   - 32Bの "no" はすべて Frame #1 の内容を根拠にしていた（S1-C1, S6-C1, S12-C1）。
   - 単一フレーム（原寸 864×480）での1問1答は Stage 1 検証で 8B と 75% 一致しており、そちらの運用が正しい。
   - → 32B は「原寸1〜2フレーム × 少数問」で使い、モンタージュは使わない。

## 4. 32B 単一フレーム再実行（2026-12-24 実施、594秒）

モンタージュが使えないため、要点を単一原寸フレームで再確認した（`results/stage2_pilot_arbitration_32b_frames.json`）:

| 候補 | フレーム | 質問 | 32B | 8Bとの関係 |
|---|---|---|---|---|
| S1-C1 s2s02 | f4 (4.79s) | whale_color | **yes**（淡いパステル虹色で柔らかい） | 8Bはwhale identity 2/6（青い）→ **不一致** |
| S1-C1 s2s02 | f4 (4.79s) | main_beat（跳躍） | **yes** | 8Bのscript 0/6（1フレーム設問の影響）と整合的でない |
| S6-C1 s2s02 | f2 (3.31s) | four_characters | **yes**（4者すべて正しい） | 8Bのidentity欠落フラグは主にf0の欠落起因と整合 |
| S12-C1 s2s02 | f1 (1.74s) | drop_beat | **no**（手のひらが空でしずくが無い） | 8Bも「drop not held」で一致 → **ビートのタイミングが遅い** |
| S12-C1 s2s02 | f4 (6.53s) | hands_ownership | **yes**（小さな子どもの手・黄色袖） | 8Bは「大人の手」で no → **不一致（要目視）** |
| S12-C3 s2s01 | f1 (1.03s) | hand_and_identity | **yes**（同一少女の連続した腕・少女1人） | 8Bの hand/role/dup/arm 6/6 と一致 |

- 32B は単一フレームでは 8B と同程度に具体的な根拠を返し、Stage 1 検証（8B一致75%）と整合。
- **32B の使い方結論**: 原寸1〜2フレーム × 少数問（`script` ではなく具体的な1点）に限定する。モンタージュは使わない。

## 5. 次のアクション（案）

1. 人間ゲート（`human_review/` 6枚）で推奨6候補を確認
   - 特に S12-C1 の f4/f5 の手（8B=大人の手 / 32B=子どもの手で不一致）と、しずく生成のタイミング
2. 不合格カットは修正→cond再エンコード→再生成→再検品（最大2回）
   - 候補: S12-C1（開始を手のひらのクローズアップにする／しずく生成を早める）、S1-C1（淡い虹色のクジラを安定化）、必要なら S3-C2
3. 検品ルーブリック改訂（可視要素の前置質問、script_fidelity のカット単位化）
4. 格子状アーティファクトは VAE 構造由来（`docs/verification/07_3min_silent_film/H3_VAE_GRID_NOTE_ja.md`）。VAE差し替えでは消えないため、後処理で対応するか判断。
