# vLLM #76822: keep `null` and `"null"` as written in JSON tool arguments

**Status Dec 22, 3:50 PM IST: another contributor opened PR #76825 for this issue. Don't open this one.** Kept for reference.

Bug: https://github.com/vllm-project/vllm/issues/76822 (tool-call parser engine, CPU only, no GPU).

Built before claiming, as you asked on Dec 22. Free (no comments, no PR) at 3:48 PM IST Dec 22.

**Heads-up:** two existing vLLM tests asserted the old behaviour. The patch moves them to a raw-text
config (where that behaviour still applies) instead of deleting them, and the PR text says so. A
maintainer may still prefer a different shape of fix. Read `REVIEWER-QA.md` question 1 before opening.

## Your steps (Windows cmd, in your vLLM fork clone)

```
cd %USERPROFILE%\inference-contrib-notes
git pull
cd %USERPROFILE%\vllm
git fetch upstream main
git checkout -b fix-76822-json-null upstream/main
git am --3way --keep-non-patch %USERPROFILE%\inference-contrib-notes\issues\76822\fix-76822.patch
git --no-pager show --stat HEAD
```

Read the change (`git --no-pager show HEAD`), then add your sign-off only if you agree with the DCO
(https://developercertificate.org):

```
git commit --amend --reset-author --signoff --no-verify -C HEAD
git --no-pager log -1
```

If `git am` fails: `git am --abort`, `git checkout main`, `git branch -D fix-76822-json-null`, and send me the output.

Run the tests yourself (any Python env with vLLM's deps; Colab works):

```
python -m pytest -q tests/parser/engine/test_parser_engine.py -k TestFixArgTypes
```

Expected: `24 passed`.

Push and open:

```
git push -u origin fix-76822-json-null
```

Then open https://github.com/vllm-project/vllm/compare/main...Madhavan20906:vllm:fix-76822-json-null,
paste `PR.md`, rewrite the `[EDIT]` line, tick "AI assistance was used". Post `claim-comment.md`
on the issue right after.

Git Bash users can run `apply-76822.sh` instead of the first two blocks.

| File | What it is |
|---|---|
| `fix-76822.patch` | The commit (fix + tests). Author you, Co-Authored-By trailer, no sign-off. Base in `BASE`. |
| `apply-76822.sh` | Git Bash version of the apply steps, with the DCO prompt and ruff. |
| `DESIGN.md`, `REVIEWER-QA.md` | What changes and why; likely review questions. |
| `PR.md`, `claim-comment.md` | PR description and claim text. |
