#!/bin/bash
# GATE v2 (rule unchanged) for mixed-precision attention: INT8 P.V on blocks 1-35 (P8e) and on blocks 1-49 (P8a); everything else = E6 + F1 + HQ2 stack. Seeds 6-9.
cd /home/shi3z/xepiflow; O=/data/xepiflow/ComfyUI/output/pih3; M=/data/xepiflow/qgate_n8
echo on > /data/xepiflow/xg.cfg; echo on > /data/xepiflow/f1.cfg; echo on > /data/xepiflow/hq.cfg; echo on > /data/xepiflow/f1dpas.cfg
for name in P8e P8a; do
  cp /data/xepiflow/p8_$([ $name = P8e ] && echo early || echo all).json /data/xepiflow/sparse.cfg
  for seed in 6 7 8 9; do tag=g2_${seed}_$name
    ./bench/kchk.sh mark; COND_CACHE=1 SALT=1 FSS=0.5000000000000002 /data/xepiflow/.venv/bin/python run_pih3.py $tag 864 480 124 $seed > /dev/null
    ./bench/kchk.sh check || { echo "ABORT gpu error"; break 2; }
    ld=$(grep -E 'loaded (partially|completely).*MB loaded' /data/xepiflow/comfy.log | grep -v 'AudioVAE\|577.08' | tail -1 | grep -o 'loaded [a-z]*;')
    [ "$ld" = "loaded completely;" ] || { echo "ABORT: not a full load at $seed $name"; break 2; }
    echo "$seed E6_$name $(ls -t $O/${tag}_*.mp4 | head -1)" >> $M/manifest.txt
    echo "$name $seed $(grep '\[denoise\]' /data/xepiflow/comfy.log | tail -1 | grep -o '[0-9.]* s$')"
  done
done
echo '{"off":true}' > /data/xepiflow/sparse.cfg; echo "gatep8 done"
