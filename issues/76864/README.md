# vLLM #76864: /health returns 500 instead of 503 on engine death (apps without init_app_state)

> **Status (Dec 22, 7:05 PM IST): taken.** The reporter opened PR #76871 at 6:53 PM IST and another contributor opened #76872 at 6:54 PM IST, about 23 minutes after the issue was filed. Don't open this one.

Bug: https://github.com/vllm-project/vllm/issues/76864 (API server, CPU only).

Built before claiming, as you asked on Dec 22. It was free (no comments, no PR) at 6:43 PM IST.
The reporter has opened PRs for their own issues before, so claim and open fast.

The change is 3 lines in `vllm/entrypoints/launchers/launcher.py` (`serve_http` stores the keep-alive
value it resolves on `app.state`) plus one test (2 cases) in
`tests/entrypoints/unit_tests/launchers/test_terminate_if_errored.py`.
The new test fails on main with `500 == 503` and passes with the fix. Run on CPU at vLLM main `af29fcd7`.

## Your steps (Windows cmd, in your vLLM fork clone)

```
cd %USERPROFILE%\inference-contrib-notes
git pull
cd %USERPROFILE%\vllm
git fetch upstream main
git checkout -b fix-76864-health-503 upstream/main
git am --3way --keep-non-patch %USERPROFILE%\inference-contrib-notes\issues\76864\fix-76864.patch
git --no-pager show HEAD
```

Read the change, then add your sign-off only if you agree with the DCO (https://developercertificate.org):

```
git commit --amend --reset-author --signoff --no-verify -C HEAD
git --no-pager log -1
```

If `git am` fails: `git am --abort`, `git checkout main`, `git branch -D fix-76864-health-503`, and send me the output.

Optional, if you have a vLLM dev environment:
`python -m pytest -q tests/entrypoints/unit_tests/launchers/test_terminate_if_errored.py` should print `7 passed`.

Push and open:

```
git push -u origin fix-76864-health-503
```

Then open https://github.com/vllm-project/vllm/compare/main...Madhavan20906:vllm:fix-76864-health-503,
paste `PR.md`, rewrite the `[EDIT]` line, tick "AI assistance was used", and post `claim-comment.md` on the issue.

Git Bash users can run `apply-76864.sh` instead of the first two blocks.
