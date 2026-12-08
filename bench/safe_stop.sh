#!/bin/bash
# refuse to stop while any job driver is active (queue-idle alone races with the next request)
busy=$(pgrep -af "run_pih3.py|gate.sh|ab_e2e.sh" | grep -vE "bash -c|shell-snapshots|pgrep|safe_stop" | head -1)
if [ -n "$busy" ] && [ "$FORCE_STOP_OK" != "1" ]; then echo "safe_stop: job driver still running ($(echo $busy | cut -c1-80)); refusing"; exit 1; fi
# stop the ComfyUI server only when its queue is idle (never kill with GPU work in flight)
for i in $(seq 1 120); do
  q=$(curl -s -m 3 localhost:8189/queue 2>/dev/null)
  if [ -z "$q" ] || echo "$q" | python3 -c "import sys,json; d=json.load(sys.stdin); sys.exit(0 if not d['queue_running'] and not d['queue_pending'] else 1)"; then break; fi
  sleep 5
done
sleep 3
for u in $(systemctl --user list-units --type=scope --no-legend 2>/dev/null | awk '/xepi-comfy/{print $1}'); do systemctl --user kill -s SIGTERM $u 2>/dev/null; done
for i in $(seq 1 30); do pgrep -f "main.py --listen" >/dev/null || break; sleep 1; done
for u in $(systemctl --user list-units --type=scope --no-legend 2>/dev/null | awk '/xepi-comfy/{print $1}'); do systemctl --user stop $u; done
sleep 5
