# CPU test runs (Dec 22, 2026)

vLLM main `be8896db`, Python 3.13, run from the source tree, no GPU. Hugging Face downloads are
blocked in this container, so tests that need a real tokenizer error out on both runs.

## TestFixArgTypes (`tests/parser/engine/test_parser_engine.py -k TestFixArgTypes`)

| | main (with the new tests) | with fix |
|---|---|---|
| Summary | 3 failed, 21 passed | 24 passed |

The 3 failures on main are the new cases: `null` for a string schema, `"null"` for `str | None`,
and the nested object/array case.

## `pytest tests/parser tests/tool_parsers --ignore=tests/parser/cohere`

(cohere needs the `cohere_melody` package, not installed.)

| | main | with fix |
|---|---|---|
| Summary | 34 failed, 2842 passed, 843 errors | 31 failed, 2845 passed, 843 errors |

- The 3 extra failures on main are the new tests. No test fails or errors only with the fix.
- The 843 errors and the other 31 failures are the same on both runs: tests that fetch a
  tokenizer from Hugging Face (blocked here), mostly Mistral and Ergo.
- Not exercised here: `tests/tool_parsers/test_granite_tool_parser.py` and
  `test_kimi_k2_tool_parser.py` (need tokenizers). Worth running in Colab before opening:
  `python -m pytest -q tests/tool_parsers/test_granite_tool_parser.py tests/tool_parsers/test_kimi_k2_tool_parser.py tests/parser/mistral`
