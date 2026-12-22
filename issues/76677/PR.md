<!-- Draft for Madhavan to edit. Before opening:
  1. Run apply-76677.sh in your fork's clone (it adds your sign-off after you confirm).
  2. Run the test commands in README.md yourself and check the numbers below match.
  3. Rewrite the [EDIT] spot in your own words. Delete this comment block.
  4. Fill in the vLLM PR template's checklist (tick "AI assistance was used").
Title: [Bugfix][Tool Parser] Keep whitespace of string arguments in the dots tool parser
-->

### Motivation

Fixes #76677.

`DotsToolParser._parse_xml_invoke()` called `.strip()` on every parameter value, including `string` ones. A code argument such as `"    if x:\n        return 1\n"` reached the client as `"if x:\n        return 1"`, so an edit tool's `old_str` no longer matched the file. Streaming uses the same path, so it was affected too.

### Modifications

- For string-typed parameters (`string`/`str`/`text`, including `["string", "null"]` and unknown parameters, which default to string), remove only the one newline the chat template writes on each side of the value, and keep all other whitespace. Same approach as `_trim_wrapping_newlines` in `vllm/parser/qwen3.py` (#48753).
- Other types (integer, number, boolean, object, array) are still `.strip()`-ed before conversion, so `"\n 3 \n"` still becomes `3`.
- Small refactor: the type normalisation in `_convert_param_value()` moved to `_normalize_param_type()` so both places use it.
- Tests: `test_non_stream_keeps_string_argument_whitespace` and `test_streaming_keeps_string_argument_whitespace` (indented multi-line string plus an integer parameter).

### Result

CPU, vLLM main `8b6c0dc6`:

| | main | this PR |
|---|---|---|
| `pytest tests/tool_parsers/test_dots_tool_parser.py` | 2 failed, 10 passed (the 2 new tests) | 12 passed |

No other test file uses the dots parser.

---

**Behaviour change to note:** a string value written inline with extra spaces, like `<parameter name="q"> chairs </parameter>`, now keeps those spaces. The dots template always writes `\n` + value + `\n`, so normal model output is unaffected; this matches the Qwen3 parser. [EDIT this paragraph into your own words.]

AI assistance: I used Claude to trace the parser and draft the change and tests. I reviewed every changed line, ran the tests above myself, and can answer questions about the change.
