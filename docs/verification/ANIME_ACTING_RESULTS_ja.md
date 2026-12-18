# MiniMax H3 アニメ系 表現・演技・動き 検証結果（2026-12-18）

計画: `ANIME_ACTING_PLAN_ja.md` / ワークフロー: `workflows/05_anime_acting/` / 評価データ: `$XEPI_ROOT/verify_anime/`

## 進捗サマリー

| Phase | 内容 | 本数 | 状態 | ワークフロー |
|---|---|---:|---|---|
| 0 | 参照画像生成・スタイルテンプレート・キャラ定義・実行/評価基盤 | — | 完了 | 参照素材のみ |
| 1 | キャラクター×スタイル基盤（10キャラ×4スタイル） | 40 | **40/40成功** | 40本生成・ミラー済み |
| 2 | 表現（8感情×4スタイル＋キャラ別＋遷移＋微表情） | 58 | **58/58成功** | 58本生成・ミラー済み |
| 3 | 演技（台詞・掛け合い・身振り・音声参照・キャラ別） | 28 | 保留（一旦切り上げ） | — |
| 4 | 動き（移動・アクション・カメラ・ポーズ・LoRA） | 38 | 保留（一旦切り上げ） | — |
| 5 | 統合ミニシーン | 4 | 保留（一旦切り上げ） | — |

- **2026-12-18 一旦切り上げ**: Phase 0〜2を完了（検証98本、検証済みWF 98本、全体201 JSON）。Phase 3〜5（演技・動き・統合）は未実施・保留。再開時は本計画と `ANIME_ACTING_PLAN_ja.md` に従う。

## Phase 0: 準備・参照素材（完了）

- キャラクター参照シート10枚（Animagine XL 4.0、通常ComfyUI 8188で生成）:
  `$XEPI_ROOT/ComfyUI/input/anime/characters/<id>_neutral.png`
  - c01_girl / c02_boy / c03_woman / c04_man / c05_oldwoman / c06_oldman / c07_cat / c08_dog / c09_robot / c10_dragon
  - 三面図＋カラーパレット入り、1024×1024、生成スクリプト `scripts/make_anime_assets.py`
  - 確認用シート: `$XEPI_ROOT/verify_anime/asset_contact_sheet.png`
- スタイル参照4枚: `$XEPI_ROOT/ComfyUI/input/anime/styles/style_ref_{cel,water,sketch,r2v}.png`
  - cel/water/sketchは各アンカー動画の2.0秒フレーム、r2vは既存 `style_ref_anime.png`
- 定義・テンプレート: `prompts/anime/characters.json`、`prompts/anime/styles/st_{cel,water,sketch,r2v}.txt`
- 実行基盤: `scripts/make_anime_prompts.py`、`scripts/verify_anime.py`、`scripts/make_anime_workflows.py`
- 条件付け: テキスト30件（`cond/`）、R2V 10件（`cond_r2v/anime_p1_*`）を保存済み（削除禁止）

## Phase 1: キャラクター×スタイル基盤（40/40成功）

- 全40本が `status=success`、864×480 / 124f（5.167s） / 24fps / seed 42、映像＋音声あり。
- 内訳: `st_cel` 10、`st_water` 10、`st_sketch` 10、`st_r2v` 10。
- 評価コンタクトシート（40本）: `$XEPI_ROOT/verify_anime/eval/contact_p1_all40.png`
- 音声・差分・スタイル統計（各10本平均）:

| スタイル | n | wall平均 | denoise平均 | diff平均 | audio平均 | 輝度 | 彩度 | エッジ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| st_cel | 10 | 63.3s | 39.6s | 2.09 | -26.1 dB | 136.1 | 0.326 | 0.0239 |
| st_water | 10 | 42.2s | 38.7s | 1.22 | -27.2 dB | 210.8 | 0.140 | 0.0193 |
| st_sketch | 10 | 55.1s | 38.7s | 3.91 | -28.3 dB | 184.8 | 0.157 | 0.0294 |
| st_r2v | 10 | 135.7s | 81.3s | 12.43 | -40.5 dB | 99.7 | 0.450 | 0.0388 |

（wall平均はモデル初回ロードを含む。初回のみ cel 246.8s / sketch 169.3s / r2v 253.9s、以降は cel 41〜44s / water 42s / sketch 42〜44s / r2v 122〜123s。）

### 目視・所見
- **st_cel（2Dセルアニメ）**: 全10キャラで破綻なく描画。少女・少年・青年男女・老女・老男・猫・柴犬・ロボット・ドラゴンすべて判別可能。和室背景で統一され、線・フラット塗りが明瞭。待機モーションは控えめ（diff 2.09）。
- **st_water（水彩）**: 全10キャラで成立。明るく淡い水彩調（輝度210.8・彩度0.140）。ロボット・ドラゴンも水彩の質感で描かれる。動きは最も静か（diff 1.22）。
- **st_sketch（手描きスケッチ）**: 全10キャラで成立。白フチ＋ラフな線が強く出る。ロボット・ドラゴン・動物も良好。diff 3.91とやや動きが多い。
- **st_r2v（R2Vスタイル参照＋キャラ参照）**: 高密度なアニメ商店街背景＋リッチな色・線（彩度0.450・エッジ0.0388）で、全キャラの描画は成功。ただし **スタイル参照/キャラ参照由来の赤コート女性が背景・別人物として漏れるケース** を確認（例: c02_boy / c04_man / c05_oldwoman / c06_oldman の背景）。スタイルの説得力は高いが、単一キャラに限定したい演技・表現検証では漏れ対策（参照画像のトリミングやプロンプト強化、背景人物を許容するか）が必要。
- **安定性メモ**: Pi-H3系30本完了後、同一サーバーでRef2VA（st_r2v）へ切替えた1本目で `UR_RESULT_ERROR_DEVICE_LOST` が発生。サーバーをクリーン再起動した後はR2V 10本すべて成功した。**Pi-H3→Ref2VAの切替前はクリーン再起動必須**。
- 音声は全件生成（AAC）。R2Vは音声平均 -40.5dB と小さめだが、これは静かな待機プロンプト（環境音中心）のため。台詞系のPhase 3で再評価する。

### ワークフロー化
- 成功40本すべてを以下に生成・実環境ミラー済み:
  - pi-H3系（cel/water/sketch）: `workflows/05_anime_acting/character_style/piH3_1_5_DWD_B65_anime_p1_<char>__<style>.json`（30本）
  - R2V系（st_r2v）: `workflows/05_anime_acting/character_style/h3_anime_p1_<char>__st_r2v.json`（10本）
- 生成スクリプト: `scripts/make_anime_workflows.py --phase p1 --skip-existing`
- 各JSONの `MarkdownNote` に検証日・条件・実測値・出力を記録。`workflows/README.md` に `05_anime_acting` を追記。

## Phase 1 全40本の実測テーブル

| ID | style | char | wall | denoise | diff | audio mean | size | workflow |
|---|---|---|---:|---:|---:|---:|---:|---|
| p1_c01_girl__st_cel | st_cel | c01_girl | 246.8s | 51.0s | 3.5 | -25.2 | 1076926 | `piH3_1_5_DWD_B65_anime_p1_c01_girl__st_cel.json` |
| p1_c02_boy__st_cel | st_cel | c02_boy | 44.2s | 38.74s | 4.4 | -23.1 | 1148048 | `piH3_1_5_DWD_B65_anime_p1_c02_boy__st_cel.json` |
| p1_c03_woman__st_cel | st_cel | c03_woman | 42.2s | 39.28s | 1.34 | -28.5 | 714391 | `piH3_1_5_DWD_B65_anime_p1_c03_woman__st_cel.json` |
| p1_c04_man__st_cel | st_cel | c04_man | 42.1s | 38.5s | 2.14 | -27.4 | 784815 | `piH3_1_5_DWD_B65_anime_p1_c04_man__st_cel.json` |
| p1_c05_oldwoman__st_cel | st_cel | c05_oldwoman | 44.1s | 40.18s | 1.87 | -27.2 | 903276 | `piH3_1_5_DWD_B65_anime_p1_c05_oldwoman__st_cel.json` |
| p1_c06_oldman__st_cel | st_cel | c06_oldman | 43.1s | 39.43s | 1.05 | -26.4 | 775961 | `piH3_1_5_DWD_B65_anime_p1_c06_oldman__st_cel.json` |
| p1_c07_cat__st_cel | st_cel | c07_cat | 41.1s | 38.14s | 1.56 | -26.4 | 774234 | `piH3_1_5_DWD_B65_anime_p1_c07_cat__st_cel.json` |
| p1_c08_dog__st_cel | st_cel | c08_dog | 42.1s | 38.72s | 2.0 | -26.3 | 811488 | `piH3_1_5_DWD_B65_anime_p1_c08_dog__st_cel.json` |
| p1_c09_robot__st_cel | st_cel | c09_robot | 44.1s | 39.69s | 1.07 | -23.3 | 667408 | `piH3_1_5_DWD_B65_anime_p1_c09_robot__st_cel.json` |
| p1_c10_dragon__st_cel | st_cel | c10_dragon | 43.1s | 39.44s | 2.01 | -26.9 | 1125343 | `piH3_1_5_DWD_B65_anime_p1_c10_dragon__st_cel.json` |
| p1_c01_girl__st_water | st_water | c01_girl | 43.1s | 39.4s | 1.79 | -35.6 | 1116108 | `piH3_1_5_DWD_B65_anime_p1_c01_girl__st_water.json` |
| p1_c02_boy__st_water | st_water | c02_boy | 42.1s | 38.51s | 1.94 | -30.7 | 1048984 | `piH3_1_5_DWD_B65_anime_p1_c02_boy__st_water.json` |
| p1_c03_woman__st_water | st_water | c03_woman | 42.1s | 38.82s | 1.23 | -26.1 | 978425 | `piH3_1_5_DWD_B65_anime_p1_c03_woman__st_water.json` |
| p1_c04_man__st_water | st_water | c04_man | 42.1s | 38.76s | 0.85 | -26.5 | 907369 | `piH3_1_5_DWD_B65_anime_p1_c04_man__st_water.json` |
| p1_c05_oldwoman__st_water | st_water | c05_oldwoman | 42.1s | 38.61s | 1.12 | -22.6 | 1037172 | `piH3_1_5_DWD_B65_anime_p1_c05_oldwoman__st_water.json` |
| p1_c06_oldman__st_water | st_water | c06_oldman | 42.1s | 38.59s | 0.91 | -33.3 | 998265 | `piH3_1_5_DWD_B65_anime_p1_c06_oldman__st_water.json` |
| p1_c07_cat__st_water | st_water | c07_cat | 42.1s | 38.72s | 0.86 | -30.3 | 882515 | `piH3_1_5_DWD_B65_anime_p1_c07_cat__st_water.json` |
| p1_c08_dog__st_water | st_water | c08_dog | 42.1s | 38.69s | 1.14 | -22.6 | 1062697 | `piH3_1_5_DWD_B65_anime_p1_c08_dog__st_water.json` |
| p1_c09_robot__st_water | st_water | c09_robot | 42.1s | 38.67s | 0.98 | -17.8 | 846864 | `piH3_1_5_DWD_B65_anime_p1_c09_robot__st_water.json` |
| p1_c10_dragon__st_water | st_water | c10_dragon | 42.1s | 38.59s | 1.41 | -26.7 | 1026028 | `piH3_1_5_DWD_B65_anime_p1_c10_dragon__st_water.json` |
| p1_c01_girl__st_sketch | st_sketch | c01_girl | 169.3s | 38.77s | 5.0 | -27.2 | 1383658 | `piH3_1_5_DWD_B65_anime_p1_c01_girl__st_sketch.json` |
| p1_c02_boy__st_sketch | st_sketch | c02_boy | 42.1s | 38.67s | 4.48 | -25.9 | 1202422 | `piH3_1_5_DWD_B65_anime_p1_c02_boy__st_sketch.json` |
| p1_c03_woman__st_sketch | st_sketch | c03_woman | 44.1s | 38.94s | 4.54 | -30.7 | 1255627 | `piH3_1_5_DWD_B65_anime_p1_c03_woman__st_sketch.json` |
| p1_c04_man__st_sketch | st_sketch | c04_man | 42.1s | 38.7s | 3.8 | -27.5 | 1175379 | `piH3_1_5_DWD_B65_anime_p1_c04_man__st_sketch.json` |
| p1_c05_oldwoman__st_sketch | st_sketch | c05_oldwoman | 42.1s | 38.52s | 4.11 | -30.8 | 1322996 | `piH3_1_5_DWD_B65_anime_p1_c05_oldwoman__st_sketch.json` |
| p1_c06_oldman__st_sketch | st_sketch | c06_oldman | 42.1s | 38.58s | 3.78 | -31.7 | 1289567 | `piH3_1_5_DWD_B65_anime_p1_c06_oldman__st_sketch.json` |
| p1_c07_cat__st_sketch | st_sketch | c07_cat | 42.1s | 38.5s | 2.38 | -28.7 | 981380 | `piH3_1_5_DWD_B65_anime_p1_c07_cat__st_sketch.json` |
| p1_c08_dog__st_sketch | st_sketch | c08_dog | 43.1s | 39.42s | 2.87 | -29.1 | 984649 | `piH3_1_5_DWD_B65_anime_p1_c08_dog__st_sketch.json` |
| p1_c09_robot__st_sketch | st_sketch | c09_robot | 42.1s | 38.65s | 4.05 | -27.2 | 1127977 | `piH3_1_5_DWD_B65_anime_p1_c09_robot__st_sketch.json` |
| p1_c10_dragon__st_sketch | st_sketch | c10_dragon | 42.1s | 38.62s | 4.08 | -24.2 | 1176983 | `piH3_1_5_DWD_B65_anime_p1_c10_dragon__st_sketch.json` |
| p1_c01_girl__st_r2v | st_r2v | c01_girl | 253.9s | 86.03s | 15.84 | -39.9 | 2630783 | `h3_anime_p1_c01_girl__st_r2v.json` |
| p1_c02_boy__st_r2v | st_r2v | c02_boy | 123.2s | 81.93s | 13.94 | -32.6 | 2448527 | `h3_anime_p1_c02_boy__st_r2v.json` |
| p1_c03_woman__st_r2v | st_r2v | c03_woman | 122.2s | 81.17s | 14.71 | -41.4 | 2318289 | `h3_anime_p1_c03_woman__st_r2v.json` |
| p1_c04_man__st_r2v | st_r2v | c04_man | 122.2s | 81.19s | 15.09 | -43.5 | 2803403 | `h3_anime_p1_c04_man__st_r2v.json` |
| p1_c05_oldwoman__st_r2v | st_r2v | c05_oldwoman | 123.2s | 81.33s | 16.84 | -42.2 | 2986066 | `h3_anime_p1_c05_oldwoman__st_r2v.json` |
| p1_c06_oldman__st_r2v | st_r2v | c06_oldman | 122.3s | 81.08s | 15.26 | -43.2 | 2633028 | `h3_anime_p1_c06_oldman__st_r2v.json` |
| p1_c07_cat__st_r2v | st_r2v | c07_cat | 122.2s | 81.02s | 6.23 | -37.5 | 1865763 | `h3_anime_p1_c07_cat__st_r2v.json` |
| p1_c08_dog__st_r2v | st_r2v | c08_dog | 122.2s | 81.3s | 4.8 | -42.5 | 1595144 | `h3_anime_p1_c08_dog__st_r2v.json` |
| p1_c09_robot__st_r2v | st_r2v | c09_robot | 123.3s | 82.16s | 7.68 | -42.7 | 2179423 | `h3_anime_p1_c09_robot__st_r2v.json` |
| p1_c10_dragon__st_r2v | st_r2v | c10_dragon | 122.2s | 81.09s | 13.86 | -39.4 | 2993046 | `h3_anime_p1_c10_dragon__st_r2v.json` |

- st_cel: n=10, wall_avg=63.3s, diff_avg=2.09, audio_avg=-26.1 dB
- st_water: n=10, wall_avg=42.2s, diff_avg=1.22, audio_avg=-27.2 dB
- st_sketch: n=10, wall_avg=55.1s, diff_avg=3.91, audio_avg=-28.3 dB
- st_r2v: n=10, wall_avg=135.7s, diff_avg=12.43, audio_avg=-40.5 dB

## Phase 2: 表現（表情・感情） 58/58成功

- 内訳: E1 感情スイープ32（8感情×4スタイル、固定c03_woman）、E2 キャラ別表現スポット10（ラテン方格）、E3 感情遷移8（4パターン×cel/R2V）、E4 微表情8（4パターン×cel/R2V、4step）。
- 全58本 `status=success`。Pi-H3 40本（cel 19 / water 11 / sketch 10）＋ R2V 18本。
- 測定: E1 wall avg81.0s / denoise49.8s / diff5.05 / audio -31.9dB、E2 58.5s / 47.3s / 4.74 / -31.5dB、E3 82.7s / 60.4s / 3.21 / -32.1dB、E4 115.6s / 77.5s / 4.21 / -33.0dB。
- R2Vはクリーン再起動後に18本すべて成功（初回ロード込み356.3s、以降122〜124s）。Pi-H3系はR2Vとは別セッションで実行。
- E1目視（`verify_anime/eval/contact_p2_e1.png`）:
  - **st_cel**: 8感情すべて明確（喜び/悲しみ/怒り/驚き/恐怖/照れ/決意/困惑）。眉・目・口の変化が最も読みやすい。
  - **st_water**: 8感情とも読み取れるが、線・色が淡いため強度はcelより控えめ。照れ・困惑は特に繊細。
  - **st_sketch**: 8感情とも表情は成立。線が簡略化されるため微細な感情（困惑・決意）はやや弱め。
  - **st_r2v**: 8感情とも高品質な顔・背景で成立。背景の人物・赤コート女性の漏れは継続（参照画像対策は今後も課題）。
- E3時系列目視（`verify_anime/eval/contact_p2_e3_timeline.png`）: 4遷移すべてで時刻指示が効いている。calm→angerは約2.8sで眉が吊り上がり、calm→joyは笑顔、neutral→surpriseは目を見開き口を開け、smile→sadは下向きの悲しい表情へ遷移。cel/R2Vとも成立。
- E4は4step（celは4step adapter、R2VはTurbo4step）で生成。微表情の明瞭度は詳細目視・部分評価の確認対象（コンタクトシート `verify_anime/eval/contact_p2_e234.png`）。
- ワークフロー化: 58本すべて `workflows/05_anime_acting/expression/` へ生成・実環境ミラー済み。名前は `piH3_1_5_DWD_B65_anime_p2_<id>.json` / `h3_anime_p2_<id>.json`。

### Phase 2 全58本の実測テーブル


| ID | group | style | char | wall | denoise | diff | audio mean | size | workflow |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| p2_e1_anger__st_cel | E1 | st_cel | c03_woman | 248.7s | 48.92s | 0.99 | -26.1 | 679589 | `piH3_1_5_DWD_B65_anime_p2_e1_anger__st_cel.json` |
| p2_e1_anger__st_r2v | E1 | st_r2v | c03_woman | 356.3s | 85.99s | 16.95 | -41.2 | 2304769 | `h3_anime_p2_e1_anger__st_r2v.json` |
| p2_e1_anger__st_sketch | E1 | st_sketch | c03_woman | 94.3s | 38.64s | 5.83 | -26.6 | 1338293 | `piH3_1_5_DWD_B65_anime_p2_e1_anger__st_sketch.json` |
| p2_e1_anger__st_water | E1 | st_water | c03_woman | 148.3s | 39.06s | 1.54 | -31.2 | 1240566 | `piH3_1_5_DWD_B65_anime_p2_e1_anger__st_water.json` |
| p2_e1_confusion__st_cel | E1 | st_cel | c03_woman | 42.2s | 38.62s | 0.95 | -26.7 | 605276 | `piH3_1_5_DWD_B65_anime_p2_e1_confusion__st_cel.json` |
| p2_e1_confusion__st_r2v | E1 | st_r2v | c03_woman | 122.2s | 81.12s | 14.46 | -40.0 | 2017596 | `h3_anime_p2_e1_confusion__st_r2v.json` |
| p2_e1_confusion__st_sketch | E1 | st_sketch | c03_woman | 42.1s | 38.69s | 2.21 | -26.7 | 821063 | `piH3_1_5_DWD_B65_anime_p2_e1_confusion__st_sketch.json` |
| p2_e1_confusion__st_water | E1 | st_water | c03_woman | 42.1s | 38.58s | 1.05 | -33.3 | 940230 | `piH3_1_5_DWD_B65_anime_p2_e1_confusion__st_water.json` |
| p2_e1_determination__st_cel | E1 | st_cel | c03_woman | 42.1s | 38.59s | 3.13 | -24.8 | 899758 | `piH3_1_5_DWD_B65_anime_p2_e1_determination__st_cel.json` |
| p2_e1_determination__st_r2v | E1 | st_r2v | c03_woman | 123.2s | 81.51s | 18.15 | -43.0 | 2463144 | `h3_anime_p2_e1_determination__st_r2v.json` |
| p2_e1_determination__st_sketch | E1 | st_sketch | c03_woman | 42.1s | 38.48s | 6.03 | -26.3 | 1334358 | `piH3_1_5_DWD_B65_anime_p2_e1_determination__st_sketch.json` |
| p2_e1_determination__st_water | E1 | st_water | c03_woman | 42.1s | 38.46s | 1.44 | -32.7 | 1131091 | `piH3_1_5_DWD_B65_anime_p2_e1_determination__st_water.json` |
| p2_e1_embarrassment__st_cel | E1 | st_cel | c03_woman | 42.1s | 38.51s | 1.08 | -26.6 | 663195 | `piH3_1_5_DWD_B65_anime_p2_e1_embarrassment__st_cel.json` |
| p2_e1_embarrassment__st_r2v | E1 | st_r2v | c03_woman | 122.1s | 81.19s | 6.49 | -43.7 | 1591945 | `h3_anime_p2_e1_embarrassment__st_r2v.json` |
| p2_e1_embarrassment__st_sketch | E1 | st_sketch | c03_woman | 42.1s | 38.48s | 4.89 | -29.6 | 1147057 | `piH3_1_5_DWD_B65_anime_p2_e1_embarrassment__st_sketch.json` |
| p2_e1_embarrassment__st_water | E1 | st_water | c03_woman | 42.1s | 38.61s | 1.2 | -33.3 | 1050311 | `piH3_1_5_DWD_B65_anime_p2_e1_embarrassment__st_water.json` |
| p2_e1_fear__st_cel | E1 | st_cel | c03_woman | 42.1s | 38.6s | 0.99 | -27.1 | 654713 | `piH3_1_5_DWD_B65_anime_p2_e1_fear__st_cel.json` |
| p2_e1_fear__st_r2v | E1 | st_r2v | c03_woman | 122.3s | 81.16s | 12.4 | -40.1 | 2012457 | `h3_anime_p2_e1_fear__st_r2v.json` |
| p2_e1_fear__st_sketch | E1 | st_sketch | c03_woman | 42.1s | 38.48s | 2.38 | -27.0 | 847856 | `piH3_1_5_DWD_B65_anime_p2_e1_fear__st_sketch.json` |
| p2_e1_fear__st_water | E1 | st_water | c03_woman | 42.2s | 39.2s | 1.13 | -33.8 | 1018676 | `piH3_1_5_DWD_B65_anime_p2_e1_fear__st_water.json` |
| p2_e1_joy__st_cel | E1 | st_cel | c03_woman | 42.1s | 38.49s | 1.27 | -26.2 | 644693 | `piH3_1_5_DWD_B65_anime_p2_e1_joy__st_cel.json` |
| p2_e1_joy__st_r2v | E1 | st_r2v | c03_woman | 123.2s | 81.26s | 15.78 | -41.3 | 2304480 | `h3_anime_p2_e1_joy__st_r2v.json` |
| p2_e1_joy__st_sketch | E1 | st_sketch | c03_woman | 42.1s | 38.48s | 5.85 | -28.2 | 1292823 | `piH3_1_5_DWD_B65_anime_p2_e1_joy__st_sketch.json` |
| p2_e1_joy__st_water | E1 | st_water | c03_woman | 42.1s | 38.56s | 1.16 | -28.7 | 1031716 | `piH3_1_5_DWD_B65_anime_p2_e1_joy__st_water.json` |
| p2_e1_sadness__st_cel | E1 | st_cel | c03_woman | 43.1s | 38.65s | 0.87 | -27.2 | 638595 | `piH3_1_5_DWD_B65_anime_p2_e1_sadness__st_cel.json` |
| p2_e1_sadness__st_r2v | E1 | st_r2v | c03_woman | 122.3s | 81.14s | 15.3 | -42.1 | 2144503 | `h3_anime_p2_e1_sadness__st_r2v.json` |
| p2_e1_sadness__st_sketch | E1 | st_sketch | c03_woman | 42.1s | 38.49s | 5.25 | -28.2 | 1230025 | `piH3_1_5_DWD_B65_anime_p2_e1_sadness__st_sketch.json` |
| p2_e1_sadness__st_water | E1 | st_water | c03_woman | 42.1s | 38.66s | 1.15 | -36.1 | 1024214 | `piH3_1_5_DWD_B65_anime_p2_e1_sadness__st_water.json` |
| p2_e1_surprise__st_cel | E1 | st_cel | c03_woman | 42.1s | 38.64s | 1.28 | -27.0 | 637693 | `piH3_1_5_DWD_B65_anime_p2_e1_surprise__st_cel.json` |
| p2_e1_surprise__st_r2v | E1 | st_r2v | c03_woman | 123.2s | 81.6s | 6.39 | -35.1 | 1604966 | `h3_anime_p2_e1_surprise__st_r2v.json` |
| p2_e1_surprise__st_sketch | E1 | st_sketch | c03_woman | 42.1s | 38.61s | 2.59 | -27.4 | 741060 | `piH3_1_5_DWD_B65_anime_p2_e1_surprise__st_sketch.json` |
| p2_e1_surprise__st_water | E1 | st_water | c03_woman | 42.1s | 38.66s | 1.29 | -34.4 | 972869 | `piH3_1_5_DWD_B65_anime_p2_e1_surprise__st_water.json` |
| p2_e2_c01_girl__st_cel | E2 | st_cel | c01_girl | 42.1s | 38.49s | 3.28 | -26.8 | 985496 | `piH3_1_5_DWD_B65_anime_p2_e2_c01_girl__st_cel.json` |
| p2_e2_c02_boy__st_water | E2 | st_water | c02_boy | 43.1s | 39.9s | 0.57 | -33.0 | 678814 | `piH3_1_5_DWD_B65_anime_p2_e2_c02_boy__st_water.json` |
| p2_e2_c03_woman__st_sketch | E2 | st_sketch | c03_woman | 42.1s | 38.51s | 4.7 | -28.2 | 1126609 | `piH3_1_5_DWD_B65_anime_p2_e2_c03_woman__st_sketch.json` |
| p2_e2_c04_man__st_r2v | E2 | st_r2v | c04_man | 123.2s | 81.31s | 15.25 | -40.7 | 2475992 | `h3_anime_p2_e2_c04_man__st_r2v.json` |
| p2_e2_c05_oldwoman__st_cel | E2 | st_cel | c05_oldwoman | 42.1s | 38.57s | 0.9 | -27.1 | 693769 | `piH3_1_5_DWD_B65_anime_p2_e2_c05_oldwoman__st_cel.json` |
| p2_e2_c06_oldman__st_water | E2 | st_water | c06_oldman | 42.1s | 38.43s | 0.9 | -37.4 | 940231 | `piH3_1_5_DWD_B65_anime_p2_e2_c06_oldman__st_water.json` |
| p2_e2_c07_cat__st_sketch | E2 | st_sketch | c07_cat | 43.1s | 39.2s | 3.46 | -28.9 | 1060910 | `piH3_1_5_DWD_B65_anime_p2_e2_c07_cat__st_sketch.json` |
| p2_e2_c08_dog__st_r2v | E2 | st_r2v | c08_dog | 123.2s | 81.27s | 13.18 | -38.3 | 2580720 | `h3_anime_p2_e2_c08_dog__st_r2v.json` |
| p2_e2_c09_robot__st_cel | E2 | st_cel | c09_robot | 42.1s | 38.48s | 2.04 | -24.0 | 667119 | `piH3_1_5_DWD_B65_anime_p2_e2_c09_robot__st_cel.json` |
| p2_e2_c10_dragon__st_water | E2 | st_water | c10_dragon | 42.1s | 38.56s | 3.09 | -31.0 | 1567771 | `piH3_1_5_DWD_B65_anime_p2_e2_c10_dragon__st_water.json` |
| p2_e3_calm_to_anger__st_cel | E3 | st_cel | c03_woman | 42.1s | 38.59s | 0.88 | -25.4 | 617367 | `piH3_1_5_DWD_B65_anime_p2_e3_calm_to_anger__st_cel.json` |
| p2_e3_calm_to_anger__st_r2v | E3 | st_r2v | c03_woman | 124.2s | 82.84s | 5.7 | -44.0 | 1457732 | `h3_anime_p2_e3_calm_to_anger__st_r2v.json` |
| p2_e3_calm_to_joy__st_cel | E3 | st_cel | c03_woman | 42.1s | 38.49s | 1.42 | -27.0 | 707204 | `piH3_1_5_DWD_B65_anime_p2_e3_calm_to_joy__st_cel.json` |
| p2_e3_calm_to_joy__st_r2v | E3 | st_r2v | c03_woman | 123.3s | 82.52s | 6.03 | -40.1 | 1540021 | `h3_anime_p2_e3_calm_to_joy__st_r2v.json` |
| p2_e3_neutral_to_surprise__st_cel | E3 | st_cel | c03_woman | 42.1s | 38.58s | 0.86 | -27.0 | 599571 | `piH3_1_5_DWD_B65_anime_p2_e3_neutral_to_surprise__st_cel.json` |
| p2_e3_neutral_to_surprise__st_r2v | E3 | st_r2v | c03_woman | 123.2s | 81.58s | 5.25 | -24.7 | 1450081 | `h3_anime_p2_e3_neutral_to_surprise__st_r2v.json` |
| p2_e3_smile_to_sad__st_cel | E3 | st_cel | c03_woman | 42.1s | 39.17s | 1.0 | -26.7 | 638387 | `piH3_1_5_DWD_B65_anime_p2_e3_smile_to_sad__st_cel.json` |
| p2_e3_smile_to_sad__st_r2v | E3 | st_r2v | c03_woman | 122.2s | 81.11s | 4.56 | -42.3 | 1406324 | `h3_anime_p2_e3_smile_to_sad__st_r2v.json` |
| p2_e4_gaze_shift__st_cel | E4 | st_cel | c03_woman | 204.7s | 73.74s | 1.23 | -24.5 | 692331 | `piH3_1_5_DWD_B65_anime_p2_e4_gaze_shift__st_cel.json` |
| p2_e4_gaze_shift__st_r2v | E4 | st_r2v | c03_woman | 122.2s | 81.23s | 5.81 | -42.0 | 1310195 | `h3_anime_p2_e4_gaze_shift__st_r2v.json` |
| p2_e4_shy_glance__st_cel | E4 | st_cel | c03_woman | 77.1s | 73.82s | 1.5 | -24.0 | 775539 | `piH3_1_5_DWD_B65_anime_p2_e4_shy_glance__st_cel.json` |
| p2_e4_shy_glance__st_r2v | E4 | st_r2v | c03_woman | 122.2s | 81.07s | 5.82 | -42.2 | 1390969 | `h3_anime_p2_e4_shy_glance__st_r2v.json` |
| p2_e4_suppressed_anger__st_cel | E4 | st_cel | c03_woman | 77.1s | 73.73s | 1.77 | -23.0 | 858718 | `piH3_1_5_DWD_B65_anime_p2_e4_suppressed_anger__st_cel.json` |
| p2_e4_suppressed_anger__st_r2v | E4 | st_r2v | c03_woman | 122.2s | 81.04s | 7.03 | -40.4 | 1468719 | `h3_anime_p2_e4_suppressed_anger__st_r2v.json` |
| p2_e4_tearful_smile__st_cel | E4 | st_cel | c03_woman | 77.1s | 73.77s | 1.08 | -24.4 | 746763 | `piH3_1_5_DWD_B65_anime_p2_e4_tearful_smile__st_cel.json` |
| p2_e4_tearful_smile__st_r2v | E4 | st_r2v | c03_woman | 122.3s | 81.26s | 9.43 | -43.4 | 1674184 | `h3_anime_p2_e4_tearful_smile__st_r2v.json` |
