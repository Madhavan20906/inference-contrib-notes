Paste this as a comment on https://github.com/vllm-project/vllm/issues/76899 (your words, edit freely), then open the PR right after:

---

I have a fix for this: the Rust renderer now passes `tools` and `documents` as `none` when the request has neither (a template kwarg or the request still wins), like Transformers does, so `tools is none` works. It also makes `none is iterable` false as in Jinja2, so the Hermes-style `tools is iterable and tools | length > 0` guard keeps working. Opening the PR now.
