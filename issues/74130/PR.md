<!-- Draft for Madhavan to edit. Before opening:
  1. Run apply-74130.sh in your fork's clone (it adds your sign-off after you confirm).
  2. The Result section below is your Colab T4 run from Dec 18. Check it matches your notebook output.
  3. Rewrite the two [EDIT] spots in your own words. Delete this comment block.
  4. Fill in the vLLM PR template's checklist (tick "AI assistance was used").
Title: [Bugfix][Kernel] Use int64 offsets in Triton kernels that pass 2**31 elements
-->

### Motivation

Fixes #74130.

These Triton kernels compute row or flat offsets in int32: `tl.program_id` is i32, and so is the `int32` start-index tensor in prefill attention. Once a tensor passes 2**31 elements, `row * stride` wraps negative, and the kernel either faults with an illegal memory access or silently reads or writes the wrong row:

- `triton_prefill_attention._fwd_kernel`: `(start + row) * stride_*bs`. With interleaved QKV (32×128 heads, stride 12288), this hits at token 174,763.
- `int8_utils._per_token_quant_int8`: `row_id * stride_x`, at (262145, 8192).
- `mxfp8_utils._mxfp8_quant_triton_kernel`: `offs_m * sxm`.
- `relu2_fp8_quant._relu_squared_static_fp8_quant_kernel`: flat `pid * BLOCK_SIZE`.

Relation to #74813: I claimed #74130 on Dec 14 (comment on the issue) and had this fix in progress when #74813 was opened on Dec 16. For three kernels (`per_token_quant_int8`, mxfp8, relu2) the source change is the same one-line cast. This PR adds:
- A regression test per kernel that fails on main and passes with the fix. #74813 has no tests.
- The same fix in `_per_token_group_quant_int8`, which #74813 leaves unchanged.
- In prefill attention, int64 base pointers for Q/Out instead of widening the start index. Both versions compile to the same KV loop. Widening the start index adds about 15% instructions outside the loop on sm80 (4115 vs 3536 PTX instructions, BLOCK=128 causal); this version adds about 2% (3620).
If maintainers prefer to land #74813, I'm happy to move these tests there instead. [EDIT this paragraph into your own words.]

### Modifications

- Quant and activation kernels: cast the program id to int64 before it multiplies a stride or block size. Column offsets stay int32.
- Prefill attention: move the token-row term into int64 scalar base pointers for Q and Out. The K/V row term in the loop becomes an int64 scalar. Per-element tile offsets stay int32, so the KV loop compiles to the same code.
- `_per_token_group_quant_int8` has the same pattern and gets the same one-line change. On CUDA/ROCm the C++ op is used instead, so this only affects other platforms.
- One regression test per kernel. Each places a row at element offset ≥ 2**31 and checks it against a reference, using row 0 as a control. The tests skip when free device memory is short (same pattern as `tests/v1/worker/test_gpu_row_offsets_i64.py`).

### Result

Tested on a Tesla T4 (sm75) in Google Colab: vLLM main `9d96fcd5`, torch 2.14.0+cu130, Triton 3.8.0.

| Check | main | this PR |
|---|---|---|
| Prefill attention repro (token row past 2**31) | illegal memory access | OK |
| `per_token_quant_int8` repro (row past 2**31) | illegal memory access | OK |
| New tests (`-k int64`) | | 2 passed, 2 skipped (the FP8 tests need SM89+/SM90) |
| Existing tests in `test_triton_prefill_attention.py` and `test_int8_kernel.py` | 38 failed, 148 passed, 2 skipped | 38 failed, 148 passed, 2 skipped |

The same 38 existing tests fail on unpatched main on this T4, and no test fails only with this PR. Four of them are the float32, head_dim 512 attention cases: their smallest tile needs 66,560 bytes of shared memory, and a T4 allows 65,536.

Timing on the T4 (median ms, before → after):

| Case | main | this PR | change |
|---|---|---|---|
| attention b1 s2048 hq32 hkv32 causal | 271.634 | 273.482 | +0.7% |
| attention b8 s1024 hq32 hkv8 causal | 561.449 | 564.110 | +0.5% |
| attention b4 s4096 hq32 hkv8 causal | 4254.114 | 4293.236 | +0.9% |
| attention b16 s256 hq32 hkv32 non-causal | 108.430 | 108.129 | -0.3% |
| int8 16x4096 | 0.006 | 0.005 | (too small to measure) |
| int8 2048x4096 | 0.108 | 0.108 | +0.3% |
| int8 8192x8192 | 0.834 | 0.836 | +0.3% |
| int8 32768x4096 | 1.613 | 1.620 | +0.4% |

---

### Details

- **Why not make every offset int64?** The per-tile terms are bounded by BLOCK × stride, which can't overflow. Making them int64 roughly triples the 64-bit address ops outside the loop for no benefit.
- **A single long sequence is covered too.** The tile's starting row and the loop's K/V row are both int64.
- **The FP8 kernels (mxfp8, relu2)** were checked by reading Triton's IR: every row or flat pointer offset is i64 after the change and i32 before. I couldn't run them at size, because they need SM89+ (mxfp8) and SM90 (relu2) and I tested on a T4; their new tests will run in vLLM's L4 and H100 CI. [EDIT if you ran them on other hardware.]

AI assistance: I used Claude to trace the kernels, write CPU reproducers (`TRITON_INTERPRET=1`) and draft the change and tests. I reviewed every changed line, ran the reproducers and tests above myself, and can answer questions about the change.
