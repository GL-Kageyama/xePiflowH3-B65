#!/bin/bash
# extra SALTs for dense_a/dense_b/E6/E7 (same protocol as quality_gate.sh). Server must run with --cache-none.
cd /home/shi3z/xepiflow; O=/data/xepiflow/ComfyUI/output/pih3; OUT=/data/xepiflow/qgate
declare -A C=( [dense_a]='{"off":true}' [dense_b]='{"off":true}' [E6_qk8_both]='{"dense_blocks":[0],"mode":"xfa","sparse_steps":[0,1]}' [E7_qk8_s1_sparse04_s2]='{"dense_blocks":[0],"step_cfg":{"0":{"mode":"xfa"},"1":{"mode":"xfa_sparse","rho":0.4}}}' )
for salt in ${SALTS:-404 505 606 707 808}; do for name in dense_a dense_b E6_qk8_both E7_qk8_s1_sparse04_s2; do
  echo "${C[$name]}" > /data/xepiflow/sparse.cfg; sleep 1; ./bench/kchk.sh mark
  SALT=$salt /data/xepiflow/.venv/bin/python run_pih3.py qg_${name}_$salt 864 480 124 2 > /dev/null
  ./bench/kchk.sh check || { echo "ABORT gpu error"; exit 3; }
  f=$(ls -t $O/qg_${name}_${salt}_*00001_.mp4 | head -1); echo "$salt $name $f" >> $OUT/manifest.txt; echo "$salt $name done"
done; done; echo "more runs done"
