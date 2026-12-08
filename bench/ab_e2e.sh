#!/bin/bash
# interleaved end-to-end A/B on one card; cache enabled, random SALT per run (timing only). usage: ab_e2e.sh N
cd /home/shi3z/xepiflow; N=${1:-5}
declare -A C=( [A_dense]='{"off":true}' [B_qk8_both]='{"dense_blocks":[0],"mode":"xfa","sparse_steps":[0,1]}' [C_full8_both]='{"dense_blocks":[0],"mode":"xfa8","sparse_steps":[0,1]}' [F_E7_qk8_s1_sparse04_s2]='{"dense_blocks":[0],"step_cfg":{"0":{"mode":"xfa"},"1":{"mode":"xfa_sparse","rho":0.4}}}' [D_full8_s1_sparse_s2]='{"dense_blocks":[0],"step_cfg":{"0":{"mode":"xfa8"},"1":{"mode":"xfa_sparse","rho":0.2}}}' )
echo "# card $(cat /sys/class/drm/card0/device/hwmon/hwmon*/power1_cap) uW cap (card0=03:00.0)"
SALT=$RANDOM /data/xepiflow/.venv/bin/python run_pih3.py warm 864 480 124 2 > /dev/null 2>&1
for i in $(seq 1 $N); do for k in ${KEYS:-A_dense B_qk8_both C_full8_both D_full8_s1_sparse_s2}; do
  echo "${C[$k]}" > /data/xepiflow/sparse.cfg; sleep 1; ./bench/kchk.sh mark
  mf0=$(awk '/pgmajfault/{print $2}' /proc/vmstat); pi0=$(awk '/^pgpgin/{print $2}' /proc/vmstat); io0=$(awk -F"total=" '/some/{print $2}' /proc/pressure/io); hw=$(ls -d /sys/class/drm/card0/device/hwmon/hwmon*); e0=$(cat $hw/energy1_input); t0=$(date +%s.%N)
  w=$(SALT=$RANDOM /data/xepiflow/.venv/bin/python run_pih3.py ab$i 864 480 124 2 | tail -1 | grep -o '"wall": [0-9.]*' | cut -d' ' -f2)
  ./bench/kchk.sh check || { echo "ABORT gpu error"; exit 3; }
  e1=$(cat $hw/energy1_input); t1=$(date +%s.%N); pid=$(pgrep -f "main.py --listen" | tail -1)
  mf1=$(awk '/pgmajfault/{print $2}' /proc/vmstat); pi1=$(awk '/^pgpgin/{print $2}' /proc/vmstat); io1=$(awk -F"total=" '/some/{print $2}' /proc/pressure/io)
  echo "$k $w  | majflt $((mf1-mf0)) pgpgin_MB $(( (pi1-pi0)/1024 )) io_stall_s $(python3 -c "print(round(($io1-$io0)/1e6,1))") | avgW $(python3 -c "print(round(($e1-$e0)/1e6/($t1-$t0)))") free_cache_MB $(free -m | awk '/Mem/{print $6}') avail_MB $(free -m | awk '/Mem/{print $7}') swap_MB $(free -m | awk "/Swap/{print \$3}") RSS_GB $(awk '/VmRSS/{printf "%.1f",$2/1e6}' /proc/$pid/status) load $(cut -d' ' -f1 /proc/loadavg)"; done; done
