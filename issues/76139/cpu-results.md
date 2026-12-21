# CPU test runs (Dec 21, 2026)

Machine: cloud CPU container, no GPU. vLLM source at main `e47275f2`, Python 3.13, run from
the source tree. The patch also applies cleanly to main `c87c644b` (checked with `git apply --check`).

## New regression tests

| | main | with fix |
|---|---|---|
| `test_failed_store_submit_releases_job_and_pin` | FAILED: `assert not self.manager._jobs` (job 0 left behind) | passed |
| `test_failed_request_level_cascade_submit_releases_job_and_pin` | FAILED: `assert not self.manager._jobs` (job 2 left behind) | passed |

## Existing tests

`pytest tests/v1/kv_offload/tiering tests/v1/kv_connector/unit/test_offloading_connector.py`
(1108 tests, both runs at the same time):

| | main | with fix |
|---|---|---|
| Summary | 12 failed, 1072 passed, 25 skipped | 10 failed, 1074 passed, 25 skipped |

- The 2 extra failures on main are the 2 new tests.
- 8 tests in `test_offloading_connector.py` fail on both. They start an engine and fail the same way on unpatched main in this container.
- `test_p2p_lifecycle_e2e.py`: in the parallel run, `test_inference_reuses_a_finished_kv_request_id` failed only in the fixed run. Run on its own 3 times each, it and `test_inference_uses_completion_buffered_after_disconnect` fail 3 of 3 times on main and 3 of 3 with the fix. So it fails on main in this container too, and no test fails only with the fix.
- `test_tiering_offloading.py` alone on main: 161 passed (before the 2 new tests).
