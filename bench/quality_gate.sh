#!/bin/bash
# Pre-registered gate. Server must run with --cache-none and SPARSE_ATTN=1. usage: quality_gate.sh OUTDIR
# per SALT in (101 202 303): dense_a, dense_b, D(full8 step1 + sparse rho=0.2 step2). Writes OUTDIR/manifest.txt "salt name file"
cd /home/shi3z/xepiflow; O=/data/xepiflow/ComfyUI/output/pih3; OUT=${1:-/data/xepiflow/qgate}; mkdir -p $OUT; : > $OUT/manifest.txt
DCFG='{"dense_blocks":[0],"step_cfg":{"0":{"mode":"xfa8"},"1":{"mode":"xfa_sparse","rho":0.2}}}'
for salt in 101 202 303; do for name in dense_a dense_b D; do
  if [ $name = D ]; then echo "$DCFG" > /data/xepiflow/sparse.cfg; else echo '{"off":true}' > /data/xepiflow/sparse.cfg; fi
  sleep 1; ./bench/kchk.sh mark
  r=$(SALT=$salt /data/xepiflow/.venv/bin/python run_pih3.py qg_${name}_$salt 864 480 124 2 | tail -1)
  ./bench/kchk.sh check || { echo "ABORT gpu error"; exit 3; }
  f=$(ls -t $O/qg_${name}_${salt}_*00001_.mp4 | head -1); echo "$salt $name $f" >> $OUT/manifest.txt; echo "$salt $name $(echo $r | grep -o '"wall": [0-9.]*')"
done; done; echo "gate runs done"
