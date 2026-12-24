Paste this as a comment on https://github.com/vllm-project/vllm/issues/77489 (your words, edit freely), then open the PR right after:

---

I have a fix for this: when a tool message has already been routed and a `<|start|>` header is still open at the handoff, `MuseStreamingParserEngine.finish()` now forwards `<|start|>` plus the buffered header as content instead of clearing it, so the tool pass re-parses the whole header. With your two-call turn split at every token, and three calls split into two and three deltas, the calls, content and reasoning now match the single-delta result. Opening the PR now.
