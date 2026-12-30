# 09 高速モーション短編の検証素材計画（カタログ型・作品は固めない）— 2026-12-30（rev2）

関連: [`../08_thirdparty_ext/FAST_MOTION_RESULTS_ja.md`](../08_thirdparty_ext/FAST_MOTION_RESULTS_ja.md)（A2） / [`../08_thirdparty_ext/THIRD_PARTY_EXT_RESULTS_ja.md`](../08_thirdparty_ext/THIRD_PARTY_EXT_RESULTS_ja.md) §9.6 / [`../07_3min_silent_film/`](../07_3min_silent_film/) / [`../../workflows/README.md`](../../workflows/README.md) / **結果: [`FAST_MOTION_SHORT_RESULTS_ja.md`](FAST_MOTION_SHORT_RESULTS_ja.md)（完了 2026-12-30）**

改訂: 初版 2026-12-30（「真鍮の心臓」12カットの固定コンセプト）→ **同日 rev2: この検証段階では作品を確定しない。キャラ・世界観・動き・カメラ・話型は「幅（複数パターン）」で揃え、本制作で選んで固められるようにする** → rev3: WF 化「適宜」＋完全自走ルール → **実行完了（2026-12-30・自走、結果は上記 RESULTS）**。

## 1. 目的（この段階では作品を固めない）

- **早い動き（パルクール）を全編に使う約1分の短編**を作るための **検証素材を「カタログ」として複数パターン揃える**。世界観・キャラ・動き・カメラ・話の型・混在スタイル方式を**幅広く用意**し、本制作の段階で選んで固定できるようにする。
- 作品のあらすじ・主人公・12カット割り・最終ルックは**本段階で決めない**。本計画では「どの組み合わせが成立するか」「何が弱いか」の**特性表（カタログ）**を作る。
- 前提知見: A2 で Singularity V3 は速い動き全般に強い（pass 36/45）。条件付きは ロボット（smear）・実写宙返り（sb=2）・ダッシュ（smear）・whip pan（smear）・実写スピン。→ 本検証はその回避/採用判断も含む。
- 本計画の範囲: デザイン素材（背景・キャラ複数案）、条件付け、**要素別の検証クリップ（複数パターン、計36本）**、評価カタログ。**本編（1分）の本生成・編集は次段階**。
- **固定の画作り（本検証・本制作とも変えない）**: **背景・環境＝実写調（photorealistic live-action cinematic）／人物（キャラ）＝アニメ（2D cel-shaded 既定）**。この混在は全 36 ケース共通の制約とし、`style_separation`（人物アニメ／背景実写の分離度）を必須評価項目にする（§3.1・§5）。水彩キャラはアニメ表現の派生（比較用 1 本）で、**実写人物は対象外**。

## 2. 世界観・キャラクターのバリエーション（幅を持たせる）

### 2.1 世界観パターン（3案・背景は実写調）

| ID | 世界観 | 背景プレート（各1-2候補→選定） |
|---|---|---|
| **W-A** | スチームパンク（朝霧〜夕景、真鍮・煙突・飛行船） | A1 屋上連なり／A2 市場通り／A3 時計塔内部（歯車）／A4 空中の梁・クレーン |
| **W-B** | スチームパンク **夜**（ガス灯・蒸気機関車・雨の石畳） | B1 夜の石畳通り／B2 駅・高架橋／B3 飛行船ドック |
| **W-C** | **和風**スチームパンク（鳥居・瓦屋根・桜＋蒸気機関） | C1 神社の石段・鳥居／C2 城下の瓦屋根／C3 温泉街の路地 |

### 2.2 キャラクターアーキタイプ（6案・2Dアニメ、`<Picture 1>` 用）

| ID | キャラ | 要点 |
|---|---|---|
| **CH-1** | 配達人少女 | ショート黒髪/三つ編み、真鍮ゴーグル、革ジャン、サッチェル |
| **CH-2** | 青年整備士 | 作業服・工具ベルト・ゴーグル頭乗せ |
| **CH-3** | 老発明家 | 白髭・丸眼鏡・ロングコート・杖 |
| **CH-4** | 子ども探検家 | 帽子・小柄・背負い鞄 |
| **CH-5** | 機械人形 | 真鍮のアンドロイド（少女/少年風）、関節に歯車 |
| **CH-6** | 猫（相棒） | スチームパンクの首輪・ゴーグル |

- 各キャラ: **三面図＋ポーズ2–3のシート**（2候補生成→1選定）。**表示スタイルは 2 種**を用意: `cel`（2Dセル、既定）と `watercolor`（水彩**アニメ**、比較用に CH-1 のみ追加）。いずれも人物はアニメであり、実写人物は作らない（背景のみ実写）。

### 2.3 その他の軸（幅）

- **混在スタイル方式（3）**: (a) R2V refs（キャラ＋背景プレート）／(b) 合成先頭フレーム I2VA（背景にキャラ透過PNGを合成）／(c) prompt-only 混在
- **パルクール動き（6）**: vault（飛び越え）/ leap（跳躍）/ wall-run（壁走り）/ slide（滑り込み）/ roll（受け身・くぐり）/ climb（よじ登り）
- **カメラ（6）**: crash push-in（走り寄り）/ snap zoom（瞬時ズーム）/ whip pan（急パン）/ vertical tilt follow（縦追従）/ low-angle tracking（低角追走）/ overhead tracking（俯瞰追走）
- **起承転結の型（3型 × 4ビート）**: 逃走型／発見型／対決型（下記 3.4）

## 3. 検証マトリクス（複数パターン・計 36 本）

共通条件: **864×480 / 124f / seed42 / 4step + `ref2v_turbo_4step` / Singularity V3**（A2 と同一）。テキストは英語プロンプト。

### 3.1 StyleMix（背景実写 × 人物アニメ、3方式 × 2世界 = 6本）

| ID | 方式 | 内容 |
|---|---|---|
| `pk_sm_a_wa` | (a) R2V refs | CH-1（anime）＋ W-A 背景プレートを `<Picture 2>` に。プロンプトで「人物=2Dセルアニメ／背景=実写調」 |
| `pk_sm_b_wa` | (b) 合成先頭フレーム I2VA | W-A 背景＋CH-1 透過合成の静止画を first_frame に |
| `pk_sm_c_wa` | (c) prompt-only | ref なし・プロンプトのみで混在指定 |
| `pk_sm_a_wb` | (a) | W-B（夜）で同様 |
| `pk_sm_b_wb` | (b) | W-B（夜）で同様 |
| `pk_sm_c_wb` | (c) | W-B（夜）で同様 |

→ 3方式の優劣と `style_separation` を比較し、**本制作の既定方式を決定**（世界差 A/B も見る）。

### 3.2 カメラパターン（6本・W-A ＋ CH-1、屋上/市場）

| ID | カメラ | 内容 |
|---|---|---|
| `pk_cam_pushin` | crash push-in | 被写体へ走り寄る急寄り |
| `pk_cam_snapzoom` | snap zoom | 瞬時にズームイン（急激な寄り） |
| `pk_cam_whip` | whip pan | 急パンで被写体/対象へ |
| `pk_cam_tilt` | vertical tilt follow | 縦方向の追従（跳躍・落下） |
| `pk_cam_lowtrack` | low-angle tracking | 低角の追走 |
| `pk_cam_overhead` | overhead tracking | 俯瞰の追走 |

### 3.3 パルクール動きパターン（6本・W-A ＋ CH-1）

| ID | 動き | 内容 |
|---|---|---|
| `pk_mv_vault` | vault | 配管・手すりを飛び越える |
| `pk_mv_leap` | leap | 屋根の隙間を跳び越える |
| `pk_mv_wallrun` | wall-run | 壁を蹴って壁走り→別屋根へ |
| `pk_mv_slide` | slide | 蒸気噴出の下を滑り込む |
| `pk_mv_roll` | roll | 着地受け身→即ダッシュ／歯車の下をくぐる |
| `pk_mv_climb` | climb | パイプ・梯子を素早くよじ登る |

### 3.4 起承転結の型（3型 × 4ビート = 12本）

| 型 | 起（beat1） | 承（beat2） | 転（beat3） | 結（beat4） |
|---|---|---|---|---|
| **SB-1 逃走型** | 屋上で走り出す（ダッシュ） | 障害を越えて逃げる（vault→leap） | 追手登場＋**急激な寄り**（whip pan→push-in） | 大跳躍で振り切る（leap） |
| **SB-2 発見型** | 静かな場所で何かを見つける（clock塔内） | 手に取る・調べる（close-up） | 仕掛け始動＋**急激な寄り**（snap zoom） | 爆発的アクションで脱出（slide→dash） |
| **SB-3 対決型** | 対峙（低角・間） | 駆け引きのパルクール（wall-run） | 危機・落下＋**急激な寄り** | 逆転の跳躍（leap→roll） |

- 環境/キャラ: SB-1=W-A＋CH-1、SB-2=W-A 時計塔＋CH-3、SB-3=W-B ＋ CH-2（世界・キャラも分散）。
- **連続性検証**: SB-1 の 4 ビートを **I2V 継続（前カット最終フレーム→次カット先頭）** で連結する方法を 2 通り（`cond_i2v` 継続 / ハードカット対照）で評価。SB-2/3 はハードカット前提。
- 型の評価: `beat_legibility`（VLM: 「このクリップは beat の役割（起/承/転/結）として読めるか」0–5）。

### 3.5 キャラクター × 世界の組合せ（6本）

| ID | キャラ | 世界・内容 |
|---|---|---|
| `pk_cw_ch1` | CH-1 少女 | W-A 屋上をダッシュ（基準） |
| `pk_cw_ch2` | CH-2 青年整備士 | W-B 駅ホームで vault |
| `pk_cw_ch3` | CH-3 老発明家 | W-A 時計塔で climb |
| `pk_cw_ch4` | CH-4 孩子 | W-C 神社の石段で leap |
| `pk_cw_ch5` | CH-5 機械人形 | W-B 飛行船ドックで slide |
| `pk_cw_ch6` | CH-6 猫 | W-A 市場で roll・ダッシュ |

**合計**: StyleMix 6 ＋ Camera 6 ＋ Parkour 6 ＋ 起承転結 12 ＋ キャラ×世界 6 = **36 本**（＋必要なら水彩キャラ比較 1–2 本）。

## 4. 揃える検証素材

### 4.1 デザイン素材（生成: メイン ComfyUI 8188: Z-Image-Turbo / Qwen-Image 2.1）

- **背景プレート 10 枚**（W-A×4: A1–A4／W-B×3: B1–B3／W-C×3: C1–C3）。各 **2 候補**生成（1536×864 か 1024²→16:9 トリム）→ VLM 説明で内容確認 → 代表 1 枚を `$XEPI_ROOT/ComfyUI/input/film_steam/bg_<id>.png` へ。プロンプトは `photorealistic live-action cinematic steampunk`（W-C は和風: torii, tiled roofs, cherry blossoms + steam machinery）。
- **キャラクターシート 6 種**（CH-1〜CH-6、2D cel-shaded anime、三面図+ポーズ 2–3）＋ **CH-1 の水彩版**（比較用 1）。各 2 候補 → 代表を `input/film_steam/char_<id>.png`。**透過 RGBA 版**（特に CH-1）を Qwen-Image 2.1 の透過生成で作成（`char_<id>_rgba.png`）。
- **合成画像（方式 (b) 用）** `input/film_steam/comp_<case>.png`: 背景プレートへキャラ透過を合成（PIL、864×480）。StyleMix b 用 2 + 他の (b) 使用ケース分（必要数）。
- 追加: 小物（蒸気核など）は任意。デザインは**本制作で選べるよう候補画像も残す**（`input/film_steam/cand/`）。

### 4.2 プロンプト／仕様（`prompts/film_steam/`）

- `scripts/make_pk_prompts.py` が生成: 各検証ケースの `pk_*.txt`、`pk_manifest.json`（id, group, 世界, キャラ, 方式, 動き, カメラ, beat, refs, cond_name, 期待役割）。
- テンプレ: A2 の `a2_fast_motion` 形式を踏襲し、**混在スタイル文**（「人物は 2D セルアニメ、背景・環境は実写調スチームパンク」等）と**カメラ文**（例: `the camera snaps into a rapid zoom-in on the subject`）を明記。
- 方式 (b) は I2VA 用 spec（first frame = comp 画像）を別に持つ。

### 4.3 条件付け（cond）と命名

- R2V cond 名 `cond_r2v/pk_<case>.pt`（**消さない**）。方式 (a) は `images=[char, bg]` の 2 ref、方式 (c) は images なし。
- 方式 (b) は R2V cond ではなく **I2VA**（`cond_frame/` 系または I2V 条件）を使う。既存の I2V 条件付けユーティリティ/`H3I2VCondLoad` 経路を P2 で確認して実装（`scripts/encode_i2v_cond.py` 等）。
- 継続（3.4）: 前カット最終フレームを `cond_i2v`/`cond_frame` で次カット頭に使う（既存 `H3I2VCondLoad` ルート）。
- 予定 cond 数: R2V 約 30（StyleMix a/c 4、Camera 6、Parkour 6、SB 12、char×world 6 の一部）＋ 方式 b / 継続用の I2V 系 数本。

### 4.4 検証クリップ（計 36 本、必要なら +1–2）

- 出力: `output/pih3/pk_*.mp4`、結果 `$XEPI_ROOT/verify_thirdparty/pk_results.jsonl`、評価 `eval/pk_*`。
- StyleMix 6 / Camera 6 / Parkour 6 / SB 12 / char×world 6。失敗ケースは方式・プロンプトを変えて最大 2 回再試行（ハード障害でない限り先へ進む）。

## 5. 評価（AI 観測ゲート）

- **A2 rubric 継承**（motion_complete, speed_power, structural_break, smear_ghost, temporal_consistency, subject_preservation, style_match）＋ **追加 3 項目**:
  - `style_separation`（0–5）: 人物アニメ／背景実写が分離できているか（StyleMix 判定の主指標）
  - `camera_readability`（0–5）: 意図したカメラ（急寄り/whip pan/追従/俯瞰…）が読み取れるか
  - `beat_legibility`（0–5、SB 群のみ）: そのクリップが beat の役割（起/承/転/結）として読めるか
- **判定（暫定）**:
  - 一般: motion_complete ≥3 かつ structural_break ≤2 かつ smear_ghost ≤2
  - StyleMix: 上記＋ **style_separation ≥3**（3 方式で比較し最大の方式を採用候補）
  - Camera: ＋ **camera_readability ≥3**
  - SB: ＋ **beat_legibility ≥3**
  - 継続: 前カット最終フレーム vs 次先頭フレームの PSNR（目安 ≥20dB）＋VLM「同一シーン継続」yes
- 集計: **カタログ表**（世界・キャラ・方式・動き・カメラ・型 ごとの成立/弱み/回避メモ）。
- 記述指標（diff 等）は合否に使わない（A0-4 §9.6）。AI 画像表示が使えない場合は VLM＋strips（`eval/pk_strip_*.png` 保存、人間最終確認）。

## 6. フェーズ・スケジュール（自走・約 3.5 時間）

| 段階 | 内容 | 目安 |
|---|---|---:|
| P0 | 計画確定・`scripts/make_pk_prompts.py`（36 ケース＋デザイン用プロンプト/manifest） | 20分 |
| P1 | **デザイン素材**: 背景 10×2 候補、キャラ 6×2 候補（＋CH-1 水彩/透過）→ VLM 確認 → 代表選定（**メイン ComfyUI 8188**、H3 停止） | 50分 |
| P2 | 条件付け: R2V cond 約 30 本 encode ＋ 方式(b)/継続用の I2V spec・合成画像作成 | 35分 |
| P3 | StyleMix 6 本 ＋ Camera 6 本 → 合格分は**都度 WF 化**（§10） | 40分 |
| P4 | Parkour 6 本 ＋ キャラ×世界 6 本 → 合格分は**都度 WF 化** | 40分 |
| P5 | 起承転結 12 本（SB-1 は I2V 継続/ハードカット両方）→ 合格分は**都度 WF 化** | 35分 |
| P6 | 評価（rubric・strips・継続 PSNR）・カタログ集計・方式/パターンの採否記録 | 40分 |
| P7 | 結果ドキュメント・WF（適宜・合格分）・README 更新・commit/push | 30分 |
| — | **合計** | **約 4 時間** |

- **ワークフロー化は適宜（自走内・§10）**: 各フェーズの判定直後に、合格ケースはその場で `wf: true` にして WF 生成・ミラー・README 反映（P7 まで待たない。人間の承認も待たない）。
- 資源: **新規DLなし**（H3: Singularity V3 + `ref2v_turbo_4step`／デザイン: Z-Image-Turbo・Qwen-Image 2.1 既存）。**8188 と 8189 は同時起動しない**。HDD 空き 1.4TB。
- 注意: A0-4 の DEVICE_LOST 教訓 → 864×480 から。XPU エラー後は 10 分待って再起動。VLM は H3 停止後に実行。TE ロード後はクリーン再起動してから生成。

## 7. 成果物

- **デザイン素材（幅）**: `$XEPI_ROOT/ComfyUI/input/film_steam/` — `bg_{a1..a4,b1..b3,c1..c3}.png`（10）、`char_{ch1..ch6}.png`＋`char_ch1_watercolor.png`＋`char_*_rgba.png`、`comp_*.png`、候補 `cand/`
- **プロンプト/manifest**: `prompts/film_steam/pk_*.txt`（36）、`pk_manifest.json`、デザイン用 `design_*.txt`
- **cond**: `cond_r2v/pk_*.pt`（約30、**消さない**）＋方式(b)/継続の I2V 条件（`cond_i2v/` 等）
- **検証クリップ**: `output/pih3/pk_*.mp4`（36本＋継続用）、評価 `eval/pk_metrics.json`・`pk_vlm.json`・`pk_judgment.json`・`pk_strips/`・`pk_continuity.json`
- **結果ドキュメント**: **`09_fast_motion_short/FAST_MOTION_SHORT_RESULTS_ja.md`** — カタログ表（世界・キャラ・方式・動き・カメラ・型ごとの成立/条件付き/不成立＋所見）、StyleMix 既定方式の推奨、本制作向けの「選べる選択肢一覧（幅）」、未検証事項
- **スクリプト**: `scripts/make_pk_prompts.py`、`scripts/make_film_steam_assets.py`（デザイン生成ドライバ、既存 `run_comic.py` 使用）、`scripts/eval_pk.py`、`scripts/vlm_pk.py`、`scripts/grade_pk.py`、`scripts/make_pk_workflows.py`（WF 化、§10）
- **検証済み WF（適宜・合格分／§10）**: `workflows/09_fast_motion_short/h3_pk_<id>.json`（正本＋`$XEPI_ROOT/ComfyUI/user/default/workflows/09_fast_motion_short/` ミラー）＋`workflows/README.md` 更新
- **本制作への引き継ぎ**: 世界観3×背景10・キャラ6・混在3方式の比較・動き6・カメラ6・起承転結3型の結果 → 次段階で「作品」を選んで固定

## 8. 自律進行プロトコル（A1/A2 と同じ）

- **人間の判断は入れない（完全自走・完遂まで）**: P0→P7 を連続実行。各フェーズ末に **AI 観測ゲート**（status/wall、rubric、style_separation/camera_readability/beat_legibility、VLM 記述、strips、継続 PSNR）で合否を判定し次へ。曖昧なら「条件付き／記録のみ」で先へ。
- **WF 化・commit/push も自走内（人間の承認を待たない）**: 合格ケースは判定直後に AI が都度 WF 化（§10）し、ミラー・README 更新・最終 commit/push まで自動で行う。**人間の判断を待たずに完遂**する。
- **停止はハード障害のみ**: 生成失敗連続2回／ロード不可／同一 XPU エラー2回連続／時間枠超過。
- **最後に人間が確認する（完了後のみ・進行を止めない）**: 最終確認パック = `FAST_MOTION_SHORT_RESULTS_ja.md`／デザイン候補＋strips／評価 JSON／WF／再現コマンド／commit・push。
- P7 完了条件: 結果ドキュメント（カタログ）・**WF（適宜・合格分）**・README 更新・**commit/push** まで自走で完遂。

## 9. リスク・未決（計画時点）

- **混在スタイルは未検証**（背景実写×人物アニメ）→ StyleMix 6 本で 3 方式×2 世界を比較し既定方式を決定。
- **急激な寄り**: A2 の whip pan は smear=3。`crash push-in` と `snap zoom` を検証し、不可なら短い寄り・カット割りで回避。
- **実写宙返りは sb=2 の既知リスク** → 跳躍/回転は 3D 寄り・半回転・カメラで隠す案を併記。
- **キャラ間の同一性**: 各キャラは 1 シート固定、混在方式での identity 保持を `subject_preservation` で確認。
- デザイン生成（8188）とショット生成（8189）のサーバー切替が発生（同時起動しない）。
- **AI 画像確認の制約**（画像表示不可の可能性）: VLM＋strips で判定し strips 保存（人間最終確認）。
- 本段階では**作品を確定しない**（世界観・キャラ・型は幅のまま）。本編 1 分の本生成・音声/音楽・編集・最終書き出しは次段階（P8+）で、今回のカタログから選択して固定する。
- 状態: **完了（2026-12-30・自走完遂）** — 36/36 生成成功・rubric 全 pass・WF 12 本・結果 [`FAST_MOTION_SHORT_RESULTS_ja.md`](FAST_MOTION_SHORT_RESULTS_ja.md)（rev3: WF化「適宜」ルール＋フック準備・完全自走での完遂を明記）。
- **本編への方針（2026-12-30 決定）**: 本編は**キャラクター・舞台デザインを完全にゼロベースで刷新**する。本書の世界観 W-A/W-B/W-C・キャラ ch1–ch6・背景 bg_* は検証素材であり本編では使わない。継承するのは作り方のみ（背景実写×人物アニメ／方式 (a) R2V refs／I2V 継続／4step Singularity V3／演出指針）。詳細 [`../10_shot_direction/SHOT_DIRECTION_RESULTS_ja.md`](../10_shot_direction/SHOT_DIRECTION_RESULTS_ja.md) §14。

## 10. ワークフロー化ポリシー（適宜・自走内）— rev3 追加

- **基本（適宜）**: 合格したものは**その都度**（P3–P5 の各群の判定直後、および P6 のカタログ確定時）に AI が WF 化する。**P7 までまとめて待たない・人間の承認を待たない**。
- **WF 化の対象（合格の定義）**:
  - 一般: motion_complete ≥3 かつ structural_break ≤2 かつ smear_ghost ≤2
  - StyleMix: ＋ `style_separation` ≥3（方式比較で採用した方式の代表）
  - Camera: ＋ `camera_readability` ≥3（**急寄り push-in / snap zoom を優先**）
  - 起承転結: ＋ `beat_legibility` ≥3（型ごとの代表ビート）
  - 継続: 連続が成立した方式（PSNR 目安）は手順を結果ドキュメントへ（R2V WF＋I2V 継続は別手順で記載）
- **本数の目安**: 合格が多ければ分類代表で **6–12 本**（StyleMix 既定方式 1–2／Camera 合格分／Parkour 合格分／SB 代表／char×world 代表）。Conditional・Fail は WF 化しない（結果ドキュメントのみ）。
- **生成（フック準備済み）**: `python3 scripts/make_pk_workflows.py --manifest prompts/film_steam/pk_manifest.json`
  - manifest の `wf: true` ケースを `mew.build_standard_workflow`（R2V 標準経路: UNET=Singularity V3 / `ref2v_turbo_4step`@1.0 / 4step / 864×480・124f・seed42）で生成 → `workflows/09_fast_motion_short/h3_pk_<id>.json`（正本）＋ `$XEPI_ROOT/ComfyUI/user/default/workflows/09_fast_motion_short/` ミラー。
  - `wf / wf_name / rec / note` は `grade_pk.py --set-wf` が manifest に設定。WF の MarkdownNote に「世界・キャラ・方式・カメラ/動き・rubric 点数・条件」を記載。
  - 方式 (b)（I2VA/合成フレーム）は R2V ビルダー対象外 → 必要な場合は I2VA 用 WF を別途用意（当面は結果ドキュメント＋合成画像・cond で再現可）。
- **README**: `workflows/README.md` の `09_fast_motion_short/` 行（本数・一覧）を WF 追加ごとに更新。



