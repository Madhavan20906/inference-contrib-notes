Paste this as a comment on https://github.com/vllm-project/vllm/issues/76864 (your words, edit freely), then open the PR right after:

---

I have a fix for this: `serve_http` now stores the keep-alive setting it resolves on `app.state` when `init_app_state` didn't set it, so `/health` (and the engine error handler) can read it and return 503. Test added next to the existing `serve_http` regression test. Opening the PR now.
