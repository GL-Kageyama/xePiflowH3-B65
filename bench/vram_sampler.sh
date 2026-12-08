#!/bin/bash
# vram_sampler.sh OUT : every 0.2 s append "epoch usage_MB free_MB" from the xe debugfs vram_mm of 03:00.0 (needs sudo)
D=/sys/kernel/debug/dri/0000:03:00.0/tile0/vram_mm
while true; do sudo -n cat $D 2>/dev/null | awk -v t=$(date +%s.%N) '/usage:/{u=$2} /free:/{match($0,/free: [0-9]+/); f=substr($0,RSTART+6,RLENGTH-6)} END{printf "%s %d %s\n", t, u/1048576, f}' >> $1; sleep 0.2; done
