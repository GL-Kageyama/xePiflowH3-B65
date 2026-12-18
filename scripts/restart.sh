#!/bin/bash
# restart ComfyUI server (under the machine-wide GPU lock /tmp/b60.lock, as scripts/b60run in xeflash does) on GPU idx 1 (env passes through). usage: [ENV=..] restart.sh
D="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$D/.." && pwd)"
# refuse to (re)start while the kernel log shows a recent GPU error, whatever mark file other scripts may have rewritten meanwhile
recent_err() { journalctl -k --since "-${XF_RECENT_MIN:-10} min" --no-pager 2>/dev/null | grep -E "xe 0000:0[38]:00.0.*(Engine reset|CAT error|Timedout job|TLB invalidation|Fault response)|\*ERROR\*.*xe|wedged"; }
if [ "$XF_IGNORE_RECENT" != "1" ] && recent_err | head -3 | grep .; then echo "restart.sh: GPU error in the last ${XF_RECENT_MIN:-10} min (above); NOT touching the server (human decision / health check first)"; exit 2; fi
"$ROOT/bench/kchk.sh" mark
"$ROOT/bench/safe_stop.sh" || { echo "restart.sh: refusing to stop a busy server"; exit 1; }
# let the driver finish tearing down the old context before a new H2D load starts, then require a quiet kernel log
sleep ${XF_SETTLE:-45}
if ! "$ROOT/bench/kchk.sh" check || { [ "$XF_IGNORE_RECENT" != "1" ] && recent_err | grep -q .; }; then echo "restart.sh: GPU error in the kernel log since the stop began; NOT starting a new server (report to the human)"; exit 2; fi
# attention kernel: FAT (transposed-score, xfa/libfat.so; adopted 2026-12-13 after E2E -1.09 s @120 W and gate v2 PASS n=4) is the default.
# SWITCH BACK to the previous FAI2 path (hash 5b341e45): XFAT_OFF=1 ./restart.sh   (XFA_LIB must still point at libxfa10.so as before)
if [ "$XFAT_OFF" = "1" ]; then unset XFAT_LIB XFAT_NB; else export XFAT_LIB=${XFAT_LIB:-$ROOT/xfa/libfat.so} XFAT_NB=${XFAT_NB:-12}; fi
echo "restart.sh: attention path = $([ -n "$XFAT_LIB" ] && echo "FAT $XFAT_LIB NB=$XFAT_NB" || echo "FAI2 (XFAT_OFF)")"
export INT8_CHUNK_MB=${INT8_CHUNK_MB:-256}   # keeps the working set inside 24 GB VRAM (768 spilled ~1.5 GB to system RAM -> drift)
cd ${XEPI_ROOT:-/data/xepiflow}/ComfyUI
ONEAPI_DEVICE_SELECTOR=${ONEAPI_DEVICE_SELECTOR:-level_zero:1} SYCL_CACHE_PERSISTENT=1 SYCL_CACHE_DIR=${XEPI_ROOT:-/data/xepiflow}/sycl_cache systemd-run --user --scope --quiet --unit=xepi-comfy-$RANDOM -p OOMPolicy=continue -p MemoryMax=${XF_MEM_MAX:-52G} -p MemorySwapMax=${XF_SWAP_MAX:-0} flock -w ${XF_LOCK_WAIT:-900} ${XF_GPU_LOCK:-/tmp/b60.lock} ../.venv/bin/python main.py --listen 127.0.0.1 --port 8189 $COMFY_ARGS > ../comfy.log 2>&1 < /dev/null &
until curl -s localhost:8189/object_info/KSamplerSelect >/dev/null; do sleep 3; done
