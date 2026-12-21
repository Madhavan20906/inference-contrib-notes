# #76139: roll back a store job when `SecondaryTierManager.submit_store()` raises

## The bug

`TieringOffloadingManager` (vllm/v1/kv_offload/tiering/manager.py) sends chunks from the CPU
primary tier to secondary tiers (fs, obj, p2p, custom) in two places:

- `complete_store()`: after a GPU→CPU store finishes, it cascades the new chunks to each
  secondary tier.
- `_cascade_existing_chunks_to_request_level_tiers()`: from `prepare_store()`, a request-level
  tier also gets chunks that were already in the CPU tier.

Both call `_claim()` first. For chunks already in the CPU tier, `_claim()`:
1. pins them with `primary_tier.prepare_read()` (ref count +1, so they can't be evicted), and
2. registers a new store job in `self._jobs` (and in the tiering metrics).

Then they call `tier.submit_store(claim.job)` with no `try/except`. If a tier raises
synchronously (an `OSError` from the filesystem tier, a submission error from a network tier),
nothing undoes steps 1 and 2:

| Left behind | Effect |
|---|---|
| job stays in `self._jobs` | `has_pending_work()` stays True; `reset_cache()` fails on `assert not self._jobs` |
| CPU chunk pin never released | those chunks can never be evicted; usable CPU cache shrinks for good |
| `on_job_unregistered()` never called | the active-cascade-jobs gauge stays high |
| `complete_store()` skips `pending_primary_stores -= 1` and `_maybe_finalize_request()` | the request is never finalized, so the secondary tiers' `on_request_finished()` never runs |

`submit_load()` in the same file already handles this: it pops the job, fails the primary
write, unregisters the metric, and re-raises. `SecondaryTierManager.submit_load()` documents
that contract; `submit_store()` documents nothing.

## The fix (about 40 lines)

1. New helper `TieringOffloadingManager._submit_store(tier, job)`: calls `tier.submit_store(job)`;
   on any exception it pops the job, calls `primary_tier.complete_read(job.keys, job.req_context)`
   to release the pin, calls `_metrics.on_job_unregistered()`, and re-raises. Both store call
   sites use it.
2. `complete_store()`: the cascade loop goes in `try/finally`, so `pending_primary_stores -= 1`
   and `_maybe_finalize_request()` run even when a cascade submit raises. The GPU→CPU store
   has already finished at that point, so counting it is correct.
3. `SecondaryTierManager.submit_store()` docstring: "If this method raises, it must not retain
   the job or read from the pinned primary slots: the framework drops the job and releases the
   pin." This is the store-side twin of the existing `submit_load()` sentence.

### Why re-raise instead of logging and continuing

`submit_load()` re-raises, and the store path does the same so a broken tier stays visible.
The change only guarantees that the manager's own bookkeeping is clean when the exception
leaves. Swallowing the error (log + skip the tier) is a reasonable alternative, but it changes
behaviour, not just cleanup, and it's the maintainers' call. Easy to switch if a reviewer asks.

### What it doesn't change

- No change when `submit_store()` succeeds: same calls, same order.
- If tier 0 raises in `complete_store()`, tiers after it are not tried for that batch
  (same as today, because the exception leaves the loop).
- Tier implementations are untouched. Open PR #62650 makes the OBJ tier stop raising on NIXL
  submission failures; that's tier-side and complementary. This fix covers any tier that does
  raise.

## Tests

Two new tests in `tests/v1/kv_offload/tiering/test_tiering_offloading.py`
(`TestTieringOffloadingManager`), CPU only, using the existing `ExampleSecondaryTierManager`
fixture with `submit_store` monkeypatched to raise `OSError`:

- `test_failed_store_submit_releases_job_and_pin`: the `complete_store()` path.
- `test_failed_request_level_cascade_submit_releases_job_and_pin`: the request-level cascade
  path from `prepare_store()`.

Each checks: the `OSError` still reaches the caller, `_jobs` is empty, the chunks are evictable
again (pin released), `pending_primary_stores` is back to 0 (first test), and `reset_cache()`
succeeds. On main both fail at `assert not self.manager._jobs` (the stuck job).
