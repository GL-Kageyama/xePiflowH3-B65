#!/bin/bash
# restart ComfyUI server (under the machine-wide GPU lock /tmp/b60.lock, as scripts/b60run in xeflash does) on GPU idx 1 (env passes through). usage: [ENV=..] restart.sh
"$(dirname "$0")/bench/safe_stop.sh" || { echo "restart.sh: refusing to stop a busy server"; exit 1; }
sleep 6
export INT8_CHUNK_MB=${INT8_CHUNK_MB:-256}   # keeps the working set inside 24 GB VRAM (768 spilled ~1.5 GB to system RAM -> drift)
cd ${XEPI_ROOT:-/data/xepiflow}/ComfyUI
ONEAPI_DEVICE_SELECTOR=${ONEAPI_DEVICE_SELECTOR:-level_zero:1} SYCL_CACHE_PERSISTENT=1 SYCL_CACHE_DIR=${XEPI_ROOT:-/data/xepiflow}/sycl_cache systemd-run --user --scope --quiet --unit=xepi-comfy-$RANDOM -p OOMPolicy=continue -p MemoryMax=${XF_MEM_MAX:-52G} -p MemorySwapMax=${XF_SWAP_MAX:-0} flock -w ${XF_LOCK_WAIT:-900} ${XF_GPU_LOCK:-/tmp/b60.lock} ../.venv/bin/python main.py --listen 127.0.0.1 --port 8189 $COMFY_ARGS > ../comfy.log 2>&1 < /dev/null &
until curl -s localhost:8189/object_info/KSamplerSelect >/dev/null; do sleep 3; done
