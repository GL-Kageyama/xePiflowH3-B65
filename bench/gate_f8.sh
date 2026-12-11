#!/bin/bash
# GATE v2 for FAI8 (fp16-compressed Oacc, chunk M=2; XFA_LIB=libxfa_f8m2.so XFA_LP_ALIGN=64 on server): same rule, seeds 6-9, card1 120 W
cd /home/shi3z/xepiflow; O=/data/xepiflow/ComfyUI/output/pih3; M=/data/xepiflow/qgate_n8
echo on > /data/xepiflow/xg.cfg; echo on > /data/xepiflow/f1.cfg; echo on > /data/xepiflow/hq.cfg; echo on > /data/xepiflow/f1dpas.cfg
echo '{"dense_blocks":[0],"mode":"xfa","sparse_steps":[0,1],"NB":4}' > /data/xepiflow/sparse.cfg
for seed in 6 7 8 9; do tag=g2_${seed}_E6F8
  ./bench/kchk.sh mark; COND_CACHE=1 SALT=1 FSS=0.5000000000000002 /data/xepiflow/.venv/bin/python run_pih3.py $tag 864 480 124 $seed > /dev/null
  ./bench/kchk.sh check || { echo "ABORT gpu error"; break; }
  ld=$(grep -E 'loaded (partially|completely).*MB loaded' /data/xepiflow/comfy.log | grep -v 'AudioVAE\|577.08' | tail -1 | grep -o 'loaded [a-z]*;')
  [ "$ld" = "loaded completely;" ] || { echo "ABORT: not a full load at $seed"; break; }
  echo "seed $seed $(grep "\[denoise\]" /data/xepiflow/comfy.log | tail -1)" >> /data/xepiflow/qgate_n8/f8_denoise.txt
  echo "$seed E6_F8M2on $(ls -t $O/${tag}_*.mp4 | head -1)" >> $M/manifest.txt
done
echo off > /data/xepiflow/f1.cfg; echo '{"off":true}' > /data/xepiflow/sparse.cfg; echo "gatefhq done"
