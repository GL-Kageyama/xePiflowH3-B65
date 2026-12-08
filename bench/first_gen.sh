#!/bin/bash
# restart (settle+kchk gate inside restart.sh), ONE generation with MEMWATCH, then check the kernel log. Log: /data/xepiflow/first_gen.log
cd /home/shi3z/xepiflow; L=/data/xepiflow/first_gen.log; : > $L
rm -f /data/xepiflow/memwatch.txt; ./bench/kchk.sh mark
( MLP_CHUNK=4096 MEMWATCH=1 XG_LIB=/home/shi3z/xepiflow/xfa/libxg.so ONEAPI_DEVICE_SELECTOR=level_zero:0 XPU_INT8=1 SPARSE_ATTN=1 XFA_LIB=/home/shi3z/xepiflow/xfa/libxfa10.so ./restart.sh >> $L 2>&1 ) &
RS=$!
until curl -s -m 3 localhost:8189/object_info/KSamplerSelect >/dev/null 2>&1 || ! kill -0 $RS 2>/dev/null; do sleep 3; done
if ! curl -s -m 3 localhost:8189/object_info/KSamplerSelect >/dev/null 2>&1; then echo "SERVER NOT STARTED (restart.sh refused/failed)" >> $L; echo "first_gen done" >> $L; exit 2; fi
echo "server up $(date -u +%T)" >> $L
w=$(SALT=$RANDOM /data/xepiflow/.venv/bin/python run_pih3.py fg1 864 480 124 2 2>&1 | tail -1 | grep -o '"wall": [0-9.]*')
echo "gen1 $w" >> $L
if ./bench/kchk.sh check >> $L 2>&1; then echo "journal clean after first gen" >> $L; else echo "GPU ERROR after first gen" >> $L; fi
echo "first_gen done" >> $L
