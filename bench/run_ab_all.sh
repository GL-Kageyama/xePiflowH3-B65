#!/bin/bash
# gated restart + warm-up gen, then alternating A/B: mlp (n=8), xg (n=8). abort on any GPU error. log: /data/xepiflow/ab13.log
cd /home/shi3z/xepiflow; L=/data/xepiflow/ab13.log; : > $L
rm -f /data/xepiflow/memwatch.txt /data/xepiflow/xg.cfg /data/xepiflow/mlp_chunk.cfg; ./bench/kchk.sh mark
OLD=$(pgrep -f 'main.py --listen 127.0.0.1' | sort -n | tail -1)
( MLP_CHUNK=4096 MLP_CHUNK_RT=1 MEMWATCH=1 XG_LIB=/home/shi3z/xepiflow/xfa/libxg.so ONEAPI_DEVICE_SELECTOR=level_zero:0 XPU_INT8=1 SPARSE_ATTN=1 XFA_LIB=/home/shi3z/xepiflow/xfa/libxfa10.so ./restart.sh >> $L 2>&1 ) &
RS=$!
up() { NEW=$(pgrep -f 'main.py --listen 127.0.0.1' | sort -n | tail -1); [ -n "$NEW" ] && [ "$NEW" != "$OLD" ] && curl -s -m 3 localhost:8189/object_info/KSamplerSelect >/dev/null 2>&1; }
until up || ! kill -0 $RS 2>/dev/null; do sleep 3; done
up || { echo "SERVER NOT STARTED (restart.sh refused/failed)" >> $L; echo "ab13 done" >> $L; exit 2; }
echo "server up $(date -u +%T)" >> $L
SALT=$RANDOM /data/xepiflow/.venv/bin/python run_pih3.py warm1 864 480 124 2 > /dev/null 2>&1
./bench/kchk.sh check >> $L 2>&1 || { echo "GPU ERROR after warm-up gen; aborting" >> $L; echo "ab13 done" >> $L; exit 3; }
echo "warm-up clean $(date -u +%T)" >> $L
for f in mlp xg; do ./bench/ab_toggle.sh $f 8 >> $L 2>&1 || { echo "ABORTED in $f" >> $L; break; }; done
echo "ab13 done" >> $L
