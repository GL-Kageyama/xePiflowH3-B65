# 09 高速モーション短編（パルクール × スチームパンク）検証素材計画 — 2026-12-30

関連: [`../08_thirdparty_ext/FAST_MOTION_RESULTS_ja.md`](../08_thirdparty_ext/FAST_MOTION_RESULTS_ja.md)（A2: Singularity V3 の高速モーション 45 シナリオ） / [`../08_thirdparty_ext/THIRD_PARTY_EXT_RESULTS_ja.md`](../08_thirdparty_ext/THIRD_PARTY_EXT_RESULTS_ja.md) §9.6 / [`../07_3min_silent_film/`](../07_3min_silent_film/) / [`../../workflows/README.md`](../../workflows/README.md)

## 1. 目的

- A2 の知見（**Singularity V3 は高速モーション全般に強い**: pass 36/45、条件付きは ロボット/実写宙返り/ダッシュ/whip pan/実写スピン）を前提に、**早い動きを全編に使った 1 分程度の短編（パルクール／スチームパンク／起承転結あり／背景実写＋人物アニメ／激しいカメラワーク＋急激な寄り）** を制作するための **検証素材** を揃える。
- 本計画で作るもの: ① 作品コンセプト＋ショットリスト（起承転結） ② 背景実写・キャラアニメの**デザイン素材** ③ ショット用プロンプト／cond ④ 要素別**検証クリップ**と判定 ⑤ 検証済みの設定・WF（次段階へ引き継ぎ）。
- **1 分本編（12 カット）の本生成・編集は次段階**（本計画は「素材を揃え、要素リスクを潰す」まで）。

## 2. 作品コンセプト（仮）「真鍮の心臓 / Brass Heart」

| 項目 | 内容 |
|---|---|
| 尺 / 形式 | 約 60 秒（124f＝5.17s × 12 カット ≒ 62s）、24fps、検証は **864×480**（本制作で 1344×768 も検討） |
| 世界観 | **スチームパンク**: 真鍮の配管・歯車・蒸気・飛行船・赤レンガ・霧。朝霧 → 夕景の色変化 |
| スタイル | **背景は実写調（photorealistic live-action cinematic）／登場人物は 2D アニメ（セル画）** の混在。小物（蒸気核）は真鍮メカ |
| あらすじ（起承転結） | 配達人少女（アニメ）が「蒸気核（Brass Heart）」を時計塔へ運ぶ。屋上パルクール（起・承）→ 時計仕掛けの追手ロボット登場、空中で核を落としそうになる（転）→ 時計塔の歯車を抜け塔の先端へ、核を掲げて終幕（結） |
| 音 | H3 ネイティブ音声（蒸気の噴出・金属音・足音・歯車・鐘）＋音楽。検証段階では有無のみ確認 |
| リスク既知 | 実写宙返り（sb=2）・ロボット（smear=3）・ダッシュ（smear=4）・whip pan（smear=3）は A2 で条件付き → **P3–P5 で回避策も検証** |

## 3. ショットリスト（12 カット・起承転結・カメラ指定入り）

| # | 秒 | 起承転結 | 内容 | カメラ（激しさ） | 場所（背景 B*） | 備考 |
|---|---:|---|---|---|---|---|
| c01 | 0.0–5.2 | 起 | 朝霧の都市遠景→屋上の少女へ素早くパン、走り出す | 航拍ワイド → **whip pan** → ダッシュ追従 | B1 都市遠景 | 導入・世界観提示 |
| c02 | 5.2–10.4 | 起 | 屋上の配管を飛び越える（vault） | 斜め後方の追走 | B2 屋上 | パルクール開始 |
| c03 | 10.4–15.6 | 承 | 屋根の隙間を跳び越える（leap） | 低角トラッキング | B2 屋上 | 落差の強調 |
| c04 | 15.6–20.8 | 承 | 壁を蹴って壁走り→別の屋根へ（wall-run） | 横移動トラッキング | B2 屋上 | 横方向の速さ |
| c05 | 20.8–26.0 | 承 | 市場の屋根を疾走（ダッシュ） | 高所からの俯瞰→追従 | B3 市場通り | ダッシュ（smear 注意） |
| c06 | 26.0–31.2 | 承 | 蒸気噴出をスライディングでくぐる（slide） | 低角の固定→素早いパン | B3 市場通り | 蒸気で一部隠す |
| c07 | 31.2–36.4 | 転 | 追手ロボット登場：**whip pan** でロボットへ、目（ガラス眼）に**急激な寄り** | 急パン＋**crash push-in** | B3/B4 境 | 対立の提示 |
| c08 | 36.4–41.6 | 転 | クレーン/梁へ大跳躍（leap、必要なら半宙返り） | 縦追従（ティルト） | B4 塔外部 | 宙返りは 3D 風 or 簡略で回避 |
| c09 | 41.6–46.8 | 転 | 空中で蒸気核が手から離れる：**急激な寄り**で核→少女の顔へ | **crash zoom → 顔へ** | B4 塔外部 | サスペンスのピーク |
| c10 | 46.8–52.0 | 転/結 | 時計塔の歯車の間を滑り抜ける（slide / roll） | 歯車の間を追走 | B5 時計塔内部 | 歯車のフレーム |
| c11 | 52.0–57.2 | 結 | 塔の先端へ飛び出す・蒸気核を掲げる | **急寄り** → ヒーローカット（低角） | B5 塔先端 | 見せ場 |
| c12 | 57.2–62.0 | 結 | 夕景の都市と飛行船、少女のシルエット、鐘が鳴る | ワイドへ引く | B5 夕景 | 余韻・終幕 |

- **急激な寄り** は c07 / c09 / c11 の 3 カットで使う（2 種類: `crash push-in`＝被写体へ走り寄る、`snap zoom`＝短時間でズームイン）。P3 で両方を検証して採否を決める。
- カット間は **I2V 継続（前カット最終フレーム → 次カット先頭）** を P5 で検証（既存 `cond_i2v`/`H3I2VCondLoad` ルート）。継続が難しいカットは**カット割り（ハードカット）**で逃がす。

## 4. 揃える検証素材

### 4.1 背景デザイン（実写調・スチームパンク）— 生成: メイン ComfyUI（Z-Image-Turbo / Qwen-Image 2.1, port 8188）

| ID | 内容 | 備考 |
|---|---|---|
| B1 | 朝霧のスチームパンク都市 遠景（飛行船・赤レンガ・煙突・真鍮配管） | c01 用 |
| B2 | 屋上の連なり（配管・水槽・煙突・手すり・高所） | c02–c04 用 |
| B3 | 市場通り（屋根・日除け・蒸気噴出口） | c05–c06（c07 境）用 |
| B4 | 時計塔の外部／空中の梁・クレーン | c07–c09 用 |
| B5 | 時計塔内部（巨大歯車）＋塔先端／夕景の都市＋飛行船 | c10–c12 用 |

- 各 **2 候補**生成（`1536×864` または `1024²` から 16:9 にトリム）→ VLM で内容確認 → 代表 1 枚を `$XEPI_ROOT/ComfyUI/input/film_steam/bg_*.png` に保存。
- プロンプトは `photorealistic live-action cinematic steampunk` 系。既存 comic 環境の `run_comic.py` / workflows `30` 系（Z-Image-Turbo）を使用。**H3 サーバー（8189）は停止**してから。

### 4.2 キャラクターデザイン（2D アニメ）

| ID | 内容 | 用途 |
|---|---|---|
| HERO | 配達人少女: ショートの黒髪/三つ編み、**真鍮ゴーグル**、革ジャンパー、サッチェル。**正面・側面・背面の三面＋ポーズ 2–3** のシート | 全カットの `<Picture 1>`（R2V identity） |
| ROBOT | 時計仕掛けの追手ロボット: 真鍮・歯車・ガラス眼（単眼） | c07 の `<Picture 2>`（必要時のみ） |
| CORE | 蒸気核（Brass Heart）: 真鍮の心臓型コア、青い蒸気が漏れる | c09/c11 の小物 ref（任意） |

- 生成: **Z-Image-Turbo（LoRA 可）/ Qwen-Image 2.1** で各 2–3 案 → VLM で整合確認 → 代表を `input/film_steam/char_hero.png` / `char_robot.png` / `prop_core.png` に保存。スタイルは「2D cel-shaded anime」。
- 透過（RGBA）版も 1 枚（Qwen-Image 2.1 の透過生成）: **背景合成方式（下記 4.3-b）** 用。

### 4.3 条件付け（混在スタイルの 3 方式を用意し P2 で比較）

| 方式 | 内容 | 長所/短所 |
|---|---|---|
| (a) **R2V refs 方式** | `<Picture 1>`=HERO（anime）、`<Picture 2>`=背景プレート（実写）を **MiniMaxH3ReferenceToVideo** に渡し、プロンプトで「人物は2Dアニメ、背景は実写調」と明記 | 実装が既存 cond (`a2_*` と同じ) で簡単。ref がスタイルを引きずる可能性 |
| (b) **合成先頭フレーム I2VA** | 背景プレートに HERO（透過 PNG）を合成した静止画を `MiniMaxH3ImageToVideo` の first_frame に渡して動かす | スタイル分離が確実。動きの自由度はプロンプト次第 |
| (c) **prompt-only 混在** | ref なし、プロンプトで混合スタイル指定 | 最も軽いが再現性・同一性が弱い |

- 新規 cond（R2V）: `cond_r2v/pk_c01.pt` 〜 `pk_c12.pt` を用意（`scripts/make_pk_prompts.py` → `encode_r2v_cond.py`）。**`pk_*.pt` は消さない**。
- 方式 (b) 用の合成画像: `input/film_steam/comp_c*.png`（背景＋HERO 透過合成、`PIL` で 864×480 に）。
- プロンプト: `prompts/film_steam/c01.txt` 〜 `c12.txt`（カメラ指定・スタイル混在・音）、`prompts/film_steam/pk_manifest.json`（cut, scene, 起承転結, camera, refs, cond_name）。

### 4.4 検証クリップ（要素別、計 約 16–18 本）

| 群 | 内容 | 本数 |
|---|---|---:|
| StyleMix | (a)/(b)/(c) の 3 方式 × 1 カット（c02 屋上走り or c05 市場ダッシュ） | 3 |
| Camera | `crash push-in`（c09 系）／`snap zoom`（c07 系）／whip pan（c07）／縦追従（c08）／低角トラッキング（c03） | 5 |
| Parkour | vault（c02）／leap（c03）／wall-run（c04）／dash（c05）／slide（c06）／roll・歯車くぐり（c10） | 6 |
| Continuity | c03→c04→c05 の 3 カット I2V 継続（1–2 本）＋ハードカット対照 | 2–3 |

- 共通条件: **864×480 / 124f / seed42 / 4step + `ref2v_turbo_4step` / Singularity V3**（A2 と同一）。
- 出力: `output/pih3/pk_*.mp4`、結果 `$XEPI_ROOT/verify_thirdparty/pk_results.jsonl`・`eval/pk_*`。

### 4.5 評価（AI 観測ゲート）

- **A2 rubric を継承**（motion_complete, speed_power, structural_break, smear_ghost, temporal_consistency, subject_preservation, style_match）＋ **A2 追加 2 項目**:
  - `style_separation`（0–5）: 「人物がアニメ調で、背景が実写調」に分離できているか（0=混ざる/崩壊, 5=明確に分離）
  - `camera_readability`（0–5）: 意図したカメラ（急寄り/whip pan/追従など）が読み取れるか（0=読めない）
- **継続検証**: 前カット最終フレーム vs 次カット先頭フレームの **PSNR**（＋VLM「同一シーン継続」yes/no）。目安 ≥ 20dB（既存 I2V 継続の実績レンジを参照し、未達は「カット割りで逃がす」判断）。
- **判定（暫定）**:
  - 各要素 **合格**: motion_complete ≥3 かつ structural_break ≤2 かつ smear_ghost ≤2 かつ camera_readability ≥3（Camera 群は camera_readability ≥3 を必須）
  - **StyleMix は style_separation ≥3** を必須（3 方式で比較し、最も高い方式を本制作の既定にする）
  - 不合格は方式/プロンプトを変えて最大 2 回再試行。それでも不可なら「カット割り・短い寄り・3D 寄り」で回避策を記録。
- **AI 画像確認の制約**: 本セッションでは画像表示が使えない可能性が高い → 判定は VLM＋strips（`eval/pk_strip_*.png`）。人間最終確認用に strips を保存。
- 記述指標（diff等）は合否に使わない（A0-4 §9.6）。

## 5. フェーズ・スケジュール（自走・約 3.5 時間）

| 段階 | 内容 | 目安 |
|---|---|---:|
| P0 | 本計画確定・ショットリスト・プロンプト草案（`prompts/film_steam/`、`scripts/make_pk_prompts.py`） | 20分 |
| P1 | **デザイン素材**: 背景 5×2 候補、HERO/ROBOT/CORE 各 2–3 案（メイン ComfyUI 8188、H3停止）→ VLM 確認 → 代表を `input/film_steam/` に選定 | 45分 |
| P2 | 条件付け: `pk_c01–c12` R2V cond encode（TE ロード込み）＋方式 (b) 合成画像（`comp_*.png`）作成 | 30分 |
| P3 | StyleMix 検証 3 本（a/b/c）＋ Camera 検証 5 本 | 40分 |
| P4 | Parkour 検証 6 本 | 25分 |
| P5 | Continuity 検証（3 カット I2V 継続、1–2 方式） | 25分 |
| P6 | 評価（rubric＋strips＋継続 PSNR）・判定・設定確定・結果ドキュメント・WF化・commit/push | 40分 |
| — | **合計** | **約 3.5 時間** |

- 資源: **新規DLなし**（H3：Singularity V3＋`ref2v_turbo_4step`、デザイン：Z-Image-Turbo / Qwen-Image 2.1 既存環境）。**8188（デザイン）と 8189（ショット）は同時起動しない**（GPU 1枚）。HDD 空き 1.4TB。
- 注意: A0-4 の DEVICE_LOST 教訓（高解像度・upscaler）→ 検証は 864×480 から。XPU エラー時は 10 分待って再起動。VLM は H3 サーバー停止後に実行。

## 6. 成果物

- デザイン素材: `$XEPI_ROOT/ComfyUI/input/film_steam/{bg_b1..b5,char_hero,char_hero_rgba,char_robot,prop_core,comp_c*}.png`＋プロンプト/生成ログ
- プロンプト/仕様: `prompts/film_steam/c01–c12.txt`、`pk_manifest.json`、デザイン用 `design_*.txt`
- 条件付け: **`cond_r2v/pk_c01–c12.pt`（消さない）**、方式(b)用の合成画像、検証用の追加 cond（`pk_cam_*`, `pk_move_*`, `pk_cont_*`）
- 検証出力: `output/pih3/pk_*.mp4`（約16–18本）、評価: `eval/pk_metrics.json`・`pk_vlm.json`・`pk_judgment.json`・`pk_strip_*.png`・継続 PSNR `pk_continuity.json`
- 結果ドキュメント: **`09_fast_motion_short/FAST_MOTION_SHORT_RESULTS_ja.md`**（判定表・方式決定・カメラ/パルクール採否・継続結果・次段階への引き継ぎ）
- スクリプト: `scripts/make_pk_prompts.py`（プロンプト/manifest）、`scripts/make_film_steam_assets.py`（デザイン生成のドライバ、既存 `run_comic.py` を利用）、`scripts/eval_pk.py`、`scripts/vlm_pk.py`、`scripts/grade_pk.py`
- 検証済み WF（必要分）: `workflows/09_fast_motion_short/`（例: 方式決定後の代表カット、急寄り、パルクール）→ ミラー＋`workflows/README.md` 更新
- 次段階への引き継ぎ: 採用した StyleMix 方式、カメラ別推奨プロンプト、12 カットの cond/プロンプト（本生成 1 分編へ）

## 7. 自律進行プロトコル（A1/A2 と同じ）

- **人間の判断は入れない（完全自走）**: P0→P6 を連続実行。各フェーズ末に **AI 観測ゲート**（status/wall、rubric、style_separation/camera_readability、VLM 記述、strips、継続 PSNR）で合否を判定し次へ。曖昧なら「条件付き／記録のみ」で先へ。
- **停止はハード障害のみ**: 生成失敗の連続（2回）／ロード不可／同一 XPU エラー2回連続／時間枠超過。
- **最後に人間が確認する（完了後のみ・進行を止めない）**: 最終確認パック = `FAST_MOTION_SHORT_RESULTS_ja.md`／デザイン画像＋strips／評価 JSON／WF／再現コマンド／commit・push。
- P6 完了条件: 結果ドキュメント・方式決定・検証済み WF（必要分）・README 更新・**commit/push** まで自走で完遂。

## 8. リスク・未決（計画時点）

- **混在スタイルは未検証**（背景実写×人物アニメ）→ P3 の 3 方式比較で決定。R2V ref が背景スタイルを引きずる/人物が実写化する可能性。
- **急激な寄り**: A2 の whip pan は smear=3（条件付き）。`crash push-in` / `snap zoom` を検証し、不可なら短い寄り・カット割りで回避。
- **実写宙返りは sb=2 の既知リスク**（A2）→ 3D 寄り/半回転/カメラで隠す選択肢を P4 で確認。
- **カット間の連続性**（同一キャラ・衣装・時刻/場所の整合）: 同一 HERO ref と背景プレートで担保。時刻の色変化（朝→夕）はカットで計画的に。
- 12 カット用の cond encode（TE ロード約 200s＋35s×12）とデザイン生成（8188）を**交互に行うためサーバー切替が発生**（同時起動しない）。
- **AI 画像確認の制約**（画像表示不可の可能性）: VLM＋strips で判定し、strips を保存して人間最終確認。
- 本計画は**検証素材の準備まで**。1 分本編の本生成・音声/音楽・編集・最終書き出しは次段階（P7+）として別計画。
- 状態: **計画済み（未着手）**。


