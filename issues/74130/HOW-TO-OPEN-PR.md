# Opening your first vLLM pull request (#74130)

You need git and Python on any machine: your laptop, WSL on Windows, or GitHub Codespaces on your fork (free tier is enough, no GPU needed for these steps). The GPU part is the Kaggle notebook, which you run separately.

## Fast path (Dec 18): three things to do
Your claim is already on the issue. #74813 (opened Dec 16, no tests, no review yet) overlaps; `PR.md` explains how yours differs.

1. **Colab (or Kaggle).** Use `colab_74130_t4.ipynb` on Google Colab (`kaggle_74130_t4.ipynb` is the same notebook with Kaggle paths; don't mix them up).
   - Get it: on colab.research.google.com, File > Open notebook > **GitHub** tab, tick **Include private repos**, allow access, pick `Madhavan20906/inference-contrib-notes`, then `issues/74130/colab_74130_t4.ipynb`. Or download the file from GitHub (open it, then the download-raw button) and use File > Upload notebook.
   - Runtime > Change runtime type > **T4 GPU** > Save. Runtime > **Run all**. Keep the tab open.
   - The last cell prints a **Result** block (also saved as `/content/RESULT-BLOCK.md`, under the folder icon). If a cell prints `NEXT STEP:`, do what it says, or send me the output.
2. **Your branch.** While Kaggle runs, fork vLLM on GitHub (section 2 below, one time), set your git name and email, then from inside your fork's clone run:
   ```bash
   bash ../inference-contrib-notes/issues/74130/apply-74130.sh
   ```
   (Clone this notes repo next to your fork first if you haven't.) It makes the branch from today's main, applies the patch, shows you the DCO and adds your sign-off only when you type `I certify`, runs ruff, and prints the push command and the link to open the PR. Read `git show HEAD`, then push.
3. **Open the PR.** Paste `PR.md` (from `### Motivation` down) as the description. Paste the Kaggle Result block over the `[FILL]` line, rewrite the two `[EDIT]` spots in your own words, and tick "AI assistance was used" in the template's checklist. Read `REVIEWER-QA.md` before you click Create.

The sections below are the same steps by hand, if the script stops.

## 1. Run the Kaggle notebook
Upload `kaggle_74130_t4.ipynb` to Kaggle, set Accelerator to GPU T4 and Internet to on, then Run all. Copy the Result block from the last cell; it goes into the PR description.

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
git config user.email "<the noreply address shown in GitHub Settings > Emails>"
```
The noreply address looks like `12345678+Madhavan20906@users.noreply.github.com`; copy yours from that page.

## 3. Put the fix on a branch, signed by you
```bash
git clone https://github.com/Madhavan20906/inference-contrib-notes.git ../notes
git checkout -b fix-74130-int64-offsets upstream/main
git am --3way --keep-non-patch ../notes/issues/74130/fix-74130.patch
git commit --amend --reset-author --signoff --no-edit
git log -1
```
`git log -1` should show you as author, a `Co-Authored-By: Claude ...` line and your `Signed-off-by:` line. The sign-off is your legal statement (the DCO) that you have the right to submit this code, which is why only you add it.

If `git am` reports a conflict, run `git am --abort` and send me the output.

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
