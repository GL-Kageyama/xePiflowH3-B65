#!/bin/bash
# determinism matrix on the running server (needs DETPROBE=1): for each variant run the SAME dense job twice (FSS 1-ulp doubles bust the ComfyUI cache only) and compare decoded-frame hashes.
cd /home/shi3z/xepiflow; O=/data/xepiflow/ComfyUI/output/pih3; echo '{"off":true}' > /data/xepiflow/sparse.cfg
declare -A V=( [v0_plain]='{}' [v1_sync_block]='{"sync":["block"]}' [v2_sync_attn_mlp]='{"sync":["attn","mlp"]}' [v3_sync_linear]='{"sync":["linear"]}' [v4_fill_nan]='{"fill_nan":true}' [v5_sync_all]='{"sync":["block","attn","mlp","linear","norm","adaln"]}' )
for name in ${VARIANTS:-v0_plain v1_sync_block v2_sync_attn_mlp v3_sync_linear v4_fill_nan v5_sync_all}; do
  echo "${V[$name]}" > /data/xepiflow/detprobe.cfg; hs=""
  for fss in 0.5 0.5000000000000001; do
    ./bench/kchk.sh mark; FSS=$fss SALT=777 /data/xepiflow/.venv/bin/python run_pih3.py dm_${name}_${fss: -2} 864 480 124 2 > /dev/null
    ./bench/kchk.sh check || { echo "ABORT gpu error"; exit 3; }
    f=$(ls -t $O/dm_${name}_${fss: -2}_*00001_.mp4 | head -1); hs="$hs $(ffmpeg -loglevel error -i $f -f rawvideo -pix_fmt rgb24 - 2>/dev/null | sha1sum | cut -c1-10)"
  done; set -- $hs; echo "$name hashes: $hs -> $([ "$1" = "$2" ] && echo IDENTICAL || echo DIFFERENT)"
done; echo "matrix done"
