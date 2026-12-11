#!/bin/bash
# baked (bk) vs unbaked (nb) alternating on one server. aborts at the first GPU error. env: PAIRS (default 3), CARDLBL (card/power label printed with results)
cd /home/shi3z/xepiflow; echo '{"dense_blocks":[0],"mode":"xfa","sparse_steps":[0,1]}' > /data/xepiflow/sparse.cfg
for f in f1 hq f1dpas sgc; do echo on > /data/xepiflow/$f.cfg; done; touch /data/xepiflow/prepack.on; rm -f /data/xepiflow/bake.on
run() { m=$1; n=$2; ./bench/kchk.sh mark
  if [ $m = bk ]; then export BAKED=/data/xepiflow/baked/h3_pi2step_xg; else unset BAKED; fi
  COND_CACHE=1 /data/xepiflow/.venv/bin/python run_pih3.py $n 864 480 124 1 > /tmp/ab_$n.out 2>&1
  if ! ./bench/kchk.sh check >/tmp/ab_k.out; then echo "GPU ERROR during $n -> abort"; cat /tmp/ab_k.out; exit 3; fi
  echo "$n [$CARDLBL] sparse.cfg=xfa/dense0 denoise $(grep '\[denoise\]' /data/xepiflow/comfy.log | tail -1 | grep -o '[0-9.]* s$') $(grep '\[prepack\]' /data/xepiflow/comfy.log | tail -1 | grep -o '[0-9]* layers packed.*') hash $(ffmpeg -loglevel error -i $(ls -t /data/xepiflow/ComfyUI/output/pih3/${n}_*.mp4 | head -1) -f rawvideo - | md5sum | cut -c1-8)"; }
run nb abwarm
for i in $(seq 1 ${PAIRS:-3}); do run nb abnb$i; run bk abbk$i; done
echo '{"off":true}' > /data/xepiflow/sparse.cfg; rm -f /data/xepiflow/prepack.on; echo bake_ab done
