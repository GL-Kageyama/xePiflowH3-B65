#!/bin/bash
D="$(cd "$(dirname "$0")" && pwd)"
export REF=/data/xepiflow/ComfyUI/output/pih3/cap_00001_.mp4
for spec in 'noise|{"off":true}' 's0_r30|{"mode":"spark","rho":0.3,"dense_blocks":[0],"sparse_steps":[0]}' 's0_r50|{"mode":"spark","rho":0.5,"dense_blocks":[0],"sparse_steps":[0]}' 's1_r10|{"mode":"spark","rho":0.1,"dense_blocks":[0],"sparse_steps":[1]}' 's1_r20|{"mode":"spark","rho":0.2,"dense_blocks":[0],"sparse_steps":[1]}'; do
  n=${spec%%|*}; c=${spec#*|}; echo "== $n $c"; "$D/exp.sh" $n "$c" 2>&1 | tail -1
done
