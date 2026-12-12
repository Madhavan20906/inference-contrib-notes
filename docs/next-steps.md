# Next steps you can run yourself

1. Pick one project and stay with it. vLLM is the closest match to your Python/PyTorch work; llama.cpp suits C/C++ and has an explicit, workable AI policy.
2. Watch for fresh issues daily (they get claimed within hours):
   `gh search issues --repo vllm-project/vllm --state open --sort created --label bug "scheduler OR kv cache OR prefix cache"`
3. For any candidate: read the whole thread, search open PRs for the issue number, reproduce it locally, then comment in the issue with your reproduction and proposed approach before writing code.
4. Write the failing test first (see `docs/dev-env-cpu.md`), then the fix. Keep the PR small.
5. For the "measured impact" PR, use a Kaggle T4 or Colab GPU for benchmarks and report real numbers from `vllm bench serve` (p50 / p99 TTFT and ITL) before and after.
6. One open PR at a time until the first one merges.

Where an assistant helps safely: reading and explaining code paths, reviewing your diff, writing extra test cases you then read and run, setting up benchmarks.
