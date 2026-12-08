#!/bin/bash
# N cache-on generations on the running server (no text-encoder swap in steady state); kchk after each. usage: steady_gens.sh N LOG
cd /home/shi3z/xepiflow; N=${1:-3}; L=${2:-/data/xepiflow/steady.log}; : > $L
for i in $(seq 1 $N); do
  ./bench/kchk.sh mark
  w=$(SALT=$RANDOM /data/xepiflow/.venv/bin/python run_pih3.py sg$i 864 480 124 2 2>&1 | tail -1 | grep -o '"wall": [0-9.]*')
  if ./bench/kchk.sh check >> $L 2>&1; then echo "gen$i $w clean" >> $L; else echo "gen$i $w GPU ERROR - stopping" >> $L; echo "steady done" >> $L; exit 3; fi
done; echo "steady done" >> $L
