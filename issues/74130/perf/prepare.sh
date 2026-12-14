#!/bin/sh
# usage: sh prepare.sh /path/to/vllm-checkout-with-fix   (base: origin/main)
# tpa_main.py = origin/main, tpa_fix2.py = the committed fix (working tree).
# tpa_fix.py (kept here) is the first draft: only the start index cast to
# int64, which made every Q/O tile offset 64-bit. Then from the checkout:
#   PYTHONPATH=. python /path/to/compile_cmp.py main fix fix2
set -e
here=$(cd "$(dirname "$0")" && pwd); cd "$1"
f=vllm/v1/attention/ops/triton_prefill_attention.py
git show origin/main:$f > "$here/tpa_main.py"; cp $f "$here/tpa_fix2.py"
