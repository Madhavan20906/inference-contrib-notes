# vLLM #77571: decoder_start_token_id in generation_config.json is ignored

> **Status (Dec 24, 10:18 PM IST): taken.** AadityaBhuree opened PR #77586 at 10:06 PM IST. Don't open this one.

Bug: https://github.com/vllm-project/vllm/issues/77571 (renderer, Python, CPU only).

Built before claiming, as you asked on Dec 22. It was free (no comments, no PR) at 9:43 PM IST Dec 24.

The change is about 12 lines in `vllm/renderers/base.py` plus a new test file `tests/renderers/test_dec_start_token_id.py`
(7 tests; 4 fail on main, all pass with the fix). Run on CPU at vLLM main `8e641252`.

## Your steps (Windows cmd, in your vLLM fork clone)

```
cd %USERPROFILE%\inference-contrib-notes
git pull
cd %USERPROFILE%\vllm
git fetch upstream main
git checkout -b fix-77571-dec-start-genconfig upstream/main
git am --3way --keep-non-patch %USERPROFILE%\inference-contrib-notes\issues\77571\fix-77571.patch
git --no-pager show HEAD
```

Read the change, then add your sign-off only if you agree with the DCO (https://developercertificate.org):

```
git commit --amend --reset-author --signoff --no-verify -C HEAD
git --no-pager log -1
```

If `git am` fails: `git am --abort`, `git checkout main`, `git branch -D fix-77571-dec-start-genconfig`, and send me the output.

Optional, if you have a vLLM dev environment:
`python -m pytest -q tests/renderers/test_dec_start_token_id.py` should print `7 passed`.

Push and open:

```
git push -u origin fix-77571-dec-start-genconfig
```

Then open https://github.com/vllm-project/vllm/compare/main...Madhavan20906:vllm:fix-77571-dec-start-genconfig,
paste `PR.md`, rewrite the `[EDIT]` line, tick "AI assistance was used", and post `claim-comment.md` on the issue.

Git Bash users can run `apply-77571.sh` instead of the first two blocks.
