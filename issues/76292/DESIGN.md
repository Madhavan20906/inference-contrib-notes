# #76292: honour the stride of `out` in `compute_token_to_req_indices`

## The bug

`vllm/v1/attention/ops/metadata.py`: `compute_token_to_req_indices(query_start_loc, out, num_mapped, num_tokens)`
maps each token to its request index on the GPU. The Triton kernel stores at `output + token`,
i.e. it assumes `out` is contiguous. Given a strided 1-D view (e.g. `parent[::2]`):

- storage offset `token` gets token's value, so view slot i (storage offset i*stride) holds
  the value of token i*stride, view slots past num_tokens/stride keep stale data, and storage
  cells between view slots (outside the view) are overwritten.

Today's engine callers pass contiguous buffers, so no current model is affected. It's a
correctness hole in a shared helper that four backends and the DeepSeek-V4.1 AMD path call.

## The fix (4 changed lines)

- The kernel takes `output_stride` and stores at `output + token * output_stride`.
- The wrapper passes `out.stride(0)`.

`output_stride` is left specializable (not in `do_not_specialize`), so contiguous callers
(stride 1) compile to the same store as before. `num_tokens` etc. stay unspecialized for
CUDA-graph reuse, as on main.

### Why stride-aware instead of an assert (the issue's other suggestion)

Both are small. Supporting the stride costs one multiply and makes the helper do what its
signature suggests; an assert would turn a silent bug into a crash for the same callers. If a
reviewer prefers the assert, it's a one-line swap.

## Test

`tests/v1/attention/test_token_to_req_indices.py` (GPU-gated like the other metadata kernel
tests): 3 batch layouts (including empty requests and 300 one-token requests, so more than one
256-token program) × steps 1, 2, 3. Each fills a parent buffer with a sentinel, passes
`parent[::step]` as `out`, and checks (1) the mapping, including tokens past `num_mapped`
being 0, (2) the returned tensor, (3) every parent cell outside the view still holds the
sentinel. Step 1 is the contiguous control.

Checked on CPU with `TRITON_INTERPRET=1` (cpu-results.md): on main 6 of 9 cases fail (all
strided ones), with the fix 9 of 9 pass. The Colab notebook runs it on a real T4.
