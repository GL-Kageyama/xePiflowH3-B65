#!/bin/bash
# F1 A/B on one server (E6 config): f1.cfg off/on alternating; sample seconds from memwatch "< sample" lines
cd /home/shi3z/xepiflow; echo '{"dense_blocks":[0],"mode":"xfa","sparse_steps":[0,1]}' > /data/xepiflow/sparse.cfg
smp() { grep "\[denoise\]" /data/xepiflow/comfy.log | tail -1 | grep -o "[0-9.]* s$"; }
run() { ./bench/kchk.sh mark; COND_CACHE=1 /data/xepiflow/.venv/bin/python run_pih3.py $1 864 480 124 1 > /tmp/f1ab.out; ./bench/kchk.sh check || { echo ABORT; exit 3; }
  echo "$1 f1=$(cat /data/xepiflow/f1.cfg) sample $(smp) $(grep -o '"wall": [0-9.]*' /tmp/f1ab.out) hash $(ffmpeg -loglevel error -i $(ls -t /data/xepiflow/ComfyUI/output/pih3/$1_*.mp4 | head -1) -f rawvideo -pix_fmt rgb24 - | sha1sum | cut -c1-8)"; }
echo off > /data/xepiflow/f1.cfg; run f1warm
echo check > /data/xepiflow/f1.cfg; run f1chk; grep -E "block_f1|self-check|WARNING layer" /data/xepiflow/comfy.log | tail -12 | cut -c1-520
for i in $(seq 1 ${PAIRS:-3}); do echo off > /data/xepiflow/f1.cfg; run f1off$i; echo on > /data/xepiflow/f1.cfg; run f1on$i; done
echo '{"off":true}' > /data/xepiflow/sparse.cfg; echo "f1ab done"
