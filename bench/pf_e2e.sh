#!/bin/bash
# alternate-session E2E of XFA_LIB=$1 on card1 (120 W): restart server, N runs of seed 6 (same config as gate_kernel preflight), print denoise + output hash + mapped lib. usage: pf_e2e.sh LIB N LABEL
cd /home/shi3z/xepiflow; LIB=$1; N=${2:-3}; LBL=$3; R=$PWD; O=/data/xepiflow/ComfyUI/output/pih3
echo on > /data/xepiflow/xg.cfg; for f in f1 hq f1dpas sgc; do echo on > /data/xepiflow/$f.cfg; done; touch /data/xepiflow/prepack.on
echo '{"dense_blocks":[0],"mode":"xfa","sparse_steps":[0,1],"NB":4}' > /data/xepiflow/sparse.cfg
env XFAT_OFF=${XFAT_OFF:-0} $EXTRA MLP_CHUNK=4096 MLP_CHUNK_RT=1 MEMWATCH=1 XG_LIB=$R/xfa/libxg.so ONEAPI_DEVICE_SELECTOR=level_zero:${CARD:-1} XPU_INT8=1 SPARSE_ATTN=1 XFA_LIB=$R/xfa/$LIB XFA_LP_ALIGN=32 COMFY_ARGS=--cache-none F1_BLOCK=1 XF1_LIB=$R/xfa/libf1v2.so XHQ_LIB=$R/xfa/libf1v2.so ./restart.sh || exit 2
for i in $(seq 0 $N); do ./bench/kchk.sh mark; COND_CACHE=1 SALT=1 FSS=0.5000000000000002 /data/xepiflow/.venv/bin/python run_pih3.py pf_${LBL}_$i 864 480 124 6 > /dev/null 2>&1
 ./bench/kchk.sh check || { echo "GPU ERROR -> abort"; exit 3; }
 h=$(ffmpeg -loglevel error -i $(ls -t $O/pf_${LBL}_${i}_*.mp4 | head -1) -f rawvideo - | md5sum | cut -c1-8)
 echo "$LBL run$i [${CARDLBL:-card1 120W}] $(grep '\[denoise\]' /data/xepiflow/comfy.log | tail -1 | grep -o '[0-9.]* s$') hash $h xfa-errors $(grep -c 'xfa:' /data/xepiflow/comfy.log)"; done
pid=$(pgrep -f "^\.\./\.venv/bin/python main.py --listen" | head -1); grep -oE "lib(xfa1[0-9]|fat).so" /proc/$pid/maps | sort -u
