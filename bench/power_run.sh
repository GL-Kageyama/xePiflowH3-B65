#!/bin/bash
# power_run.sh CARD cmd...  -> runs cmd, reports average card power (energy1_input delta) and median act_freq while it runs
C=$1; shift; hw=$(ls -d /sys/class/drm/card$C/device/hwmon/hwmon*); fq=/sys/class/drm/card$C/device/tile0/gt0/freq0/act_freq
e0=$(cat $hw/energy1_input); t0=$(date +%s.%N)
( while true; do cat $fq; sleep 0.2; done > /tmp/claude-1000/freq_$C.txt ) & sp=$!
"$@" | tail -1
e1=$(cat $hw/energy1_input); t1=$(date +%s.%N); kill $sp 2>/dev/null
python3 - <<P
import statistics
f=[int(x) for x in open('/tmp/claude-1000/freq_$C.txt').read().split() if x.strip().isdigit()]
f=[x for x in f if x>0]
print(f"  card$C: avg power {($e1-$e0)/1e6/($t1-$t0):.0f} W over {($t1-$t0):.1f} s (incl. host setup), median act_freq {statistics.median(f) if f else 0} MHz, cap $(cat $hw/power1_cap)/1e6 W")
P
