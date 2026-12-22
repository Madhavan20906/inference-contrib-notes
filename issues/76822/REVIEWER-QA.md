# #76822: questions a reviewer may ask, and short answers

**1. Two existing tests asserted the old behaviour. Why change them?**
They used the default test config, which is a JSON-args format, but the behaviour they pin (text "null" means null, null becomes "null" for strings) only makes sense when values arrive as raw text. They now use a `tool_args_json=False` config, so the raw-text behaviour is still tested, and new tests cover the JSON case.

**2. Which parsers change?**
Every format with `tool_args_json=True`: granite, llama3_json, mistral, kimi_k2, ergo, inkling, plamo3. Only `null` / `"null"` handling changes for them.

**3. Why keep `12345` → `"12345"` for a string schema but not `null` → `"null"`?**
`"12345"` is the same value in another type; `"null"` is a different value from `null`. Tools check for missing/None, and the string "null" passes those checks.

**4. Why not make every JSON value stay as decoded?**
That would change much more behaviour (quoted numbers, booleans), which models do write and the coercion fixes. This PR keeps to the reported problem.

**5. What does `integer | null` with `"null"` do now?**
Still `None`: the schema doesn't accept strings, so the text can't mean the string.

**6. Does streaming change?**
The same `_fix_arg_types()` runs for streamed and final arguments, so both get the same values.

**7. Does it match the Rust frontend?**
The issue says the Rust frontend keeps both values with `llama3_json`; this makes the Python engine do the same.

**8. Did you use AI?**
Yes, Claude, to trace the coercion path and draft the change and tests. I reviewed every line and can explain each change.
