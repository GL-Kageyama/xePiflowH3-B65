# Stage 8 手動カット割り（クジラ2.mp4）解析・再構成レポート（2026-12-26）

- 入力（Mac/iMovie 書き出し）: `/home/kage/デスクトップ/手動カット割り/クジラ2.mp4` — 1280×720, 23.976fps, 3160f, 131.798s
- 解析: `scripts/analyze_manual_edit.py`（`qa/STAGE8_MANUAL_EDIT_ANALYSIS.md`、`results/stage8_manual_edit_analysis.json`）

## 1. 解析結果

- **20 カット**（元28 → 20、**削除 8 カット**）、全カット元クリップ全長（トリムなし）、順序変更あり
- 削除カット: S2-C2, S5-C2, S9-C2, S9-C3, S10-C3, S11-C1, S11-C2, S12-C3
- 差し替え: **S2-C1 は承認外候補 `S2-C1__s2s02`**（seed 8502, stage2_pilot、desktopのファイルと sha256 一致）
- 合計 3160 フレーム = 24fps で 131.667 秒（Mac 書き出しは 23.976fps で 131.798 秒）

| # | Cut | 候補 | seed | frames | 秒 | Mac書き出し時間 | 一致 |
|---:|---|---|---:|---:|---:|---|---|
| 1 | S1-C1 | `S1-C1__s2s02` | 8501 | 209 | 8.71 | 0.00–8.72s | 0.953 |
| 2 | S2-C1 | `S2-C1__s2s02` | 8502 | 209 | 8.71 | 8.72–17.43s | 0.934 |
| 3 | S1-C2 | `S1-C2__s3s01` | 7601 | 124 | 5.17 | 17.43–22.61s | 0.961 |
| 4 | S3-C1 | `S3-C1__s3v2s02` | 8801 | 124 | 5.17 | 22.61–27.78s | 0.931 |
| 5 | S3-C2 | `S3-C2__s2s01` | 7503 | 124 | 5.17 | 27.78–32.95s | 0.951 |
| 6 | S4-C1 | `S4-C1__s3v2s02` | 8802 | 209 | 8.71 | 32.95–41.67s | 0.933 |
| 7 | S4-C2 | `S4-C2__s3v2s02` | 8803 | 124 | 5.17 | 41.67–46.84s | 0.962 |
| 8 | S5-C1 | `S5-C1__s4v2s01` | 7901 | 124 | 5.17 | 46.84–52.01s | 0.929 |
| 9 | S6-C1 | `S6-C1__s2s02` | 8504 | 209 | 8.71 | 52.01–60.73s | 0.941 |
| 10 | S6-C3 | `S6-C3__s4s01` | 7904 | 124 | 5.17 | 60.73–65.90s | 0.931 |
| 11 | S6-C2 | `S6-C2__s4s03` | 9903 | 124 | 5.17 | 65.90–71.07s | 0.937 |
| 12 | S7-C1 | `S7-C1__s4s01` | 7905 | 209 | 8.71 | 71.07–79.79s | 0.944 |
| 13 | S7-C2 | `S7-C2__s4s01` | 7906 | 124 | 5.17 | 79.79–84.96s | 0.967 |
| 14 | S8-C1 | `S8-C1__s4s01` | 7907 | 124 | 5.17 | 84.96–90.13s | 0.955 |
| 15 | S8-C2 | `S8-C2__s4s01` | 7908 | 124 | 5.17 | 90.13–95.30s | 0.933 |
| 16 | S10-C1 | `S10-C1__s5s02` | 9004 | 209 | 8.71 | 95.30–104.02s | 0.947 |
| 17 | S9-C1 | `S9-C1__s5s01` | 8001 | 209 | 8.71 | 104.02–112.74s | 0.952 |
| 18 | S10-C2 | `S10-C2__s5v2s01` | 8005 | 124 | 5.17 | 112.74–117.91s | 0.942 |
| 19 | S12-C1 | `S12-C1__s2s02` | 8505 | 209 | 8.71 | 117.91–126.63s | 0.927 |
| 20 | S12-C2 | `S12-C2__s5s01` | 8009 | 124 | 5.17 | 126.63–131.80s | 0.932 |

## 2. 再構成（元クリップから再連結、Mac の再エンコードを経由しない）

- EDL: `results/stage8_manual_edit_manifest.json`（20カット, 3160f, 131.6667s）
- `python3 scripts/assemble_film.py --edl results/stage8_manual_edit_manifest.json --build --out-subdir manual_edit --name film_v2_manual --audio-mode both`

| ファイル | 内容 | 解像度 | frames | 尺 | 音声 | サイズ | 格子 p16 x/y | 格子 p32 x/y | sharp | sha256 |
|---|---|---|---:|---:|---|---:|---:|---:|---:|---|
| `film_v2_manual_with_audio.mp4` | rebuilt from sources (with audio) | 864×480 | 3160 | 131.7162s | あり | 56.642MB | —/— | —/— | — | `a980ebd5e0b5f3f7` |
| `film_v2_manual_silent.mp4` | rebuilt from sources (silent) | 864×480 | 3160 | 131.6669s | なし | 54.554MB | —/— | —/— | — | `40055a020cc2f075` |
| `film_v2_manual_anime6b_2x_with_audio.mp4` | 2x 1728x960 with audio | 1728×960 | 3160 | 131.7162s | あり | 215.215MB | —/— | —/— | — | `4649518c3290af84` |
| `film_v2_manual_anime6b_2x_silent.mp4` | 2x 1728x960 silent | 1728×960 | 3160 | 131.6667s | なし | 213.129MB | 1.0965/1.0981 | 1.1113/1.1311 | 468.87 | `eced116079756c7f` |
| `film_v2_manual_anime6b_4x_with_audio.mp4` | 4x 3456x1920 with audio | 3456×1920 | 3160 | 131.7162s | あり | 620.4MB | —/— | —/— | — | `5f3597520549f45f` |
| `film_v2_manual_anime6b_4x_silent.mp4` | 4x 3456x1920 silent | 3456×1920 | 3160 | 131.6667s | なし | 618.317MB | 1.1838/1.1321 | 1.1795/1.159 | 137.44 | `4b7d86821e44e38f` |

- 保存先: `$XEPI_ROOT/verify_film/stages/06_final/manual_edit/`（`film_v2_manual_*.mp4`、`upscaled/anime6b_2x/`、`upscaled/anime6b_4x/`）
- アップスケール: Stage 7 と同じ `RealESRGAN_x4plus_anime_6B`（spandrel, XPU, fp16, batch 4、`scripts/upscale_manual_film.sh`）。2x 推奨 / 4x は最大解像度版。
- Mac 書き出しは 1280×720/23.976fps かつ再エンコード済みのためスケール・fpsが変わる。本再構成版は元の 864×480/24fps を維持し、そこからアップスケールしている。
- 境界確認シート: `06_final/sheets/manual_edit_boundaries.png`

## 3. 完成（2026-12-26 人間承認）

- **これにて完成**（`results/stage8_decision.json`）。**正式タイトル「クジラを追って」、2026-12-26 に YouTube へ公開済み**（https://youtu.be/5eAICEwfy-0 、制作時の仮題は「空飛ぶクジラ（仮）」）。最終版は手動カット割り版（20カット, 3160f, 131.67s）を元クリップから再構成した 2x（1728×960, 推奨）/ 4x（3456×1920, 最大解像度版）。864×480 の元解像度版も保持。
- 成果物（`$XEPI_ROOT/verify_film/stages/06_final/manual_edit/`）:
  - `film_v2_manual_{with_audio,silent}.mp4`
  - `upscaled/anime6b_2x/film_v2_manual_anime6b_2x_{with_audio,silent}.mp4`
  - `upscaled/anime6b_4x/film_v2_manual_anime6b_4x_{with_audio,silent}.mp4`
- 関連: `qa/STAGE6_FINAL_EDIT_REPORT.md`（v1 28カット版の編集・差し替え表）、`qa/STAGE7_UPSCALE_REPORT.md`（アップスケール方針）、`results/stage8_manual_final_media.json`（sha256・ffprobe）。


