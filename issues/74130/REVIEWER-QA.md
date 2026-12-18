# #74130: questions a reviewer may ask

Read the change (`git show HEAD`) first. For each question, say the answer out loud in your own words without looking. If you can't, open the file and line it points to until you can. Don't paste these answers into GitHub as written: reviewers notice.

**1. Why does it overflow at all?**
`tl.program_id(0)` is int32, and so is anything loaded from an int32 tensor (`B_Start_Loc`). In Triton, int32 × int32 stays int32. For `per_token_quant_int8` at (262145, 8192), `row_id * stride` = 262144 × 8192 = 2,147,483,648, one past int32's max (2,147,483,647). It wraps to a negative number, so the pointer lands before the tensor: illegal memory access, or a silent read/write of the wrong row.

**2. When would a real user hit this?**
Prefill attention with interleaved QKV (32 heads × 128 × 3 → row stride 12288) crosses 2**31 elements at token 174,763 in one batch. Long-context or large batched prefill gets there. For int8 quant it's 262k tokens of an 8192-wide activation.

**3. Why int64 base pointers in attention instead of casting the start index, like #74813?**
Only the token-row term can get big. The per-tile terms are at most BLOCK × stride, which fits easily in int32. Casting the start index makes every element offset in the tile int64, and GPUs do 64-bit integer math as two 32-bit ops. Moving the row term into the base pointer (a scalar) keeps the tile math 32-bit. File: `vllm/v1/attention/ops/triton_prefill_attention.py`, `tile_row`.

**4. What's the performance impact?**
Compiled for sm75, sm80 and sm90, the KV loop is the same (within ±2 PTX instructions). The extra 64-bit work is once per program, outside the loop: about +2% instructions overall (sm80, BLOCK=128 causal: 3620 vs 3536). Casting the start index instead is about +15% (4115). Measured T4 timing is in the PR's table. Expect the difference to be noise.

**5. Is the K/V side covered too?**
Yes. In the loop, `(start + start_n) * stride` is a scalar int64, and the per-element offsets stay int32. A single sequence longer than the limit is covered, because the tile's starting row is int64 too.

**6. Why cast the program id instead of making the stride int64?**
Triton specializes small integer arguments as int32, so the stride arrives as int32. Casting one factor to int64 makes the product int64. Casting the program id is one cast per kernel and leaves column offsets in int32.

**7. Why do the tests skip when memory is short?**
They need a tensor past 2**31 elements: about 4 to 6 GB. On a small runner they would fail with out-of-memory instead of testing the bug, so they skip, like `tests/v1/worker/test_gpu_row_offsets_i64.py` does. vLLM's CI GPUs have the memory.

**8. Why weren't the FP8 kernels run?**
mxfp8 needs SM89+ and relu2's tests need SM90; a T4 is SM75. They were checked by reading Triton's IR: the row offsets are i64 after the change and i32 before (`ttir/ttir_check.out`). Their new tests run in vLLM's L4 and H100 CI.

**9. Why does the mxfp8 test compare the last row with row 0, not with a reference?**
Rounding at exact ties can differ slightly between the kernel and a torch reference, which would make the test flaky. Copying row 0 into the last row and requiring the same bits tests only addressing, which is the bug.

**10. Why change `_per_token_group_quant_int8` when CUDA uses the C++ op?**
It has the same `program_id * stride` pattern, and its Triton path is used on platforms without that op. It's a one-line, same-style change. If a reviewer wants it out, drop that hunk and its mention in the PR.

**11. How does this relate to #74813?**
You claimed #74130 on Dec 14; #74813 opened Dec 16. For three kernels the change is identical. Yours adds a test per kernel (vLLM asks for one on bug fixes), the group int8 kernel, and the leaner attention change. Offer to move your tests to #74813 if maintainers prefer that one. Stay polite and short; don't argue about who was first.

**12. Did you use AI?**
Yes, and the PR says so. Say what you did yourself: you reviewed every line, ran the Kaggle reproducers and tests, and can explain the change. vLLM doesn't accept PRs the author can't stand behind.

**13. Why do 38 existing tests fail in your T4 run?**
They fail on unpatched main too: the same 38 fail with and without the fix (148 pass in both), so they're unrelated to this PR. Four are explained: `test_context_attention` with float32 and head_dim 512 needs 66,560 bytes of shared memory even at the smallest tile (16), and a T4 (sm75) allows 65,536 per block, so Triton can't launch it. I checked this by compiling the kernel for sm75 for every test case; no other case goes over the limit. I haven't pinned down the other 34. pytest printed no message for them, and CI runs these tests on newer GPUs where they pass. If asked, say they also fail on main on a T4 and offer the list.
