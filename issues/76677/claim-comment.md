Paste this as a comment on https://github.com/vllm-project/vllm/issues/76677 (your words, edit freely), then open the PR right after:

---

I have a fix for this: for string-typed parameters, remove only the newline the template puts on each side (like the Qwen3 parser) and keep the rest; other types are still stripped. Tests for streaming and non-streaming. Opening the PR now.
