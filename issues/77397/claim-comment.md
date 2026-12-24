Paste this as a comment on https://github.com/vllm-project/vllm/issues/77397 (your words, edit freely), then open the PR right after:

---

I have a fix for this: when the schema also accepts `string`, `_coerce` skips the `integer`/`number`/`boolean` casts, so `"007"` and `"true"` stay as written in either union order. It keeps decoding JSON objects/arrays (so `test_union_with_container_still_keeps_scalar_text` still passes, which the suggested early `return raw` would break) and still maps `null` to `None` for an Optional string. Opening the PR now.
