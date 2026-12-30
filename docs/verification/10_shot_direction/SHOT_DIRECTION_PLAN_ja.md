# 10 演出深度の高いカット バリエーション計画（ショット・ディレクション・カタログ）— 2026-12-30

関連: [`../09_fast_motion_short/FAST_MOTION_SHORT_RESULTS_ja.md`](../09_fast_motion_short/FAST_MOTION_SHORT_RESULTS_ja.md)（09 カタログ） / [`../08_thirdparty_ext/FAST_MOTION_RESULTS_ja.md`](../08_thirdparty_ext/FAST_MOTION_RESULTS_ja.md)（A2） / [`../../workflows/README.md`](../../workflows/README.md) / **結果: [`SHOT_DIRECTION_RESULTS_ja.md`](SHOT_DIRECTION_RESULTS_ja.md)（完了 2026-12-30）**

## 1. 目的

09 カタログの **`pk_cont_sb1_c3` / `pk_cont_sb1_c4`** は「1 カット 5 秒の中で演出が段階的に進む」点が興味深いと評価された。本計画は、**その演出深度（＝1 カット内の演出要素の重なり）を持ちながら、演出の型が異なるカット**を複数パターン揃えることを目的とする。

- 09 は「動き・カメラ・混在スタイル・話型」の**成立可否のカタログ**だった。本 10 は **演出（staging / shot direction）の型**に絞って、深度のあるカットを増やす。
- 作品・あらすじ・キャラの確定は**行わない**（09 同様、本制作で選べる材料として並べる）。固定方針も 09 を継承: **背景＝実写調、人物＝2D アニメ**、864×480/124f（5.17s）/24fps、seed42、Singularity V3 + `ref2v_turbo_4step` 4step。

### 1.1 参照カットの観察（strips 実見・`eval/pk_strip_cont_sb1_c3.png` / `_c4.png`）

| カット | 構成（f0 → f41 → f82 → f123） | 演出要素 |
|---|---|---|
| `pk_cont_sb1_c3` | 屋上の広い俯瞰 → 中景で主人公＋**背後に機械人形が立ち上がる** → 2ショット（顔＋機械人形） → **ゴーグルのドアップ** | 2段カメラ（広い→ドアップ）、新要素の出現、反応の演技、I2V 連続 |
| `pk_cont_sb1_c4` | **顔のドアップ（前カット末）** → 中景で跳び出す → 屋上の空撮ワイド → 市街の俯瞰ワイドへ**引き切り** | 2段カメラ（ドアップ→広い俯瞰）、アクション、I2V 連続 |
| （参考）`pk_sb2_c3` | 歯車 → 歯車＋**光る核（insert）** → 核のドアップ → **老人の驚きの顔（reverse）** | 視線誘導（insert→反応）、2段カメラ、反応 |

→ 「演出深度」＝ **①スケール変化のある 2 段カメラ ②画面内への新要素の出現 ③反応の演技 ④前景/背景のレイヤー（遮蔽・肩越し・通過） ⑤視線誘導（insert→反応→対象） ⑥前カットからの I2V 連続** のうち複数が 1 カットに重なっていること。

## 2. 設計原則

1. **1 カット最低 2 要素**（必須: 「2 段カメラ」または「前景レイヤー」のどちらか ＋ 「出現」または「反応」または「視線誘導」のどちらか）。単発の移動カット（09 の cam_* / mv_* 相当）は作らない。
2. **カメラは必ず 2 段**（例: 広い→ドアップ、ドアップ→引き、顔→ティルトアップ→顔、固定→スナップズーム）。1 段だけの寄り引きは 09 で済み。
3. **反応の演技を必ず入れる**（振り返る・息をのむ・見上げる・目を見開く）。09 は「動き」中心で演技の反応が薄かった。
4. **キャラは 09 の既存デザイン素材**（ch1–ch6）、**背景も既存**（bg_a1–a4, b1–b3, c1–c3）。新規 DL・新規デザイン生成なし。
5. 2 人（主人公＋追手）は **ch5（機械人形）を 2 人目の参照**にすると安定する見込み（F2 / F6）→ 3 参照（ch＋ch5＋bg）は未検証なので、**失敗時は 1 人版（追手はプロンプトのみ）にフォールバック**して記録。
6. I2V 継続（C 群）は**前カットの最終フレームを先頭に**渡す。base が弱い場合は継続も条件付き扱い。

## 3. 検証マトリクス（24 カット：R 6 / I 6 / F 6 / C 3×2）

### 3.1 R 群 — Reveal + Reaction（出現 → 反応 → 寄り）

| ID | 背景 | キャラ | アクション（演出） | カメラ（2段） | 要素 |
|---|---|---|---|---|---|
| `rd_r1_pursuer_night` | b1 (W-B 夜) | ch2 | 背後に機械人形が立ち上がる → 振り返り息をのむ | 広い中景 → 顔へ急寄り | ①②③ |
| `rd_r2_airship_tilt` | a1 (W-A) | ch1 | 頭上を飛行船が通過 → 見上げる → 顔に戻る | 顔 → ティルトアップで飛行船 → 顔へ戻し寄り | ①②③ |
| `rd_r3_floor_gives` | a3 (時計塔内) | ch2 | 足元の鉄板が抜け落ちる → 見下ろす → 落下 | 固定中景 → 真下への急降下視点 | ①②③ |
| `rd_r4_gate_opens` | b2 (駅) | ch5 | 鉄門が開き光が差す → 振り向く | 後ろ姿 → 門へ寄る → 顔へ戻し寄り | ①②③ |
| `rd_r5_steam_reveal` | a2 (市場) | ch1 | 蒸気が晴れると追手が立っている → 息をのむ | 蒸気越しの広い → 晴れた瞬間に寄り | ①②③④ |
| `rd_r6_shadow_wall` | b1 (夜) | ch3 | 壁に巨大な影が伸びる → 振り返る | 壁の影をなぞるパン → 顔へ急寄り | ①②③ |

### 3.2 I 群 — Insert + Eyeline（insert → 反応 → 対象）

| ID | 背景 | キャラ | アクション（演出） | カメラ（2段） | 要素 |
|---|---|---|---|---|---|
| `rd_i1_gear_to_face` | a3 | ch3 | 手元の歯車を回す → 顔を上げる → 光る核へ | insert（手元）→ 顔 → 核へ寄り | ①③⑤ |
| `rd_i2_key_grab` | a2 | ch1 | 鍵が落ちる → 手が掴む → 顔を上げる | 落下追従 → 手元 → 顔へ | ①③⑤ |
| `rd_i3_window_figure` | b2 | ch2 | 窓の人影を見つける → 顔 → 窓へ | 窓の暗中景 → 顔 → 窓へ寄り | ①③⑤ |
| `rd_i4_edge_look` | a4 (梁) | ch1 | 足が梁の縁で止まる → 下を見る | 足元ドアップ → 俯瞰で市街へ引き | ①③⑤ |
| `rd_i5_core_glow` | a3 | ch5 | 胸の核が光る → 顔 → 光が顔を照らす | 胸の insert → 顔 → ドアップ | ①③⑤ |
| `rd_i6_robot_eye_on` | b1 | ch5 | 機械人形の目が点灯 → 主人公が息をのむ | 目のドアップ → 顔へカットイン的に寄る | ①③⑤ |

### 3.3 F 群 — Foreground Layering（遮蔽・通過・肩越し）

| ID | 背景 | キャラ | アクション（演出） | カメラ（2段） | 要素 |
|---|---|---|---|---|---|
| `rd_f1_pipe_through` | a1 | ch1 | 手前のパイプ越しに走り抜ける | パイプ越しの固定 → 抜けた瞬間に並走寄り | ①④ |
| `rd_f2_crossing` | a1 | ch2（＋ch5） | 奥から追手が迫り、手前を主人公が横切る | 奥の追手に固定 → 手前通過で急パン→寄り | ②④ |
| `rd_f3_gear_gap` | a3 | ch3 | 歯車の隙間からのぞく → 歯車が回り隠れる | 隙間の覗き（前景歯車） → 隠れて→再び現れ寄り | ①④ |
| `rd_f4_steam_emerge` | a2 | ch1 | 蒸気の中から走り出てくる | 蒸気越し固定 → 現れた瞬間に寄り | ①④ |
| `rd_f5_birds_flurry` | a1 | ch1 | 鳩が一斉に飛び立つ → その中を走る | 手前を鳥が横切る → 鳥で隠れる→抜けて寄り | ①②④ |
| `rd_f6_ots_pursuer` | a1 | ch1（＋ch5） | 肩越しに追手を見る → 振り返る | OTS 中景 → 肩越しのまま寄る → 顔 | ④③ |

### 3.4 C 群 — Continuity chain（I2V 2 段 × 3 チェーン）

| chain | base（R2V） | cont（I2V：前カット最終フレームから） | ねらい |
|---|---|---|---|
| C1 | `rd_c1a_run`：屋上を全力で走る（横追走） | `rd_c1b_turn`：走りながら振り返る。**追手が屋根の向こうから現れ、カメラが顔へ急寄り** | 09 の c3 型を別キャラ・別演出で |
| C2 | `rd_c2a_reach`：機械の歯車の間に光る核を見つけ手を伸ばす | `rd_c2b_react`：手が触れた瞬間**機械が動き出し、顔へ急寄り** | insert→反応→カメラ急変 |
| C3 | `rd_c3a_gate`：閉じた鉄門の前に立つ（後ろ姿） | `rd_c3b_open`：**門が開き光が差し込む**、振り返る | 静→動の落差＋光の出現 |

- 合計 **24 カット**（R2V 21 ＋ I2V 3）。R2V cond は **`cond_r2v/rd_*.pt` 21 本**（消さない）。

## 4. 評価（AI 観測ゲート）

- **strips**（上段 overview 4 コマ＋下段 速い瞬間の密コマ 8）と数値（diff / lap / block16）は `eval_rd.py`（`eval_a2` 再利用）。
- **VLM rubric（Qwen3-VL-8B）** — 09 は天井飽和したので **0–10 の深度スコア＋厳しめの指示**に変更:
  - `staging_depth`（0–10）: 演出要素の重なり（2段カメラ / 出現 / 反応 / 前景 / 視線誘導）。**5 = 平均的、9–10 は参照級**と明示。
  - `reveal_clarity`（0–5）、`reaction_acting`（0–5）、`camera_dynamics`（0–5）
  - 9 と同じ `motion_complete` / `structural_break` / `smear_ghost` / `style_separation`
  - **参照アンカー**: 同条件で `pk_strip_cont_sb1_c3` / `pk_strip_cont_sb1_c4` も採点し、「参照級（depth ≥ 参照−1）」の判定基準にする。
  - ペア比較はしない（右列バイアス既知）。
- **判定**: `pass` = mc≥3・sb≤2・sg≤2・sep≥3・**staging_depth ≥ 6 かつ（参照平均−1）以上**／`conditional` = 上記未満だが破綻なし／`fail` = mc≤2 or sb≥4。
- **AI 画像確認**: 本セッションは画像表示が使えるので、**strips を AI が実見**して所見（強み/弱み）を結果ドキュメントに書く（人間の最終確認の前段）。

## 5. フェーズ（自走・約 2〜2.5 時間）

| Phase | 内容 | 目安 |
|---|---|---|
| P0 | `make_rd_prompts.py` で 24 プロンプト＋spec＋manifest 生成（`prompts/shot_direction/`） | 5 分 |
| P1 | H3 サーバー起動 → R2V cond 21 本 encode（`cond_r2v/rd_*.pt`） | 25 分 |
| P2 | 生成 24 本（R2V 21 + I2V 3）。I2V は前カット最終フレームを切り出して使用 | 60 分 |
| P3 | `eval_rd.py`：数値・strips・連続性 PSNR（C 群） | 5 分 |
| P4 | H3 停止 → `vlm_rd.py`：24＋参照 2 の採点 | 15 分 |
| P5 | `grade_rd.py`：判定・集計（群別/要素別）・`--set-wf` → `make_rd_workflows.py` で合格分を**都度 WF 化** | 10 分 |
| P6 | 結果ドキュメント `SHOT_DIRECTION_RESULTS_ja.md`（strips 実見の所見含む）＋索引更新 | 20 分 |
| P7 | commit / push | 5 分 |

## 6. ワークフロー化ポリシー（適宜・自走内）

- 合格（pass）は**判定直後に WF 化**（`workflows/10_shot_direction/h3_rd_<id>.json` ＋ `$XEPI_ROOT/ComfyUI/user/default/workflows/` ミラー）。
- 本数目安 **8–12 本**（R/I/F から各 2–3 本、深度スコア上位を優先）。
- **C 群（I2V 継続）は R2V ビルダーの対象外**なので、base カットを WF 化し、継続は「前カット最終フレームを `input/shot_direction/` に書き出して `run_omni.py MODE=i2va`」の手順を結果ドキュメントに記載。
- 再生成: `python3 scripts/make_rd_workflows.py`（manifest の `wf:true` を読む）。

## 7. 自律進行プロトコル（09 と同じ）

- **人間の判断は入れない**（P0→P7 を連続実行）。各フェーズ末に AI 観測ゲート（status/wall、strips 実見、rubric、参照アンカー比較）で合否を出して次へ。
- 止めるのはハード障害のみ（encode 失敗 2 回連続・サーバー起動不可・同一 XPU エラー 2 回連続・時間枠超過）。曖昧なものは「条件付き／記録のみ」で先へ進む。
- **最後に人間が確認**する「最終確認パック」（結果ドキュメント・strips・WF・再現コマンド・commit/push）を用意する。進行は止めない。

## 8. リスク・未決

1. **3 参照（ch＋ch5＋bg）は未検証** → F2 / F6 が失敗したら 1 人版（追手はプロンプトのみ）に差し替えて再実行し、結果を記録。
2. **I2V 継続の連鎖**（C 群）は base の品質が波及 → base が conditional なら継続も条件付き扱いにし、差し替えはしない（記録のみ）。
3. **演出要素が多すぎると破綻**（09 で老発明家の slide が mc3/sg1 だった例）→ 高齢キャラ（ch3）は激しい身体動作ではなく「反応・覗き」中心に割り当て済み。
4. VLM は依然として甘めに出る可能性 → **staging_depth の解像度を 0–10 に上げ、参照アンカーで相対判定**。最終は strips 実見＋人間確認。
5. 音声は今回も形式（長さ/チャンネル）のみ確認、内容は未評価。

## 9. 成果物

- `prompts/shot_direction/`（`rd_*.txt` 24、`rd_specs/`、`rd_manifest.json`）
- `$XEPI_ROOT/cond_r2v/rd_*.pt` 21（**消さない**）／`$XEPI_ROOT/ComfyUI/input/shot_direction/`（I2V 継続用フレーム 3）
- `$XEPI_ROOT/ComfyUI/output/pih3/rd_*.mp4` 24
- `$XEPI_ROOT/verify_thirdparty/eval/rd_*`（metrics / vlm / judgment / strips 24＋anchors）
- `workflows/10_shot_direction/h3_rd_*.json`（pass 分、ミラー付き）
- `docs/verification/10_shot_direction/SHOT_DIRECTION_RESULTS_ja.md`
- スクリプト: `make_rd_prompts.py` / `eval_rd.py` / `vlm_rd.py` / `grade_rd.py` / `make_rd_workflows.py`

## 10. 状態

**完了（2026-12-30・自走）** — 24/24 生成成功、参照級 3 本（depth 6）＋参照−1 3 本、WF 6 本、結果 [`SHOT_DIRECTION_RESULTS_ja.md`](SHOT_DIRECTION_RESULTS_ja.md)。VLM のペア比較は位置バイアスで不可（RESULTS §3）。

- **本編への方針（2026-12-30 決定）**: 本編は**キャラクター・舞台デザインを完全にゼロベースで刷新**する（本書・09 のデザインは検証素材）。引き継ぐのは作り方のみ → RESULTS §14「本編への引き継ぎ」。
