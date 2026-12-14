# vLLM #74130: int32 offset overflow in four Triton kernels

Order of work:
1. Post `claim-comment.md` on the issue, if nobody has claimed it.
2. Read `DESIGN.md`, then the patch: `fix-74130.patch` (base `bded28aa`, one commit, no sign-off yet).
3. Run `kaggle_74130_t4.ipynb` on Kaggle (GPU T4, internet on). It shows the crash before, the pass after, the new tests and the timing.
4. On your fork: `git checkout -b fix-74130-int64-offsets bded28aa && git am --signoff fix-74130.patch`, rebase on the latest main, then run `pre-commit run --files <changed files>`.
5. Fill in the [FILL] lines in `PR.md` with your own results and open the PR.

| File | What it is |
|---|---|
| `repro_prefill_attn.py`, `repro_quant.py` | reproducers; prefill and int8 run on CPU too (`TRITON_INTERPRET=1`) |
| `bench_74130.py` | timing on normal shapes |
| `ttir/` | int32 vs int64 pointer offsets in Triton IR, main vs fix (no GPU needed) |
| `perf/` | compiled-code comparison of the attention kernel |
| `cpu-results.md` | what was run on CPU and what came out |
