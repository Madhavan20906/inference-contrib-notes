<!-- Draft for Madhavan to edit. Before opening:
  1. Apply the patch with your sign-off (README.md has Windows cmd steps).
  2. If you can, run the pytest command below yourself.
  3. Rewrite the [EDIT] spot in your own words. Delete this comment block.
  4. Fill in the vLLM PR template's checklist (tick "AI assistance was used").
Title: [Bugfix][Renderer] Read decoder_start_token_id from generation_config.json
-->

### Motivation

Fixes #77571.

`BaseRenderer.get_dec_start_token_id()` checks only `hf_config.decoder_start_token_id` before falling back to the tokenizer's BOS. `decoder_start_token_id` is a standard `GenerationConfig` field, and checkpoints may set it only in `generation_config.json`. For those, an encoder-decoder model whose tokenizer has no BOS (T5-style) fails with `RuntimeError: Cannot find decoder start token id or <BOS>`, and one with a BOS starts decoding from BOS instead of the configured token.

### Modifications

- `get_dec_start_token_id()` checks `model_config.try_get_generation_config()["decoder_start_token_id"]` after `hf_config` and before BOS. `hf_config` still wins when both are set, so no existing model changes behaviour.
- The generation-config value is a `cached_property`, because `try_get_generation_config()` loads the file on every call and this runs per encoder-decoder request.
- The BOS-fallback warning now says that neither config sets the id.
- New `tests/renderers/test_dec_start_token_id.py`: model config wins; generation config is used without and before BOS; an id of `0` is kept; BOS fallback; error when nothing sets it; the generation config is read once.

### Result

Run on CPU, vLLM main `8e641252`:

| | main | this PR |
|---|---|---|
| `pytest tests/renderers/test_dec_start_token_id.py` | 4 failed, 3 passed | 7 passed |

---

**Why keep `hf_config` first?** Transformers prefers `generation_config.json` when both are set, but changing the order could change the start token for models that already work. This PR only fills the gap. [EDIT this paragraph into your own words.]

AI assistance: I used Claude to trace the code and draft the change and tests. I reviewed every changed line and can answer questions about the change; the tests above were run on CPU.
