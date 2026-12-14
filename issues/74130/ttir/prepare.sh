#!/bin/sh
# usage: sh prepare.sh /path/to/vllm-checkout-with-fix   (base: origin/main)
# Writes <module>_main.py (origin/main) and <module>_fix.py (working tree)
# next to ttir_check.py. Then from the checkout:
#   PYTHONPATH=. python /path/to/ttir_check.py
set -e
here=$(cd "$(dirname "$0")" && pwd); cd "$1"
for f in vllm/model_executor/layers/quantization/utils/int8_utils.py \
         vllm/model_executor/layers/quantization/utils/mxfp8_utils.py \
         vllm/model_executor/layers/fusion/relu2_fp8_quant.py; do
  b=$(basename "$f" .py)
  git show origin/main:"$f" > "$here/${b}_main.py"; cp "$f" "$here/${b}_fix.py"
done
