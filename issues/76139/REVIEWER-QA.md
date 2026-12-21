# #76139: questions a reviewer may ask, and short answers

**1. What exactly leaks today?**
`_claim()` pins the CPU chunks (`prepare_read`) and registers a job before `submit_store()` is called. If `submit_store()` raises, the job stays in `_jobs` forever, the pin is never released, the active-job metric stays up, and in `complete_store()` the request's `pending_primary_stores` is never decremented. The next `reset_cache()` then fails on `assert not self._jobs`.

**2. Why copy the `submit_load()` approach?**
It's the same file and the same kind of job, and that rollback was reviewed and merged recently. Reusing it keeps one contract for both directions: if a tier raises, it owns nothing, and the manager undoes its own bookkeeping.

**3. Why re-raise instead of logging and skipping the tier?**
`submit_load()` re-raises, so I kept the same behaviour and only made the cleanup correct. If you'd rather treat a failed cascade store as best-effort (log, count it, carry on with the other tiers), I can change it; it's a small edit in `_submit_store()`.

**4. Why `complete_read()` and not `complete_write()`?**
A store job reads from the CPU tier, so the pin it holds is a read pin from `prepare_read()`. The load path calls `complete_write(..., False)` because a promotion writes into the CPU tier.

**5. Why `try/finally` in `complete_store()`?**
By the time `complete_store()` runs, the GPU→CPU copy has finished. Counting it as done (`pending_primary_stores -= 1`) and trying to finalize the request is correct whether or not the cascade to a secondary tier worked. Without it the request is never finalized.

**6. What if a tier raises after it already started the transfer?**
Then it broke the contract this PR documents in the `submit_store()` docstring: a tier that raises must not keep the job or read the pinned slots. Same rule as `submit_load()`.

**7. Does it change anything when `submit_store()` succeeds?**
No. Same calls in the same order; the helper only adds a `try/except` around the call.

**8. How does this relate to #62650 and RFC #74139?**
#62650 stops the OBJ tier itself from raising on NIXL submission errors. That's tier-side; this PR covers any tier that does raise (fs, p2p, custom). RFC #74139 proposes a full lifecycle contract; this PR adds the store-side sentence that matches the existing load-side one.

**9. How did you test it?**
Two CPU tests that make the example tier's `submit_store` raise, one per call site. Both fail on main at `assert not self.manager._jobs` and pass with the fix. I also ran all of `tests/v1/kv_offload` on main and with the fix (results in the PR description).

**10. Did you use AI?**
Yes, Claude, to trace the code paths and draft the change and tests. I reviewed every line, ran the tests myself, and can explain each change.
