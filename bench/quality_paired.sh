#!/bin/bash
# PAIRED gate (deterministic server): same SALT for all configs of a group; FSS 1-ulp doubles bust the ComfyUI cache only. dense_a vs dense_b = bit-exactness control.
# Rule (fixed before running, 2026-12-09): control must be bit-identical (LPIPS 0); PASS iff mean LPIPS(approx,dense) over SALTs <= 0.02 (= noise 0 + 0.02); max over SALTs reported.
cd /home/shi3z/xepiflow; O=/data/xepiflow/ComfyUI/output/pih3; OUT=${OUT:-/data/xepiflow/qgate_pair2}; mkdir -p $OUT; : > $OUT/manifest.txt
declare -A C=( [dense_a]='{"off":true}' [dense_b]='{"off":true}' [E6_qk8_both]='{"dense_blocks":[0],"mode":"xfa","sparse_steps":[0,1]}' [E7_qk8_s1_sparse04_s2]='{"dense_blocks":[0],"step_cfg":{"0":{"mode":"xfa"},"1":{"mode":"xfa_sparse","rho":0.4}}}' [E8_sparse06_s1_sparse04_s2]='{"dense_blocks":[0],"step_cfg":{"0":{"mode":"xfa_sparse","rho":0.6},"1":{"mode":"xfa_sparse","rho":0.4}}}' )
FS=(0.5 0.5000000000000001 0.5000000000000002 0.5000000000000003 0.5000000000000004)
for salt in ${SALTS:-11 22 33 44}; do k=0; for name in ${NAMES:-dense_a dense_b E6_qk8_both E7_qk8_s1_sparse04_s2 E8_sparse06_s1_sparse04_s2}; do
  echo "${C[$name]}" > /data/xepiflow/sparse.cfg; sleep 1; tag=pq_${salt}_${name:0:4}_$k
  ./bench/kchk.sh mark; COND_CACHE=1 FSS=${FS[$k]} SALT=$salt /data/xepiflow/.venv/bin/python run_pih3.py $tag 864 480 124 $([ -n "$SEED_FROM_SALT" ] && echo $salt || echo 2) > /dev/null
  ./bench/kchk.sh check || { echo "ABORT gpu error"; echo '{"off":true}' > /data/xepiflow/sparse.cfg; exit 3; }
  ld=$(grep -E 'loaded (partially|completely).*MB loaded' /data/xepiflow/comfy.log | grep -v 'AudioVAE\|577.08' | tail -1 | grep -o 'loaded [a-z]*;')
  [ "$ld" = "loaded completely;" ] || { echo "ABORT: model not fully loaded ($ld) at $salt $name"; echo '{"off":true}' > /data/xepiflow/sparse.cfg; exit 4; }
  echo "$salt $name $(ls -t $O/${tag}_*.mp4 | head -1)" >> $OUT/manifest.txt; k=$((k+1))
done; done; echo '{"off":true}' > /data/xepiflow/sparse.cfg; echo "pair done"
