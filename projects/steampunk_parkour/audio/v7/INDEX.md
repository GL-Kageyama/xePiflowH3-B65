# v7 — MV（映像＋ACE-Step 1.5 音楽）

| ファイル | 内容 |
|---|---|
| **`mv_video_v2.mp4`** | **MV 本編 v2（インスト・`mv_f`・相関 0.223）** |
| **`mv_video_v2_lyrics.mp4`** | **v2 歌詞あり（`mv_e`・相関 0.287）** |
| `mv_video_with_music.mp4` | **MV 本編（161.41 秒・映像は無加工＋音楽差し替え）** インスト版（`mv_b`） |
| `mv_video_with_music_lyrics.mp4` | **歌詞あり版**（`mv_d`・日本語歌詞 `mv_d_lyrics.txt`） |
| `mv_b.mp3` / `mv_d.mp3` | 音楽だけ（試聴用） |
| `mv_d_lyrics.txt` | 歌詞（[Intro]/[Verse]/[Chorus]/[Outro] 構造） |

## 生成条件
- 映像: `~/デスクトップ/クリップ連結/スチームボール（課題）１.mp4`（161.41 秒・26 カット・ショット中央値 5.17 秒）
- 音楽: **ACE-Step 1.5**（ComfyUI 8187? 8188・`ace_step_1.5_turbo_aio.safetensors`・8 step・XPU）
- **BPM 139**（3 小節 = 5.18 秒 → 5.17 秒パルスに一致）／D minor／日本語／162 秒
- 拍位相を映像のカット位相に合わせて mux（`scripts/mv_mux.py`・シフト 0.06〜0.24 秒）

## 判定（`results/mv_match_*.json`）
| 候補 | BPM | カット平均ずれ | ±80ms 率 | 拍オンセット強度 | エネルギー相関 | LUFS |
|---|---:|---:|---:|---:|---:|---:|
| mv_a | 116 | 148.5ms（位相未補正）| 0.23 | 0.91 | 0.08 | −11.7 |
| mv_b | 139 | **55.0ms** | **0.654** | 0.96 | 0.098 | −18.8 |
| mv_c | 139 | 55.0ms | 0.654 | 0.99 | −0.029 | −18.6 |
| mv_d（歌詞）| 139 | 55.0ms | 0.654 | **1.01** | 0.058 | −11.9 |

## 再現
```bash
cd ~/xePiflowH3-B65/projects/steampunk_parkour
~/ComfyUI/run.sh --port 8188 &
python3 scripts/mv_analyze.py "<video>" --out results/mv_analysis.json --verbose
python3 scripts/mv_make.py --analysis results/mv_analysis.json --name mv_b --bpm 139 --duration 162 \
  --tags 'steampunk adventure music video, fast energetic orchestral, brass fanfare, pounding drums, driving strings, heroic' \
  --language ja --keyscale 'D minor' --seed 42
python3 scripts/mv_mux.py --match results/mv_match_mv_b.json --video "<video>" --out audio/v7/mv_video_with_music.mp4
```
