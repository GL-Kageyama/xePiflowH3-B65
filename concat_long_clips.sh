#!/bin/bash
# Concatenate H3 clips (same codec/resolution/fps) into one mp4.
# usage: concat_long_clips.sh OUT.mp4 CLIP1.mp4 CLIP2.mp4 [CLIP3.mp4 ...]
set -e
OUT="$1"; shift
LIST=$(mktemp)
trap 'rm -f "$LIST"' EXIT
for f in "$@"; do
  [ -f "$f" ] || { echo "missing: $f" >&2; exit 1; }
  printf "file '%s'\n" "$(readlink -f "$f")" >> "$LIST"
done
ffmpeg -y -v warning -f concat -safe 0 -i "$LIST" -c copy "$OUT"
ffprobe -v error -show_entries format=duration:stream=codec_type,codec_name,width,height,nb_frames -of default=noprint_wrappers=1 "$OUT"
