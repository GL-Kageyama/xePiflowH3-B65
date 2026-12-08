#!/bin/bash
# GPU-free: compile fused-GEMM variants for the N=5376 sweep into /data/xepiflow/xgsweep/libxg_GM{g}_GN{n}_SMR{s}.so (AOT for bmg).
# M=15520 needs M%(8*GM)==0 (GM 2,4); N=5376 needs N%(16*GN)==0 (GN 3,4,6).  Measure later with bench/run_xg_sweep.sh (needs the GPU; server must be stopped).
source /opt/intel/oneapi/setvars.sh >/dev/null 2>&1; cd /home/shi3z/xepiflow/xfa; mkdir -p /data/xepiflow/xgsweep
for gm in 4 2; do for gn in 4 3 6; do for smr in 16 32 48 64 96 128; do
  [ $((gm*gn)) -gt 16 ] && continue
  o=/data/xepiflow/xgsweep/libxg_GM${gm}_GN${gn}_SMR${smr}.so; [ -f $o ] && continue
  icpx -fsycl -O2 -std=c++20 -fPIC -shared -DGM=$gm -DGN=$gn -DSMR=$smr -fsycl-targets=spir64_gen -Xsycl-target-backend=spir64_gen '-device bmg -options -ze-opt-large-register-file' gemm_lib.cpp -o $o 2>/dev/null && echo built $o || echo FAIL $o
done; done; done
