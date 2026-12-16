#!/bin/bash
HDD=/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2
ROOT=$HDD/xepiflow
DL=$ROOT/dl
BASE=https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main
LOG=$ROOT/dl_wget.log
mkdir -p "$DL/vae" "$DL/text_encoders" "$DL/diffusion_models"
dl() {
  rel="$1"
  target="$DL/$rel"
  echo "$(date +%H:%M:%S) START $rel current=$(stat -c %s "$target" 2>/dev/null || echo 0)" >> "$LOG"
  wget -c --tries=0 --timeout=30 --waitretry=5 -O "$target" "$BASE/$rel?download=true" >> "$LOG" 2>&1
  echo "$(date +%H:%M:%S) END $rel size=$(stat -c %s "$target" 2>/dev/null || echo 0)" >> "$LOG"
}
dl vae/minimax_h3_video_vae_int8_convrot.safetensors
dl text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors
dl diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors
echo "$(date +%H:%M:%S) ALL_DONE" >> "$LOG"
