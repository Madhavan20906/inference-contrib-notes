# vLLM #76292: honour the stride of `out` in `compute_token_to_req_indices` (PR #2)

Bug: https://github.com/vllm-project/vllm/issues/76292 (attention metadata, Triton, T4-testable).

## Your steps, in order

1. **Claim it now** if you haven't: post `claim-comment.md` (edit into your words) on the issue.
2. **Run the Colab notebook** `colab_76292.ipynb` on a T4 (File > Open notebook > GitHub > this repo, Include private repos; Runtime > Change runtime type > T4 GPU; Run all). It shows the new test failing on main and passing with the fix, runs the existing GPU tests that call the kernel before and after, and prints a Result block.
3. **Apply with your sign-off** (Git Bash, in your fork clone):
   `cd ~/inference-contrib-notes && git pull && cd ~/vllm && bash ../inference-contrib-notes/issues/76292/apply-76292.sh`
4. **Read it:** `git show HEAD`, then `DESIGN.md` and `REVIEWER-QA.md`.
5. **Push and open:** `git push -u origin fix-76292-strided-out`, open the compare link the script prints, paste `PR.md` with the Result block, rewrite the `[EDIT]` line, tick "AI assistance was used".

## Files

| File | What it is |
|---|---|
| `fix-76292.patch` | The commit (fix + test). Author you, Co-Authored-By trailer, no sign-off. Base in `BASE`. |
| `apply-76292.sh` | Puts the patch on a branch of your fork with your sign-off, runs ruff. |
| `colab_76292.ipynb` | Before/after run on a Colab T4. Built by `tools/make_notebook.py`. |
| `DESIGN.md`, `REVIEWER-QA.md` | Root cause, the fix, likely review questions. |
| `claim-comment.md`, `PR.md` | Claim comment and PR description draft. |
| `cpu-results.md`, `tools/cpu_check.py` | CPU interpreter check: 6 of 9 cases fail on main, 9 of 9 pass with the fix. |
