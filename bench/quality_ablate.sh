#!/bin/bash
# ablations under the same protocol; appends to /data/xepiflow/qgate/manifest.txt
cd /home/shi3z/xepiflow; O=/data/xepiflow/ComfyUI/output/pih3; OUT=/data/xepiflow/qgate
declare -A C=( [E1_full8_s1_dense_s2]='{"dense_blocks":[0],"step_cfg":{"0":{"mode":"xfa8"},"1":{"off":true}}}' [E2_dense_s1_sparse_s2]='{"dense_blocks":[0],"step_cfg":{"0":{"off":true},"1":{"mode":"xfa_sparse","rho":0.2}}}' [E3_full8_both]='{"dense_blocks":[0],"mode":"xfa8","sparse_steps":[0,1]}' [E4_qk8_s1_dense_s2]='{"dense_blocks":[0],"step_cfg":{"0":{"mode":"xfa"},"1":{"off":true}}}' )
for salt in 101 202 303; do for name in E1_full8_s1_dense_s2 E2_dense_s1_sparse_s2 E3_full8_both E4_qk8_s1_dense_s2; do
  echo "${C[$name]}" > /data/xepiflow/sparse.cfg; sleep 1; ./bench/kchk.sh mark
  SALT=$salt /data/xepiflow/.venv/bin/python run_pih3.py qg_${name}_$salt 864 480 124 2 > /dev/null
  ./bench/kchk.sh check || { echo "ABORT gpu error"; exit 3; }
  f=$(ls -t $O/qg_${name}_${salt}_*00001_.mp4 | head -1); echo "$salt $name $f" >> $OUT/manifest.txt; echo "$salt $name done"
done; done; echo "ablation runs done"
