# vLLM #74130: int32 offset overflow in four Triton kernels

Order of work: follow the **Fast path** at the top of `HOW-TO-OPEN-PR.md` (Colab notebook, `apply-74130.sh`, open the PR). Read `DESIGN.md` and `REVIEWER-QA.md` before you open it.

| File | What it is |
|---|---|
| `repro_prefill_attn.py`, `repro_quant.py` | reproducers; prefill and int8 run on CPU too (`TRITON_INTERPRET=1`) |
| `bench_74130.py` | timing on normal shapes |
| `ttir/` | int32 vs int64 pointer offsets in Triton IR, main vs fix (no GPU needed) |
| `perf/` | compiled-code comparison of the attention kernel |
| `apply-74130.sh` | puts the patch on a branch of your fork from today's main and adds your sign-off after you confirm |
| `REVIEWER-QA.md` | questions reviewers may ask, with short answers to learn |
| `colab_74130_t4.ipynb` | the GPU notebook for Google Colab (T4); self-contained |
| `tools/make_notebook.py` | rebuilds both notebooks from the files here |
| `cpu-results.md` | what was run on CPU and what came out |
