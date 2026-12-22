<!-- Draft for Madhavan to edit. Before opening:
  1. Apply the patch with your sign-off (README.md has Windows cmd steps).
  2. If you can, run the cargo test command below yourself.
  3. Rewrite the [EDIT] spot in your own words. Delete this comment block.
  4. Fill in the vLLM PR template's checklist (tick "AI assistance was used").
Title: [Bugfix][Rust Frontend] Parse an empty object before another Gemma 4 argument
-->

### Motivation

Fixes #76821.

`gemma4_key` in `rust/src/parser/src/unified/gemma4.rs` takes everything up to the next `:`. Right after the `{` of an empty object it reads `},query` as a key, so `filters:{},query:<|"|>cats<|"|>` fails to parse and the whole tool call comes back as content. Inside a list, `items:[{},{a:1}]` parsed to the wrong value `[{"},{a": 1}]`. The Python frontend handles both.

### Modifications

- `gemma4_key` also stops at `}` and `,`. A key can't contain either in this format, and stopping there lets `gemma4_args` see zero pairs and the object close with `}`.
- Tests: an empty object before another argument, empty objects in a list, and nested empty objects (`a:{b:{},c:{}},d:{ }`).

### Result

Run on CPU, vLLM main `be8896db` (Rust 1.95):

| | main | this PR |
|---|---|---|
| `cargo test -p vllm-parser --lib gemma4` (in `rust/`) | 3 failed, 39 passed (the new tests) | 42 passed |
| `cargo test -p vllm-parser --lib` | | 765 passed |

---

**Why `,` too?** Without it, a stray `,` right after `{` (e.g. `{,}`) would also be read into a key. Neither character can appear in a bare key here. [EDIT this paragraph into your own words.]

AI assistance: I used Claude to trace the parser and draft the change and tests. I reviewed every changed line and can answer questions about the change; the tests above were run on CPU.
