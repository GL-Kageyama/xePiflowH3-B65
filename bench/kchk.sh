#!/bin/bash
# kchk.sh mark  -> store "now" ; kchk.sh check -> exit 3 and print if GPU errors appeared since the mark
M=/tmp/claude-1000/kchk.mark
if [ "$1" = mark ]; then date -u +"%Y-%m-%d %H:%M:%S" > $M; exit 0; fi
since=$(cat $M 2>/dev/null || date -u -d "-5 min" +"%Y-%m-%d %H:%M:%S")
out=$(journalctl -k --since "$since" --utc 2>/dev/null | grep -E "xe 0000:0[38]:00.0.*(CAT error|Engine reset|reset failed|TLB invalidation fence timeout|wedged)")
if [ -n "$out" ]; then echo "!!! GPU ERROR since $since UTC:"; echo "$out" | cut -c1-170; exit 3; fi
exit 0
