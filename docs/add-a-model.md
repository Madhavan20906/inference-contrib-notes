# Add-a-model: what I found (2026-12-13)

## Short version
A native NanoChat model file for vLLM would very likely be rejected. vLLM already serves NanoChat, and most small unregistered decoder architectures, through its **Transformers modeling backend**, and the project is actively *removing* native implementations of simple models.

## Evidence (vLLM main c6a0f55, 2026-12-12)
- `vllm/model_executor/models/registry.py`: `_TRANSFORMERS_SUPPORTED_MODELS` maps Llama, Qwen2, Gemma, Olmo/Olmo2/Olmo3, Phi, Phi3, Starcoder2 and others to `("transformers", "TransformersForCausalLM")`. `qwen2.py` has been deleted.
- `_try_resolve_transformers`: for an unregistered architecture with `model_impl="auto"`, vLLM uses the Transformers backend if the HF class is backend-compatible.
- `docs/contributing/model/README.md`: "Many decoder language models can now be automatically loaded using the Transformers modeling backend without having to implement them in vLLM. See if `vllm serve <model>` works first!"
- Compatibility check with transformers 5.25.1: NanoChat, Helium, Doge, DiffLlama, AXK2, xLSTM, RecurrentGemma, BitNet, JetMoe all report compatible. Not compatible (mostly old archs): gpt_neo, gpt_neox_japanese, mpt, openai-gpt, xglm, xlm, xlnet, rwkv, reformer, roformer, rembert, ...
- `transformers/causal.py` already applies `logit_scale` and `final_logit_softcapping` (NanoChat uses softcap 15.0).
- Activity: 52 merged "[Transformers backend]" PRs since October 2026, 35 open (migrations, fused ops, per-head attention output).

## Where real contributions are
"Compatible" only means the class has the right hooks. It does not prove outputs match. Likely gaps:
1. **Stateful / recurrent architectures** (RecurrentGemma, xLSTM): the backend swaps attention for vLLM's paged attention; recurrence state is not paged KV, so these may load and then give wrong output or crash.
2. **Unusual attention** (DiffLlama differential attention, Doge dynamic mask): the backend replaces the attention call; anything the HF module does around that call may be lost.
3. **Forward-pass extras** in `ForCausalLM.forward` that the backend skips (the closed-unmerged #52158 on logit scaling is an example of this class of bug).

`notebooks/vllm_hf_parity_sweep.ipynb` checks this on a Kaggle T4: each model runs through HF and vLLM, greedy, with top-5 logprobs, and is marked match / MISMATCH / VLLM_FAILED. A hit is a bug you found yourself; shrink it to a tiny random-weight config for the unit test, then search issues/PRs before writing the fix.

## Not run
I could not run the notebook: the cloud workspace has no GPU and Hugging Face downloads are blocked there. Model ids in it are from memory and unverified.
