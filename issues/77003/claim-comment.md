Paste this as a comment on https://github.com/vllm-project/vllm/issues/77003 (your words, edit freely), then open the PR right after:

---

I have a fix for this: the hermes parser gets a `finish_streaming()` that sends the text it held back as a possible `<tool_call>` start, and `DelegatingParser` now calls a tool parser's `finish_streaming()` at stream end even when it isn't engine-based. Tests cover a lone `<`, `while i <`, and a held-back `<tool_` with no tool call. Opening the PR now.
