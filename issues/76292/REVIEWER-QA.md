# #76292: questions a reviewer may ask, and short answers

**1. Does any engine path hit this today?**
No. The callers in `backend.py`, the sparse MLA backends and the DeepSeek-V4.1 AMD path pass contiguous buffers. This fixes the helper so a future caller passing a slice gets the right result instead of silent corruption.

**2. Why make it stride-aware instead of asserting contiguity?**
One extra multiply makes the helper correct for any 1-D view; an assert would crash the same callers. Happy to switch to an assert if you prefer.

**3. Does it change the contiguous path or CUDA graphs?**
`output_stride` is not in `do_not_specialize`, so stride 1 compiles to the same store as before. The other ints stay unspecialized, as on main, so graph capture and reuse are unchanged.

**4. Could `token * output_stride` overflow int32?**
Only if `num_tokens * stride` passes 2**31; the buffer would then need over 8 GB of int32s for a per-token map. Not a real case.

**5. Why not also fix the other kernels in that file?**
`_indexer_decode_metadata_kernel` already takes strides for its 2-D buffers. Its 1-D outputs come from the same contiguous builder buffers; I kept this PR to the reported function.

**6. How was it tested?**
New test with strided views of a sentinel-filled parent: 6 of 9 cases fail on main, 9 of 9 pass with the fix (CPU interpreter and T4). Existing GPU tests that call the kernel pass on the T4 with the fix (see the PR description).

**7. Did you use AI?**
Yes, Claude, to trace the callers and draft the change and test. I reviewed every line, ran the tests myself, and can explain each change.
