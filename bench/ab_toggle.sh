#!/bin/bash
# alternating A/B on ONE cache-on server. usage: ab_toggle.sh FACTOR N   FACTOR = mlp (off=0 rows / on=4096) | attn (off=E6 qk8 both steps / on=E7 qk8 + sparse rho .4 step 2) | rows (off=INT8_ROWS 4096 / on=2048 via int8_rows.cfg) | xg (off / on; each measurement preceded by a discarded run)
cd /home/shi3z/xepiflow; F=$1; N=${2:-8}; MW=/data/xepiflow/memwatch.txt
echo '{"dense_blocks":[0],"step_cfg":{"0":{"mode":"xfa"},"1":{"mode":"xfa_sparse","rho":0.4}}}' > /data/xepiflow/sparse.cfg
echo "# card $(cat /sys/class/drm/card0/device/hwmon/hwmon*/power1_cap) uW cap (card0=03:00.0); factor=$F; pairs off,on"
for i in $(seq 1 $N); do for m in off on; do
  if [ $F = attn ]; then [ $m = off ] && echo '{"dense_blocks":[0],"mode":"xfa","sparse_steps":[0,1]}' > /data/xepiflow/sparse.cfg || echo '{"dense_blocks":[0],"step_cfg":{"0":{"mode":"xfa"},"1":{"mode":"xfa_sparse","rho":0.4}}}' > /data/xepiflow/sparse.cfg
  elif [ $F = rows ]; then [ $m = off ] && echo 4096 > /data/xepiflow/int8_rows.cfg || echo 2048 > /data/xepiflow/int8_rows.cfg
  elif [ $F = mlp ]; then [ $m = off ] && echo 0 > /data/xepiflow/mlp_chunk.cfg || echo 4096 > /data/xepiflow/mlp_chunk.cfg
  else echo $m > /data/xepiflow/xg.cfg; fi
  sleep 1
  if [ $F = xg ]; then SALT=$RANDOM /data/xepiflow/.venv/bin/python run_pih3.py abd$i 864 480 124 2 > /dev/null 2>&1; fi
  ./bench/kchk.sh mark
  w=$(SALT=$RANDOM /data/xepiflow/.venv/bin/python run_pih3.py abm$i 864 480 124 2 | tail -1 | grep -o '"wall": [0-9.]*' | cut -d' ' -f2)
  ./bench/kchk.sh check || { echo "ABORT gpu error"; exit 3; }
  echo "${F}_$m $w | $(grep '< sample' $MW | tail -1 | grep -o 'sample *[0-9.]*s torch peak alloc [0-9.]*G reserved [0-9.]*G')"
done; done; echo "ab_toggle done"
