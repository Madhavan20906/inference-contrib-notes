# Opening your first vLLM pull request (#74130)

You need git and Python on any machine: your laptop, WSL on Windows, or GitHub Codespaces on your fork (free tier is enough, no GPU needed for these steps). The GPU part is the Kaggle notebook, which you run separately.

## Update, Dec 16
A second PR for this issue, #74813, was opened on Dec 16 (no tests). Before you open yours, read #74813 and its comments. Then either open yours with the "Relation to #74813" paragraph in `PR.md`, or offer your tests on #74813 instead. Don't open yours without that paragraph: an unexplained second PR reads as a duplicate.

## 0. Claim the issue (now)
Post the text in `claim-comment.md` as a comment on https://github.com/vllm-project/vllm/issues/74130. If someone else has already claimed it or opened a PR, stop and tell me.

## 1. Run the Kaggle notebook
Upload `kaggle_74130_t4.ipynb` to Kaggle, set Accelerator to GPU T4 and Internet to on, then Run all. Save the outputs of sections 2 to 4; they go into the PR description.

## 2. Fork and clone (one time)
1. Open https://github.com/vllm-project/vllm and click **Fork**. Keep the default name, uncheck nothing.
2. On your machine:
```bash
git clone https://github.com/Madhavan20906/vllm.git
cd vllm
git remote add upstream https://github.com/vllm-project/vllm.git
git fetch upstream
```
3. Set your identity. The email must be one GitHub knows for your account; the private noreply one works:
```bash
git config user.name "Your Full Name"
git config user.email "Madhavan20906@users.noreply.github.com"
```

## 3. Put the fix on a branch, signed by you
```bash
git clone https://github.com/Madhavan20906/inference-contrib-notes.git ../notes
git checkout -b fix-74130-int64-offsets bded28aa0650f16a05562736c4be4169a804b146
git am ../notes/issues/74130/fix-74130.patch
git commit --amend --reset-author --signoff --no-edit
git rebase upstream/main
git log -1
```
`git log -1` should show you as author, a `Co-Authored-By: Claude ...` line and your `Signed-off-by:` line. The sign-off is your legal statement (the DCO) that you have the right to submit this code, which is why only you add it.

If `git rebase` reports a conflict, stop and send me the output.

## 4. Read the change and run the checks
```bash
git show --stat
git show            # read every line; you will be asked about it
pip install pre-commit
pre-commit run --files $(git diff --name-only upstream/main)
```
If pre-commit changes any file: `git add -A && git commit --amend --no-edit -s`.

## 5. Push
```bash
git push -u origin fix-74130-int64-offsets
```

## 6. Open the PR on GitHub
1. Open your fork on GitHub. A yellow bar says the branch had recent pushes: click **Compare & pull request**.
2. Check that base is `vllm-project/vllm` `main` and compare is your branch.
3. Title: `[Bugfix][Kernel] Use int64 offsets in Triton kernels that pass 2**31 elements`
4. Body: paste `PR.md` (everything after the comment block), replace each `[FILL]` with your Kaggle results, and tick the boxes in the template's checklist that are true, including "AI assistance was used".
5. Click **Create pull request** (not draft, unless you still have [FILL] lines left).

## 7. After you open it
- CI starts in a few minutes. The DCO check should pass right away; if it fails, the commit email and the sign-off email don't match.
- Reviewers may take days. Answer their comments yourself; `DESIGN.md` has the likely questions. To change something: edit, `git commit --amend -s --no-edit` (or a new commit with `-s`), then `git push --force-with-lease`.
- Paste me any review comment you're unsure about and I'll help you work out the answer.
