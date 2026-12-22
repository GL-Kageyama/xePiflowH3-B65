# Stage 1 候補比較・採用案（2026-12-23・pi-H3水彩版）

## 方針・生成方式

- ご提示の `anime_p1_c01_girl__st_water` / `anime_p1_c02_boy__st_water` と同じ **pi-H3 1.5 DWD 2-step プロンプトのみ**（参照画像なし）でStage 1プローブを再生成。
- 参照画像（cuts/<Cut>/ref_01, ref_02, 小物）は**検品用の参照シートにのみ使用**し、条件付けには使わない（参照に寄りすぎてセル画になるのを回避）。
- 水彩プロンプト: 白紙余白・wet-on-wet のにじみ・溶ける輪郭・透明感のある色だまり・クジラも淡い虹色が紙ににじむ水彩・no hard outlines / no cel shading を明示。
- 全プロンプトに「Only these characters appear; no extra people/children/townspeople/bystanders/animals/background figures」を明記。
- Stage 1でも本生成用8観点（技術／アセット／水彩／キャラ／脚本・アクション／動き／破綻／一貫性）を先取り検品。
- 各カット2候補を生成し、Tier 0＋VLM＋目視で最良を提案（人間の了承待ち）。

## 水彩寄りの定量確認（スタイル統計）

| 動画 | luma | contrast | saturation | edge | white-paper率 |
|---|---:|---:|---:|---:|---:|
| anime_p1_c01_girl__st_water（基準） | 233.4 | 22.7 | 0.081 | 0.008 | 0.841 |
| anime_p1_c02_boy__st_water（基準） | 227.4 | 29.8 | 0.104 | 0.010 | 0.672 |
| R2V S12-C2 c01（旧方式） | 183.3 | 49.3 | 0.214 | 0.044 | 0.063 |
| **pi-H3 S12-C2 c01（新方式）** | **212.0** | **31.9** | 0.235 | **0.019** | 0.171 |
| R2V S4-C2 c01（旧方式） | 188.5 | 48.4 | 0.257 | 0.036 | 0.149 |
| **pi-H3 S4-C2 c01（新方式）** | **200.3** | **29.1** | 0.213 | **0.021** | 0.136 |

→ 明るさ・コントラスト・エッジの柔らかさが基準動画に大きく近づいた（R2V比で edge 約半分、コントラスト約6割）。白紙率は背景を描くため基準より低いが、R2Vより改善。

## 検品結果

- 候補: 28カット x 2 = 56本。Tier 0メトリクス 56/56 OK。
- VLM監査: 56/56 pass（8観点・9スコア）。
- 選好: {'borderline': 1, 'pass': 27}（proposal_only=True / human_approval_required=True）。
- 修正ループ: S1-C1初回に町の人物が入ったため「町の道は完全に無人」を追記→cond再エンコード→S1-C1候補2本を再生成→再監査。人物なしを確認。
- S12-C2はユーザー好評のc01（seed 7127）を優先採用。
- S12-C3は最終静止カットのため22fプローブで motion_appeal=3 の borderline（他項目は4-5）。カット間境界・本生成で再確認する。

## 採用案（28カット）

| Cut | 採用候補 | seed | 判定 | 9観点スコア (style/asset/water/char/presence/comp/script/motion/within) | 比較シート |
|---|---|---:|---|---|---|
| S1-C1 | S1-C1__c01 | 7101 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S1-C1_compare.jpg` |
| S1-C2 | S1-C2__c01 | 7102 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S1-C2_compare.jpg` |
| S2-C1 | S2-C1__c01 | 7103 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S2-C1_compare.jpg` |
| S2-C2 | S2-C2__c01 | 7104 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S2-C2_compare.jpg` |
| S3-C1 | S3-C1__c01 | 7105 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S3-C1_compare.jpg` |
| S3-C2 | S3-C2__c01 | 7106 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S3-C2_compare.jpg` |
| S4-C1 | S4-C1__c01 | 7107 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S4-C1_compare.jpg` |
| S4-C2 | S4-C2__c01 | 7108 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S4-C2_compare.jpg` |
| S5-C1 | S5-C1__c01 | 7109 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S5-C1_compare.jpg` |
| S5-C2 | S5-C2__c01 | 7110 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S5-C2_compare.jpg` |
| S6-C1 | S6-C1__c01 | 7111 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S6-C1_compare.jpg` |
| S6-C2 | S6-C2__c01 | 7112 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S6-C2_compare.jpg` |
| S6-C3 | S6-C3__c01 | 7113 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S6-C3_compare.jpg` |
| S7-C1 | S7-C1__c01 | 7114 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S7-C1_compare.jpg` |
| S7-C2 | S7-C2__c01 | 7115 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S7-C2_compare.jpg` |
| S8-C1 | S8-C1__c01 | 7116 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S8-C1_compare.jpg` |
| S8-C2 | S8-C2__c01 | 7117 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S8-C2_compare.jpg` |
| S9-C1 | S9-C1__c01 | 7118 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S9-C1_compare.jpg` |
| S9-C2 | S9-C2__c01 | 7119 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S9-C2_compare.jpg` |
| S9-C3 | S9-C3__c02 | 8120 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S9-C3_compare.jpg` |
| S10-C1 | S10-C1__c01 | 7121 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S10-C1_compare.jpg` |
| S10-C2 | S10-C2__c02 | 8122 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S10-C2_compare.jpg` |
| S10-C3 | S10-C3__c02 | 8123 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S10-C3_compare.jpg` |
| S11-C1 | S11-C1__c01 | 7124 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S11-C1_compare.jpg` |
| S11-C2 | S11-C2__c01 | 7125 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S11-C2_compare.jpg` |
| S12-C1 | S12-C1__c01 | 7126 | pass | 5/5/5/5/5/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S12-C1_compare.jpg` |
| S12-C2 | S12-C2__c01 | 7127 | pass | 5/5/5/5/4/5/5/5/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S12-C2_compare.jpg` |
| S12-C3 | S12-C3__c01 | 7128 | borderline | 4/4/4/5/5/4/5/3/5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/01_probe/candidates/S12-C3_compare.jpg` |

## 生成物・パス

- 候補動画: `$XEPI_ROOT/ComfyUI/output/pih3/film_probe_pih3/`（56本）
- 候補シート: `$XEPI_ROOT/verify_film/stages/probe_pih3_candidates/sheets/`
- 比較シート: `$XEPI_ROOT/verify_film/stages/01_probe/candidates/<Cut>_compare.jpg`
- 採用案（提案）: `$XEPI_ROOT/verify_film/stages/01_probe/proposed/`（28本）
- 選好レポート: `results/probe_candidate_selection.json`, `results/probe_selected_manifest.json`, `results/probe_selected_metrics.json`, `results/probe_selected_vlm_audit.json`
- 旧R2V候補: `$XEPI_ROOT/verify_film/superseded/probe_r2v_candidates/` に退避

## 人間の了承待ち

- この28カット採用案でStage 1を確定してよいか確認をお願いします。
- さらに水彩を寄せたいカット（白紙余白を増やす・背景を淡くする等）があれば、該当カットをプロンプト修正→cond再エンコード→再生成→再監査します。
- 了承後に `approved/` へ確定コピーし、Stage 2へ進みます。
