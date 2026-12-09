#!/bin/bash
# history dependence: R1 dense (after dense) / R2 E6 / R3 dense (after sparse) / R4 dense (after dense); DETPROBE record on; same SALT, FSS ulps bust cache
cd /home/shi3z/xepiflow; echo '{"record":true}' > /data/xepiflow/detprobe.cfg
i=0; for st in 'dense {"off":true} 0.5' 'E6 {"dense_blocks":[0],"mode":"xfa","sparse_steps":[0,1]} 0.5000000000000001' 'dense {"off":true} 0.5000000000000002' 'dense {"off":true} 0.5000000000000003'; do
  set -- $st; echo "$2" > /data/xepiflow/sparse.cfg; sleep 1; i=$((i+1)); rm -f /data/xepiflow/detprobe_*.json
  ./bench/kchk.sh mark; FSS=$3 SALT=22 /data/xepiflow/.venv/bin/python run_pih3.py hist$i 864 480 124 2 >/dev/null; ./bench/kchk.sh check || { echo ABORT; exit 3; }
  f=$(ls /data/xepiflow/detprobe_*.json | head -1); cp $f /data/xepiflow/hist_$i.json; echo "R$i $1 -> $(ls -t /data/xepiflow/ComfyUI/output/pih3/hist${i}_*00001_.mp4 | head -1 | xargs -I{} sh -c 'ffmpeg -loglevel error -i {} -f rawvideo -pix_fmt rgb24 - | sha1sum | cut -c1-10')"
done; echo '{"off":true}' > /data/xepiflow/sparse.cfg; echo '{}' > /data/xepiflow/detprobe.cfg; echo "hist done"
