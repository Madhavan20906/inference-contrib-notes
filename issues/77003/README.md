# vLLM #77003: hermes tool parser drops a trailing `<` when streaming

> **Status (Dec 24, 4:10 AM IST): taken.** AdityaBil opened PR #77227 for the hermes fix at 7:19 PM IST Dec 23 (KOlizer's #77088 covers granite4). Don't open this one.

Bug: https://github.com/vllm-project/vllm/issues/77003 (Python frontend tool parser, CPU only).

Built before claiming, as you asked on Dec 22. It was free (no comments, no PR) at 9:43 AM IST Dec 23.

The change: `finish_streaming()` in `vllm/tool_parsers/hermes_tool_parser.py` sends the held-back text at stream end, and
`vllm/parser/abstract_parser.py` now calls it for a tool parser that isn't engine-based. 6 new tests in
`tests/parser/test_streaming.py`: 5 fail on main, all pass with the fix. Run on CPU at vLLM main `d64eee6f`.

## Your steps (Windows cmd, in your vLLM fork clone)

```
cd %USERPROFILE%\inference-contrib-notes
git pull
cd %USERPROFILE%\vllm
git fetch upstream main
git checkout -b fix-77003-hermes-trailing-lt upstream/main
git am --3way --keep-non-patch %USERPROFILE%\inference-contrib-notes\issues\77003\fix-77003.patch
git --no-pager show HEAD
```

Read the change, then add your sign-off only if you agree with the DCO (https://developercertificate.org):

```
git commit --amend --reset-author --signoff --no-verify -C HEAD
git --no-pager log -1
```

If `git am` fails: `git am --abort`, `git checkout main`, `git branch -D fix-77003-hermes-trailing-lt`, and send me the output.

Optional, if you have a vLLM dev environment:
`python -m pytest -q tests/parser/test_streaming.py -k "held_back or not_flushed"` should print `6 passed`.

Push and open:

```
git push -u origin fix-77003-hermes-trailing-lt
```

Then open https://github.com/vllm-project/vllm/compare/main...Madhavan20906:vllm:fix-77003-hermes-trailing-lt,
paste `PR.md`, rewrite the `[EDIT]` line, tick "AI assistance was used", and post `claim-comment.md` on the issue.

Git Bash users can run `apply-77003.sh` instead of the first two blocks.
