# vLLM #77982: hunyuan_a13b loses a tool call when a string argument contains `</tool_calls>`

> **Status (Dec 27, 4:10 AM IST): taken.** amuldarkchoco opened PR #77988 at 9:59 AM IST Dec 26, 14 minutes after this package was ready. Don't open this one.

Bug: https://github.com/vllm-project/vllm/issues/77982 (Python tool parser, CPU only).

Built before claiming, as you asked on Dec 22. It was free (no comments, no PR) at 9:48 AM IST Dec 26.

The change is in `preprocess_model_output` in `vllm/tool_parsers/hunyuan_a13b_tool_parser.py` plus 4 tests in
`tests/tool_parsers/test_hunyuan_a13b_tool_parser.py` (3 fail on main, all pass with the fix).

## Your steps (Windows cmd, in your vLLM fork clone)

```
cd %USERPROFILE%\inference-contrib-notes
git pull
cd %USERPROFILE%\vllm
git fetch upstream main
git checkout -b fix-77982-hunyuan-tool-calls-end upstream/main
git am --3way --keep-non-patch %USERPROFILE%\inference-contrib-notes\issues\77982\fix-77982.patch
git --no-pager show HEAD
```

Read the change, then add your sign-off only if you agree with the DCO (https://developercertificate.org):

```
git commit --amend --reset-author --signoff --no-verify -C HEAD
git --no-pager log -1
```

If `git am` fails: `git am --abort`, `git checkout main`, `git branch -D fix-77982-hunyuan-tool-calls-end`, and send me the output.

Optional, if you have a vLLM dev environment:
`python -m pytest -q tests/tool_parsers/test_hunyuan_a13b_tool_parser.py` should print `14 passed, 1 xfailed`.

Push and open:

```
git push -u origin fix-77982-hunyuan-tool-calls-end
```

Then open https://github.com/vllm-project/vllm/compare/main...Madhavan20906:vllm:fix-77982-hunyuan-tool-calls-end,
paste `PR.md`, rewrite the `[EDIT]` line, tick "AI assistance was used", and post `claim-comment.md` on the issue.

Git Bash users can run `apply-77982.sh` instead of the first two blocks.
