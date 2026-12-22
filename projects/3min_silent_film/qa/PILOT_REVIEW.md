# Stage 2 本生成パイロット レビュー（2026-12-23）

> 2026-12-23 追記: このパイロットは Stage 1 の人間承認前の参考成果として保留。Stage 1 に戻り、
> クジラをよりにじむ水彩に・参照を緩めのヒントに・各カット数候補→最良選択＋人間承認の方式で再実施中。
> 本文の「強参照」は当時の設定であり、最新方針は `VIDEO_GENERATION_PLAN.md` を参照。

## 方針改訂（2026-12-22 ユーザー指示）
- 水彩をよりルーズに: 白い紙の余白・ウェットなにじみ・柔らかい輪郭・透明感のある色だまりを許容。
- 参照の強弱: **カット専用参照（`cuts/<Cut>/ref_01.png`, `ref_02.png`）を強い主参照**、
  共通の `backgrounds/`・`characters/`・`props/` は**弱い補助**（画像参照は原則不使用）。
  しずく系カットのみ `props/prop1_rainbow_drop.png` を弱いヒントとして追加。
- 全プロンプトに「列挙した被写体以外を追加しない（no extra people / children / townspeople / crowds）」制約を追加。
- 旧 `assets/style/style_ref_water.png` は削除済み（赤コート女性の混入原因）。

## パイロット6カット結果

| Cut | frames | 尺 | 生成時間 | VLM (style/asset/water/char/presence/comp) | verdict | 備考 |
|---|---:|---:|---:|---|---|---|
| S1-C1 | 209f | 8.708s | 435.7s | 5/5/5/5/5/5 | pass | 町の人物が入る初回失敗を、空の道＋no-extra制約で修正 |
| S2-C1 | 209f | 8.708s | 455.0s | 5/5/5/5/4/5 | pass | 少女・クジラ・水たまり反射を確認 |
| S3-C2 | 124f | 5.167s | 128.1s | 5/5/5/5/4/4 | pass | 少女・少年・クジラ（空）を確認 |
| S6-C1 | 209f | 8.708s | 244.1s | 5/5/5/5/4/4 | pass | ドラゴン・少女・少年・クジラを確認 |
| S12-C1 | 209f | 8.708s | 250.1s | 5/5/5/5/5/5 | pass | 手のひらのしずく＋少女・少年・ドラゴン |
| S12-C3 | 124f | 5.167s | 126.1s | 4/4/4/4/4/4 | pass | しずく・水たまり・3人（少女・少年・ドラゴン） |

- メトリクス: **6/6 OK**（864×480 / 24fps / 規定フレーム数 / 音声ストリームあり）
- VLM監査: **6/6 pass**（`results/pilot_vlm_audit.json`）。VLMが `visible_characters` と
  `missing_expected_characters` に矛盾を返す場合があるため、可視リストと期待キャラを突き合わせて
  矛盾を正規化する処理を `scripts/vlm_audit.py` に追加（`normalization` フィールドに記録）。
- 手動シート確認: 白い紙の余白・にじみ・柔らかい水彩タッチが全カットで確認でき、
  想定外の人物・動物の追加は見当たらない（S1-C1の旧版にあった町の人物は解消）。
- 承認版: `$XEPI_ROOT/verify_film/stages/02_pilot/approved/<Cut>_<seed>_v1.mp4`
- シート: `$XEPI_ROOT/verify_film/stages/02_pilot/sheets/<Cut>_{grid,refs}.jpg`
- 旧設定のS1-C1出力: `$XEPI_ROOT/verify_film/superseded/pilot/`

## 注意・未確認
- 音声の聴取検証はユーザー方針により未実施（音声は素材として保持）。
- Stage 1の28本は改訂前（style anchor＋共通キャラ/背景参照込み）の設定で承認済み。
  Stage 2以降は本改訂方針を適用する。
- XPU Engine reset は2026-12-22 23:03にS2-C1（旧設定）で発生。清浄再起動・クールダウン後、
  新設定の6カットは連続生成で成功（GPUエラーなし）。
- `generate_cuts.py --force` の旧実装は出力ファイルを同prefixでリネームしていたため
  ComfyUIの連番が `_00002_` になりFAIL判定になる問題があった。退避先を
  `$XEPI_ROOT/verify_film/superseded/<stage>/` に変更して修正済み。

## 次の工程
- Stage 3 Wave 1: S1-C2, S2-C2, S3-C1, S4-C1, S4-C2（新方針のプロンプト・強参照で生成）
