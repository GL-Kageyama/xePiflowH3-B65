#!/bin/bash
# Ensure HDD is mounted, start the xePiflowH3 ComfyUI server (port 8189) if needed, and open the browser.
set -e
D="$(cd "$(dirname "$0")" && pwd)"
export XEPI_ROOT=${XEPI_ROOT:-/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow}
HDD_MNT="${XEPI_ROOT%/xepiflow}"
if ! mountpoint -q "$HDD_MNT"; then
  echo "HDD not mounted; mounting /dev/sdb..."
  udisksctl mount -b /dev/sdb || { echo "failed to mount HDD" >&2; exit 1; }
fi
if ! wget -q -O /dev/null "http://127.0.0.1:8189/object_info/KSamplerSelect"; then
  echo "Starting xePiflowH3 ComfyUI on :8189 ..."
  nohup "$D/start_h3.sh" > "$XEPI_ROOT/restart_local.log" 2>&1 &
  for i in $(seq 1 180); do
    wget -q -O /dev/null "http://127.0.0.1:8189/object_info/KSamplerSelect" && break
    sleep 2
  done
fi
if ! wget -q -O /dev/null "http://127.0.0.1:8189/object_info/KSamplerSelect"; then
  echo "Server did not start; see $XEPI_ROOT/restart_local.log and $XEPI_ROOT/comfy.log" >&2
  exit 1
fi
echo "ComfyUI H3: http://127.0.0.1:8189/"
if command -v xdg-open >/dev/null 2>&1; then
  xdg-open "http://127.0.0.1:8189/" >/dev/null 2>&1 &
fi
