<!-- Draft for Madhavan to edit. Before opening:
  1. Apply the patch with your sign-off (README.md has Windows cmd steps).
  2. If you can, run the pytest command below yourself.
  3. Rewrite the [EDIT] spot in your own words. Delete this comment block.
  4. Fill in the vLLM PR template's checklist (tick "AI assistance was used").
Title: [Bugfix][Tool Parser] Send the hermes parser's held-back text when the stream ends
-->

### Motivation

Fixes #77003.

`Hermes2ProToolParser._extract_content` holds back any suffix that could be the start of `<tool_call>`, such as a trailing `<`. That's right mid-stream, but nothing sends the held text when the stream ends: `DelegatingParser._flush_engine_parsers` only calls `finish_streaming()` on engine-based parsers. So a streamed answer ending in `<` loses it, and an answer of just `<` arrives empty with `finish_reason="stop"`. Non-streaming is fine.

### Modifications

- `Hermes2ProToolParser.finish_streaming()` returns the held-back text when no tool call started. It remembers the last `current_text` it saw. `LongcatFlashToolParser` inherits it.
- `DelegatingParser._flush_engine_parsers` also calls the tool parser's `finish_streaming()` when the tool parser isn't engine-based. Tool parsers without the method are skipped, as before; the reasoning parser's rules are unchanged.
- Tests in `tests/parser/test_streaming.py` (they use a mock tokenizer, so no download): `<`, `3 <`, `while i <`, `a <tool` and `<tool_call` with no tool call all stream in full; a stream with a real tool call sends no tag text as content.

### Result

Run on CPU, vLLM main `d64eee6f`:

| | main | this PR |
|---|---|---|
| `pytest tests/parser/test_streaming.py -k "held_back or not_flushed"` | 5 failed (e.g. `'' == '<'`), 1 passed | 6 passed |
| `pytest tests/parser tests/tool_parsers` (without `tests/parser/cohere` and the two replay modules, which fail to collect on main) | 36 failed, 2841 passed | 31 failed, 2846 passed: the same failures minus the new tests; the rest need Hugging Face tokenizer downloads and fail on main too |

---

**Not in this PR:** the `granite4` parser on the Python frontend loses a trailing `<` the same way (the issue mentions it); it has its own streaming code, so that can be a follow-up. #51937 moves hermes to the new parser engine and may also fix this, but it has been open since August. [EDIT this paragraph into your own words.]

AI assistance: I used Claude to trace the code and draft the change and tests. I reviewed every changed line and can answer questions about the change; the tests above were run on CPU.
