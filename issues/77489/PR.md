<!-- Draft for Madhavan to edit. Before opening:
  1. Apply the patch with your sign-off (README.md has Windows cmd steps).
  2. If you can, run the pytest command below yourself.
  3. Rewrite the [EDIT] spot in your own words. Delete this comment block.
  4. Fill in the vLLM PR template's checklist (tick "AI assistance was used").
Title: [Bugfix][Parser] Keep the muse tool call whose header the handoff delta ends inside
-->

### Motivation

Fixes #77489.

At the reasoning-to-tool handoff, `DelegatingParser.parse_delta` seeds the tool pass with the reasoning pass's `content` for that delta plus `finish_streaming()`. If the delta also reaches into a later message header and ends there (`...<|eom|><|start|>assistant to=get_wea`), the reasoning engine has consumed `<|start|>` and holds the rest in its header buffer, and `MuseStreamingParserEngine.finish()` clears that buffer. The tool pass then gets the rest of the header (`ther<|message|>...`) without its recipient and drops the call. When the delta ends right after `<|start|>`, `assistant ` also leaks into `content`.

### Modifications

- `MuseStreamingParserEngine` remembers whether a tool header has been routed and whether the last terminal was `<|start|>`. In that case `finish()` forwards `<|start|>` plus the buffered header as content, so the tool pass re-parses the whole header.
- A header left open at the end of a stream with no tool message before it is still dropped, as before (no new content leak; covered by a test).
- Tests in `tests/parser/engine/test_muse.py`: two calls, reasoning then two calls, and a call then a `to=user` answer, each streamed as two deltas cut after every token, must match the single-delta result (and the tool calls must match non-streaming); plus the cut-short-header case.

### Result

Run on CPU, vLLM main `34925c2e`, using the mock tokenizer from the existing muse tests (no download):

| | main | this PR |
|---|---|---|
| `pytest tests/parser/engine/test_muse.py` | 3 failed (the new split tests), 41 passed | 44 passed |
| Extra check, not in the PR: reasoning + three calls, every 2-delta split and a grid of 3-delta splits (4482 variants) | 387 wrong | 0 wrong |

---

**Not in this PR:** the issue's "related observation" that a `to=commentary` / `to=user` message after a tool call is missing from buffered (non-streaming) `content` reproduces here too, but it's a separate code path, so I kept it out. The new test compares content against the single-delta streamed result for that reason. `tests/parser/engine/test_replay.py` and `test_delegating_replay.py` fail to collect on main right now (missing trace builders for two other parsers), so they weren't run. [EDIT this paragraph into your own words.]

AI assistance: I used Claude to trace the code and draft the change and tests. I reviewed every changed line and can answer questions about the change; the tests above were run on CPU.
