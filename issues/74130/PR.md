<!-- Draft for Madhavan to edit. Before opening:
  1. Apply fix-74130.patch on a branch of your fork, read every line, then sign it:
       git am --signoff fix-74130.patch   (or: git commit --amend -s)
     The Signed-off-by line is your own DCO certification, so add it yourself.
  2. Run the Kaggle notebook and replace every [FILL] below with your real output.
  3. Fill in the vLLM PR template's checklist (tick "AI assistance was used").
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

- **Fails before, passes after, on a T4** (`bded28aa`):

  | Repro | main | this PR |
  |---|---|---|
  | prefill attention, sequence at token 174,763 | [FILL: illegal memory access / WRONG] | [FILL: OK] |
  | `per_token_quant_int8`, (262145, 8192) | [FILL] | [FILL] |

- **New tests on the T4:** [FILL: exact pytest summary line and time, e.g. "2 passed, 3 skipped in N s"]. The mxfp8 test needs SM89+ and runs in the L4 quantization step. The relu2 test needs SM90, like the rest of that file.
- **Existing tests** for the touched kernels: [FILL: summary line].
- **Performance:**
  - Compiled for sm75, sm80 and sm90, the prefill-attention KV loop is unchanged (within ±2 PTX instructions). The extra int64 math is in the prologue and epilogue, once per program.
  - T4 timing, before → after:

    [FILL: paste the table from the notebook]

---

### Details

- **Why not make every offset int64?** The per-tile terms are bounded by BLOCK × stride, which can't overflow. Making them int64 roughly triples the 64-bit address ops outside the loop for no benefit.
- **A single long sequence is covered too.** The tile's starting row and the loop's K/V row are both int64.
- **The FP8 kernels (mxfp8, relu2)** were checked by reading Triton's IR: every row or flat pointer offset is i64 after the change and i32 before. I couldn't run them at size: [FILL: say which hardware you ran them on, or that you couldn't].

AI assistance: I used Claude to trace the kernels, write CPU reproducers (`TRITON_INTERPRET=1`) and draft the change and tests. I reviewed every changed line, ran the reproducers and tests above myself, and can answer questions about the change.
