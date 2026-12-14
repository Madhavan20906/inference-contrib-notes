# #74130: int32 offset overflow in four Triton kernels

Base: vLLM main `bded28aa` (2026-12-13). Patch: `fix-74130.patch` (one commit, no Signed-off-by yet).

## Root cause

In Triton, `tl.program_id(...)` is i32, and a value loaded from an int32 tensor (like `B_Start_Loc`) is i32. `row * stride` is then computed in i32 and wraps once it reaches 2**31 elements, so the pointer goes negative: an illegal memory access, or a silent read or write of the wrong row.

| Kernel | Offset that wraps | First failing shape |
|---|---|---|
| `triton_prefill_attention._fwd_kernel` | `(start + row) * stride_qbs` (also k, v, o) | token 174,763 of interleaved QKV, stride 12288 |
| `int8_utils._per_token_quant_int8` | `row_id * stride_x` | (262145, 8192) |
| `mxfp8_utils._mxfp8_quant_triton_kernel` | `offs_m * sxm` | (262145, 8192) |
| `relu2_fp8_quant._relu_squared_static_fp8_quant_kernel` | `pid * BLOCK_SIZE + arange` (flat) | numel > 2**31 |
| `int8_utils._per_token_group_quant_int8` (not in the issue) | `g_id * y_stride` | numel > 2**31 |

The last one has the same pattern. On CUDA/ROCm `per_token_group_quant_int8` calls the C++ op, so this Triton kernel only runs on other platforms. It's a one-line change in the same file. If a reviewer wants the PR kept to the four kernels, drop it.

## The fix

- **Quant kernels:** cast the program id to int64 before multiplying by the stride or block size. The column offsets (`cols`, `offs_k * sxk`) stay i32 because they're bounded by one row.
- **Prefill attention:** the first draft only cast `cur_batch_in_all_start_index` to int64. That's correct, but every [BLOCK_M, D] Q/O tile offset became i64. The committed version folds the token-row part into int64 scalar base pointers (`Q += tile_row * stride_qbs`, same for `Out`), so the per-element tile offsets stay i32. In the KV loop, `(start + start_n) * stride_kbs` was already a scalar and is now an i64 scalar.

## Performance evidence

`perf/compile_cmp.out`: `_fwd_kernel` compiled for sm75, sm80 and sm90 (fp16, D=128, BLOCK 64/128, causal and not). Counts are PTX instructions.

- **KV loop body** (where the time goes): the same in all variants, within ±2 instructions and +0 to +4 64-bit ops. Example, sm80 BLOCK=128 causal: main 1801, fix 1802.
- **Whole kernel**, committed fix vs main: +0 to +13% instructions outside the loop, all prologue/epilogue, run once per program. The first draft was +12 to +17%, which is why it was replaced.
  - sm80 BLOCK=128 causal: 3620 vs 3536.
  - sm80 BLOCK=128 non-causal: 3357 vs 3397.
- **Real timing:** section 4 of `kaggle_74130_t4.ipynb` (T4, before vs after). Still to run.

The quant kernels are memory-bound single-pass kernels, where an i64 multiply per row is noise. The notebook times `per_token_quant_int8` too.

## Evidence the fix works

**CPU, no GPU** (`TRITON_INTERPRET=1`, Triton 3.8):
- **Prefill attention** (`repro_prefill_attn.py cpu`):
  - main, second sequence at token 174,000 (offset just under 2**31): OK.
  - main, at token 174,763: segfault (exit 139).
  - Fix, at 174,763 and at 174,755 (a tile that straddles 2**31): control and overflow rows both OK, max err ≈ 1e-3.
- **per_token_quant_int8** (`repro_quant.py int8 cpu`, 262145×8192, ~11 min): with the fix, row 0 and row 262144 both OK (err 0.016 and 0.017). Unfixed main: segfault (exit 139).

**Compiled IR** (`ttir/ttir_check.out`): every `tt.addptr` offset type, main vs fix, for the four quant/activation kernels.
- On main, all offsets are i32.
- With the fix, every row or flat offset is i64. The remaining i32 offsets are the column parts.

This is the check for mxfp8 and relu2: their FP8 conversions need SM89+, and the CPU interpreter has no fp8.

**GPU, real size** (needs a run): the Kaggle notebook. Prefill and int8 should fail on main and pass with the fix on a T4. The mxfp8 and relu2 tests need an L4 (sm89) or H100.

## The tests

Each test puts one row at element offset ≥ 2**31 and checks it against a reference, with row 0 as a control. Memory is the only real cost: only two rows hold data, and there is no O(n²) compute.

| Test | Device memory | Runs in CI on |
|---|---|---|
| `test_context_attention_int64_token_offset` | ~6 GiB | Attention kernels step (L4 / H100) |
| `test_per_token_quant_int8_int64_row_offset` | ~7 GiB | quantization step (L4) |
| `test_mxfp8_triton_quant_int64_row_offset` | ~7 GiB, sm89+ or ROCm | quantization step (L4) |
| `test_relu2_static_fp8_quant_int64_offsets` | ~7 GiB, sm90 | the existing relu2 steps only (sm90 gated like the rest of that file) |

- **Attention test:** puts the second sequence at a start index just past 2**31 // stride. That runs the kernel on 2×16 tokens instead of 175k, so the cost is the 4.3 GB buffer, not attention compute.
- **mxfp8 test:** copies row 0 into the last row and asserts the two outputs are bit-identical. That avoids depending on the torch reference matching Triton bit for bit on CUDA.
- **Skips:** each test skips when free device memory is short, the same pattern as `tests/v1/worker/test_gpu_row_offsets_i64.py` and `tests/v1/sample/test_logprobs.py`.

## Reviewer questions to be ready for

1. **Why not cast every offset to int64?**
   - Cost. Per-element i64 address math on [BLOCK_M, D] tiles roughly triples the 64-bit ops outside the loop (the first-draft numbers above).
   - Only the row term can pass 2**31. Within one tile it's at most BLOCK_M × stride, which is far below 2**31.
2. **Does a single long sequence still overflow, without a second batch entry?**
   - No. `tile_row = start + start_m * BLOCK_M` is int64, and the loop's K/V offset `(start + start_n) * stride` is an int64 scalar.
   - The repro at 174,755 crosses 2**31 inside a tile and passes.
3. **Is the test realistic?** Yes. 174,763 tokens of interleaved QKV with 32×128 heads is one long-context prefill batch on an 80 GB GPU, which is what the issue reports.
4. **Why change the group-quant kernel too?** Same pattern, same file. It runs off CUDA/ROCm only. Happy to drop it.
5. **Did you run it end to end?**
   - Answer with your own Kaggle results: before (crash) and after (pass) for prefill and int8, plus the timing table.
   - For mxfp8 and relu2, say plainly that they were checked by IR inspection and that the tests need SM89+/SM90 hardware.
   - Don't claim a GPU run you didn't do.
6. **AI use:** say what the assistant did (traced the kernels, wrote the CPU repros, drafted the change and tests) and what you did (reviewed every line, ran the Kaggle notebook, answered the review).
