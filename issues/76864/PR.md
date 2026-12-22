<!-- Draft for Madhavan to edit. Before opening:
  1. Apply the patch with your sign-off (README.md has Windows cmd steps).
  2. If you can, run the pytest command below yourself.
  3. Rewrite the [EDIT] spot in your own words. Delete this comment block.
  4. Fill in the vLLM PR template's checklist (tick "AI assistance was used").
Title: [Bugfix][Frontend] Return 503 from /health on engine death for apps without init_app_state
-->

### Motivation

Fixes #76864.

For an app built without `init_app_state`, `serve_http` resolves the keep-alive setting itself (env-only fallback) and passes it to the watchdog, but never stores it. The `/health` handler reads `app.state.keep_alive_on_engine_death`, so on `EngineDeadError` it raises `AttributeError` and the client gets 500 instead of 503. The `EngineDeadError` exception handler reads the same attribute.

### Modifications

- `serve_http` stores the value it resolves on `app.state.keep_alive_on_engine_death` when the app didn't set it. Apps that ran `init_app_state` are unchanged.
- Test: a FastAPI app with only `engine_client` and the health router, served by `serve_http`, gets 503 from `/health` on `EngineDeadError`, and `app.state` holds the env value (`VLLM_KEEP_ALIVE_ON_ENGINE_DEATH=1` and `0`).

### Result

Run on CPU, vLLM main `af29fcd7`:

| | main | this PR |
|---|---|---|
| `pytest tests/entrypoints/unit_tests/launchers/test_terminate_if_errored.py` | 2 failed (the new test: `500 == 503`), 5 passed | 7 passed |
| `pytest tests/entrypoints/unit_tests/launchers tests/entrypoints/unit_tests/serve` | 160 failed, 430 passed | 158 failed, 432 passed: the same failures minus the new test; the rest need Hugging Face downloads or GPU and fail on main too |

---

**Why fix it in `serve_http` and not with `getattr` in the handlers?** `serve_http` already resolves the value for the watchdog, so storing it keeps one source of truth, and it covers both readers (`/health` and the engine error handler) at once. [EDIT this paragraph into your own words.]

AI assistance: I used Claude to trace the code and draft the change and test. I reviewed every changed line and can answer questions about the change; the tests above were run on CPU.
