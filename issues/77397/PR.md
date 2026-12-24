<!-- Draft for Madhavan to edit. Before opening:
  1. Apply the patch with your sign-off (README.md has Windows cmd steps).
  2. If you can, run the pytest command below yourself.
  3. Rewrite the [EDIT] spot in your own words. Delete this comment block.
  4. Fill in the vLLM PR template's checklist (tick "AI assistance was used").
Title: [Bugfix][Parser] Keep string tool arguments as text when the schema also accepts a string
-->

### Motivation

Fixes #77397.

`_coerce` in `vllm/parser/chat_parsing/response_parser.py` tries every non-string type in a union schema and returns the first cast that works. So a parameter declared as `["string", "integer"]` turns `"007"` into `7`, and `{"anyOf": [{"type": "string"}, {"type": "boolean"}]}` turns `"true"` into `True`. The text was already a valid value for the schema; the cast changes its JSON type and drops the leading zeros.

### Modifications

- When the schema accepts `string`, `_coerce` skips the `integer`, `number` and `boolean` casts, in either union order.
- JSON objects and arrays are still decoded, so the existing `test_union_with_container_still_keeps_scalar_text` keeps passing. The early `return raw` suggested in the issue would fail it, because `["string", "object"]` with a `{"a": 1}` body would stay text.
- A `null` literal still becomes `None` for an Optional string (`{"type": "string", "nullable": true}` gives `("string", "null")`), as before.
- Tests: `_coerce` keeps scalar text for string unions in both orders and still casts without `string`; Optional strings keep `null` as `None`; `parse_response(..., tools=...)` keeps `"7"` and `"true"` for string-or-integer and string-or-boolean parameters.

### Result

Run on CPU, vLLM main `9d797df7`:

| | main | this PR |
|---|---|---|
| `pytest tests/parser/test_chat_parsing.py tests/parser/test_beam_parser.py` | 2 failed (the new tests), 162 passed | 164 passed |

---

**Why not keep union order instead?** JSON Schema unions are unordered, and the existing container test already expects `["string", "object"]` to decode an object body, so "skip the lossy scalar casts when a string is accepted" fits the current behaviour better than "stop at `string`". [EDIT this paragraph into your own words.]

AI assistance: I used Claude to trace the code and draft the change and tests. I reviewed every changed line and can answer questions about the change; the tests above were run on CPU.
