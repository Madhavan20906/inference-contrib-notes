# vLLM #77489: muse parsers lose a streamed tool call at the reasoning-to-tool handoff

> **Status (Dec 24, 3:48 PM IST): taken.** jackgogo360 opened PR #77492 at 3:44 PM IST, 15 minutes after the issue was filed. Don't open this one.

Bug: https://github.com/vllm-project/vllm/issues/77489 (Python parser, CPU only).

Built before claiming, as you asked on Dec 22. It was free (no comments, no PR) at 3:43 PM IST Dec 24.

The change is in `MuseStreamingParserEngine` in `vllm/parser/muse.py` (about 25 lines) plus 4 tests in
`tests/parser/engine/test_muse.py`. The 3 split tests fail on main and all 44 muse tests pass with the fix. An extra check
over 4482 ways to split a three-call turn into deltas: 387 wrong on main, 0 with the fix.

## Your steps (Windows cmd, in your vLLM fork clone)

```
cd %USERPROFILE%\inference-contrib-notes
git pull
cd %USERPROFILE%\vllm
git fetch upstream main
git checkout -b fix-77489-muse-handoff-header upstream/main
git am --3way --keep-non-patch %USERPROFILE%\inference-contrib-notes\issues\77489\fix-77489.patch
git --no-pager show HEAD
```

Read the change, then add your sign-off only if you agree with the DCO (https://developercertificate.org):

```
git commit --amend --reset-author --signoff --no-verify -C HEAD
git --no-pager log -1
```

If `git am` fails: `git am --abort`, `git checkout main`, `git branch -D fix-77489-muse-handoff-header`, and send me the output.

Optional, if you have a vLLM dev environment:
`python -m pytest -q tests/parser/engine/test_muse.py` should print `44 passed`.

Push and open:

```
git push -u origin fix-77489-muse-handoff-header
```

Then open https://github.com/vllm-project/vllm/compare/main...Madhavan20906:vllm:fix-77489-muse-handoff-header,
paste `PR.md`, rewrite the `[EDIT]` line, tick "AI assistance was used", and post `claim-comment.md` on the issue.

Git Bash users can run `apply-77489.sh` instead of the first two blocks.
