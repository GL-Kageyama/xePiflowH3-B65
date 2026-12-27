#!/bin/bash
# Local adaptation of restart.sh for this machine:
#  - single Arc Pro B65 -> ONEAPI_DEVICE_SELECTOR=level_zero:0
#  - RAM 64GB (was 30GB until 2026-12-27) -> MemoryMax default 56G
#  - no curl -> wget wait loop
D="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$D/.." && pwd)"
export XEPI_ROOT=${XEPI_ROOT:-/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow}
export ONEAPI_DEVICE_SELECTOR=${ONEAPI_DEVICE_SELECTOR:-level_zero:0}
export SYCL_CACHE_PERSISTENT=1
export SYCL_CACHE_DIR=${SYCL_CACHE_DIR:-$XEPI_ROOT/sycl_cache}
export INT8_CHUNK_MB=${INT8_CHUNK_MB:-256}
mkdir -p /tmp/claude-1000

recent_err() { journalctl -k --since "-${XF_RECENT_MIN:-10} min" --no-pager 2>/dev/null | grep -E "xe 0000:0[0-9a-f]+:[0-9a-f]+\.[0-9]+.*(Engine reset|CAT error|Timedout job|TLB invalidation|Fault response)|\*ERROR\*.*xe|wedged"; }
if [ "$XF_IGNORE_RECENT" != "1" ] && recent_err | head -3 | grep .; then echo "restart_local.sh: GPU error in the last ${XF_RECENT_MIN:-10} min (above); NOT starting"; exit 2; fi
"$ROOT/bench/kchk.sh" mark || true
"$ROOT/bench/safe_stop_local.sh" || { echo "restart_local.sh: refusing to stop a busy server"; exit 1; }
sleep ${XF_SETTLE:-20}
if [ "$XF_IGNORE_RECENT" != "1" ] && recent_err | grep -q .; then echo "restart_local.sh: GPU error since stop; NOT starting"; exit 2; fi
if [ "$XFAT_OFF" = "1" ]; then
  unset XFAT_LIB XFAT_NB
else
  export XFAT_LIB=${XFAT_LIB:-$ROOT/xfa/libfat.so} XFAT_NB=${XFAT_NB:-12}
fi
echo "restart_local.sh: attention path = $([ -n "$XFAT_LIB" ] && echo "FAT $XFAT_LIB NB=$XFAT_NB" || echo "stock (XFAT_OFF)")"
cd "$XEPI_ROOT/ComfyUI"
systemd-run --user --scope --quiet --unit=xepi-comfy-$RANDOM \
  -p OOMPolicy=continue -p MemoryMax=${XF_MEM_MAX:-56G} -p MemorySwapMax=${XF_SWAP_MAX:-0} \
  flock -w ${XF_LOCK_WAIT:-900} ${XF_GPU_LOCK:-/tmp/b60.lock} \
  "$XEPI_ROOT/.venv/bin/python" main.py --listen 127.0.0.1 --port 8189 $COMFY_ARGS \
  > "$XEPI_ROOT/comfy.log" 2>&1 < /dev/null &
echo "waiting for server on :8189 ..."
for i in $(seq 1 400); do
  if wget -q -O /dev/null "http://127.0.0.1:8189/object_info/KSamplerSelect"; then echo "restart_local.sh: server ready ($(($i*3))s)"; exit 0; fi
  sleep 3
done
echo "restart_local.sh: server did not become ready; see $XEPI_ROOT/comfy.log"; exit 1
