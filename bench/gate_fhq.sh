#!/bin/bash
# GATE v2 for F1 (pre-registered rule unchanged): E6 config with block F1 fusion ON, seeds 6-9, compared with dense_a (seeds 6-9) and the XGOFF floor already in /data/xepiflow/qgate_n8/manifest.txt.
cd /home/shi3z/xepiflow; O=/data/xepiflow/ComfyUI/output/pih3; M=/data/xepiflow/qgate_n8
echo on > /data/xepiflow/xg.cfg; echo on > /data/xepiflow/f1.cfg; echo on > /data/xepiflow/hq.cfg; echo on > /data/xepiflow/f1dpas.cfg
echo '{"dense_blocks":[0],"mode":"xfa","sparse_steps":[0,1]}' > /data/xepiflow/sparse.cfg
for seed in 6 7 8 9; do tag=g2_${seed}_E6FHQ
  ./bench/kchk.sh mark; COND_CACHE=1 SALT=1 FSS=0.5000000000000002 /data/xepiflow/.venv/bin/python run_pih3.py $tag 864 480 124 $seed > /dev/null
  ./bench/kchk.sh check || { echo "ABORT gpu error"; break; }
  ld=$(grep -E 'loaded (partially|completely).*MB loaded' /data/xepiflow/comfy.log | grep -v 'AudioVAE\|577.08' | tail -1 | grep -o 'loaded [a-z]*;')
  [ "$ld" = "loaded completely;" ] || { echo "ABORT: not a full load at $seed"; break; }
  echo "$seed E6_F1HQ2on $(ls -t $O/${tag}_*.mp4 | head -1)" >> $M/manifest.txt
done
echo off > /data/xepiflow/f1.cfg; echo '{"off":true}' > /data/xepiflow/sparse.cfg; echo "gatefhq done"
