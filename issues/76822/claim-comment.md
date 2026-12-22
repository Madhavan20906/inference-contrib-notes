Paste this as a comment on https://github.com/vllm-project/vllm/issues/76822 (your words, edit freely), then open the PR right after:

---

I have a fix for this: for formats whose arguments are JSON (`tool_args_json=True`), `_fix_arg_types` leaves a decoded `null` alone and doesn't turn a decoded `"null"` into null when the schema accepts strings; raw-text formats keep today's behaviour. Tests included. Opening the PR now.
