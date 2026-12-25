<!-- Draft for Madhavan to edit. Before opening:
  1. Apply the patch with your sign-off (README.md has Windows cmd steps).
  2. Run colab_77675.ipynb on a T4 and paste its Result block over [FILL: Colab Result block] below.
     If the fixed build still shows WRONG rows, don't open the PR.
  3. Rewrite the [EDIT] spot in your own words. Delete this comment block.
  4. Fill in the vLLM PR template's checklist (tick "AI assistance was used").
Title: [Bugfix][Kernel] Keep the Marlin bias out of the reduction buffer
-->

### Motivation

Fixes #77675.

In `csrc/quantization/marlin/marlin_template.h` (and the same code in `csrc/moe/marlin_moe_wna16/marlin_template.h`), `sh_b` and `sh_red` share the same start, and `sh_bias` was placed after the *smaller* of the two. With 2 pipeline stages (Turing), `sh_b` is the smaller one, so `sh_bias` sat inside `sh_red`. For the last block of a slice the bias is loaded before `global_reduce_fp16` copies the partial output into `sh_red`, so with `use_fp32_reduce=False` the bias read back afterwards can be part of a partial sum. vLLM's own Marlin layers pass `use_fp32_reduce=True`, so this is reached by calling `ops.marlin_gemm` directly, where it defaults to `False`.

### Modifications

- Both kernels: `sh_bias` starts right after `sh_red`, and the shared region is `max(sh_b_size, sh_red_size + sh_bias_size)`. The bias may still share space with `sh_b`, which is idle by the time the bias is loaded; that's what already happens whenever `sh_red` is the smaller buffer, so the 4-stage layouts that were already correct don't move.
- Both `get_kernel_cache_size` functions use the same size, so config selection accounts for it. The 2-stage configs that had the overlap need up to `sh_bias_size` more shared memory (512 B for `thread_n=256`).
- `test_marlin_gemm_with_bias` also runs with `use_fp32_reduce=False`.

### Result

[FILL: Colab Result block]

A CPU-only check of the layout arithmetic (not part of the PR) over the 4 thread configs, 2 and 4 stages, `thread_m_blocks` 1 to 4, 4- and 8-bit weights: on main 12 combinations put `sh_bias` inside `sh_red` (the reduction may not touch all of them); with this PR, none.

---

**Why not keep "after the smaller buffer" and just enlarge it?** The bias has to survive the global reduction, which writes `sh_red`, while `sh_b` is free at that point; so "after `sh_red`" is the one placement that's always safe. [EDIT this paragraph into your own words.]

AI assistance: I used Claude to trace the kernel code and draft the change and test. I reviewed every changed line and can answer questions about the change; I ran the Colab T4 check above myself.
