# 09 高速モーション短編 検証素材 結果（カタログ型・作品は固めない）— 2026-12-30

計画: [`FAST_MOTION_SHORT_PLAN_ja.md`](FAST_MOTION_SHORT_PLAN_ja.md)（rev4）。評価物: `$XEPI_ROOT/verify_thirdparty/eval/pk_*`／出力 `$XEPI_ROOT/ComfyUI/output/pih3/pk_*.mp4`（39本）／デザイン `$XEPI_ROOT/ComfyUI/input/film_steam/`。

## 1. 結論サマリ

- **36/36 カタログクリップ生成成功・rubric 全件 pass（conditional 0 / fail 0）**、連続性検証 3 本も成功。全 39 runs 成功（wall mean **154.6s**、min 115.1 / max 502.4、失敗 0・GPU エラー 0）。
- **固定画作り（背景実写／人物アニメ）は全方式で成立**: StyleMix の `style_separation` は方式 a/b/c すべて平均 **5.0**（天井）。差が出なかったため、**標準経路で最も単純な方式 (a) R2V refs（キャラ＋背景の 2 参照）を既定に推奨**（b/c も代替可）。
- **カメラ 6 種すべて合格**（`camera_readability` 全件 5）: **crash push-in・snap zoom（急激な寄り）**・whip pan・縦追従・低角追走・俯瞰追走。A2 で条件付きだった whip pan も、混在スタイル・キャラ固定・背景 ref 付きの本条件では pass。
- **パルクール 6 動きすべて合格**（vault / leap / wall-run / slide / roll / climb、mc 全件 5）。
- **起承転結 3 型 × 4 ビート = 12 本すべて合格**（beat_legibility 4–5、1 本のみ mc=3/sg=1: sb2_c4）。
- **連続性**: ハードカットは PSNR 7.1–10.9dB、**I2V 継続（前カット最終フレームを次カット頭に）は 28.2–29.1dB** → 継続方式を採用。
- **デザイン素材 18（背景10・キャラ6・水彩1・透過1）＋合成2＋継続用フレーム3**（計23枚）を生成（`input/film_steam/`、候補2案ずつ `cand/` 36枚）。
- **WF 化（適宜・§10）**: 合格代表 **12 本**を `workflows/09_fast_motion_short/h3_pk_*.json` に生成（＋ミラー）。
- **注意（評価の限界）**: VLM 8B rubric は本バッチで**天井飽和**（ほぼ全項目 5、sb=0/sg=0）し識別力が低い。AI 画像表示も本セッションで使えず AI 目視は未実施。**strips（39枚）とデザイン画像で人間が最終確認**する前提。数値指標（diff等）は合否に不使用。

## 2. 実行・素材

### 2.1 デザイン素材（P1、メイン ComfyUI 8188: Z-Image-Turbo / Qwen-Image 2.1 透過）

| 種別 | 内容 | 枚数 |
|---|---|---:|
| 背景（実写調） | W-A: bg_a1 屋上／bg_a2 市場／bg_a3 時計塔内部／bg_a4 梁・クレーン。W-B: bg_b1 夜の石畳／bg_b2 駅・高架／bg_b3 飛行船ドック。W-C 和風: bg_c1 神社石段・鳥居／bg_c2 城下瓦屋根／bg_c3 温泉街 | 10 |
| キャラ（2Dアニメ） | char_ch1 配達人少女／ch2 青年整備士／ch3 老発明家／ch4 子ども探検家／ch5 機械人形／ch6 猫 | 6 |
| 追加 | char_ch1_watercolor（水彩アニメ）／char_ch1_rgba（透過PNG、alpha 実測 透過83.9%） | 2 |
| 合成（方式b用） | comp_sm_b_wa / comp_sm_b_wb（背景＋キャラ透過合成 864×480） | 2 |
| 継続用フレーム | cont_sb1_c2 / c3 / c4（前カットの最終フレームを次カット頭に渡す I2VA 用） | 3 |

- 各素材 2 候補生成 → c1 を代表、c2 を `cand/` に保存（本制作で差し替え可）。生成プロンプトは `prompts/film_steam/design_*.txt`、`design_manifest.json`。

### 2.2 条件付け・生成（H3 8189, Singularity V3 / 4step + ref2v_turbo_4step / 864×480 124f seed42）

- R2V cond: **`cond_r2v/pk_*.pt` 34本（消さない）**（方式 a/c・camera・parkour・sb・charworld）。
- 方式 b（2本）と SB-1 継続（3本）は I2VA（`run_omni.py` に `SCHEDULE=h3` 追加: first_frame=合成画像/前カット最終フレーム）。
- 実行: P0 prompts/manifest → P1 デザイン → P2 encode 34/34 OK → P3–P5 39 runs（36＋cont 3）。
- 壁時計: 06:36 着手 → 08:50 VLM 完了（約 2h15、モデルロード含む）。

## 3. 群別サマリ（VLM rubric 8B）

| 群 | 本数 | pass/cond/fail | mc | sb | sg | 結果 |
|---|---:|---|---:|---:|---:|---|
| StyleMix（背景実写×人物アニメ） | 6 | 6/0/0 | 5.0 | 0.0 | 0.0 | 3方式×2世界すべて成立（sep=5 全件） |
| Camera（激しいカメラ） | 6 | 6/0/0 | 5.0 | 0.0 | 0.0 | **急寄り（crash push-in / snap zoom）含め全種成立**（cr=5） |
| Parkour（動き） | 6 | 6/0/0 | 5.0 | 0.0 | 0.0 | vault/leap/wall-run/slide/roll/climb 全成立 |
| SB-1（起承転結 逃走型） | 4 | 4/0/0 | 5.0 | 0.0 | 0.0 | beat 4–5 |
| SB-2（発見型・老発明家） | 4 | 4/0/0 | 4.5 | 0.0 | 0.25 | **sb2_c4 のみ mc=3/sg=1/beat=3**（バッチ唯一の非5） |
| SB-3（対決型・整備士×機械人形） | 4 | 4/0/0 | 5.0 | 0.0 | 0.0 | beat 5 |
| キャラ×世界 | 6 | 6/0/0 | 5.0 | 0.0 | 0.0 | 6 キャラすべて成立（和風 W-C 含む） |

- 全 36 本の wall: **mean 146.5s**（min 115.1 / max 502.4＝方式 b の I2VA 初回）。R2V 経路の定常は **122–126s**（864×480/124f/4step）。
- 追加項目（sep=style_separation / sm=stylemix成立 / spr=スプリント描写 / cr=camera_readability / beat=beat_legibility）は全件 5（sb2_c4 のみ beat=3）。

## 4. StyleMix：背景実写 × 人物アニメ（方式 a/b/c）

| ID | 世界 | 方式 | sep | sm | spr | wall s | メモ |
|---|---|---|---:|---:|---:|---:|---|
| sm_a_wa | W-A | a: R2V refs（char＋bg） | 5 | 5 | 5 | 332（初回） | 標準経路・cond 再利用可 |
| sm_b_wa | W-A | b: 合成先頭フレーム I2VA | 5 | 5 | 5 | 502 | 合成画像を作る手間＋I2VA で毎回エンコード |
| sm_c_wa | W-A | c: prompt-only | 5 | 5 | 5 | 115 | 最速だが背景/キャラの固定力は弱い |
| sm_a_wb | W-B | a | 5 | 5 | 5 | 124 | 夜の石畳でも分離成立 |
| sm_b_wb | W-B | b | 5 | 5 | 5 | 382 | 同上 |
| sm_c_wb | W-B | c | 5 | 5 | 5 | 115 | 同上 |

- **方式による品質差は出ず**（sep 5.0 天井）。**既定は (a) R2V refs**（キャラ＋背景の 2 参照でデザインを固定でき、cond を再利用でき、定常 124s）。(b) は合成の手間と 3–4 倍の時間で利点なし。(c) は最速だが本制作では絵柄・背景がブレやすい。
- 背景実写／人物アニメの分離は W-A（昼スチームパンク）・W-B（夜）とも明確で、**混在スタイルは本条件で安定**。

## 5. Camera（激しいカメラ、6種）

| ID | 内容 | cr | メモ |
|---|---|---:|---|
| cam_pushin | 屋上で振り向く → **crash push-in（急激な寄り）** | 5 | 破綻なし・2D/実写分離維持 |
| cam_snapzoom | 肩越し → **snap zoom（顔へ急ズーム）** | 5 | 顔への急ズーム成立 |
| cam_whip | 真鍮ドローン通過 → **whip pan** | 5 | A2 で条件付きだったが本条件では pass |
| cam_tilt | 屋上から跳躍 → **縦追従ティルト** | 5 | — |
| cam_lowtrack | 市場を走る → **低角トラッキング** | 5 | — |
| cam_overhead | 市場を走る → **俯瞰追走** | 5 | — |

- **急寄り 2 種はいずれも成立**（本短編の要件）。whip pan も背景 ref とキャラ固定で改善。いずれも `sb=0`/`sg=0`。

## 6. Parkour（動き 6種、W-A・ch1）

| ID | 内容 | mc | sb | sg |
|---|---|---:|---:|---:|
| mv_vault | 真鍮手すりを片手で越える | 5 | 0 | 0 |
| mv_leap | 屋根の間を大きく跳ぶ | 5 | 0 | 0 |
| mv_wallrun | レンガ壁を走り蹴って飛ぶ | 5 | 0 | 0 |
| mv_slide | 蒸気噴出の下を滑り抜ける | 5 | 0 | 0 |
| mv_roll | 着地→前転→立ち上がる | 5 | 0 | 0 |
| mv_climb | 真鍮パイプ梯子を素早く登る | 5 | 0 | 0 |

- A2 で条件付きだった「実写の宙返り」「ダッシュ」の弱さは、**背景実写＋人物アニメ＋キャラ/背景 ref 固定の本条件では解消**（mc 5 / sb 0 / sg 0）。

## 7. 起承転結（3型×4ビート＝12本・全部 pass）

| 型 | 起 | 承 | 転 | 結 |
|---|---|---|---|---|
| SB-1 逃走型（W-A/ch1） | c1 屋上を走り出す（beat5） | c2 パイプ越え＋跳躍（beat4） | c3 **追手の機械人形が現れ whip＋push-in**（5） | c4 遠い屋根へ大跳躍（5） |
| SB-2 発見型（W-A/ch3 老発明家） | c1 歯車を調べる（5） | c2 蒸気核を持ち上げる（5） | c3 機械が動き出し**急寄り**（5） | c4 歯車の下を滑り抜ける（**beat3/mc3/sg1**） |
| SB-3 対決型（W-B/ch2 整備士） | c1 機械人形と対峙（5） | c2 クレートを越える（5） | c3 配管破裂で滑り落下（5） | c4 転がり立ち上がり跳躍（5） |

- 12 本中 11 本が全項目 5。**唯一の弱い点は sb2_c4**（老発明家が歯車の下を滑る：mc3/beat3/sg1）＝激しい動き＋老齢キャラの組み合わせが難所。**本制作では老齢キャラに slide を割り当てない**のが無難。

## 8. 連続性：ハードカット vs I2V 継続（SB-1）

| 方式 | ペア | 前→次 の PSNR |
|---|---|---:|
| ハードカット（各カット独立生成） | c1→c2 / c2→c3 / c3→c4 | 10.85 / 9.60 / 7.13 dB |
| **I2V 継続**（前カット最終フレームを次カット頭に） | c1→cont_c2 / cont_c2→cont_c3 / cont_c3→cont_c4 | **29.06 / 28.24 / 28.29 dB** |

- 継続は **+19〜21dB** で、カット境界の見た目つながりが明確に良くなる。wall は 153–433s（初回 433s は I2VA 初回ロード込み）。
- **推奨**: 1 分本編は「カット 1 のみ R2V（キャラ＋背景 ref）→ 以降は I2V 継続」で組み、話の転換点だけハードカット。継続 3 本は参考クリップ（`output/pih3/pk_cont_sb1_c*.mp4`）。

## 9. キャラ×世界（6 アーキタイプを 3 世界へ）

| ID | 世界 | キャラ | 動き | mc/sep |
|---|---|---|---|---:|
| cw_ch1 | W-A | 配達人少女 | 屋上ダッシュ | 5/5 |
| cw_ch2 | W-B | 青年整備士 | 駅のベンチを越え走る | 5/5 |
| cw_ch3 | W-A | 老発明家 | 鎖を登る | 5/5 |
| cw_ch4 | **W-C 和風** | 子ども探検家 | 石段を一気に跳ぶ | 5/5 |
| cw_ch5 | W-B | 機械人形（少女型） | 飛行船の渡り板を滑る | 5/5 |
| cw_ch6 | W-A | 猫 | 屋台の下を転がり走る | 5/5 |

- **6 キャラすべて成立**。**和風世界（W-C）でも背景実写×人物アニメが成立**（cw_ch4）。猫・機械人形（人以外）も問題なし → **キャラの型（性別/年齢/人外/機械）の幅が有効**と確認（本編ではデザインを刷新するので、ここで検証したのは「型」であり、個別デザインは引き継がない）。

## 10. デザイン素材の AI 観測（VLM 8B・`pk_design_vlm.json`、17 点）

- 背景 10 点: **photoreal 9/10**。**bg_c2（城下の瓦屋根）は anime2d で不適合**、**bg_b3 は飛行船ドック要求に対し汽船ドック**（内容不一致）。
- キャラ 6 点: **すべて anime2d**、要求一致 4 / 部分一致 2（**char_ch1・char_ch5 はポーズ 2 つが欠け**、三面図のみ）。
- 対応: 各素材は 2 候補（`cand/*_c2.png`）があるので **bg_c2 / bg_b3 / char_ch1 / char_ch5 は cand 差し替え or 再生成**が望ましい（**本編ではゼロベース刷新のため不要**。検証素材として残置）。
- 透過 PNG（char_ch1_rgba）は alpha 実測で背景透過 83.9%（合成方式 b 用に利用可）。

## 11. ワークフロー化（適宜・12 本）

`workflows/09_fast_motion_short/`（正本）＋ `$XEPI_ROOT/ComfyUI/user/default/workflows/09_fast_motion_short/`（ミラー、12/12 一致）:

| WF | 何の代表か |
|---|---|
| `h3_pk_sm_a_wa.json` / `h3_pk_sm_a_wb.json` | StyleMix 既定方式 (a)・W-A（昼）/ W-B（夜） |
| `h3_pk_cam_pushin.json` / `h3_pk_cam_snapzoom.json` / `h3_pk_cam_whip.json` | **急寄り 2 種**＋whip pan |
| `h3_pk_mv_vault.json` / `h3_pk_mv_leap.json` / `h3_pk_mv_wallrun.json` | パルクール代表 3 動き |
| `h3_pk_sb1_c1.json` / `h3_pk_sb2_c1.json` / `h3_pk_sb3_c1.json` | 起承転結 3 型の「起」 |
| `h3_pk_cw_ch1.json` | キャラ×世界の代表 |

- 再生成: `python3 scripts/make_pk_workflows.py`（`prompts/film_steam/pk_manifest.json` の `wf:true` を読む）。`grade_pk.py --set-wf` で合格群から代表を自動選定。Conditional/Fail は 0。strips（39 枚）は `eval/pk_strip_*.png`。

## 12. 制限・注意（人間確認で見てほしい点）

1. **rubric 天井飽和**: VLM 8B がほぼ全項目 5 を返し（sb/sg は全件 0）、**識別力が低い**。良し悪しは **strips（39枚）と実 mp4 の目視**で確認が必要。**AI の画像目視は本セッションでは未実施**（画像表示が使えなかった）。
2. 音声（aac 32kHz/2ch/5.167s）は長さ・形式のみ確認、**内容・口パクは未評価**。
3. デザイン 4 点（bg_c2 / bg_b3 / char_ch1 / char_ch5）は上記の不一致 → 差し替え推奨。
4. sb2_c4（老発明家の slide）はバッチ唯一の弱判定。
5. 本段階は**素材カタログであり作品は未確定**（世界観 3・キャラ 6・方式 3・動き 6・カメラ 6・話型 3 を並べた）。

## 13. 本制作（1 分短編）への推奨レシピ

> **重要（2026-12-30 決定・確定）: 本編はキャラクター・舞台（世界観）デザインを完全にゼロベースで刷新する。**
> 本ファイルのデザイン（世界観 W-A/W-B/W-C、キャラ ch1–ch6、背景 bg_*）と下記の具体名（ch1/ch2/W-A 等）は**検証で成立した例**であり、**本編のキャラ・舞台を指定するものではない**。本編では新規にデザインし直す（方針＝背景実写×人物アニメ、手段＝Z-Image-Turbo / Qwen-Image 2.1）。引き継ぐのは作り方（方式 (a) R2V refs／3 参照で 2 人／I2V 継続／4step Singularity V3／演出指針）のみ。詳細は [`../10_shot_direction/SHOT_DIRECTION_RESULTS_ja.md`](../10_shot_direction/SHOT_DIRECTION_RESULTS_ja.md) §14「本編への引き継ぎ」。

- 構成: **1 カット目のみ R2V refs（方式 a、キャラ＋背景 2 参照）→ 以降 I2V 継続**、転換点でハードカット。
- カメラ: **crash push-in / snap zoom を「転」に配置**、whip pan・縦追従・低角/俯瞰を組み合わせ。
- キャラ: ch1（配達人少女）または ch2（青年整備士）を主役、ch3 老発明家は slide を避ける。猫・機械人形は脇役可。
- 世界: W-A（昼スチームパンク）が最も素材が揃い安定。W-B（夜）も可。W-C（和風）は背景 1 点差し替え後に使用。
- 尺: 864×480/124f/4step で 1 カット約 123s（R2V）・153–170s（I2V）→ 12 カットで実測 30〜40 分。

## 14. 再現・ファイル一覧

- スクリプト: `scripts/make_pk_prompts.py`（prompts/manifest 生成）／`make_film_steam_assets.py`（デザイン生成）／`eval_pk.py`（指標・strips・連続性）／`vlm_pk.py`／`grade_pk.py`（判定・`--set-wf`）／`make_pk_workflows.py`。`run_omni.py` に `SCHEDULE=h3`（I2VA 経路）を追加。
- プロンプト/マニフェスト: `prompts/film_steam/`（design_* 19、pk_* 36、`design_manifest.json`、`pk_manifest.json`）
- デザイン素材: `$XEPI_ROOT/ComfyUI/input/film_steam/`（23 枚＋`cand/` 36 枚）
- cond: **`cond_r2v/pk_*.pt` 34 本（消さない）**
- 出力: `$XEPI_ROOT/ComfyUI/output/pih3/pk_*.mp4` 39 本
- 評価物: `$XEPI_ROOT/verify_thirdparty/eval/pk_*`（metrics / vlm / judgment(+summary) / continuity / walls / design_vlm / strip 39 枚）
- 実行ログ: `$XEPI_ROOT/dl_thirdparty/logs/pk_{encode,run,final}.log`

## 15. 状態

**完了（2026-12-30）** — P0〜P7（プロンプト・デザイン・encode・生成・評価・WF 化・記録・commit/push）自走完遂。人間確認は strips とデザイン画像で（未実施の AI 目視の代替）。**本検証（09・10）は完了。本編はキャラ・舞台をゼロベースで刷新する（10 RESULTS §14）。**
