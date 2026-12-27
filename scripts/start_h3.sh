#!/bin/bash
# Start xePiflowH3 ComfyUI (port 8189) with settings validated on this machine (Arc Pro B65, 64GB RAM since 2026-12-27).
# Override any variable via environment if needed (e.g. XPU_INT8_FUSED=1 RMSROPE=1 once a C compiler is available).
set -e
D="$(cd "$(dirname "$0")" && pwd)"
export XEPI_ROOT=${XEPI_ROOT:-/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow}
if ! mountpoint -q "${XEPI_ROOT%%/xepiflow}"; then
  echo "HDD not mounted: run 'udisksctl mount -b /dev/sdb' first" >&2
  exit 1
fi
export ONEAPI_DEVICE_SELECTOR=${ONEAPI_DEVICE_SELECTOR:-level_zero:0}
export XF_MEM_MAX=${XF_MEM_MAX:-56G}   # 64GB RAM (MemTotal 60.5GiB) since 2026-12-27; was 26G on 32GB
export XF_SWAP_MAX=${XF_SWAP_MAX:-8G}
export XPU_INT8=${XPU_INT8:-1}
export XPU_INT8_FUSED=${XPU_INT8_FUSED:-0}   # needs a C compiler for Triton fused kernels (set 1 after installing one)
export RMSROPE=${RMSROPE:-0}                # same: fused Triton RMS/RoPE needs a C compiler
export XF_IGNORE_RECENT=${XF_IGNORE_RECENT:-0}
export COMFY_ARGS=${COMFY_ARGS:---fast-disk}
exec bash "$D/restart_local.sh"
