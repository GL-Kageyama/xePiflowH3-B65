#!/bin/bash
HDD=/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2
OUT=$HDD/xepiflow/dl_status.txt
PIDFILE=/tmp/xepiflow_setup.pid
while true; do
{
 date '+%H:%M:%S'
 echo "setup: $(ps -p $(cat $PIDFILE 2>/dev/null) -o etime= 2>/dev/null || echo DONE/DEAD)"
 find $HDD/xepiflow/dl $HDD/hf_cache -name '*.incomplete' -printf '%s %p\n' 2>/dev/null | awk '{n=$2; sub(/.*\//,"",n); printf "%6.2f GB  %s\n", $1/1e9, n}'
 echo --
 find $HDD/xepiflow/dl $HDD/xepiflow/ComfyUI/models/diffusion_models $HDD/xepiflow/ComfyUI/models/text_encoders $HDD/xepiflow/ComfyUI/models/vae $HDD/xepiflow/ComfyUI/models/loras -type f -name '*.safetensors' -printf '%s %f\n' 2>/dev/null | awk '{printf "%6.2f GB  %s\n", $1/1e9, $2}'
 echo --
 tail -3 $HDD/xepiflow/setup_resume.log 2>/dev/null
} > $OUT 2>&1
 sleep 15
done
