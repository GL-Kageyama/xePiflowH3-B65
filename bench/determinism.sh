#!/bin/bash
# Same SALT and numerically identical inputs; FSS (final_step_size_scale, 1-ulp doubles that are the same float32) only busts the ComfyUI cache -> N real executions. Prints a hash of the decoded frames.
cd /home/shi3z/xepiflow; CFG=${1:-'{"off":true}'}; TAG=${2:-det}; O=/data/xepiflow/ComfyUI/output/pih3
echo "$CFG" > /data/xepiflow/sparse.cfg; sleep 1; i=0
for m in 0.5 0.5000000000000001 0.5000000000000002 0.5000000000000003; do
  i=$((i+1)); ./bench/kchk.sh mark
  FSS=$m SALT=777 /data/xepiflow/.venv/bin/python run_pih3.py ${TAG}_$i 864 480 124 2 > /dev/null
  ./bench/kchk.sh check || { echo "ABORT gpu error"; exit 3; }
  f=$(ls -t $O/${TAG}_${i}_*00001_.mp4 | head -1); echo "$i $m $(ffmpeg -loglevel error -i $f -f rawvideo -pix_fmt rgb24 - 2>/dev/null | sha1sum | cut -c1-12) $f"
done; echo "det done"
