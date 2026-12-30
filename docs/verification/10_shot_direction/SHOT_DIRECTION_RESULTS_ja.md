# 10 演出深度の高いカット 結果（ショット・ディレクション・カタログ）— 2026-12-30

計画: [`SHOT_DIRECTION_PLAN_ja.md`](SHOT_DIRECTION_PLAN_ja.md)。評価物 `$XEPI_ROOT/verify_thirdparty/eval/rd_*`、出力 `$XEPI_ROOT/ComfyUI/output/pih3/rd_*.mp4`（24 本）。

## 1. 結論サマリ

- **24/24 生成成功（fail 0・GPU エラー 0）**。R2V 21 本の wall は **mean 140.2s**（初回ロード込み 342s）、I2V 継続 3 本は 389–511s。
- **構造破綻 0・スメア 0（1 本のみ sg=3）・スタイル分離 sep=5 全件**。背景実写×人物アニメ、2 人カット（3 参照 ch＋ch5＋bg）も安定。
- **「参照級」（depth=6、参照 `pk_cont_sb1_c3` と同点）は 3 本**: `r1_pursuer_night` / `r5_steam_reveal` / `r6_shadow_wall`。
- **「参照−1」（depth=5）が 3 本**: `i2_key_grab` / `f1_pipe_through` / `f4_steam_emerge`。
- 残り 18 本は depth 3–4（**参照の 1.5〜3 点下**）＝ 2 段カメラは動くが、**スケール変化の幅・反応の演技が参照より弱い**。
- **連続性（I2V チェーン）**: PSNR **28.7 / 31.2 / 28.8dB**（無関係カット間 8.1–9.2dB）＝ 09 と同じく継続は強力。
- **WF 化**: `pass`（参照級 3 本）＋`準合格`（参照−1 の 3 本、`near` ラベル付き）＝ **6 本**を `workflows/10_shot_direction/` に生成（ミラー一致）。
- **計測上の重要な発見**: VLM の**絶対スケールは圧縮**（参照アンカー自身が 6/5 点）で、**ペア比較は 24/24 で「画像 1」を選ぶ完全な位置バイアス**（理由文も定型文）→ ペア比較は**使用不可**。判定は strict な depth スコアの**参照相対**（参照平均 5.5 → フロア 6）で行った。

## 2. 実行

| Phase | 内容 | 実績 |
|---|---|---|
| P0 | `make_rd_prompts.py`：24 プロンプト＋spec 21＋manifest | 24 ケース |
| P1 | R2V cond encode（8189） | **21/21 OK**（09:03–09:10、TE ロード込み 7 分） |
| P2 | 生成 24 本（R2V 21＋I2V 3） | **24/24 OK**（09:11–10:22） |
| P3 | `eval_rd.py`：metrics・strips 24・連続性 | 24 strips |
| P4 | `vlm_rd.py`：24＋参照アンカー 2 を strict 採点 | 26 件 |
| P4b | `vlm_rd_pair.py`：参照とのペア比較（左右 2 回） | 24×2＝48 回（**位置バイアス判明**） |
| P5 | `grade_rd.py --set-wf` → `make_rd_workflows.py` | WF 6 本 |
| 合計 | 09:00 着手 → 11:00 完了 | 約 2 時間 |

## 3. 判定ルールと参照アンカーの較正

- VLM rubric（strict）は `staging_depth` 0–10 ＋ `reveal_clarity` / `reaction_acting` / `camera_dynamics`（0–5）＋ 09 と同じ `mc/sb/sg/sep`。「5=平均、9–10 は参照級」と明示して**厳しめ**に採点させた。
- **参照アンカー**（同条件で採点）: `cont_sb1_c3` = **depth 6**（reveal4/react4/cam4）、`cont_sb1_c4` = **depth 5**（3/3/4）→ **平均 5.5**。
  - つまり「参照級」とされる 2 本が VLM では 5–6 点に落ち、**絶対スケールは 1〜4 点ぶん低く圧縮**されている（9–10 を出さない）。
  - → 判定は **参照相対**: `pass` = depth ≥ max(6, 参照平均−1) = **6**、`準合格` = depth = **5**（参照平均−1）、それ以下 = conditional。
- **ペア比較（`vlm_rd_pair.py`）は不成立**: 左右を入れ替えて 2 回聞いても **48/48 で「Image 1」が勝つ**（`ref_first=ref` かつ `cand_first=cand` が全 24 件）。理由文も「Image 1 demonstrates a richer multi-beat staging…」の定型文で、内容を読んでいない。**Qwen3-VL-8B のペア比較は位置バイアスで使えない**（A4 の「右列バイアス」と同根）。結果は `eval/rd_vlm_pair.json` に残置（記録のみ）。

## 4. 24 カット一覧（strict rubric）

| ID | 群 | 世界/キャラ | 要素 | 判定 | depth | mc | sb | sg | sep | rev | rea | cam | wall s |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| r1_pursuer_night | R | W-B / ch2 | 1,2,3 | **pass** | 6 | 4 | 0 | 0 | 5 | 4 | 4 | 4 | 342 |
| r2_airship_tilt | R | W-A / ch1 | 1,2,3 | conditional | 4 | 3 | 0 | 0 | 5 | 3 | 3 | 3 | 131 |
| r3_floor_gives | R | W-A / ch2 | 1,2,3 | conditional | 3 | 3 | 0 | 0 | 5 | 2 | 3 | 2 | 130 |
| r4_gate_opens | R | W-B / ch5 | 1,2,3 | conditional | 4 | 3 | 0 | 0 | 5 | 3 | 2 | 3 | 130 |
| r5_steam_reveal | R | W-A / ch1 | 1,2,3,4 | **pass** | 6 | 3 | 0 | 0 | 5 | 4 | 4 | 4 | 130 |
| r6_shadow_wall | R | W-B / ch3 | 1,2,3 | **pass** | 6 | 4 | 0 | 0 | 5 | 4 | 4 | 4 | 130 |
| i1_gear_to_face | I | W-A / ch3 | 1,3,5 | conditional | 4 | 3 | 0 | 0 | 5 | 3 | 3 | 3 | 130 |
| i2_key_grab | I | W-A / ch1 | 1,3,5 | conditional | 5 | 4 | 0 | 1 | 5 | 3 | 3 | 3 | 128 |
| i3_window_figure | I | W-B / ch2 | 1,3,5 | conditional | 4 | 3 | 0 | 0 | 5 | 3 | 3 | 3 | 129 |
| i4_edge_look | I | W-A / ch1 | 1,3,5 | conditional | 4 | 3 | 0 | 0 | 5 | 3 | 2 | 3 | 128 |
| i5_core_glow | I | W-A / ch5 | 1,3,5 | conditional | 4 | 3 | 0 | 0 | 5 | 3 | 3 | 3 | 129 |
| i6_robot_eye_on | I | W-B / ch5 | 1,3,5 | conditional | 4 | 3 | 0 | 0 | 5 | 3 | 3 | 3 | 129 |
| f1_pipe_through | F | W-A / ch1 | 1,4 | conditional | 5 | 4 | 0 | 0 | 5 | 3 | 3 | 3 | 129 |
| f2_crossing | F | W-A / ch2+ch5 | 2,4 | conditional | 4 | 3 | 0 | 0 | 5 | 3 | 3 | 3 | 136 |
| f3_gear_gap | F | W-A / ch3 | 1,4 | conditional | 4 | 3 | 0 | 0 | 5 | 3 | 3 | 3 | 129 |
| f4_steam_emerge | F | W-A / ch1 | 1,4 | conditional | 5 | 4 | 0 | 0 | 5 | 3 | 3 | 3 | 128 |
| f5_birds_flurry | F | W-A / ch1 | 1,2,4 | conditional | 4 | 3 | 0 | 3 | 5 | 2 | 2 | 3 | 129 |
| f6_ots_pursuer | F | W-A / ch1+ch5 | 3,4 | conditional | 4 | 3 | 0 | 0 | 5 | 3 | 3 | 3 | 136 |
| c1a_run | C1 | W-A / ch1 | - | conditional | 3 | 4 | 0 | 1 | 5 | 1 | 2 | 3 | 128 |
| c1b_turn | C1 | - / ch1 | 1,2,3,6 | conditional | 4 | 3 | 0 | 0 | 5 | 3 | 3 | 3 | 511 |
| c2a_reach | C2 | W-A / ch2 | - | conditional | 4 | 3 | 0 | 0 | 5 | 3 | 3 | 3 | 130 |
| c2b_react | C2 | - / ch2 | 1,2,3,6 | conditional | 4 | 3 | 0 | 1 | 5 | 3 | 3 | 3 | 389 |
| c3a_gate | C3 | W-B / ch1 | - | conditional | 3 | 3 | 0 | 0 | 5 | 0 | 0 | 2 | 129 |
| c3b_open | C3 | - / ch1 | 1,2,3,6 | conditional | 4 | 3 | 0 | 0 | 5 | 3 | 3 | 3 | 406 |

（要素: 1=2段カメラ 2=新要素の出現 3=反応の演技 4=前景レイヤー 5=insert/視線 6=前カットからの継続。rev=reveal_clarity, rea=reaction_acting, cam=camera_dynamics）

## 5. 群別・要素別の傾向

| 群 | n | pass | cond | fail | avg depth | mc | sb | sg |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| R（出現＋反応） | 6 | **3** | 3 | 0 | **4.83** | 3.33 | 0.0 | 0.0 |
| I（insert＋視線） | 6 | 0 | 6 | 0 | 4.17 | 3.17 | 0.0 | 0.17 |
| F（前景レイヤー） | 6 | 0 | 6 | 0 | 4.33 | 3.33 | 0.0 | 0.50 |
| C1 / C2 / C3（継続） | 2×3 | 0 | 6 | 0 | 3.5 / 4.0 / 3.5 | 3.2 | 0.0 | 0.33 |

- **R（出現＋反応）が最も高い**。参照 `cont_sb1_c3` と同じ型（広い → 新要素 → 反応 → 寄り）なので当然ではあるが、**「出現→反応」を 1 カットに入れると depth が上がる**ことは確認できた。
- **I（insert）は反応が弱く 4 止まり**（手元→顔は行くが「顔の演技」が足りない）。**F（前景）は前景そのものは出るが「2段目」が弱い**（`f1`/`f4` の 5 が上限）。`f5_birds_flurry` は鳥で画面が埋まり **smear 3**（唯一の破綻寄り）。
- **C の base カット（a）は「準備カット」なので要素ゼロ → depth 3**（設計どおり）。継続側（b）は 4。
- 要素別 depth: 前景(4)=4.57 ＞ 出現(2)=4.45 ＞ 2段カメラ(1)=4.42 ＞ 反応(3)=4.38 ＞ insert(5)=4.17 ＞ 継続(6)=4.0。**大きな差はなく、組み合わせ数（2 要素より 3 要素）とスケール幅が効く**。

## 6. AI による strips 実見メモ（本セッションで表示できた 7 本＋参照 2 本）

| カット | 実見所見 |
|---|---|
| **参照 `cont_sb1_c3`** | 広い屋上 → 中景（背後に追手） → 2ショット → ゴーグルのドアップ。**スケール幅が最大**（全体→顔のみ） |
| **参照 `cont_sb1_c4`** | 顔ドアップ → 中景 → 屋上空撮 → 市街の俯瞰。**寄り→引きの逆向き 2 段** |
| `r1_pursuer_night` | 夜の石畳の広い（人物小）→ 追手の巨大な時計塔型ロボが背後に → **驚き顔のドアップ**。参照に近い型 |
| `r4_gate_opens` | 後ろ姿（門）→ 門が開き光 → 振り返って顔。**「背→正面」の反転**が明快 |
| `i2_key_grab` | 落ちる鍵（空）→ 手が掴む → 顔を上げる。**insert の 3 ビート**が明快 |
| `i4_edge_look` | ブーツのドアップ → 足元 → 引きで梁の上 → 俯瞰で市街。**寄り→引きが効いている** |
| `f2_crossing` | 手前の主人公・奥の機械人形が**別々のアニメキャラとして描き分け**（3 参照成功）。手前通過で画面が切り替わる |
| `c1b_turn` | 中景 → 振り返り → 背後の機械人形 → **目のドアップ**。参照 `c3` とほぼ同型（ただし**開始が中景で、参照の「広い」が無い**） |
| `c2b_react` | 手元（光る核）→ 身を乗り出す → 驚き → 顔のドアップ |

→ 参照級との差は主に **(a) 開始フレームが広くない（スケール幅が小さい）**、**(b) 反応の表情が小さい／短い**。`r1`/`r5`/`r6` は両方を満たしたので 6 点。

## 7. 連続性（C 群・I2V チェーン）

| 種類 | ペア | PSNR（前カット末 → 次カット頭） |
|---|---|---:|
| I2V チェーン | c1a_run → c1b_turn | **28.73 dB** |
| I2V チェーン | c2a_reach → c2b_react | **31.16 dB** |
| I2V チェーン | c3a_gate → c3b_open | **28.80 dB** |
| 無関係カット（基準） | c1a → c2a / c2a → c3a / c3a → c1a | 8.11 / 9.24 / 9.10 dB |

- 09 と同じく、継続は **+20dB 前後**でつながる。**「準備カット（a）→ 演出カット（b）」の 2 段構成**は本制作のカット割りにそのまま使える。
- I2V の wall は 389–511s（初回 511s は I2VA 初回ロード込み）。

## 8. 参照級に必要な条件（本バッチの分析）

参照 `cont_sb1_c3` と本バッチの差を分解すると、depth 6 を得た 3 本（r1/r5/r6）に共通するのは:

1. **開始が広い**（人物が画面の 1/4 以下）→ 最後がドアップ。**スケール比が 4 倍以上**。
2. **画面に新しい要素が入る**（追手のロボ、晴れた蒸気、壁の影）。単なる自キャラの移動では depth が上がらない。
3. **反応の演技が読める**（振り返る・息をのむ・見開き）。`reaction_acting` が 4 のときだけ depth 6。
4. 2 要素より **3 要素**（r5 は 1,2,3,4 の 4 要素、f5 は鳥で画面が埋まり逆効果）。

→ **次ラウンド（round 2）のプロンプト指針**: 「①カット頭は必ず広い俯瞰/全景（人物は小さく）→ ②中盤で新要素が現れる → ③終盤で顔のドアップ」「反応は 1 秒以上見せる（驚き顔のホールド）」「前景は 1 回だけ、画面を覆い尽くさない」。

## 9. ワークフロー化（6 本・合格＋準合格）

`workflows/10_shot_direction/`（正本）＋ `$XEPI_ROOT/ComfyUI/user/default/workflows/10_shot_direction/`（ミラー、diff 一致）:

| WF | 群 | depth | 内容 |
|---|---|---:|---|
| `h3_rd_r1_pursuer_night.json` | R | 6 | 夜の石畳：背後に追手が立ち上がる → 振り返り → 急寄り（参照級） |
| `h3_rd_r5_steam_reveal.json` | R | 6 | 市場：蒸気が晴れると追手 → 息をのむ（参照級） |
| `h3_rd_r6_shadow_wall.json` | R | 6 | 夜の壁：巨大な影が伸びる → 振り返り → 急寄り（参照級） |
| `h3_rd_i2_key_grab.json` | I | 5 | 落ちる鍵 → 手が掴む → 顔（参照−1） |
| `h3_rd_f1_pipe_through.json` | F | 5 | パイプ越しの固定 → 抜けて並走（参照−1） |
| `h3_rd_f4_steam_emerge.json` | F | 5 | 蒸気の中から出現 → 寄り（参照−1） |

- 条件: Singularity V3 / `ref2v_turbo_4step`@1.0 / 4step / 864×480・124f・seed42 / R2V cond `cond_r2v/rd_*.pt`。
- **C 群（I2V 継続）は R2V ビルダー対象外**なので WF にしていない。手順:
  1. `ffmpeg` or `$XEPI_ROOT/.venv/bin/python` で前カット最終フレームを `input/shot_direction/cont_<id>.png` に保存
  2. `MODE=i2va FIRST=shot_direction/cont_<id>.png PROMPT_FILE=prompts/shot_direction/rd_<id>.txt SCHEDULE=h3 STEPS=4 UNET=Minimax-h3_Singularity_ref2va_v3_pruned_int8.safetensors LORA=minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors python3 scripts/run_omni.py rd_<id> 864 480 124 42`
- WF 再生成: `python3 scripts/make_rd_workflows.py`（`rd_manifest.json` の `wf:true`）。

## 10. 制限・注意（人間確認で見てほしい点）

1. **VLM 8B の採点は絶対スケールが圧縮**（参照が 5–6）で、**ペア比較は完全な位置バイアスで使用不可**。depth の数値は「同一ラン内の相対順位」として読んでください。
2. **AI の strips 実見は 24 本中 7 本**（＋参照 2 本）。残り 17 本は VLM の数値のみ。**最終確認は `eval/rd_strip_*.png` 24 枚の目視**をお願いします。
3. **音声**（aac 32kHz/2ch/5.167s）は形式のみ確認、内容は未評価。
4. `f5_birds_flurry` は鳥で画面が埋まり **smear 3**（唯一の破綻寄り）。鳥は「画面の一部を横切る」程度に留めるのが安全。
5. **3 参照（ch＋ch5＋bg）は成功**（`f2_crossing` で 2 人が別々のアニメキャラとして描き分けられた）→ 2 人カットの標準手段として使える。
6. depth 3–4 の 18 本は「演出は動くが参照より浅い」。**round 2 で改善可能**（§8 の指針）。

## 11. ファイル一覧・再現

- プロンプト/spec/manifest: `prompts/shot_direction/`（`rd_*.txt` 24、`rd_specs/` 21、`rd_manifest.json`）
- cond: **`$XEPI_ROOT/cond_r2v/rd_*.pt` 21 本（消さない）**／I2V 継続用フレーム `$XEPI_ROOT/ComfyUI/input/shot_direction/cont_*.png` 3
- 出力: `$XEPI_ROOT/ComfyUI/output/pih3/rd_*.mp4` 24
- 評価物: `$XEPI_ROOT/verify_thirdparty/eval/rd_{metrics,vlm,vlm_pair,judgment,rows,continuity}.json`、`rd_strip_*.png` 24、ログ `rd_{eval,vlm,vlm_pair}.log`
- 実行ログ: `$XEPI_ROOT/dl_thirdparty/logs/rd_{run,final}.log`、`$XEPI_ROOT/verify_thirdparty/rd_results.jsonl`
- スクリプト: `scripts/make_rd_prompts.py` / `eval_rd.py` / `vlm_rd.py` / `vlm_rd_pair.py` / `grade_rd.py` / `make_rd_workflows.py`
- WF: `workflows/10_shot_direction/h3_rd_*.json`（6 本、ミラー付き）

## 12. 次の一手（提案）

- **round 2（8〜12 本）**: §8 の指針（広い → 新要素 → 反応ホールド → ドアップ）で R 型を増やし、I/F は「2段目のスケール変化」を足す。所要 約 50 分。
- **演出の型を増やす**: 参照 `c4` 型（ドアップ → 引きの大俯瞰）は今回 1 本も作っていない（`i4` が近いが depth 4）。**引き型**を round 2 に入れる価値が高い。
- 09 の 12 WF（急寄り・パルクール）＋本 6 WF（演出）＋C の連続手順で、**1 分短編のカット割り（広い→寄り→継続）が組める**状態。

## 13. 状態

**完了（2026-12-30・自走）** — P0〜P7 完遂（24/24 生成・評価・WF 6 本・記録・commit/push）。**この検証（09・10）は完了**。

## 14. 本編への引き継ぎ（2026-12-30 決定・確定）

- **本編（1 分の高速モーション短編）は、キャラクター・舞台（世界観）デザインを完全にゼロベースで刷新する。**
  - `$XEPI_ROOT/ComfyUI/input/film_steam/` のデザイン（世界観 W-A/W-B/W-C、キャラ ch1–ch6、背景 bg_*、透過 char_ch1_rgba、合成 comp_*）と `prompts/film_steam/` のデザイン記述は**すべて検証用の素材**であり、**本編では使用しない**（参照・比較用として残置のみ）。
  - 本編のキャラ・舞台は**新規にデザインし直す**（生成手段は Z-Image-Turbo / Qwen-Image 2.1（透過 PNG）、手順は 09 の `make_film_steam_assets.py` を参考）。検証時の「背景実写×人物アニメ」の**方針だけ**を継承する。
- **引き継ぐのは「作り方」だけ**（キャラ・世界の指定ではない）:
  1. 画作り: **背景＝実写調、人物＝2D アニメ**（`style_separation` 5 が全 24 本で成立）
  2. 参照: **方式 (a) R2V refs**（キャラ＋背景の 2 参照）。2 人カットは **3 参照（キャラ2＋背景）** で成立（`f2_crossing`）
  3. 条件: Singularity V3 / `ref2v_turbo_4step` / 4step / 864×480・124f・seed42（R2V 定常 124–130s）
  4. 連続: **前カット最終フレーム → I2V 継続**（PSNR 28–31dB）／転換点はハードカット
  5. 演出: **①頭は広い俯瞰（人物小）→ ②中盤で新要素 → ③反応を 1 秒ホールド → ④最後に顔のドアップ**（depth 6 の条件）。**引き型（c4 型）**も有効
  6. カメラ: 急寄り（crash push-in / snap zoom）・whip pan・縦追従・低角/俯瞰（09 の WF 12 本）
  7. パルクール: vault / leap / wall-run / slide / roll / climb（09）
- **09 §13 の「推奨レシピ」にある ch1/ch2/W-A などの具体名は「検証で成立した例」であり、本編のキャラ・舞台を指定するものではない**（本決定により読み替え）。
- 本編の検証素材として使える WF: `workflows/09_fast_motion_short/`（12 本）、`workflows/10_shot_direction/`（6 本）。ただし **WF 内の参照画像・cond は旧デザインに紐づく**ため、新デザインでは **cond の再エンコードが必要**（`scripts/encode_r2v_cond.py`）。
