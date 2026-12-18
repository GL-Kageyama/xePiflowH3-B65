#!/bin/bash
# usage: bash dl_express.sh stage1|stage2|all
set -e
D="$(cd "$(dirname "$0")" && pwd)"
export XEPI_ROOT=${XEPI_ROOT:-/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow}
STAGE=${1:-stage1}
exec python3 "$D/dl_express.py" --stage "$STAGE"
