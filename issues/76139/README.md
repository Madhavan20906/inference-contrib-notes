# vLLM #76139: roll back a store job when `submit_store()` raises (PR #2)

**Status Dec 21, 07:31 UTC: another contributor opened PR #76171 for this issue before you claimed it. Don't open this one; it would be a duplicate.** The package is kept for reference.

Bug: https://github.com/vllm-project/vllm/issues/76139 (KV offload tiering, CPU-testable).

## Your steps, in order

1. **Claim it now:** post `claim-comment.md` (edit it into your words) on the issue.
2. **Run the Colab notebook** `colab_76139.ipynb` (File > Open notebook > GitHub > this repo, Include private repos; any runtime, no GPU needed; Run all). It shows the 2 new tests failing on main and passing with the fix, runs the KV offload tests before and after, and prints a Result block.
3. **Apply with your sign-off:** in your vLLM fork clone (Git Bash), run
   `cd ~/inference-contrib-notes && git pull && cd ~/vllm && bash ../inference-contrib-notes/issues/76139/apply-76139.sh`
   It branches `fix-76139-store-submit-rollback` from upstream main, applies the patch, asks you to type `I certify` before adding your Signed-off-by, and runs ruff.
4. **Read the change:** `git show HEAD`. Read `DESIGN.md` and `REVIEWER-QA.md` so you can defend every line.
5. **Push and open:** `git push -u origin fix-76139-store-submit-rollback`, then open the compare link the script prints. Paste `PR.md` with the Result block in place of `[FILL]`, rewrite the `[EDIT]` paragraph, tick "AI assistance was used".

## Files

| File | What it is |
|---|---|
| `fix-76139.patch` | The commit (fix + 2 tests). Author you, Co-Authored-By trailer, no sign-off (the script adds yours). Base in `BASE`. |
| `apply-76139.sh` | Puts the patch on a branch of your fork with your sign-off, runs ruff. Same script as #74130, Windows fixes included. |
| `colab_76139.ipynb` | Before/after test run on Colab. Built by `tools/make_notebook.py`. |
| `DESIGN.md` | Root cause, the fix, why it re-raises, what it doesn't change. |
| `REVIEWER-QA.md` | Short answers to likely review questions. |
| `claim-comment.md` | The claim comment to post on the issue. |
| `PR.md` | PR description draft with AI disclosure. |
| `cpu-results.md` | My CPU test runs (main vs fix). |
