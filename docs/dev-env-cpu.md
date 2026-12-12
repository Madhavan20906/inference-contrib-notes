# Running vLLM scheduler / KV-cache tests without a GPU

Tested on Linux, Python 3.13, vLLM main at c6a0f55 (2026-12-12).

```bash
git clone https://github.com/<you>/vllm && cd vllm
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python torch==2.14.0
uv pip install --python .venv/bin/python -r requirements/common.txt \
  pytest pytest-asyncio pytest-timeout hypothesis tblib pytest-forked \
  pytest-rerunfailures pytest-shard httpx
```

No build step: run from the source tree with `PYTHONPATH=.` (the missing `vllm._version` just falls back to "dev").

If the machine cannot reach huggingface.co, fake the OPT config that the tests load:

```bash
python - <<'PY'
import json, os
from transformers import OPTConfig
d = os.path.expanduser("~/.cache/huggingface/hub/models--facebook--opt-125m")
os.makedirs(f"{d}/snapshots/local", exist_ok=True); os.makedirs(f"{d}/refs", exist_ok=True)
open(f"{d}/refs/main", "w").write("local")
c = OPTConfig().to_dict(); c["architectures"] = ["OPTForCausalLM"]; c["torch_dtype"] = "float16"
json.dump(c, open(f"{d}/snapshots/local/config.json", "w"))
PY
export HF_HUB_OFFLINE=1
```

Run:

```bash
PYTHONPATH=. .venv/bin/python -m pytest tests/v1/core/test_scheduler.py tests/v1/core/test_prefix_caching.py -q --timeout 120
```

Known environment failures without a GPU: tests that build a `DeviceConfig` (speculative decoding, async scheduler, hisparse) fail with "Failed to infer device type". The harnesses in `tools/` work around this by setting `current_platform.device_type = "cpu"` before building the config. `VLLM_TARGET_DEVICE=cpu` instead needs triton-cpu.
