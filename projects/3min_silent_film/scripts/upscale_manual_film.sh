#!/usr/bin/env bash
# Stage 8: upscale the manual-edit baseline (film_v2_manual) with RealESRGAN_x4plus_anime_6B.
#   2x: 1728x960  -> 06_final/manual_edit/upscaled/anime6b_2x/film_v2_manual_anime6b_2x_{with_audio,silent}.mp4
#   4x: 3456x1920 -> 06_final/manual_edit/upscaled/anime6b_4x/film_v2_manual_anime6b_4x_{with_audio,silent}.mp4
# Requires H3 ComfyUI (port 8189) stopped to free VRAM.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=/home/kage/ComfyUI/.venv/bin/python
F=${XEPI_ROOT:-/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow}/verify_film/stages/06_final
SRC=$F/manual_edit/film_v2_manual_with_audio.mp4
MODEL=RealESRGAN_x4plus_anime_6B.safetensors
OUT=$F/manual_edit/upscaled
mkdir -p "$OUT/anime6b_2x" "$OUT/anime6b_4x"

echo "== 2x =="
$PY scripts/upscale_video.py --video "$SRC" --model "$MODEL" \
  --out "$OUT/anime6b_2x/film_v2_manual_anime6b_2x_with_audio.mp4" \
  --target 1728x960 --half --batch 4 --with-audio --crf 16 \
  --stats results/stage8_upscale_film_2x.json
ffmpeg -y -v error -i "$OUT/anime6b_2x/film_v2_manual_anime6b_2x_with_audio.mp4" \
  -c:v copy -an -movflags +faststart "$OUT/anime6b_2x/film_v2_manual_anime6b_2x_silent.mp4"

echo "== 4x =="
$PY scripts/upscale_video.py --video "$SRC" --model "$MODEL" \
  --out "$OUT/anime6b_4x/film_v2_manual_anime6b_4x_with_audio.mp4" \
  --half --batch 4 --with-audio --crf 16 \
  --stats results/stage8_upscale_film_4x.json
ffmpeg -y -v error -i "$OUT/anime6b_4x/film_v2_manual_anime6b_4x_with_audio.mp4" \
  -c:v copy -an -movflags +faststart "$OUT/anime6b_4x/film_v2_manual_anime6b_4x_silent.mp4"

echo "UPSCALE_MANUAL_DONE"
