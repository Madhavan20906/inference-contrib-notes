# vLLM #77397: string-or-number tool arguments get cast ("007" becomes 7)

> **Status (Dec 24, 3:45 PM IST): taken.** Another contributor opened PR #77457 at 2:38 PM IST. Don't open this one.

Bug: https://github.com/vllm-project/vllm/issues/77397 (Python response parser, CPU only).

Built before claiming, as you asked on Dec 22. It was free (no comments, no PR) at 12:48 PM IST Dec 24. The reporter filed a batch of
issues and another contributor already opened PRs for two of them within 90 minutes, so claim and open fast.

The change is a few lines in `_coerce` in `vllm/parser/chat_parsing/response_parser.py` plus 3 tests in
`tests/parser/test_chat_parsing.py`. 2 new tests fail on main; all 164 tests in the two parser test files pass with the fix.
The issue's suggested one-line fix breaks an existing test; this one doesn't (see PR.md).

## Your steps (Windows cmd, in your vLLM fork clone)

```
cd %USERPROFILE%\inference-contrib-notes
git pull
cd %USERPROFILE%\vllm
git fetch upstream main
git checkout -b fix-77397-coerce-string upstream/main
git am --3way --keep-non-patch %USERPROFILE%\inference-contrib-notes\issues\77397\fix-77397.patch
git --no-pager show HEAD
```

Read the change, then add your sign-off only if you agree with the DCO (https://developercertificate.org):

```
git commit --amend --reset-author --signoff --no-verify -C HEAD
git --no-pager log -1
```

If `git am` fails: `git am --abort`, `git checkout main`, `git branch -D fix-77397-coerce-string`, and send me the output.

Optional, if you have a vLLM dev environment:
`python -m pytest -q tests/parser/test_chat_parsing.py -k Coercion` should pass.

Push and open:

```
git push -u origin fix-77397-coerce-string
```

Then open https://github.com/vllm-project/vllm/compare/main...Madhavan20906:vllm:fix-77397-coerce-string,
paste `PR.md`, rewrite the `[EDIT]` line, tick "AI assistance was used", and post `claim-comment.md` on the issue.

Git Bash users can run `apply-77397.sh` instead of the first two blocks.
