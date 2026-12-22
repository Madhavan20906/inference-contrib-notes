# #76822: keep `null` and `"null"` as the model wrote them in JSON tool arguments

## The bug

Formats whose tool arguments are JSON (`tool_args_json=True` in their `ParserEngineConfig`:
granite, llama3_json, mistral, kimi_k2, ergo, inkling, plamo3) go through
`ParserEngine._fix_arg_types()`, which corrects each value against the tool schema with
`_coerce_value()` → `coerce_to_schema_type()`. That helper was written for raw-text formats
(the XML ones), where every value arrives as text:

- a decoded `null` is turned back into the text `"null"`, which for a `string` schema is
  returned as the string `"null"`;
- a decoded string `"null"` becomes `None` whenever the schema allows null.

| schema | model wrote | client got |
|---|---|---|
| `{"type": "string"}` | `null` | `"null"` |
| `str \| None` | `"null"` | `null` |

The first row means a tool gets the literal string "null" for an optional parameter the model
set to null. The Rust frontend keeps both values, per the issue.

## The fix

`_coerce_dict()` / `_coerce_value()` take `json_typed` (default `False`, so other callers are
unchanged), and `_fix_arg_types()` passes `self.parser_engine_config.tool_args_json`. When
`json_typed`:

1. a `None` value is left as is;
2. a string that would be coerced to `None` is left as is if the schema accepts strings
   (new helper `schema_accepts_string()` in `vllm/tool_parsers/utils.py`, using the same type
   aliases as `coerce_to_schema_type`). If the schema has no string type (e.g. `integer | null`),
   `"null"` still becomes `None`.

Nested objects and arrays pass `json_typed` down.

Unchanged on purpose: other JSON-typed corrections (e.g. `"42"` → `42` for an integer schema,
`12345` → `"12345"` for a string schema), and everything for raw-text formats
(`tool_args_json=False`), where `"null"` still means null when the schema allows it.

## Tests

`tests/parser/engine/test_parser_engine.py`, `TestFixArgTypes`:

- `test_json_args_keep_null_and_null_string`: {string, str|None} × {null, "null"} with a JSON
  format: value unchanged. Two of the four cases fail on main (the two rows above).
- `test_json_args_keep_nested_null`: null and "null" inside a nested object and an array.
  Fails on main.
- Two existing tests pinned the old behaviour with the default (JSON) test config:
  `test_string_param_reverted_from_null` and the `string_to_null_union` case. They now run with
  a raw-text config (`tool_args_json=False`), where that behaviour is kept, as
  `test_string_param_reverted_from_null_for_raw_args` and
  `test_null_string_to_null_union_for_raw_args`.
