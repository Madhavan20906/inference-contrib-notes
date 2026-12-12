# Contribution policies (read from each repo on 2026-12-12)

## vLLM
Sources: `AGENTS.md`, `docs/contributing/README.md`, `docs/contributing/agent-workflow.md`, `tests/AGENTS.md`, `.github/PULL_REQUEST_TEMPLATE.md`.

- "Pure agent PRs are not allowed." The human submitter must understand and defend the change end to end, review every changed line, and run the relevant tests. Breaches (duplicates, busywork, pure agent PRs) can lead to an automatic ban.
- Disclose AI use in the PR body and add `Co-authored-by:` trailers for the assistant.
- DCO: every commit needs `Signed-off-by:` (`git commit -s`). That line is your certification, so only you add it.
- PR body must explain why it is not a duplicate, list the test commands with the exact pytest summary line, and include model eval results if outputs change.
- Bug fixes need a test that fails before the fix. Tests use real objects, no MagicMock, no flaky or skipped tests, and must be picked up by CI (`.buildkite/test_areas/*.yaml`).
- Title format: `[Bugfix][Scheduler] ...` style bracket tags.
- Steady-state scheduler path must not add CPU-GPU syncs.

## SGLang
Sources: `.github/pull_request_template.md`, `docs` contributing guide, `test/` layout.

- No explicit AI policy file found.
- Template: Motivation, Modifications, Accuracy Tests, Speed Tests, Checklist.
- Title format: `[Type] scope: title`.
- Unit tests go in `test/registered/unit/...` mirroring `python/sglang/srt`, use `CustomTestCase`, register with `register_*_ci`, and have a `__main__` block.
- CI only runs after a maintainer comments `/approve-ci` or `/tag-and-rerun-ci`, so first PRs wait on a maintainer.

## llama.cpp
Sources: `CONTRIBUTING.md`, `AGENTS.md`.

- AI-generated code is allowed, but "the user is 100% responsible for every line".
- Commit trailer is `Assisted-by: <assistant>`, not `Co-authored-by:`. Public text ends with a footer naming the assistant. The PR template has an "AI usage disclosure" field.
- New contributors: at most 1 open PR at a time, no trivial fixes. Bug fixes need a reproducible issue and usually a regression test.
- Batch submissions are treated as spam and can lead to a ban.
- Duplicate check is mandatory: if an open PR covers it, or someone in the issue said they are on it, do not start.
- Large or new-pattern changes should be discussed in an issue first.

## What this means for Project 4
All three projects expect the person who opens the PR to have designed and understood the change. A PR set that was written end to end by an assistant and then submitted is exactly what vLLM bans and llama.cpp calls spam. The safe pattern is: you pick the issue, you reproduce it, you design the fix (assistant helps with reading code, reviewing and testing), you can answer reviewer questions without help.
