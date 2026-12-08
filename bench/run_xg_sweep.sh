#!/bin/bash
# GPU: run test_xgemm.py (timed) over the sweep libs for out (K=7168) and fc2 (K=14336), M=15520,N=5376. Server must be stopped (safe_stop) first; kchk around the whole sweep.
cd /home/shi3z/xepiflow; ./bench/kchk.sh mark
for lib in /data/xepiflow/xgsweep/libxg_*.so; do for K in 7168 14336; do
  echo "$(basename $lib) K=$K: $(flock /tmp/b60.lock /data/xepiflow/.venv/bin/python bench/test_xgemm.py $lib 15520 5376 $K time 2>&1 | grep -E 'fused|max' | tr '\n' ' ')"
done; done; ./bench/kchk.sh check || echo "GPU ERROR during sweep"
