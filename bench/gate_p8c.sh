#!/bin/bash
# extend P8a to the other 4 pre-registered seeds (1,3,4,5) -> n=8
cd /home/shi3z/xepiflow; O=/data/xepiflow/ComfyUI/output/pih3; M=/data/xepiflow/qgate_n8
echo on > /data/xepiflow/xg.cfg; echo on > /data/xepiflow/f1.cfg; echo on > /data/xepiflow/hq.cfg; echo on > /data/xepiflow/f1dpas.cfg; cp /data/xepiflow/p8_early.json /data/xepiflow/sparse.cfg
for seed in 1 3 4 5; do tag=g2_${seed}_P8e
  ./bench/kchk.sh mark; COND_CACHE=1 SALT=1 FSS=0.5000000000000002 /data/xepiflow/.venv/bin/python run_pih3.py $tag 864 480 124 $seed > /dev/null
  ./bench/kchk.sh check || { echo "ABORT gpu error"; break; }
  ld=$(grep -E 'loaded (partially|completely).*MB loaded' /data/xepiflow/comfy.log | grep -v 'AudioVAE\|577.08' | tail -1 | grep -o 'loaded [a-z]*;')
  [ "$ld" = "loaded completely;" ] || { echo "ABORT: not a full load at $seed"; break; }
  echo "$seed E6_P8e $(ls -t $O/${tag}_*.mp4 | head -1)" >> $M/manifest.txt
done
echo '{"off":true}' > /data/xepiflow/sparse.cfg; echo "gatep8c done"
