# CPU check (Dec 21, 2026)

vLLM main `8cd19a63`, Triton 3.8.0 interpreter (`TRITON_INTERPRET=1`) on CPU tensors. The new
test is GPU-gated, so `tools/cpu_check.py` imports it and calls each case directly, with
`metadata.py` loaded against the real Triton.

| | main | with fix |
|---|---|---|
| steps 1 (contiguous control) | 3 pass | 3 pass |
| steps 2 and 3 (strided views) | 6 fail (`Tensor-likes are not equal`) | 6 pass |

The existing GPU tests that call this kernel (`test_indexer_deepseek_v4_slot_mapping.py`,
`test_dsv41_mono_step_glue.py`) skip without a GPU; the Colab notebook runs them on a T4.
