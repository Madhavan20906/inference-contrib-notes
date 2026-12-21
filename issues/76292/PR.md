<!-- Draft for Madhavan to edit. Before opening:
  1. Run apply-76292.sh in your fork's clone (it adds your sign-off after you confirm).
  2. Run the Colab notebook on a T4 and paste its Result block over the [FILL] line.
  3. Rewrite the [EDIT] spot in your own words. Delete this comment block.
  4. Fill in the vLLM PR template's checklist (tick "AI assistance was used").
Title: [Bugfix][Attention] Honour the stride of `out` in compute_token_to_req_indices
-->

### Motivation

Fixes #76292.

`_token_request_mapping_kernel` stores at `output + token`, so a strided 1-D `out` view (for example a slice of a workspace) is miswritten: part of the view keeps stale data and the rest of the results land in the parent buffer outside the view. Current engine callers pass contiguous buffers, but the helper is shared by several attention backends and accepts any `out`.

### Modifications

- `_token_request_mapping_kernel` takes `output_stride` and stores at `output + token * output_stride`.
- `compute_token_to_req_indices` passes `out.stride(0)`. Contiguous callers pass 1 and compile to the same store as before (the stride is left specializable).
- New `tests/v1/attention/test_token_to_req_indices.py`: strided views (step 1, 2, 3) of a sentinel-filled parent over three batch layouts. Checks the mapping, the returned tensor, and that nothing outside the view is written.

### Result

[FILL: paste the Result block from the notebook's last cell, replacing this line and the heading above]

---

**Why stride-aware rather than an assert?** One multiply makes the helper correct for any 1-D view instead of turning the silent bug into a crash. Happy to switch to `assert out.stride(0) == 1` if preferred. [EDIT this paragraph into your own words.]

AI assistance: I used Claude to trace the callers and draft the change and test. I reviewed every changed line, ran the tests above myself, and can answer questions about the change.
