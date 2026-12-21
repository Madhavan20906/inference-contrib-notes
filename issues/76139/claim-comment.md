Paste this as a comment on https://github.com/vllm-project/vllm/issues/76139 (your words, edit freely):

---

I'd like to work on this. I'll follow the `submit_load()` rollback pattern from the same file: a shared helper that drops the job and releases the primary read pin if `submit_store()` raises, a `try/finally` in `complete_store()` so the finished GPU→CPU store is still counted, the matching note in the `SecondaryTierManager.submit_store()` docstring, and regression tests for both store paths. Will open a PR shortly.
