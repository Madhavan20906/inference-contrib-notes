"""Timing for #74130 on normal (non-overflowing) shapes, run once on the base
commit and once with the fix. Prints one JSON line per case.

usage: python bench_74130.py [label]
"""
import json, sys
import torch
from vllm.triton_utils import triton
from vllm.v1.attention.ops.triton_prefill_attention import context_attention_fwd
from vllm.model_executor.layers.quantization.utils.int8_utils import (
    per_token_quant_int8,
)

label = sys.argv[1] if len(sys.argv) > 1 else "run"
dev, dt = "cuda", torch.float16
torch.manual_seed(0)


def emit(case, ms):
    print(json.dumps({"label": label, "case": case, "ms": round(ms, 4)}), flush=True)


def bench(fn):
    return triton.testing.do_bench(fn, warmup=50, rep=300)


# Prefill attention: batch x seq_len tokens, 32 query heads, 8 or 32 KV heads.
for batch, seq, hq, hkv, causal in [
    (1, 2048, 32, 32, True),
    (8, 1024, 32, 8, True),
    (4, 4096, 32, 8, True),
    (16, 256, 32, 32, False),
]:
    t, d = batch * seq, 128
    q = torch.randn(t, hq, d, dtype=dt, device=dev)
    k = torch.randn(t, hkv, d, dtype=dt, device=dev)
    v = torch.randn(t, hkv, d, dtype=dt, device=dev)
    o = torch.empty_like(q)
    start = torch.arange(0, t, seq, dtype=torch.int32, device=dev)
    lens = torch.full((batch,), seq, dtype=torch.int32, device=dev)
    ms = bench(lambda: context_attention_fwd(q, k, v, o, start, lens, max_input_len=seq, is_causal=causal))
    emit(f"prefill_attn b{batch} s{seq} hq{hq} hkv{hkv} causal={causal}", ms)

# int8 quantization on activation-sized inputs.
for m, n in [(16, 4096), (2048, 4096), (8192, 8192), (32768, 4096)]:
    x = torch.randn(m, n, dtype=dt, device=dev)
    emit(f"per_token_quant_int8 {m}x{n}", bench(lambda: per_token_quant_int8(x)))
