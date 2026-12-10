#!/bin/bash
# HQ2 A/B on one server (E6 config, F1 on): engine.cfg off/on alternating; metric = [denoise] seconds
cd /home/shi3z/xepiflow; echo '{"dense_blocks":[0],"mode":"xfa","sparse_steps":[0,1]}' > /data/xepiflow/sparse.cfg; echo on > /data/xepiflow/f1.cfg
smp() { grep "\[denoise\]" /data/xepiflow/comfy.log | tail -1 | grep -o "[0-9.]* s$"; }
run() { ./bench/kchk.sh mark; COND_CACHE=1 /data/xepiflow/.venv/bin/python run_pih3.py $1 864 480 124 1 > /tmp/enab.out; ./bench/kchk.sh check || { echo ABORT; exit 3; }
  echo "$1 engine=$(cat /data/xepiflow/engine.cfg) denoise $(smp) hash $(ffmpeg -loglevel error -i $(ls -t /data/xepiflow/ComfyUI/output/pih3/$1_*.mp4 | head -1) -f rawvideo - | md5sum | cut -c1-8)"; }
echo off > /data/xepiflow/engine.cfg; echo on > /data/xepiflow/hq.cfg; echo on > /data/xepiflow/f1dpas.cfg; echo on > /data/xepiflow/sgc.cfg; run enwarm
for i in $(seq 1 ${PAIRS:-3}); do echo off > /data/xepiflow/engine.cfg; run enoff$i; echo on > /data/xepiflow/engine.cfg; run enon$i; done
echo '{"off":true}' > /data/xepiflow/sparse.cfg; echo "enab done"
