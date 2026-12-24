# vLLM #76899: Rust frontend, absent tools/documents should be none (OLMo 3 Instruct gets the tools prompt)

> **Status (Dec 25, 4:10 AM IST): claimed by someone else.** pk954061458 commented "I'd like to work on this" on Dec 22 (about 50 minutes after the issue was filed, before this package was handed over). No PR yet, but opening one now would duplicate a claim. Don't open this one unless they say they've dropped it.

Bug: https://github.com/vllm-project/vllm/issues/76899 (Rust frontend chat renderer, CPU only).

Built before claiming, as you asked on Dec 22. It was free (no PR) at 9:51 PM IST. One comment on the issue I couldn't read.

The change is in `rust/src/chat/src/renderer/hf/template.rs`: `tools` and `documents` render as `none` when absent, plus a Jinja2-style `iterable` test so the Hermes guard still works. 3 new tests; 2 fail on main, all 110 renderer tests pass with the fix. Clippy and rustfmt clean.

## Your steps (Windows cmd, in your vLLM fork clone)

```
cd %USERPROFILE%\inference-contrib-notes
git pull
cd %USERPROFILE%\vllm
git fetch upstream main
git checkout -b fix-76899-tools-none upstream/main
git am --3way --keep-non-patch %USERPROFILE%\inference-contrib-notes\issues\76899\fix-76899.patch
git --no-pager show HEAD
```

Read the change, then add your sign-off only if you agree with the DCO (https://developercertificate.org):

```
git commit --amend --reset-author --signoff --no-verify -C HEAD
git --no-pager log -1
```

If `git am` fails: `git am --abort`, `git checkout main`, `git branch -D fix-76899-tools-none`, and send me the output.

Optional, if you have Rust installed: `cd rust` then `cargo test -p vllm-chat --lib renderer::hf` should print `110 passed`.

Push and open:

```
git push -u origin fix-76899-tools-none
```

Then open https://github.com/vllm-project/vllm/compare/main...Madhavan20906:vllm:fix-76899-tools-none,
paste `PR.md`, rewrite the `[EDIT]` line, tick "AI assistance was used", and post `claim-comment.md` on the issue.

Git Bash users can run `apply-76899.sh` instead of the first two blocks.
