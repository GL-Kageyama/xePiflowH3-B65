#!/bin/bash
cd /home/shi3z/xepiflow; echo '{"off":true}' > /data/xepiflow/sparse.cfg; echo '{"record":true}' > /data/xepiflow/detprobe.cfg
for t in r1 r2; do rm -f /data/xepiflow/detprobe_*.json; ./bench/kchk.sh mark; COND_CACHE=1 SALT=777 /data/xepiflow/.venv/bin/python run_pih3.py detrec_$t 864 480 124 2 | tail -1 | cut -c1-60
  ./bench/kchk.sh check || { echo ABORT; exit 3; }; cp $(ls /data/xepiflow/detprobe_*.json | head -1) /data/xepiflow/detrec_$t.json
  echo "  hash $t: $(ffmpeg -loglevel error -i $(ls -t /data/xepiflow/ComfyUI/output/pih3/detrec_${t}_*00001_.mp4 | head -1) -f rawvideo -pix_fmt rgb24 - | sha1sum | cut -c1-10)"
done; echo '{}' > /data/xepiflow/detprobe.cfg; python3 bench/det_compare.py /data/xepiflow/detrec_r1.json /data/xepiflow/detrec_r2.json; echo "rec2 done"
