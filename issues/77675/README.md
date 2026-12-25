# vLLM #77675: Marlin GEMM on Turing can overwrite the bias (`use_fp32_reduce=False`)

> **Status (Dec 25, 9:47 PM IST): taken.** cloris-lin opened PR #77828 at 4:15 PM IST. Don't open this one.

Bug: https://github.com/vllm-project/vllm/issues/77675 (CUDA kernel; Turing, so the Colab T4 can reproduce it).

Built before claiming, as you asked on Dec 22. It was free (no comments, no PR) at 9:44 AM IST Dec 25.
The reporter opens PRs fast on their own issues, so claim first (claim-comment.md says you're testing on a T4),
then run the Colab check, then open the PR.

**This one costs more of your time than the parser fixes.** It changes CUDA code, so the check needs a source build
of vLLM on the Colab T4: about 10 minutes for the before part and roughly 1.5 to 3 hours for the build. vLLM's CI
doesn't run Turing, so don't open the PR without that run. Impact is limited (vLLM's own layers use
`use_fp32_reduce=True`), so merge odds are moderate, and it may wait for a kernel reviewer.

The change: `sh_bias` moves to right after `sh_red` in both Marlin templates and both `get_kernel_cache_size`
functions (about 15 lines), plus `use_fp32_reduce=False` in `test_marlin_gemm_with_bias`. `layout_check.py` is a
CPU-only check of the layout arithmetic: 12 overlapping combinations on main, none with the fix.

## Your steps (Windows cmd, in your vLLM fork clone)

```
cd %USERPROFILE%\inference-contrib-notes
git pull
cd %USERPROFILE%\vllm
git fetch upstream main
git checkout -b fix-77675-marlin-bias-smem upstream/main
git am --3way --keep-non-patch %USERPROFILE%\inference-contrib-notes\issues\77675\fix-77675.patch
git --no-pager show HEAD
```

Read the change, then add your sign-off only if you agree with the DCO (https://developercertificate.org):

```
git commit --amend --reset-author --signoff --no-verify -C HEAD
git --no-pager log -1
```

If `git am` fails: `git am --abort`, `git checkout main`, `git branch -D fix-77675-marlin-bias-smem`, and send me the output.

Required before opening: upload `colab_77675.ipynb` to Colab (T4 runtime), Run all, and paste its Result block into `PR.md`.

Push and open:

```
git push -u origin fix-77675-marlin-bias-smem
```

Then open https://github.com/vllm-project/vllm/compare/main...Madhavan20906:vllm:fix-77675-marlin-bias-smem,
paste `PR.md`, rewrite the `[EDIT]` line, tick "AI assistance was used", and post `claim-comment.md` on the issue.

Git Bash users can run `apply-77675.sh` instead of the first two blocks.
