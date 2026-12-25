<!-- Draft for Madhavan to edit. Before opening:
  1. Apply the patch with your sign-off (README.md has Windows cmd steps).
  2. If you can, run the pytest command below yourself.
  3. Rewrite the [EDIT] spot in your own words. Delete this comment block.
  4. Fill in the vLLM PR template's checklist (tick "AI assistance was used").
Title: [Bugfix][LoRA] Refuse to load a LoRA adapter while the engine sleeps
-->

### Motivation

Fixes #77872.

The GPU buffers for LoRA adapters (`lora_a_stacked` / `lora_b_stacked`) are allocated together with the model weights, so a sleep of level 1 or 2 releases them. `EngineCore.add_lora` doesn't check for that: `/v1/load_lora_adapter` during such a sleep writes the adapter into released memory, fails with a CUDA error (HTTP 500), and leaves the worker unable to run any CUDA call, so every later `/wake_up` fails too and only a restart helps.

### Modifications

- `EngineCore.add_lora` raises `RuntimeError("Cannot load LoRA adapter '<name>' while the engine is asleep. ...")` while `"weights"` is in `model_executor.sleeping_tags`, before anything reaches the workers. The load request still gets an error, but now with the reason, and the engine can be woken up and the adapter loaded afterwards.
- Level-0 sleep never sets executor tags, and `wake_up(tags=["weights"])` removes the `weights` tag, so both still allow loading, matching what the issue found works.
- `remove_lora` is unchanged: removing an adapter only updates bookkeeping and never writes into the adapter buffers.
- New `tests/v1/engine/test_add_lora_while_asleep.py` (CPU): refused while fully asleep and while only the KV cache was woken; allowed when awake and when only the weights were woken.

### Result

Run on CPU, vLLM main `a29e776c`:

| | main | this PR |
|---|---|---|
| `pytest tests/v1/engine/test_add_lora_while_asleep.py` | 2 failed, 2 passed | 4 passed |

---

**Not in this PR:** the API server still maps the error to HTTP 500 (`load_lora_adapter` turns any engine error into 500). A 409 or 503 might be nicer, but that's a separate change to the serving layer. [EDIT this paragraph into your own words.]

AI assistance: I used Claude to trace the code and draft the change and tests. I reviewed every changed line and can answer questions about the change; the tests above were run on CPU.
