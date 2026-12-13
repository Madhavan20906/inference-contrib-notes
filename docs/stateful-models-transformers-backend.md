# RETRACTED (2026-12-13, 04:20 UTC): not a bug

vLLM already refuses these models at load time with a clear error. `Base._create_attention_instances` (transformers/base.py) raises
`Layer N does not dispatch through the Transformers attention interface and vLLM has no other way to handle it.`
for any decoder layer without an attention module, and `tests/models/transformers/test_backend.py::test_attention_dispatch_is_required`
covers it ("Models selected by the permissive registry fail clearly without dispatch"). The check is in v0.34.0, v0.35.0 (latest release) and main.

`repro/check_fusers.py` confirms on CPU: RecurrentGemma (8 of 26 layers have attention), Zamba (13 of 76), xLSTM (0 of 32) and LaraMini (20 of 34)
all hit that error. So the routing below is real, but the wrong-output path is never reached. The HF-level repro is still correct about HF,
but irrelevant to vLLM. The only stateful models that pass the check are the text-only Inkling2/Inkling2Loop classes (short convs inside
every attention layer), which real checkpoints don't use (they load the native ConditionalGeneration classes) and which are far too large to test.

Original (wrong) write-up kept below for the record.

---

# Stateful models silently routed to the Transformers backend (2026-12-13)

## Finding
On vLLM main (e1881041, 2026-12-13), an architecture vLLM has no native code for is served by the Transformers modeling backend if `is_backend_compatible() or _can_set_attn_implementation()` is true (`registry.py`, `_try_resolve_transformers`). `_can_set_attn_implementation()` is a source-text heuristic that is true for almost every model, so recurrent and SSM models pass too.

The backend then calls the HF model with `use_cache=False` and all scheduled tokens of all requests packed into one `[1, num_tokens]` row (`transformers/base.py`, `forward`). Recurrent layers keep their state in module attributes only when `use_cache=True`, so:
- each decode step restarts the recurrence from zero (state lost), and
- in a batch, request B's recurrence starts from request A's last token (state leaks across requests).
vLLM's KV cache fixes this for attention layers only.

## Verified on CPU
- `repro/check_routing.py`: `ModelConfig` resolves RecurrentGemma, Zamba and xLSTM (tiny configs) to `TransformersForCausalLM`, with no warning.
- `repro/repro_state_loss.py`: RecurrentGemma's first recurrent block, tiny random weights, pure HF:
  - output scale 0.0089; last token fed alone vs in full prompt: max |diff| 0.0042
  - request B packed after A vs alone: max |diff| 0.0079
  i.e. errors of 50 to 90 percent of the output, so generations will be wrong.

Architectures affected (unregistered in vLLM, stateful, pass the check), transformers 5.25.1: BailingHybrid, Inkling2, Inkling2Loop, LaraMini (native PR #67978 open), RecurrentGemma, xLSTM, Zamba. Mamba/FalconMamba/Jamba/Bamba/MiniMax are in `_PREVIOUSLY_SUPPORTED_MODELS` and error out instead.

## Not verified
End-to-end on GPU (no GPU here). xLSTM has no attention layers at all, so it may crash at KV cache setup instead of giving wrong text. Kaggle check: run `google/recurrentgemma-2b` (gated) in vLLM and in HF, greedy, and compare.

## Upstream context
- No issue or PR reports this (searched "Transformers backend" + mamba/hybrid/recurrent/stateful/ssm, RecurrentGemma, xLSTM, Zamba, BailingHybrid).
- #59224 (hmellor, draft, needs rebase since Sep 30) adds Mamba2 SSD layers to the Transformers backend through HF's `ALL_SSD_FUNCTIONS`. It covers only Mamba2-style mixers; RG-LRU, mLSTM, Mamba1 still fall through.
- #68177 (merged Nov 25) removed Mamba1, FalconMamba and Jamba "so Mamba-family code only has to support Mamba2". Also removed recently: DBRX, TeleFLM, TeleChat2/3; Ling 1.x removal open (#72793). The project is pruning native models, not adding niche ones.
- #5431 (2024) asked for RecurrentGemma support; closed with no implementation.

## Options
1. Small fix (likely to merge): make the backend refuse stateful layers it cannot run, with a clear error, plus a CPU unit test. Detect via the HF config (`block_types`/`layer_types`/`layers_block_type` values other than attention) or recurrent module types.
2. Native RecurrentGemma (big, likely rejected): RG-LRU state + causal conv1d state in vLLM's Mamba-style state cache, a varlen diagonal-recurrence Triton kernel, local attention. Against current direction.
3. xLSTM: only known checkpoint is 7B, too large for a 16 GB T4 in fp16. Ruled out.
