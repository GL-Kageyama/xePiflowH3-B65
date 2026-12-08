#!/bin/bash
# alternating fused-GEMM A/B on ONE running server (E7 config): per pair: [off: discard + measured] then [on: discard + measured]. usage: ab_xg.sh N
cd /home/shi3z/xepiflow; N=${1:-8}; MW=/data/xepiflow/memwatch.txt
echo '{"dense_blocks":[0],"step_cfg":{"0":{"mode":"xfa"},"1":{"mode":"xfa_sparse","rho":0.4}}}' > /data/xepiflow/sparse.cfg
echo "# card $(cat /sys/class/drm/card0/device/hwmon/hwmon*/power1_cap) uW cap (card0=03:00.0); order per pair: off then on"
for i in $(seq 1 $N); do for m in off on; do
  echo $m > /data/xepiflow/xg.cfg; sleep 1
  SALT=$RANDOM /data/xepiflow/.venv/bin/python run_pih3.py abd$i 864 480 124 2 > /dev/null 2>&1      # discarded: re-layout after a mode switch
  ./bench/kchk.sh mark
  w=$(SALT=$RANDOM /data/xepiflow/.venv/bin/python run_pih3.py abm$i 864 480 124 2 | tail -1 | grep -o '"wall": [0-9.]*' | cut -d' ' -f2)
  ./bench/kchk.sh check || { echo "ABORT gpu error"; exit 3; }
  echo "xg_$m $w | $(grep '< sample' $MW | tail -1 | grep -o 'sample *[0-9.]*s torch peak alloc [0-9.]*G reserved [0-9.]*G')"
done; done; echo "ab_xg done"
