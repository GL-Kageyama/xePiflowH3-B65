# Stage 6 最終編集レポート（2026-12-26）

- 作品: クジラを追って（制作時の仮題: 空飛ぶクジラ（仮）） / 28カット / 4322f / 180.0833秒 @ 24fps / 864×480
- EDL（差し替え可能）: `results/stage6_edit_manifest.json`
- **採用表（カット別・タイムコード付き）: `results/stage6_cut_selection_table.md`**
- 差し替え候補プール（全候補のHDDパス）: `results/stage6_swap_candidates.json`
- 生成スクリプト: `scripts/assemble_film.py`（`--make-edl` / `--build` / `--swap Cut=path` / 試作 `--vf`）

## 1. 最終動画（ベースライン）

| ファイル | 内容 | frames | 尺 | 解像度 | 音声 | サイズ | sha256 |
|---|---|---:|---:|---|---|---:|---|
| `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/06_final/with_audio/film_v1_with_audio.mp4` | baseline with generated audio | 4322 | 180.133s | 864×480 | あり | 76.148MB | `c9357af90eff38fa` |
| `/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/stages/06_final/silent/film_v1_silent.mp4` | baseline silent (no audio stream) | 4322 | 180.0837s | 864×480 | なし | 73.291MB | `39871c4cabf73729` |

- 連結は ffmpeg concat demuxer の**ストリームコピー**（再エンコードなし）。
- 音声付きは生成音声（AAC 32kHz stereo）を保持（無声化前の素材）。無声版は音声ストリームなし。
- 両版とも 4322 frames・28カット順を確認（`results/stage6_ffprobe_report.json`）。

## 2. 後処理トライアル（格子低減・2xアップスケール）

16px 格子は VAE 構造由来でワークフロー回避不可（`docs/verification/07_3min_silent_film/H3_VAE_GRID_NOTE_ja.md`）。
サンプル3カット（S12-C3 / S9-C3 / S1-C1）とフル尺で後処理の効果を実測した。
詳細: `qa/STAGE6_POSTPROCESS_TRIALS.md`、`results/stage6_postprocess_trials.json`、
クロップ比較: `$XEPI_ROOT/verify_film/stages/06_final/sheets/trial_<Cut>_crops.png`。

### 2.1 サンプル3カット（orig 比）

| variant | 内容 | p16 x/y（3カット平均） | sharp 比 |
|---|---|---:|---:|
| orig | 無加工 | 1.088 | 1.00 |
| gblur04 | gblur σ=0.4 | 1.085 | 0.68 |
| hqdn3d_light | hqdn3d 弱め | 1.099 | 0.97 |
| up2down | 2x lanczos→ダウン | 1.081 | 0.87 |
| up2down_gblur02 | 2x→ダウン→gblur 0.2 | 1.080 | 0.80 |
| up2_blur05_down | 2x→gblur 0.5→ダウン | 1.076 | 0.73 |
| up2_blur08_down | 2x→gblur 0.8→ダウン | 1.074 | 0.59 |
| up2 | 2x lanczos 出力 1728×960 | 1.196 | 0.11 |

### 2.2 フル尺トライアル

| フィルム | 解像度 | p16 x/y med | p16 x/y p90 | p32 x/y med | sharp | サイズ |
|---|---|---:|---:|---:|---:|---:|
| `film_v1_silent_up2down_trial.mp4` | 864×480 | 1.1016 / 1.1038 | 1.2297 / 1.2118 | 1.1083 / 1.1133 | 311.4 | 79.06MB |
| `film_v1_silent_up2_blur05_down_trial.mp4` | 864×480 | 1.0961 / 1.0988 | 1.2195 / 1.2035 | 1.1043 / 1.1067 | 268.26 | 76.935MB |
| `film_v1_up2x_trial_silent.mp4` | 1728×960 | 1.2606 / 1.2377 | 1.4285 / 1.3568 | 1.2978 / 1.28 | 42.01 | 225.936MB |

### 2.3 結論（提案・人間確認待ち）

- 格子低減は**限定的**: フル尺 p16 y は baseline 1.119 → `up2down` 1.104 / `up2_blur05_down` 1.099。
  シャープネスは `up2down` 340→311（−8.5%）、`up2_blur05_down` 340→268（−21%）。
- `gblur04` / `hqdn3d_light` は p16 がわずかに増え、シャープネス減が大きい（非推奨）。
- 2x アップスケール単独（`up2`）は格子を**増幅**（1728×960 で p16 1.26/1.24、p32 1.30/1.28）。
  2x を正式採用するなら格子対策との併用か、学習ベース（Real-ESRGAN 等）の別検討が必要。
- 推奨: 正式版はベースライン `film_v1`（with_audio / silent）。格子が気になる場合の選択肢として
  `film_v1_silent_up2down_trial.mp4`（軽い低減）と `film_v1_silent_up2_blur05_down_trial.mp4`（強め・ソフト）を用意。
  2x 版（`film_v1_up2x_trial_*`）は試作として保持（正式採用は未定）。

## 3. カット差し替え（再編集）手順

1. `results/stage6_cut_selection_table.md` で対象カットの現行採用とタイムコードを確認。
2. `results/stage6_swap_candidates.json` から差し替え候補のHDDパスを選ぶ。
3. `python3 scripts/assemble_film.py --swap S9-C3=<mp4の絶対パス> --make-edl`（EDL・採用表を更新）。
4. `python3 scripts/assemble_film.py --build`（約0.3秒/本、ストリームコピーで再連結）。
5. `python3 scripts/stage6_report.py` で本レポート・メディアマニフェストを再生成。

## 4. メディアの保存

- 最終メディアは HDD: `$XEPI_ROOT/verify_film/stages/06_final/{with_audio,silent,trials,sheets,reports}/`。
- Git LFS はこの公開フォークではアップロード不可（`.gitattributes` の注記）。リポジトリには
  EDL・採用表・レポート・指標JSON のみをコミットし、メディアはパスと sha256（`results/stage6_final_media.json`）で参照。

