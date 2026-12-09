#!/bin/bash
# warm-up (text-encoder swap) then two identical dense executions (FSS busts the cache only); DETPROBE json k=2 vs k=3
cd /home/shi3z/xepiflow; echo '{"off":true}' > /data/xepiflow/sparse.cfg; sleep 1
for step in "warm 0.5 900" "detA 0.5 777" "detB 0.5000000000000001 777"; do set -- $step
  ./bench/kchk.sh mark; FSS=$2 SALT=$3 /data/xepiflow/.venv/bin/python run_pih3.py $1 864 480 124 2 | tail -1 | cut -c1-120
  ./bench/kchk.sh check || { echo "ABORT gpu error"; exit 3; }
done; echo "detrun done"
