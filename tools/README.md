# Randomized test harnesses for vLLM (CPU only)

Run from a vLLM checkout set up as in `docs/dev-env-cpu.md`:

```bash
cd /path/to/vllm
HF_HUB_OFFLINE=1 .venv/bin/python -I /path/to/tools/fuzz_scheduler.py 60
HF_HUB_OFFLINE=1 PYTHONPATH=. .venv/bin/python /path/to/tools/fuzz_cpu_manager.py
```

`fuzz_scheduler.py` hard-codes the checkout path in `sys.path.insert`; change it to yours.
Both found 0 failures on main c6a0f55. They are useful as a sanity check after you change scheduler or offload code.
