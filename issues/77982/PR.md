<!-- Draft for Madhavan to edit. Before opening:
  1. Apply the patch with your sign-off (README.md has Windows cmd steps).
  2. If you can, run the pytest command below yourself.
  3. Rewrite the [EDIT] spot in your own words. Delete this comment block.
  4. Fill in the vLLM PR template's checklist (tick "AI assistance was used").
Title: [Bugfix][Tool Parser] Read hunyuan_a13b tool calls past a closing tag inside a string
-->

### Motivation

Fixes #77982.

The non-streaming `hunyuan_a13b` tool parser found the block with `<tool_calls>([\s\S]*?)</tool_calls>`, which ends at the first `</tool_calls>`, also inside a JSON string. The cut text isn't valid JSON, `json.loads` fails, and the whole tool call comes back as `content`. Streaming the same output was fine.

### Modifications

- `preprocess_model_output` reads the JSON value right after `<tool_calls>` with `json.JSONDecoder().raw_decode`, which stops where the value ends, then requires `</tool_calls>` (after optional whitespace). The unused `answer_tool_calls_pattern` is removed.
- Unchanged: blocks inside `<think>` are skipped and the next block is tried; a block that isn't JSON or has no closing tag is returned as content.
- Tests: a string argument containing `</tool_calls>`, the same with content and whitespace around the array, a `<think>` block followed by a real one, and a block with no closing tag.

### Result

Run on CPU, vLLM main `89353a37`:

| | main | this PR |
|---|---|---|
| `pytest tests/tool_parsers/test_hunyuan_a13b_tool_parser.py` | 3 failed (new tests), 11 passed, 1 xfailed | 14 passed, 1 xfailed |

---

**Why require the closing tag?** The old pattern only matched a closed block, so keeping that requirement leaves truncated output handled exactly as before. [EDIT this paragraph into your own words.]

AI assistance: I used Claude to trace the code and draft the change and tests. I reviewed every changed line and can answer questions about the change; the tests above were run on CPU.
