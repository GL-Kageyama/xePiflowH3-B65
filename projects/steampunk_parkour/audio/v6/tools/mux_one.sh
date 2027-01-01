#!/bin/bash
# v6: カット 1 本に「完全新規の音」を貼る（H3 の音は剥がす）
# usage: mux_one.sh <video.mp4> <clip_name> <out.mp4> [audio_dir]
#   audio_dir 既定 = このスクリプトの 1 つ上（audio/v6）
set -eu
V="$1"; CLIP="$2"; OUT="$3"; AD="${4:-$(cd "$(dirname "$0")/.." && pwd)}"
TMP=$(mktemp -d)
# 1) 映像だけ（H3 の音を完全に除去）
ffmpeg -y -loglevel error -i "$V" -an -c:v copy "$TMP/silent.mp4"
# 2) ステムを推奨ゲインでミックス（SFX 0 / BGM -8 / AMB -12 dB）
IN=(); AF=""; N=0
for s in sfx bgm amb; do
  f="$AD/per_cut/${CLIP}_${s}.wav"
  [ -f "$f" ] || continue
  g=0; [ "$s" = "bgm" ] && g=-8; [ "$s" = "amb" ] && g=-12
  ffmpeg -y -loglevel error -i "$f" -af "volume=${g}dB" "$TMP/${s}.wav"
  IN+=("-i" "$TMP/${s}.wav"); N=$((N+1))
done
if [ "$N" -gt 0 ]; then
  ARGS=""; for i in $(seq 0 $((N-1))); do ARGS="$ARGS[$i:a]"; done
  ffmpeg -y -loglevel error "${IN[@]}" -filter_complex "${ARGS}amix=inputs=${N}:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11" \
    -c:a pcm_s24le "$TMP/mix.wav"
  ffmpeg -y -loglevel error -i "$TMP/silent.mp4" -i "$TMP/mix.wav" -c:v copy -c:a aac -b:a 192k -shortest "$OUT"
else
  cp "$TMP/silent.mp4" "$OUT"
fi
rm -rf "$TMP"
echo "wrote $OUT"
