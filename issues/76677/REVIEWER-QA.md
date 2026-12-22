# #76677: questions a reviewer may ask, and short answers

**1. Why not just stop stripping?**
The dots chat template writes a newline on each side of every value (`<parameter name="x">\n{value}\n</parameter>`). Without removing those, every string would gain a leading and trailing newline.

**2. Why only one newline each side?**
That's exactly what the template adds. Anything more belongs to the value: a code argument's trailing newline is real content.

**3. Why keep stripping non-string types?**
`int("\n3\n")` works but `json.loads` and the boolean check are stricter about stray spaces; stripping before conversion keeps those working exactly as before.

**4. What about a parameter not in the schema?**
It defaults to `string` today, so it gets the newline-only trim too. That's the safe choice for unknown values.

**5. Does streaming change?**
Streaming parses each completed block with the same `_parse_block()` → `_parse_xml_invoke()`, so it gets the same fix. The streaming test sends the text in 7-character chunks.

**6. Is this the same as the Qwen3 fix?**
Same rule (one newline each side), see `_trim_wrapping_newlines` in `vllm/parser/qwen3.py`.

**7. Did you use AI?**
Yes, Claude, to trace the parser and draft the change and tests. I reviewed every line, ran the tests myself, and can explain each change.
