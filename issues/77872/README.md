# vLLM #77872: loading a LoRA adapter while the engine sleeps breaks wake_up

> **Status (Dec 26, 4:10 AM IST): taken.** AadityaBhuree opened PR #77883 at 9:53 PM IST Dec 25, six minutes after this package was ready. Don't open this one.

Bug: https://github.com/vllm-project/vllm/issues/77872 (engine core, Python; the unit test runs on CPU).

Built before claiming, as you asked on Dec 22. It was free (no comments, no PR) at 9:46 PM IST Dec 25.

The change is 8 lines in `EngineCore.add_lora` (`vllm/v1/engine/core.py`) plus a new CPU test file
`tests/v1/engine/test_add_lora_while_asleep.py` (4 tests; 2 fail on main, all pass with the fix). No GPU run: the
end-to-end crash needs a GPU, but the fix stops the call before it reaches the GPU, and the reporter says the same
check worked for them locally.

## Your steps (Windows cmd, in your vLLM fork clone)

```
cd %USERPROFILE%\inference-contrib-notes
git pull
cd %USERPROFILE%\vllm
git fetch upstream main
git checkout -b fix-77872-lora-while-asleep upstream/main
git am --3way --keep-non-patch %USERPROFILE%\inference-contrib-notes\issues\77872\fix-77872.patch
git --no-pager show HEAD
```

Read the change, then add your sign-off only if you agree with the DCO (https://developercertificate.org):

```
git commit --amend --reset-author --signoff --no-verify -C HEAD
git --no-pager log -1
```

If `git am` fails: `git am --abort`, `git checkout main`, `git branch -D fix-77872-lora-while-asleep`, and send me the output.

Optional, if you have a vLLM dev environment:
`python -m pytest -q tests/v1/engine/test_add_lora_while_asleep.py` should print `4 passed`.

Push and open:

```
git push -u origin fix-77872-lora-while-asleep
```

Then open https://github.com/vllm-project/vllm/compare/main...Madhavan20906:vllm:fix-77872-lora-while-asleep,
paste `PR.md`, rewrite the `[EDIT]` line, tick "AI assistance was used", and post `claim-comment.md` on the issue.

Git Bash users can run `apply-77872.sh` instead of the first two blocks.
