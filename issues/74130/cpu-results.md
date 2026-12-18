# CPU results (no GPU), 2026-12-14

Machine: 4 CPUs, 15 GB RAM, Triton 3.8.0, torch 2.14.0, `TRITON_INTERPRET=1`. vLLM base `bded28aa`.

| Run | Result |
|---|---|
| prefill attention, main, sequence at token 174,000 (just under 2**31) | control OK, overflow-side sequence OK |
| prefill attention, main, sequence at token 174,763 | segfault (exit 139) |
| prefill attention, fix, at 174,763 | control 0.001065 OK, overflow 0.001089 OK |
| prefill attention, fix, at 174,755 (tile straddles 2**31) | both OK |
| per_token_quant_int8, fix, 262145×8192 | row 0 err 0.0161 OK, row 262144 err 0.0171 OK (11 min) |
| per_token_quant_int8, main, 262145×8192 | segfault (exit 139) after 11.6 min |
| mxfp8, relu2 | not runnable on CPU (fp8); see `ttir/ttir_check.out` |

## Recheck, 2026-12-15
vLLM main `243ad344` (Dec 15): none of the eight files the patch touches changed since `bded28aa`. `fix-74130.patch` applies cleanly, ruff check and format pass, and the prefill-attention CPU repro at token 174,763 still passes with the fix (control 0.001065, overflow 0.001089). The int8 kernel file is unchanged, so the Dec 14 int8 result still holds.

## Recheck, 2026-12-16
vLLM main `2dfbac46`: the patch still applies cleanly and none of its files changed. New: PR #74813 (opened Dec 16 03:33 UTC by another contributor) also says "Fixes #74130". It changes the same four kernels with `.to(tl.int64)` only, including the start-index widening in prefill attention, and adds no tests.

## Recheck, Dec 17

- `fix-74130.patch` applies cleanly (`git apply --check`) on vLLM main `fac6a0e2`.
- #74130: open, 1 comment (yours), no assignee.
- PR #74813 (other contributor): still open, not draft, labels bug + quantization, no reviews, no `ready` label, last activity Dec 16. GitHub search shows its only comment comes from the github-actions bot; its author has not commented.

## Recheck, Dec 18

- Patch applies cleanly on vLLM main `3555160a`; none of the patched source files changed since Dec 16.
- Read PR #74813's diff (fetched `pull/74813/head`): 4 lines in 4 files. int8 `row_id`, mxfp8 `offs_m` and relu2 `offsets` match ours character for character. Attention widens the start index (our rejected first draft, `perf/tpa_fix.py`). No change to `_per_token_group_quant_int8`. No tests.

## Dec 18, later
- Patch applies on main `3555160a`. `apply-74130.sh` tested on a local copy of that main: branch made, patch applied, `[Bugfix]` title kept, sign-off added only after "I certify", ruff check and format pass.
- Notebook rebuilt by `tools/make_notebook.py`: installs today's main (falls back to `bded28aa`), stops with NEXT STEP messages on setup problems, and prints a Result block for PR.md. Its formatting code was tested here with sample numbers; the notebook itself hasn't run on a GPU yet.

## Colab T4 run, Dec 18 (his run, vLLM main 9d96fcd5)
- Repros: attention and int8 both illegal memory access on main, OK with the fix. New tests: 2 passed, 2 skipped (FP8). Timing within ±1% except a 0.006 ms case.
- Existing tests with the fix: 38 failed, 148 passed. Not yet compared with main. `tools/compare_existing_tests_cell.py` runs them on both in the same session.
- Compiling the attention kernel for sm75 here: fp16, bf16 and fp32 all compile; sm75 has no MMA path in Triton (FMA fallback), 16-bit tiles use 64 KB shared memory. The patch doesn't change math, so failures caused by it would be a surprise; the comparison will settle it.
- Notebooks now run the existing tests before and after and only stop on failures that happen with the fix alone.
