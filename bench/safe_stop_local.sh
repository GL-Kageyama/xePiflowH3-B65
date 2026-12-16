#!/bin/bash
# Local safe_stop (no curl): wait until the ComfyUI queue on :8189 is idle, then stop xepi-comfy scopes.
busy=$(pgrep -af "run_pih3.py|encode_cond.py" | grep -vE "bash -c|shell-snapshots|pgrep|safe_stop" | head -1)
if [ -n "$busy" ] && [ "$FORCE_STOP_OK" != "1" ]; then echo "safe_stop_local: job driver still running ($(echo $busy | cut -c1-80)); refusing"; exit 1; fi
for i in $(seq 1 120); do
  ok=$(python3 - <<'EOF'
import json, urllib.request
try:
    d = json.load(urllib.request.urlopen('http://127.0.0.1:8189/queue', timeout=3))
    print('1' if (not d.get('queue_running') and not d.get('queue_pending')) else '0')
except Exception:
    print('1')
EOF
)
  [ "$ok" = "1" ] && break
  sleep 5
done
sleep 3
for u in $(systemctl --user list-units --type=scope --no-legend 2>/dev/null | awk '/xepi-comfy/{print $1}'); do systemctl --user kill -s SIGTERM $u 2>/dev/null; done
for i in $(seq 1 45); do pgrep -f "main.py --listen 127.0.0.1 --port 8189" >/dev/null || break; sleep 1; done
for u in $(systemctl --user list-units --type=scope --no-legend 2>/dev/null | awk '/xepi-comfy/{print $1}'); do systemctl --user stop $u 2>/dev/null; done
sleep 3
exit 0
