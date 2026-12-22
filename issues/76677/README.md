# vLLM #76677: keep whitespace of string arguments in the dots tool parser

Bug: https://github.com/vllm-project/vllm/issues/76677 (tool parser, CPU only, no GPU needed).

Built before claiming, as you asked on Dec 22. Free (no comments, no PR) at 9:46 AM IST Dec 22.

## Your steps, in order (fast: small bugs get PRs within the hour)

1. **Apply with your sign-off** (Git Bash, in your fork clone):
   `cd ~/inference-contrib-notes && git pull && cd ~/vllm && bash ../inference-contrib-notes/issues/76677/apply-76677.sh`
2. **Run the test yourself** (needs a Python env with vLLM's deps; Colab works too):
   `python -m pytest -q tests/tool_parsers/test_dots_tool_parser.py` should print `12 passed`.
   To see it fail without the fix: `git stash` is not needed; run `git show HEAD -- vllm | git apply -R`, run the test (2 failed), then `git checkout -- vllm`.
3. **Read it:** `git show HEAD`, then `REVIEWER-QA.md`.
4. **Push and open:** `git push -u origin fix-76677-dots-strip`, open the compare link the script prints, paste `PR.md`, rewrite the `[EDIT]` line, tick "AI assistance was used".
5. **Claim:** post `claim-comment.md` on the issue right after opening (or before, if you're quick).

| File | What it is |
|---|---|
| `fix-76677.patch` | The commit (fix + 2 tests). Author you, Co-Authored-By trailer, no sign-off. Base in `BASE`. |
| `apply-76677.sh` | Branch from upstream main, apply, your sign-off after "I certify", ruff. |
| `PR.md`, `REVIEWER-QA.md`, `claim-comment.md` | PR description, review answers, claim text. |
