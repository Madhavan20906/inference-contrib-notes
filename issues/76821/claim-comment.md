Paste this as a comment on https://github.com/vllm-project/vllm/issues/76821 (your words, edit freely), then open the PR right after:

---

I have a fix for this: `gemma4_key` now also stops at `}` and `,`, so an empty object no longer swallows the next argument's text as a key. Tests for `{}` before another argument, inside a list, and nested. Opening the PR now.
