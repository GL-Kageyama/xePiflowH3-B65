#!/bin/bash
# GATE v2 (reference/floor/threshold untouched: bench/gate2_eval.py over /data/xepiflow/qgate_n8) for an xsel sparse.cfg on the card1 server. env: NAME (manifest label, must start with E), CFG (sparse.cfg json), SEEDS (default "6 7 8 9"; the calibration seeds 11/12 must NOT be used here)
# Runs through kchk mark/check (the server holds the card flock). Appends manifest rows + denoise times. Does NOT restart the server.
cd /home/shi3z/xepiflow; O=/data/xepiflow/ComfyUI/output/pih3; M=/data/xepiflow/qgate_n8; NAME=${NAME:?}; SEEDS=${SEEDS:-"6 7 8 9"}; PY=/data/xepiflow/.venv/bin/python
pid=$(pgrep -f "^\.\./\.venv/bin/python main.py --listen" | head -1); [ -n "$pid" ] || { echo "ABORT: no server"; exit 5; }
echo "server env: XFAT_LIB=$(tr '\0' '\n' < /proc/$pid/environ | sed -n 's/^XFAT_LIB=//p' | xargs basename 2>/dev/null) XSEL_LIB=$(tr '\0' '\n' < /proc/$pid/environ | sed -n 's/^XSEL_LIB=//p' | xargs basename 2>/dev/null) ONEAPI=$(tr '\0' '\n' < /proc/$pid/environ | sed -n 's/^ONEAPI_DEVICE_SELECTOR=//p')"
echo "$CFG" > /data/xepiflow/sparse.cfg; sleep 1
nerr0=$(grep -c 'xfa:' /data/xepiflow/comfy.log)
for seed in $SEEDS; do tag=g2_${seed}_${NAME}
  ./bench/kchk.sh mark; COND_CACHE=1 SALT=1 FSS=0.5000000000000002 $PY run_pih3.py $tag 864 480 124 $seed > /dev/null
  ./bench/kchk.sh check || { echo "ABORT gpu error at seed $seed"; echo '{"off":true}' > /data/xepiflow/sparse.cfg; exit 6; }
  ld=$(grep -E 'loaded (partially|completely).*MB loaded' /data/xepiflow/comfy.log | grep -v 'AudioVAE\|577.08' | tail -1 | grep -o 'loaded [a-z]*;')
  [ "$ld" = "loaded completely;" ] || { echo "ABORT: not a full load at $seed"; break; }
  echo "seed $seed $(grep '\[denoise\]' /data/xepiflow/comfy.log | tail -1 | grep -o '[0-9.]* s$') xfa-errors-total $(( $(grep -c 'xfa:' /data/xepiflow/comfy.log) - nerr0 ))" | tee -a $M/${NAME}_denoise.txt
  echo "$seed $NAME $(ls -t $O/${tag}_*.mp4 | head -1)" >> $M/manifest.txt
done
grep -c "xsel_attn ACTIVE" /data/xepiflow/comfy.log | sed 's/^/xsel ACTIVE log lines: /'
echo '{"dense_blocks":[0],"mode":"xfa","sparse_steps":[0,1],"NB":4}' > /data/xepiflow/sparse.cfg; echo "gate_xsel done $NAME"
