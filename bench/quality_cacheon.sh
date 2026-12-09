#!/bin/bash
# Quality gate runs on the cache-ON server (no text-encoder swap, ~27 s per run). Every run gets a UNIQUE SALT (base+k): SALT only busts the sampler cache
# (shift_video += SALT*1e-7, below float32 resolution at 12.0), so numerics equal those of the cache-none protocol; same decision rule (quality_eval.py).
# Deviation from the earlier protocol (document with results): dense_a/dense_b are two executions with different SALTs, not a repeated identical execution.
cd /home/shi3z/xepiflow; O=/data/xepiflow/ComfyUI/output/pih3; OUT=/data/xepiflow/qgate
declare -A C=( [dense_a]='{"off":true}' [dense_b]='{"off":true}' [E7_qk8_s1_sparse04_s2]='{"dense_blocks":[0],"step_cfg":{"0":{"mode":"xfa"},"1":{"mode":"xfa_sparse","rho":0.4}}}' [E8_sparse06_s1_sparse04_s2]='{"dense_blocks":[0],"step_cfg":{"0":{"mode":"xfa_sparse","rho":0.6},"1":{"mode":"xfa_sparse","rho":0.4}}}' )
k=0; for base in ${BASES:-510 520 530 540 550 560}; do k=0; for name in dense_a dense_b E7_qk8_s1_sparse04_s2 E8_sparse06_s1_sparse04_s2; do
  echo "${C[$name]}" > /data/xepiflow/sparse.cfg; sleep 1; ./bench/kchk.sh mark
  w=$(SALT=$((base+k)) /data/xepiflow/.venv/bin/python run_pih3.py qc_${name}_$base 864 480 124 2 | tail -1 | grep -o '"wall": [0-9.]*' | cut -d' ' -f2)
  ./bench/kchk.sh check || { echo "ABORT gpu error"; exit 3; }
  f=$(ls -t $O/qc_${name}_${base}_*00001_.mp4 | head -1); echo "$base $name $f" >> $OUT/manifest_cacheon.txt; echo "$base $name wall $w | $(grep '< sample' /data/xepiflow/memwatch.txt | tail -1 | grep -o 'sample *[0-9.]*s torch peak alloc [0-9.]*G reserved [0-9.]*G')"
  k=$((k+1))
done; done; echo "cacheon gate done"
