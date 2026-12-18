#!/bin/bash
# Generate a pi-H3 2-step video using the precomputed conditioning (no text encoder load).
# usage: gen_h3.sh NAME W H FRAMES SEED [PROMPT_FILE]
#   W,H multiples of 32; FRAMES = 17*k+5 (124 = 5s @24fps); e.g.:
#   gen_h3.sh myclip 864 480 124 42
#   gen_h3.sh myclip 1344 768 124 42
# For a NEW prompt: save to a text file and run once with the server up:
#   H3_PROMPT="$(cat myprompt.txt)" XEPI_ROOT=... python3 encode_cond.py
set -e
D="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$D/.." && pwd)"
export XEPI_ROOT=${XEPI_ROOT:-/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow}
PROMPT_FILE=${6:-$ROOT/prompts/default_prompt.txt}
export H3_PROMPT="$(cat "$PROMPT_FILE")"
export COND_CACHE=1
sha=$(printf %s "$H3_PROMPT" | sha1sum | cut -d' ' -f1)
if [ ! -f "$XEPI_ROOT/cond/$sha.pt" ]; then
  echo "conditioning cache missing for prompt file: $PROMPT_FILE" >&2
  echo "run once with the server up:" >&2
  echo "  H3_PROMPT=\"\$(cat $PROMPT_FILE)\" XEPI_ROOT=$XEPI_ROOT python3 $D/encode_cond.py" >&2
  exit 1
fi
python3 "$D/run_pih3.py" "$@"
