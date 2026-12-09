#!/bin/bash
# warm-up + 3 identical dense runs on a --cache-none server; prints frame hash and the diffusion-model load line of each run
cd /home/shi3z/xepiflow; O=/data/xepiflow/ComfyUI/output/pih3; echo '{"off":true}' > /data/xepiflow/sparse.cfg
for t in warm d1 d2 d3; do ./bench/kchk.sh mark; COND_CACHE=${COND_CACHE:-0} SALT=777 /data/xepiflow/.venv/bin/python run_pih3.py det3_$t 864 480 124 2 | tail -1 | cut -c1-90
  ./bench/kchk.sh check || { echo ABORT; exit 3; }
  echo "  load: $(grep -E 'loaded (partially|completely).*MB loaded' /data/xepiflow/comfy.log | grep -v 'AudioVAE\|577.08' | tail -1 | sed 's/.*INFO.\[0m //' | cut -c1-120)"
  [ $t != warm ] && echo "  hash $t: $(ffmpeg -loglevel error -i $(ls -t $O/det3_${t}_*00001_.mp4 | head -1) -f rawvideo -pix_fmt rgb24 - | sha1sum | cut -c1-10)"
done; echo "det3 done"
