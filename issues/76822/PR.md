<!-- Draft for Madhavan to edit. Before opening:
  1. Apply the patch with your sign-off (README.md has Windows cmd steps).
  2. Run the test commands in README.md / cpu-results.md yourself if you can, and update the Result section.
  3. Rewrite the [EDIT] spot in your own words. Delete this comment block.
  4. Fill in the vLLM PR template's checklist (tick "AI assistance was used").
Title: [Bugfix][Tool Parser] Keep null and "null" as written in JSON tool arguments
-->

### Motivation

Fixes #76822.

For formats whose tool arguments are JSON (`tool_args_json=True`: granite, llama3_json, mistral, kimi_k2, ergo, inkling, plamo3), `ParserEngine._fix_arg_types()` runs each decoded value through `coerce_to_schema_type()`, which is meant for raw-text values. As a result:

| schema | model wrote | client got |
|---|---|---|
| `{"type": "string"}` | `null` | `"null"` |
| `str \| None` | `"null"` | `null` |

The first case gives a tool the string "null" for a parameter the model set to null, which passes `None` checks and schema validation. The Rust frontend keeps both values (per the issue).

### Modifications

- `_coerce_dict()` / `_coerce_value()` take `json_typed` (default `False`), and `_fix_arg_types()` passes `parser_engine_config.tool_args_json`. When set, a decoded `None` is left alone, and a string is not turned into `None` if the schema accepts strings. Nested objects and arrays pass the flag down.
- New `schema_accepts_string()` in `vllm/tool_parsers/utils.py`, using the same type aliases as `coerce_to_schema_type()`.
- Unchanged: other JSON coercions (`"42"` → `42`, `12345` → `"12345"`), `"null"` → `None` when the schema has no string type, and all raw-text (`tool_args_json=False`) formats.
- Tests in `tests/parser/engine/test_parser_engine.py`: null and `"null"` for string and `str | None` schemas, plus nested object/array. `test_string_param_reverted_from_null` and the `string_to_null_union` case pinned the old behaviour using the default (JSON) test config; they now use a raw-text config, where that behaviour is kept.

### Result

Run on CPU, vLLM main `be8896db`:

| | main | this PR |
|---|---|---|
| `pytest tests/parser/engine/test_parser_engine.py -k TestFixArgTypes` | 3 failed, 21 passed (the new cases) | 24 passed |
| `pytest tests/parser tests/tool_parsers --ignore=tests/parser/cohere` | 34 failed, 2842 passed, 843 errors | 31 failed, 2845 passed, 843 errors |

No test fails only with this PR. The shared failures/errors need Hugging Face tokenizers, which weren't reachable in the test environment.

---

**Why keep `12345` → `"12345"` but not `null` → `"null"`?** `"12345"` is the same value in another type, while `"null"` is a different value from `null`. [EDIT this paragraph into your own words.]

AI assistance: I used Claude to trace the coercion path and draft the change and tests. I reviewed every changed line and can answer questions about the change; the tests above were run on CPU.
