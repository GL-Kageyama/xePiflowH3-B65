# MiniMax H3 / pi-H3 1.5 DWD 動作確認マトリクス（2026-12-17）

## 目的
- CLI（ComfyUI API + 条件付けキャッシュ）で、複数モチーフ×複数スタイル（実写・アニメ・イラスト・3D）を網羅的に順番に生成し、H3パイプラインの安定性・品質・所要時間を確認する。
- GUI（ComfyUI画面）は使わず、`scripts/verify_batch.py` が自動で実行する。

## 条件
- 環境: `XEPI_ROOT=<HDD>/xepiflow`（port 8189、`scripts/start_h3.sh` の検証済み設定: `--fast-disk`, `XF_MEM_MAX=26G`, `XF_SWAP_MAX=8G`, `XPU_INT8=1`, `XPU_INT8_FUSED=0`, `RMSROPE=0`）
- 解像度/長さ/step: 864×480 / 124 frames (5s @24fps) / 2step（DWD）
- seed: 1001〜1016（ケースごとに固定）
- プロンプト: 各ケース `prompts/verify/NN_motif_style.txt`（H3形式: integrated_multimodal_description / overall_soundscape / non_diegetic_music）
- 出力: `<XEPI_ROOT>/ComfyUI/output/pih3/<name>_00001_.mp4`（映像＋ステレオ音声）
- ログ/結果: `<XEPI_ROOT>/verify/{batch.log,encode_results.jsonl,generate_results.jsonl}`

## マトリクス（実行順）
| # | name | モチーフ | スタイル | 主な特殊演出 |
|---|---|---|---|---|
| 01 | 01_balloon_live | 気球と鏡面湖 | 実写シネマ | 水銀的破裂→金色粒子→クジラ型気球、オーロラ、残像、浮遊都市反射 |
| 02 | 02_balloon_anime | 気球と鏡面湖 | 日本アニメ | 同上（作画・スピード線・インパクトフレーム） |
| 03 | 03_balloon_illust | 気球と鏡面湖 | イラスト/絵本 | 同上（絵本・紙彫りレイヤー・パララックス） |
| 04 | 04_balloon_3dcg | 気球と鏡面湖 | 3Dアニメ/トイ | 同上（ビニル/クレイ質感・ミニチュア） |
| 05 | 05_deepsea_live | 深海のクラゲとクジラ | 実写シネマ | 海→星空溶解、クラゲ→銀河、鯨→光る魚群→三日月、珊瑚→結晶都市 |
| 06 | 06_deepsea_anime | 深海のクラゲとクジラ | 日本アニメ | 同上 |
| 07 | 07_deepsea_illust | 深海のクラゲとクジラ | イラスト/絵本 | 同上 |
| 08 | 08_deepsea_3dcg | 深海のクラゲとクジラ | 3Dアニメ/トイ | 同上 |
| 09 | 09_neoncity_live | 雨のネオン未来都市 | 実写シネマ | 雨滴バレットタイム、逆さま都市反射、光の龍、列車→ピクセル→光る鯉 |
| 10 | 10_neoncity_anime | 雨のネオン未来都市 | 日本アニメ | 同上 |
| 11 | 11_neoncity_illust | 雨のネオン未来都市 | イラスト/絵本 | 同上 |
| 12 | 12_neoncity_3dcg | 雨のネオン未来都市 | 3Dアニメ/トイ | 同上 |
| 13 | 13_sakura_live | 夜桜と狐の神社 | 実写シネマ | 花びら→光る鯉、墨絵渦→満月ポータル、冬→春→秋モーフ、提灯→星座 |
| 14 | 14_sakura_anime | 夜桜と狐の神社 | 日本アニメ | 同上 |
| 15 | 15_sakura_illust | 夜桜と狐の神社 | イラスト/絵本 | 同上 |
| 16 | 16_sakura_3dcg | 夜桜と狐の神社 | 3Dアニメ/トイ | 同上 |

## 実行手順
1. プロンプト生成: `cd ~/xePiflowH3-B65 && python3 scripts/make_verify_prompts.py`
2. Phase A（条件付け保存・TEを1回だけロード）:
   `python3 ~/xePiflowH3-B65/scripts/verify_batch.py encode`（サーバー起動中に実行。16件を順次 H3CondSave）
3. サーバー再起動（TEをVRAMから追い出し、DiTをフル搭載にする）:
   `pkill -f 'main.py --listen 127.0.0.1 --port 8189'; ~/xePiflowH3-B65/scripts/start_h3.sh`
4. Phase B（順次生成・DiTのみ）:
   `python3 ~/xePiflowH3-B65/scripts/verify_batch.py generate`
5. 状態確認: `python3 ~/xePiflowH3-B65/scripts/verify_batch.py status`

## 所要時間の目安
- Phase A: TEロード約3.5分＋各プロンプトのエンコード（TEはロード済みを再利用）
- Phase B: DiTロード込み初回約3分＋1本あたり約43〜50秒ウォーム
- 合計目安: 約25〜35分（16本）

## 結果（2026-12-17 実行）

### Phase A: 条件付け保存（16/16 OK）
- 初回（TEロード込み）: `01_balloon_live` 217.2秒
- 2回目（サーバー再起動後のTEロード込み）: `02_balloon_anime` 149.8秒
- 3回目以降（TEロード済み再利用）: 各 4.0〜6.0秒
- cond保存先: `$XEPI_ROOT/cond/<sha1>.pt`（全16件 + 既存2件 = 18件）

### Phase B: 生成（16/16 success、すべて映像＋音声トラックあり）
- 合計時間: 約15分（01のDiTロード約200秒を含む）
- ウォーム生成: **平均44.4秒/本**（最小44.1 / 最大46.1秒、864×480・5秒・2step）
- 出力合計: 55.8MB

| # | name | モチーフ | スタイル | 結果 | wall | size |
|---|---|---|---|---|---|---|
| 01 | 01_balloon_live | 気球と鏡面湖 | 実写シネマ | OK | 250.0s（DiTロード込み） | 2.65MB |
| 02 | 02_balloon_anime | 気球と鏡面湖 | 日本アニメ | OK | 44.1s | 2.76MB |
| 03 | 03_balloon_illust | 気球と鏡面湖 | イラスト/絵本 | OK | 44.1s | 2.68MB |
| 04 | 04_balloon_3dcg | 気球と鏡面湖 | 3Dアニメ/トイ | OK | 44.1s | 2.83MB |
| 05 | 05_deepsea_live | 深海のクラゲとクジラ | 実写シネマ | OK | 45.1s | 2.88MB |
| 06 | 06_deepsea_anime | 深海のクラゲとクジラ | 日本アニメ | OK | 44.1s | 3.27MB |
| 07 | 07_deepsea_illust | 深海のクラゲとクジラ | イラスト/絵本 | OK | 44.1s | 3.66MB |
| 08 | 08_deepsea_3dcg | 深海のクラゲとクジラ | 3Dアニメ/トイ | OK | 46.1s | 3.51MB |
| 09 | 09_neoncity_live | 雨のネオン未来都市 | 実写シネマ | OK | 44.1s | 3.29MB |
| 10 | 10_neoncity_anime | 雨のネオン未来都市 | 日本アニメ | OK | 44.1s | 4.17MB |
| 11 | 11_neoncity_illust | 雨のネオン未来都市 | イラスト/絵本 | OK | 44.1s | 3.51MB |
| 12 | 12_neoncity_3dcg | 雨のネオン未来都市 | 3Dアニメ/トイ | OK | 44.2s | 3.32MB |
| 13 | 13_sakura_live | 夜桜と狐の神社 | 実写シネマ | OK | 45.1s | 4.24MB |
| 14 | 14_sakura_anime | 夜桜と狐の神社 | 日本アニメ | OK | 44.1s | 4.60MB |
| 15 | 15_sakura_illust | 夜桜と狐の神社 | イラスト/絵本 | OK | 44.2s | 3.68MB |
| 16 | 16_sakura_3dcg | 夜桜と狐の神社 | 3Dアニメ/トイ | OK | 45.1s | 4.75MB |

- 出力: `<XEPI_ROOT>/ComfyUI/output/pih3/01_balloon_live_00001_.mp4` 〜 `16_sakura_3dcg_00001_.mp4`
- 生ログ: `$XEPI_ROOT/verify/{batch.log,encode_results.jsonl,generate_results.jsonl,encode_run.log,generate_run.log}`
- 備考: 全件で `soun`/`vide` トラックを確認。Phase A開始時にDiTがVRAMに残っているとTEが部分搭載になり遅くなるため、**encode前にサーバーをクリーン再起動**するのが重要（今回も再起動して安定）。
