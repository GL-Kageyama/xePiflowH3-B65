#!/bin/bash
# N identical dense runs (COND_CACHE=1, SALT 777) on a cache-none server: hash sequence + load state + wall
cd /home/shi3z/xepiflow; echo '{"off":true}' > /data/xepiflow/sparse.cfg
for i in $(seq 1 ${N:-5}); do ./bench/kchk.sh mark; COND_CACHE=1 SALT=777 /data/xepiflow/.venv/bin/python run_pih3.py dseq$i 864 480 124 2 > /tmp/dseq.out
  ./bench/kchk.sh check || { echo ABORT; exit 3; }
  echo "run $i $(grep -o '"wall": [0-9.]*' /tmp/dseq.out) $(grep -E 'loaded (partially|completely).*MB loaded' /data/xepiflow/comfy.log | grep -v 'AudioVAE\|577.08' | tail -1 | grep -o 'loaded [a-z]*;') hash $(ffmpeg -loglevel error -i $(ls -t /data/xepiflow/ComfyUI/output/pih3/dseq${i}_*00001_.mp4 | head -1) -f rawvideo -pix_fmt rgb24 - | sha1sum | cut -c1-10)"
done; echo "seq done"
