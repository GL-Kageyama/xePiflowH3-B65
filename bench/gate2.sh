#!/bin/bash
# GATE v2 (rule fixed 2026-12-09 before the data of seeds 6-9 / E8 on seeds 1,3,4,5):
#  floor = LPIPS(dense_xgoff, dense) per seed (numerically equivalent implementation: fused GEMM off, rel diff ~1e-4)
#  PASS iff mean over 8 seeds of [LPIPS(approx,dense) - floor] <= 0.02 ; controls dense_a==dense_b must be bit-identical; every run must be a full model load.
cd /home/shi3z/xepiflow; O=/data/xepiflow/ComfyUI/output/pih3; M=/data/xepiflow/qgate_n8; mkdir -p $M
declare -A C=( [dense_a]='{"off":true}' [dense_b]='{"off":true}' [XGOFF_dense]='{"off":true}' [E6_qk8_both]='{"dense_blocks":[0],"mode":"xfa","sparse_steps":[0,1]}' [E7_qk8_s1_sparse04_s2]='{"dense_blocks":[0],"step_cfg":{"0":{"mode":"xfa"},"1":{"mode":"xfa_sparse","rho":0.4}}}' [E8_sparse06_s1_sparse04_s2]='{"dense_blocks":[0],"step_cfg":{"0":{"mode":"xfa_sparse","rho":0.6},"1":{"mode":"xfa_sparse","rho":0.4}}}' )
run() { seed=$1; name=$2; echo "${C[$name]}" > /data/xepiflow/sparse.cfg; sleep 1; tag=g2_${seed}_${name:0:5}
  ./bench/kchk.sh mark; COND_CACHE=1 SALT=1 FSS=0.5000000000000002 /data/xepiflow/.venv/bin/python run_pih3.py $tag 864 480 124 $seed > /dev/null
  ./bench/kchk.sh check || { echo "ABORT gpu error"; echo '{"off":true}' > /data/xepiflow/sparse.cfg; echo on > /data/xepiflow/xg.cfg; exit 3; }
  ld=$(grep -E 'loaded (partially|completely).*MB loaded' /data/xepiflow/comfy.log | grep -v 'AudioVAE\|577.08' | tail -1 | grep -o 'loaded [a-z]*;')
  [ "$ld" = "loaded completely;" ] || { echo "ABORT: not a full load at $seed $name"; echo on > /data/xepiflow/xg.cfg; exit 4; }
  echo "$seed $name $(ls -t $O/${tag}_*.mp4 | head -1)" >> $M/manifest.txt; }
[ -s $M/manifest.txt ] || { cat /data/xepiflow/qgate_seed2/manifest.txt /data/xepiflow/qgate_cal/man_xgoff.txt > $M/manifest.txt; }
echo on > /data/xepiflow/xg.cfg
for s in 1 3 4 5; do run $s E8_sparse06_s1_sparse04_s2; done
for s in 6 7 8 9; do for n in dense_a E6_qk8_both E7_qk8_s1_sparse04_s2 E8_sparse06_s1_sparse04_s2; do run $s $n; done; done
run 6 dense_b
echo off > /data/xepiflow/xg.cfg; sleep 1; for s in 6 7 8 9; do run $s XGOFF_dense; done
echo on > /data/xepiflow/xg.cfg; echo '{"off":true}' > /data/xepiflow/sparse.cfg; echo "gate2 done"
