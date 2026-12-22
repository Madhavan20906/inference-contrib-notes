<!-- Draft for Madhavan to edit. Before opening:
  1. Apply the patch with your sign-off (README.md has Windows cmd steps).
  2. If you can, run the cargo test command below yourself.
  3. Rewrite the [EDIT] spot in your own words. Delete this comment block.
  4. Fill in the vLLM PR template's checklist (tick "AI assistance was used").
Title: [Bugfix][Rust Frontend] Pass absent tools and documents to HF chat templates as none
-->

### Motivation

Fixes #76899.

Transformers always passes `tools` and `documents` to a chat template, as `None` when the request has neither. The Rust HF renderer serializes `TemplateContext` with `skip_serializing_none`, so they were undefined instead. `tools is none` is then false, and OLMo 3 Instruct's template (`{%- if tools is none -%}`) gives a request without tools the function-calling system prompt with `<functions>null</functions>`. The request still returns 200, so it's easy to miss.

### Modifications

- `render` (`rust/src/chat/src/renderer/hf/template.rs`) merges `tools` and `documents` as `none` under the context. A template kwarg or the request's own value still wins, so `chat_template_request_fields_override_template_kwargs` keeps passing.
- A Jinja2-style `iterable` test: `none is iterable` is false, as in Jinja2. MiniJinja iterates `none` as empty, so without this the Hermes guard `tools is iterable and tools | length > 0` (#68407) would reach `length` on `none` and fail.
- Tests: absent `tools`/`documents` are `none` (OLMo 3's check); kwargs and request values still win; `none`, undefined, string, list, map and int against `is iterable`.

### Result

Run on CPU, vLLM main `de6c57b3` (Rust 1.95):

| | main | this PR |
|---|---|---|
| `cargo test -p vllm-chat --lib renderer::hf` (in `rust/`) | 2 failed (the new tests), 108 passed | 110 passed |
| `cargo test -p vllm-chat --no-fail-fast` | same 30 failures as this PR | 30 failures, all also on main: they download tokenizers from Hugging Face, which was blocked where these ran |
| `cargo clippy -p vllm-chat --all-targets -- -D warnings`, `cargo fmt --check` | | clean |

---

**Why also change `is iterable`?** Passing `none` alone would break the Hermes tool template that #68407 fixed, because MiniJinja treats `none` as iterable and Jinja2 doesn't. [EDIT this paragraph into your own words.]

AI assistance: I used Claude to trace the renderer and draft the change and tests. I reviewed every changed line and can answer questions about the change; the tests above were run on CPU.
