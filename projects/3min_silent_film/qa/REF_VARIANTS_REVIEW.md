# Stage 1 カット参照ベース候補レビュー（2026-12-23）

## 方式

- `assets/cuts/<Cut>/ref_01.png`（＋`ref_02.png`）を **R2V（Ref2VA+Turbo4step）の主構図・モチーフ参照**として使用。
- 水彩の風合いはプロンプト（白紙余白・淡いにじみ・輪郭溶解・低彩度）で維持。S1-C1テストで参照の斜め跳躍・町並み・虹・水たまりの構図再現を確認。
- 各カット3シード（s01/s02/s03）＝全84本。22f/864×480/24fps。採用可否は保留（提案のみ）。

## 結果

- Tier 0: 84/84 OK。VLM監査: 84/84 pass。選好: {'pass': 28} / selected_ok=True。
- 選好28カットはすべて pass（多くが全項目5、最低4）。
- 選好で除外された失敗候補: S2-C2 s01（content3, whale欠落疑い）、S5-C1 s03（whale欠落）、S6-C3 s03（whale tail欠落）、S11-C2 s02（content3, whale欠落疑い）。S2-C2はs02、S5-C1はs02、S6-C3はs01、S11-C2はs01を選好。
- 参照画像の構図を主条件にしたことで、4人横並びの汎用テンプレート構図は解消。

## 採用案（28カット・採用可否は保留）

| Cut | 選好候補 | seed | 判定 | min | content | asset | style | water | 比較シート |
|---|---|---:|---|---:|---:|---:|---:|---:|---|
| S1-C1 | S1-C1__s01 | 7101 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S1-C1_compare.jpg` |
| S1-C2 | S1-C2__s01 | 7102 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S1-C2_compare.jpg` |
| S2-C1 | S2-C1__s01 | 7103 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S2-C1_compare.jpg` |
| S2-C2 | S2-C2__s02 | 8104 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S2-C2_compare.jpg` |
| S3-C1 | S3-C1__s01 | 7105 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S3-C1_compare.jpg` |
| S3-C2 | S3-C2__s01 | 7106 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S3-C2_compare.jpg` |
| S4-C1 | S4-C1__s01 | 7107 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S4-C1_compare.jpg` |
| S4-C2 | S4-C2__s01 | 7108 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S4-C2_compare.jpg` |
| S5-C1 | S5-C1__s02 | 8109 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S5-C1_compare.jpg` |
| S5-C2 | S5-C2__s01 | 7110 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S5-C2_compare.jpg` |
| S6-C1 | S6-C1__s01 | 7111 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S6-C1_compare.jpg` |
| S6-C2 | S6-C2__s01 | 7112 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S6-C2_compare.jpg` |
| S6-C3 | S6-C3__s01 | 7113 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S6-C3_compare.jpg` |
| S7-C1 | S7-C1__s01 | 7114 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S7-C1_compare.jpg` |
| S7-C2 | S7-C2__s01 | 7115 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S7-C2_compare.jpg` |
| S8-C1 | S8-C1__s01 | 7116 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S8-C1_compare.jpg` |
| S8-C2 | S8-C2__s01 | 7117 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S8-C2_compare.jpg` |
| S9-C1 | S9-C1__s01 | 7118 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S9-C1_compare.jpg` |
| S9-C2 | S9-C2__s01 | 7119 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S9-C2_compare.jpg` |
| S9-C3 | S9-C3__s01 | 7120 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S9-C3_compare.jpg` |
| S10-C1 | S10-C1__s01 | 7121 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S10-C1_compare.jpg` |
| S10-C2 | S10-C2__s01 | 7122 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S10-C2_compare.jpg` |
| S10-C3 | S10-C3__s01 | 7123 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S10-C3_compare.jpg` |
| S11-C1 | S11-C1__s01 | 7124 | pass | 4 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S11-C1_compare.jpg` |
| S11-C2 | S11-C2__s01 | 7125 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S11-C2_compare.jpg` |
| S12-C1 | S12-C1__s01 | 7126 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S12-C1_compare.jpg` |
| S12-C2 | S12-C2__s01 | 7127 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S12-C2_compare.jpg` |
| S12-C3 | S12-C3__s02 | 8128 | pass | 5 | 5 | 5 | 5 | 5 | `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/ref_variants/compare/S12-C3_compare.jpg` |

## パス

- 候補動画: `$XEPI_ROOT/ComfyUI/output/pih3/film_ref_variants/`（84本）
- 比較シート: `$XEPI_ROOT/verify_film/stages/ref_variants/compare/<Cut>_compare.jpg`（28枚）
- 提案: `$XEPI_ROOT/verify_film/stages/ref_variants/proposed/`（28本）
- 選好: `results/ref_variants_selection.json` / 監査: `results/ref_variants_vlm_audit.json` / メトリクス: `results/ref_variants_metrics.json`
- プロンプト: `prompts/ref_variants/<Cut>.txt`、spec: `prompts/ref_variants/<Cut>.spec.json`

## 次の判断

- 各カットの採用可否は保留。比較シート確認後、追加修正・再生成したいカットを指示ください。

## 修正・再生成ループ（2026-12-23）

- 初回検品で whale 欠落・content_validity低下が出た **S2-C2 / S5-C1 / S6-C3 / S11-C2** の4カットについて、プロンプトに「クジラ／尾／遠景の光を必ず画面内に含める」を追記。
- 4カットのR2V condを再エンコードし、各3候補（計12本）を再生成→再監査。
- 再監査結果: **12本すべて pass / content_validity 5**。初回の失敗候補（S2-C2 s01、S5-C1 s01/s03、S6-C3 s03、S11-C2 s02）は解消。
- 最終選好: **28/28 pass**。selected min は S11-C1 の motion_appeal=4 のみで、他は全項目5。非選好の S12-C3 s01 は borderline のまま（選好は s02 pass）。
- 採用可否は引き続き保留（提案のみ）。

## 追加ループ（S11-C1 / S12-C3 追加シード）

- 低スコア・非選好候補の改善のため、S11-C1 と S12-C3 に追加シード s04 を生成。
- 追加2本とも VLM pass（content_validity 5）。
- 選好結果: S11-C1 は s01 のまま（motion_appeal=4、静かな見送りカットのため許容）、S12-C3 は s02（pass）。S12-C3 s01 は borderline のまま非選好。
- 追加キャラ監査: 選好28本で許可4キャラ以外・重複・別デザインは 0 件（`results/ref_variants_extra_char_audit.json`）。
- 採用可否は引き続き保留。
