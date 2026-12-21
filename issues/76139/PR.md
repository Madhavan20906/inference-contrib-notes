<!-- Draft for Madhavan to edit. Before opening:
  1. Run apply-76139.sh in your fork's clone (it adds your sign-off after you confirm).
  2. Run the Colab notebook and paste its Result block over the [FILL] line.
  3. Rewrite the [EDIT] spot in your own words. Delete this comment block.
  4. Fill in the vLLM PR template's checklist (tick "AI assistance was used").
Title: [Bugfix][KV Offload] Roll back a store job when a secondary tier's submit_store() raises
-->

### Motivation

Fixes #76139.

`TieringOffloadingManager` pins the CPU chunks and registers a store job in `_claim()`, then calls `tier.submit_store(job)` with no rollback. If a secondary tier raises there (for example an `OSError` from the filesystem tier), the job stays in `_jobs`, the CPU chunks stay pinned for good, the active-job metric stays up, and `complete_store()` never finalizes the request. The next `reset_cache()` fails on `assert not self._jobs`.

`submit_load()` in the same file already rolls back on a raise. This PR does the same for the two store paths.

### Modifications

- `TieringOffloadingManager._submit_store()`: new helper used by `complete_store()` and `_cascade_existing_chunks_to_request_level_tiers()`. If `submit_store()` raises, it pops the job, releases the CPU read pin with `primary_tier.complete_read()`, unregisters the job metric, and re-raises (same as the load path).
- `complete_store()`: the cascade loop is wrapped in `try/finally`, so the finished GPU→CPU store is still counted (`pending_primary_stores -= 1`) and the request can still finalize.
- `SecondaryTierManager.submit_store()` docstring: states that a tier that raises must not keep the job or read the pinned slots, matching `submit_load()`.
- Two CPU regression tests in `tests/v1/kv_offload/tiering/test_tiering_offloading.py`, one per call site. Each makes the example tier's `submit_store` raise and checks that the error still reaches the caller, no job is left, the chunks are evictable again, and `reset_cache()` works.

No behaviour change when `submit_store()` succeeds.

### Result

[FILL: paste the Result block from the notebook's last cell, replacing this line and the heading above]

---

### Details

- **Why re-raise rather than log and skip the tier?** To match `submit_load()` and keep a failing tier visible. If maintainers prefer best-effort cascade stores, it's a small change in `_submit_store()`.
- **Related:** #62650 stops the OBJ tier from raising on NIXL submission errors (tier-side). This PR covers any tier that raises. [EDIT this paragraph into your own words.]

AI assistance: I used Claude to trace the code paths and draft the change and tests. I reviewed every changed line, ran the tests above myself, and can answer questions about the change.
