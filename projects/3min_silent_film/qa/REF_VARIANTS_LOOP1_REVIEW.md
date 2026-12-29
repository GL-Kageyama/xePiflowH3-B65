# Stage 1 修正・再生成ループ レビュー（2026-12-24）

対象: `projects/3min_silent_film` Stage 1（`ref_variants`）の範囲内  
ステータス: 旧ループ（Loop1〜6）のレビュー。**Stage 1 は 2026-12-24 に全28カット人間承認で確定済み**（詳細 `qa/STAGE1_ALL_CUTS_LOOP_REVIEW.md`、承認 `results/ref_variants_stage1_approved_manifest.json`）。Stage 2 は未着手。

## 0. 方式

- 検品は2層構成: **品物の検品** = Qwen3-VL-8B フレーム1問1答（3フレーム）＋機械検証（CLIP/DINOv2・構図・衣装色・検出器）、**美的感覚の検品** = ArtiMuse-8B（0–100）。
- 4Bのシート/フレーム検品はスクリーニングであり、今回のループ判定には使っていない（ベースラインの記録としてのみ）。
- 同一シードで比較（`s01=base_seed`、`s02=base_seed+1000`）。
- **Loop 1（v2）**: 6カット（S12-C1 / S12-C3 / S6-C2 / S6-C1 / S1-C1 / S1-C2）に
  キャラ正本参照（c01_girl/c02_boy/c10_dragon/whale_main）を追加し、衣装・手・クジラの色・脚本ビートを明示。cond再エンコード → 2シード再生成 → 再検品。
- **Loop 2（v3）**: 残課題4カット（S12-C3 / S6-C2 / S1-C1 / S6-C1）に限定し、
  S12-C3はカット参照を外して小さな子どもの手＋黄色袖を明記、S6-C2は「短いボブ（肩丈・ウェーブ不可）」、
  S1-C1はカット参照を「構図ヒント」に弱め白い入道雲＋淡い虹色水彩を明記、S6-C1はドラゴンの翼を大きく淡い青緑と明記。
  cond再エンコード → 2シード再生成 → 再検品。

## 1. Loop 1（v1 → v2、同一シード6カット）

| Cut | seed | 8Bフラグ (v1→v2) | 主な変化 |
|---|---|---|---|
| S12-C1 | s01 | 7 → **1** | script 0/3→3/3、girl/boy identity 3/9→9/9、outfit 3/9→9/9、hand 0/3→3/3。残: ref_composition のみ |
| S12-C3 | s02 | 8 → **2** | script 0/3→3/3、identity 3/9→9/9、outfit 5/9→9/9。残: ref_composition、hand_ownership |
| S6-C2 | s01 | 8 → **2** | script 0/3→3/3、identity 5/12→9/12、outfit 3/12→12/12。残: ref_composition、girl identity（髪型） |
| S6-C1 | s01 | 5 → **2** | script 0/3→3/3、identity 5/12→12/12、outfit 9/12→11/12。残: ref_composition、outfit:dragon（翼が小さい） |
| S1-C1 | s01 | 1 → **4** | 退行。script 0/3のまま、whale identity/outfit・ref_compositionが追加。クジラはまだ青系グラデーション |
| S1-C2 | s01 | 4 → **1** | script 2/3→3/3、identity 3/6→6/6、outfit 3/6→6/6。残: ref_composition のみ |

- 合計フラグ: **33 → 12**（ref_compositionを除くと **29 → 6**）。改善5/6、退行1（S1-C1）。
- v2全12候補のフラグ: 合計27（ref_composition 12、girl identity 3、script 3、hand 2、outfit:dragon 2、whale identity 2、outfit:girl 1、outfit:whale 1、extra_character 1）、クリーン0。
- ArtiMuse平均（6カット）: 48.94 → 48.39（ほぼ横ばい）。

## 2. Loop 2（v2 → v3、同一シード4カット×2）

| Cut | seed | 8Bフラグ (v2→v3) | 結果 |
|---|---|---|---|
| S12-C3 | s01 | 3 → 2 | script修正。hand_ownershipは依然no（大きい大人の手・黄色袖が見えない） |
| S12-C3 | s02 | 2 → 2 | hand_ownership継続。outfit/identity/scriptはpass |
| S6-C2 | s01 | 2 → 3 | girl identity（髪型）継続＋whale identityが1フレームで追加（「ドラゴンに見える」） |
| S6-C2 | s02 | 2 → 2 | girl identity（髪型）継続。whale/outfit/scriptはpass |
| S1-C1 | s01 | 4 → 3 | outfit:whaleは解消。script/whale identityは継続（淡い虹色でなく青系グラデーション、雲はパステル） |
| S1-C1 | s02 | 3 → 3 | 同上（雲・クジラ色） |
| S6-C1 | s01 | 2 → **1** | **outfit:dragon解消**。残: ref_compositionのみ |
| S6-C1 | s02 | 2 → **1** | **outfit:dragon解消**。残: ref_compositionのみ |

- 合計フラグ: **20 → 17**（ref_compositionを除くと **12 → 9**）。改善4・同等3・退行1。
- v3全8候補: フラグは ref_composition 8、whale identity 3、hand 2、girl identity 2、script 2 の計17。**outfit系・extra_characterは0**。
- ArtiMuse平均: S12-C3 48.88→48.82、S6-C2 **41.17→45.22**、S1-C1 **43.54→39.19**、S6-C1 48.59→48.83。

## 2.5 Loop 3（v3 → v4、同一シード3カット×2）

追加アプローチ: (a) STYLE文字列に固定で入っていた「`<Picture 1>` = PRIMARY composition」文を除去（v3のS1-C1は指示が二重・矛盾していた）、(b) 正本 `c01_girl` から「短いボブ＋黄色リボンの頭部」と「小さな手＋黄色袖」のクロップ参照を作成して追加（`assets/loop3/`）、(c) S1-C1はwhale_mainをPicture 1（主参照）に変更。

| Cut | seed | 8Bフラグ (v3→v4) | 結果 |
|---|---|---|---|
| S12-C3 | s01 | 2 → 2 | hand_ownership継続（大人の手・黄色袖不明瞭）。他はpass |
| S12-C3 | s02 | 2 → 3 | script_fidelityが追加（手が少女のものでない）、hand_ownership継続 |
| S6-C2 | s01 | 3 → 3 | refcomp / girl identity（遠景すぎる＋白襟なし）/ whale identity（1フレームでクジラが見えない） |
| S6-C2 | s02 | 2 → 2 | girl identity（髪型が肩丈・ウェーブ）継続。whale/script/outfitはpass |
| S1-C1 | s01 | 3 → 3 | script（淡い虹色でない・青紫主体）、whale identity（頭部のみで尾・胸びれが見えない）継続 |
| S1-C1 | s02 | 3 → 3 | 同上 |

- 合計フラグ: **15 → 16**（改善0・同等5・退行1）。8Bフラグは頭打ち。
- 一方で **ArtiMuseは改善**: S6-C2 **45.22 → 48.07**、S1-C1 **39.19 → 40.46**（S12-C3 48.82→48.24）。
- 目視でも、S1-C1は**白い入道雲＋淡いパステル虹色のクジラ**、S6-C2は**短いボブ＋黄色リボン・淡い虹色のクジラ**に改善。S12-C3の手は依然大きめ（大人寄り）に見える。
- 結論: **自動ループは頭打ち（3ループ目で8Bフラグ改善なし）**。これ以上の自動再生成は行わず、人間確認または別方式（I2V/FL2VA/インペイント等）の検討へ。

## 2.7 Loop 4（v4 → v5、S12-C3：over-the-shoulder＋同一人物の腕接続）

- 変更: 構図を **over-the-shoulder（少女の後ろ/横から）** に変更し、「少女自身の右腕が黄色い袖の肩から連続して手前に伸び、小さな子どもの手のひらにしずく」「画面内の少女は1人だけ（奥に別の少女を描かない）」「少年とドラゴンは水辺の向こう」を明示。参照は prop1＋c01/c02/c10＋`girl_small_hands`（カット参照の大人の手は使わない）。cond `refvar5_S12-C3` → 2シード再生成（2本）→ 8B（新質問 role_binding / duplicate_character 込み）＋機械検証＋ArtiMuseで再検品。

| Cut | seed | 8Bフラグ (v4→v5) | 結果 |
|---|---|---|---|
| S12-C3 | s01 | 2 → **1** | **script 3/3、girl/boy/dragon identity 3/3、outfit 3/3、hand_ownership 3/3、role_binding 3/3、duplicate_character 0/3 clean**、extra clean。残りは ref_compositionのみ |
| S12-C3 | s02 | 3 → 2 | script/identity/outfit/role_binding/duplicate pass。hand_ownershipのみno（手が大人サイズ・黄色袖不明瞭） |

- 合計フラグ: **5 → 3**（ref_composition除く **3 → 1**、改善2・同等0・退行0）。
- ArtiMuse: **48.24 → 52.21**（過去最高。v1 46.65 / v2 48.88 / v3 48.82 / v4 48.24）。
- 目視: 少女の背中〜黄色い袖の腕〜小さな手がつながり、奥に別の少女は写らない。`v5s01` が S12-C3 の有力候補（残フラグはref_compositionのみ）。
- **検品メソッドの検証**: 8Bの `role_binding=yes` / `hand_ownership=yes` / `duplicate_character=no` が一貫し、矛盾なし。構図変更＋関係記述で文脈問題が解消できることを確認（`results/ref_variants_v5_frame_vlm_8b.json`）。

## 2.8 Loop 5（v6：完成フレーム参照 → **不採用**）と Loop 6（v7：独立素材＋自由構図）

- **Loop 5（v6、不採用・撤回）**: v5s02の「手が左下から単独で入り腕と不連続」を受け、`arm_connection` を追加したが8Bはv5s02でも誤yesで空間的連続性を拾えないため、**v5s01の完成フレーム**を `arm_ref` として参照に追加した（参照 = arm_ref + prop + c01/c02/c10 + girl_small_hands）。
  - 結果: 3シードすべてがv5s01の構図をほぼコピー（v6s01〜v6s03のグリッドが同型）。8Bは `hand_ownership 3/3`・`arm_connection 3/3`・`role_binding 3/3`・`duplicate clean`・identity/outfit pass だが `script_fidelity 2/3`（最終フレームno）、ArtiMuse 49.55 / 52.14 / 47.75。**8Bの腕質問は構図ロックを検出できない**。
  - **却下理由（ユーザー指示 2026-12-24）**: 参照素材は独立しているべきで、完成フレーム（複合画像）を参照に入れると各カットが同じ構図になり自由な構図が失われる。`arm_ref` は撤回し、v6出力・loop5ワークフローは**無効記録**として残す（再利用しない）。
- **Loop 6（v7）**: 参照は**独立素材のみ** = `prop1_rainbow_drop` + `c01_girl` + `c02_boy` + `c10_dragon` + `girl_small_hands`（複合フレーム・前回候補フレームは使わない）。プロンプトは各参照を「standalone design sheet（レイアウトテンプレートではない）／構図は自由」と明記し、腕の連続性だけを幾何学的に明示（肩→見える肘→前腕→細い手首→小さな手のひら、横/斜めから見える腕、枠外からの手・腕の単独進入禁止、少女は1人だけ）。cond `refvar7_S12-C3` → 3シード（7128/8128/9128）→ 3本生成（259.7s / 38.1s / 36.0s）→ 再検品。
  - **v7全3候補**: `script_fidelity 3/3`、`hand_ownership 3/3`、`arm_connection 3/3`、`role_binding 3/3`、`duplicate_character clean`、`outfit 3/3`、`extra clean`。残フラグは `ref_composition`（参考指標）と `character_identity:girl`（**フレーム単位では1/3 yes**; t=0.05/0.31の左端で部分 cropping された少女に対し8Bが「リボンでなくヘッドバンド」「肩丈」「靴/靴下が見えない」と判定、t=0.87はyes）。
  - ArtiMuse: **v7s01 49.30 / v7s02 50.76 / v7s03 54.49**（v5s01 52.21）。
  - 目視: 3候補とも左端の少女（後ろ/横姿）の黄色袖の腕が肩〜肘〜手まで連続し、手のひらにしずく。少年とドラゴンは池の向こう。**v5s01（右前景の少女）とは異なる独立した構図**で、複合参照なしに成立した。v7の3シード間の構図差は小さい（OTSプロンプト由来）が、参照フレームのコピーではない。
  - 比較シート: `S12-C3_v1_v2_v3_v4_v5_v6_v7.jpg`、`S12-C3_v7_candidates.jpg`、`S12-C3_v6_candidates_INVALID.jpg`。

## 3. 残課題（ループ4後）

1. **S12-C3 の手/文脈**: **v5s01で解消**（hand_ownership 3/3・role_binding 3/3・duplicate clean・script/identity/outfit pass、残りはref_compositionのみ）。v5s02はhand_ownershipのみno（大人サイズ）。→ **v5s01を採用候補として人間確認**。さらにv7（独立素材のみ・自由構図）3候補も hand/arm/role/duplicate/script/outfit pass（残はref_compositionと部分クロップのgirl identity）。**v6は無効撤回**（完成フレーム参照で構図ロック）。
2. **S6-C2 の少女の髪型**（v4でも2/2でno）: 8Bは「肩丈・ウェーブ」と判定。v4で短いボブ参照を追加し目視・ArtiMuse（48.07）は改善したが、8Bの厳格判定は変わらず。遠景の少女に対する厳しすぎる判定の可能性もあるため、**人間目視での許容判断**を推奨。
3. **S1-C1 のクジラ**（全ループでscript/whale identity no）: v4で白い入道雲・淡いパステル虹色・水たまりからの跳躍は改善（ArtiMuse 39.2→40.5）したが、8Bは「青紫主体で淡い虹色でない」「頭部のみで尾・胸びれが見えない」と判定。**v1候補（8Bフラグ1、ArtiMuse 43.5）維持**を提案。
4. **ref_composition**: v2〜v7の全候補でno。v2以降は脚本＋キャラ正本を優先して参照を再構成しているため、カット参照との構図一致は**参考指標**として扱い、これ単独では再生成しない。
5. **ループの打ち切り**: ループ4でS12-C3の文脈問題が解消したため自動ループは停止。追加でLoop5（v6、無効）→Loop6（v7、独立素材・自由構図）を実施。**v7候補とv5s01を人間確認へ渡す**。
5. **シード揺らぎ**: S12-C1 v2s02（リボン欠落）、S1-C2 v2s02（背景に余分な子ども2人）、S6-C2 v3s01（whale identity）など。同一プロンプトでもシードで差が出るため、候補選択は人間確認が必要。

## 4. 提案（採用は保留・人間確認用）

- **良好（残フラグがref_compositionのみ）**: `S12-C3__v5s01`（role_binding/hand/duplicateを含め全pass、ArtiMuse 52.21）、`S12-C1__v2s01`、`S1-C2__v2s01`、`S6-C1__v3s01` / `S6-C1__v3s02`。
- **v7候補（独立素材のみ・自由構図、S12-C3）**: `S12-C3__v7s01`（ArtiMuse 49.30）/ `S12-C3__v7s02`（50.76）/ `S12-C3__v7s03`（54.49）。3候補とも hand_ownership/arm_connection/role_binding/script/outfit pass・duplicate clean。残は `ref_composition`（参考）と `character_identity:girl`（部分クロップの2フレームのみno）→ **人間目視で同一少女（短いボブ・黄色リボン）を確認**。`S12-C3__v6s01〜03` は**無効（再利用しない）**。
- **要人間確認**:
  - `S12-C3__v5s02`: script/identity/outfit/role_binding/duplicate pass、hand_ownershipのみno（v5s01を優先）。
  - `S6-C2__v4s02`: 衣装・クジラ・スクリプトpass、ArtiMuse 48.07（最高）。8Bの少女髪型判定のみ残るため人間目視で判断。
  - `S1-C1`: **v1（`S1-C1__s01`）維持を提案**（8Bフラグ1、ArtiMuse 43.5）。v4は見た目・ArtiMuseは改善したが8Bフラグは3のまま。
- **v1のまま維持**: 上記以外の22カットは今回未変更（Stage 1の既存候補・選好を保持）。

## 5. 成果物・パス

- ループ集計: `results/ref_variants_stage1_loop_report.json`（Loop1〜Loop6の全行・フラグ内訳・残課題）
- 検品データ:
  - `results/ref_variants_v2_frame_vlm_8b.json` / `ref_variants_v2_mech_checks.json` / `ref_variants_v2_artimuse.json`
  - `results/ref_variants_v3_frame_vlm_8b.json` / `ref_variants_v3_mech_checks.json` / `ref_variants_v3_artimuse.json`
  - `results/ref_variants_v4_frame_vlm_8b.json` / `ref_variants_v4_mech_checks.json` / `ref_variants_v4_artimuse.json`
  - `results/ref_variants_v5_frame_vlm_8b.json` / `ref_variants_v5_mech_checks.json` / `ref_variants_v5_artimuse.json`
  - `results/ref_variants_v6_frame_vlm_8b.json` / `ref_variants_v6_mech_checks.json` / `ref_variants_v6_artimuse.json`（**無効記録**）
  - `results/ref_variants_v7_frame_vlm_8b.json` / `ref_variants_v7_mech_checks.json` / `ref_variants_v7_artimuse.json`
  - 生成ログ: `results/ref_variants_v{2,3,4,5,6,7}_generate_results.jsonl`
- プロンプト/spec: `prompts/ref_variants_v2/`（6カット）、`prompts/ref_variants_v3/`（4カット）、`prompts/ref_variants_v4/`（3カット）、`prompts/ref_variants_v5/`（S12-C3）、`prompts/ref_variants_v6/`（S12-C3、無効）、`prompts/ref_variants_v7/`（S12-C3、独立素材）
- マニフェスト: `results/ref_variants_v{2,3,4,5,6,7}_{base_,}manifest.json`
- クロップ参照: `assets/loop3/girl_head_bob.png`、`assets/loop3/girl_small_hands.png`（ComfyUI入力 `film_r2v/loop3/`）。`assets/loop6/S12-C3_v5s01_arm_continuity.png` はv6用の無効な複合参照（再利用禁止）
- cond: `$XEPI_ROOT/cond_r2v/refvar2_*.pt`（6）、`refvar3_*.pt`（4）、`refvar4_*.pt`（3）、`refvar5_S12-C3.pt`、`refvar6_S12-C3.pt`（無効）、`refvar7_S12-C3.pt`
- 出力動画: `$XEPI_ROOT/ComfyUI/output/pih3/film_ref_variants_v2/`（12本）、`film_ref_variants_v3/`（8本）、`film_ref_variants_v4/`（6本）、`film_ref_variants_v5/`（2本）、`film_ref_variants_v6/`（3本、無効）、`film_ref_variants_v7/`（3本）
- APIワークフロー: `workflows/07_3min_silent_film/loop1|loop2|loop3|loop4|loop5|loop6/api/`＋H3ミラー（loop5=v6は無効）
- 比較シート: `$XEPI_ROOT/verify_film/stages/ref_variants_loop/compare/<Cut>_v1_v2_v3.jpg`（6枚）、`<Cut>_v1_v2_v3_v4.jpg`（3枚）、`S12-C3_v1_v2_v3_v4_v5.jpg`、`S12-C3_v1_v2_v3_v4_v5_v6_v7.jpg`、`S12-C3_v7_candidates.jpg`、`S12-C3_v6_candidates_INVALID.jpg`
- 監査シート: `$XEPI_ROOT/verify_film/stages/ref_variants_v2/sheets/`（12）、`ref_variants_v3/sheets/`（8）、`ref_variants_v4/sheets/`（6）、`ref_variants_v5/sheets/`（2）、`ref_variants_v6/sheets/`（3、無効）、`ref_variants_v7/sheets/`（3）
- スクリプト: `scripts/build_ref_variants_v2.py`、`build_ref_variants_v3.py`、`build_ref_variants_v4.py`、`build_ref_variants_v5.py`、`build_ref_variants_v6.py`（無効）、`build_ref_variants_v7.py`、`make_ref_variants_compare.py`

## 5.5 S12-C3の文脈問題（ユーザー指摘・2026-12-24）

- 指摘: 「黄色い服を着た女の子の腕＆手であることはわかるが、奥にもうひとり女の子が写っている」＝前景の手と奥の少女が**同一人物**として読めず、脚本の文脈（少女自身の手）が伝わっていない。
- **ネガティブプロンプトは使えない**: 現行 H3 Ref2VA（R2V）4step Turbo は `MiniMaxH3ReferenceToVideo` が positive のみ、`BasicGuider`（CFGなし）、`H3R2VCondLoad` も positive のみで、ネガティブ入力が存在しない。CFGGuiderでの negative 付与は未検証かつ蒸留モデルでは悪化リスク。関係性の制御は**ポジティブな関係記述＋構図（over-the-shoulder、彼女自身の腕が右下の黄色袖から手前に伸びて見える、背景に別の少女を描かない）**、参照クロップ、または I2V/FL2VA/インペイントで行う。
- 検品の校正（8B、frame0）: `results/ref_variants_relation_check_S12-C3.json`
  - v1: `role_binding=no`（赤ドレスで黄色袖でない）/ `duplicate_character=no` / `hand_ownership=no`
  - v2/v3/v4: `role_binding=yes` / `duplicate_character=no` / **`hand_ownership=no`** → **質問間矛盾**。8Bは「同じ少女の黄色袖」と認めつつ「大人サイズの手」とも判定する。
  - 8Bの `duplicate_character=no` では「別人物に見える」構図問題を拾えない → **人間ゲートで「同じ人物に見えるか」を必須確認**。
- 対応: チェックリスト v2 に `role_binding` / `duplicate_character` を追加、`multi_layer_report.py` に矛盾検知（`vlm_consistency`）を追加、検品手順を `docs/verification/07_3min_silent_film/INSPECTION_METHOD_ja.md` に確立。生成側の次ループ（v5）は over-the-shoulder 構図＋手のサイズ・袖の接続明示、または I2V/インペイントを候補とする。

## 6. 次の判断

- 比較シートと本レビューを人間が確認し、各カットの採用候補を決定する。S12-C3は **v7s01〜v7s03（独立素材・自由構図）** を第一候補群、**v5s01**（独立素材・右前景構図、ArtiMuse 52.21）をバックアップとして提示。同じ人物に見えるか（短いボブ・黄色リボン・腕と手の連続）を人間が目視確認する。
- **v6は無効**（完成フレーム参照で構図ロック）。以後、生成済みフレーム/複合画像を参照に追加しない（独立素材のみ）。
- 追加の自動ループは行わない。残課題（S6-C2の少女の髪型、S1-C1のクジラ、S12-C3の部分クロップgirl identity）は人間判断または必要なら32B仲裁/別方式（I2V/FL2VA等）へ。
- Stage 1 の採用確定・Stage 2 への移行は、人間の了承後に行う。
- **全カット版のループ・推奨は `qa/STAGE1_ALL_CUTS_LOOP_REVIEW.md` を参照**（v8: 全28カット独立素材＋自由構図、v9: 16カット修正、v10: S12-C1追加、final3選定 84本）。
