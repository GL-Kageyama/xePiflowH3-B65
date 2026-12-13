#!/bin/bash
# GATE v2 for the FAT (transposed) attention kernel: same procedure as gate_kernel.sh but the candidate library is the server env XFAT_LIB (XFA_LIB stays libxfa10 for the other paths). env: NAME EXPECT_LIB=libfat.so NBCFG BASEHASH
# env: NAME (manifest label), EXPECT_LIB (basename of the lib the server must have mapped), NBCFG (ring depth in sparse.cfg), BASEHASH (output hash of the FAI2 reference run, must differ)
cd /home/shi3z/xepiflow; O=/data/xepiflow/ComfyUI/output/pih3; M=/data/xepiflow/qgate_n8; NAME=${NAME:?}; EXPECT_LIB=${EXPECT_LIB:?}; NBCFG=${NBCFG:-4}; BASEHASH=${BASEHASH:-5b341e45}
pid=$(pgrep -f "^\.\./\.venv/bin/python main.py --listen" | head -1); [ -n "$pid" ] || { echo "ABORT: no server"; exit 5; }
lib=$(tr '\0' '\n' < /proc/$pid/environ | sed -n 's/^XFAT_LIB=//p'); echo "preflight: server XFAT_LIB=$lib md5=$(md5sum $lib | cut -c1-12) align=$(tr '\0' '\n' < /proc/$pid/environ | sed -n 's/^XFA_LP_ALIGN=//p')"
[ "$(basename $lib)" = "$EXPECT_LIB" ] || { echo "ABORT: server has $lib not $EXPECT_LIB"; exit 5; }
echo on > /data/xepiflow/xg.cfg; echo on > /data/xepiflow/f1.cfg; echo on > /data/xepiflow/hq.cfg; echo on > /data/xepiflow/f1dpas.cfg
echo "{\"dense_blocks\":[0],\"mode\":\"xfa\",\"sparse_steps\":[0,1],\"NB\":$NBCFG}" > /data/xepiflow/sparse.cfg
nerr0=$(grep -c 'xfa:' /data/xepiflow/comfy.log)
./bench/kchk.sh mark; COND_CACHE=1 SALT=1 FSS=0.5000000000000002 /data/xepiflow/.venv/bin/python run_pih3.py pre_${NAME} 864 480 124 6 > /dev/null 2>&1
h=$(ffmpeg -loglevel error -i $(ls -t $O/pre_${NAME}_*.mp4 | head -1) -f rawvideo - | md5sum | cut -c1-8); nerr=$(( $(grep -c 'xfa:' /data/xepiflow/comfy.log) - nerr0 ))
echo "preflight run: xfa-errors=$nerr hash=$h (FAI2 reference $BASEHASH) $(grep '\[denoise\]' /data/xepiflow/comfy.log | tail -1 | grep -o '[0-9.]* s$')"
grep -q "$EXPECT_LIB" /proc/$pid/maps && echo "preflight: $EXPECT_LIB is mapped in the server after the first attention call" || { echo "ABORT: $EXPECT_LIB not mapped into server after a run"; echo '{"off":true}' > /data/xepiflow/sparse.cfg; exit 5; }
[ "$nerr" = 0 ] || { echo "ABORT: kernel reported errors"; echo '{"off":true}' > /data/xepiflow/sparse.cfg; exit 6; }
[ "$h" != "$BASEHASH" ] || { echo "ABORT: output identical to the FAI2 reference -> candidate kernel not in the path"; echo '{"off":true}' > /data/xepiflow/sparse.cfg; exit 6; }
for seed in 6 7 8 9; do tag=g2_${seed}_${NAME}
  ./bench/kchk.sh mark; COND_CACHE=1 SALT=1 FSS=0.5000000000000002 /data/xepiflow/.venv/bin/python run_pih3.py $tag 864 480 124 $seed > /dev/null
  ./bench/kchk.sh check || { echo "ABORT gpu error"; break; }
  ld=$(grep -E 'loaded (partially|completely).*MB loaded' /data/xepiflow/comfy.log | grep -v 'AudioVAE\|577.08' | tail -1 | grep -o 'loaded [a-z]*;')
  [ "$ld" = "loaded completely;" ] || { echo "ABORT: not a full load at $seed"; break; }
  echo "seed $seed $(grep '\[denoise\]' /data/xepiflow/comfy.log | tail -1 | grep -o '[0-9.]* s$') xfa-errors-total $(( $(grep -c 'xfa:' /data/xepiflow/comfy.log) - nerr0 ))" >> $M/${NAME}_denoise.txt
  echo "$seed $NAME $(ls -t $O/${tag}_*.mp4 | head -1)" >> $M/manifest.txt
done
echo '{"off":true}' > /data/xepiflow/sparse.cfg; echo off > /data/xepiflow/f1.cfg; echo "gate_kernel done $NAME"
