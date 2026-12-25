Paste this as a comment on https://github.com/vllm-project/vllm/issues/77872 (your words, edit freely), then open the PR right after:

---

I have a fix along the lines you suggested: `EngineCore.add_lora` raises a clear error while `"weights"` is in `model_executor.sleeping_tags`, so the adapter is never written into released memory and `wake_up` keeps working. Level-0 sleeps and a partial wake that restores the weights still allow loading. CPU unit tests cover asleep, partly awake and awake. Opening the PR now.
