Paste this as a comment on https://github.com/vllm-project/vllm/issues/77982 (your words, edit freely), then open the PR right after:

---

I have a fix as you suggested: `preprocess_model_output` reads the JSON array after `<tool_calls>` with `raw_decode` and then requires `</tool_calls>`, so a closing tag inside a string argument no longer cuts the block. Blocks inside `<think>` are still skipped, and a block with no closing tag is still plain content. Opening the PR now.
