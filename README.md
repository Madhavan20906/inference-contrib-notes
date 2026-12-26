# inference-contrib-notes (private)

Working notes for Project 4: merged pull requests to a major LLM inference engine (vLLM, SGLang or llama.cpp).

State on 2026-12-12: no fix branches yet. Every candidate issue checked so far is already claimed or has an open PR, and two randomized test harnesses found no new bugs in vLLM's scheduler or CPU KV offload manager. Details and next steps below.

| File | What it holds |
|---|---|
| [docs/policies.md](docs/policies.md) | What vLLM, SGLang and llama.cpp require from contributors, AI-assisted ones in particular |
| [docs/issue-landscape.md](docs/issue-landscape.md) | Issue scan results and the issues ruled out, with reasons |
| [docs/dev-env-cpu.md](docs/dev-env-cpu.md) | How to run vLLM's scheduler and KV-cache unit tests on a laptop or CPU-only box |
| [docs/next-steps.md](docs/next-steps.md) | A plan you can run yourself |
| [tools/](tools/) | Randomized test harnesses for the vLLM scheduler and KV offload manager |
| [data/issue-scan-2026-12-12.tsv](data/issue-scan-2026-12-12.tsv) | Raw scan: 96 recent scheduler and KV-cache issues with how many PRs mention each |

## Issues in progress
- [`issues/74130/`](issues/74130/README.md): vLLM #74130, int32 offset overflow in four Triton kernels. Fix, tests, Kaggle notebook, design note, PR draft and a first-PR guide.

## PR #2: vLLM #76139 (Dec 21)

KV offload tiering: roll back a store job when a secondary tier's `submit_store()` raises. Everything is in `issues/76139/`; start with its README.

## PR #2 (second try): vLLM #76292 (Dec 21)

Attention metadata: honour the stride of `out` in `compute_token_to_req_indices`. Everything is in `issues/76292/`; start with its README.

## vLLM #76677 (Dec 22)

Dots tool parser: keep whitespace of string arguments. Everything is in `issues/76677/`; start with its README.

## vLLM #76822 (Dec 22)

JSON tool arguments: keep `null` and `"null"` as written. Everything is in `issues/76822/`; start with its README.

## vLLM #76821 (Dec 22)

Rust Gemma 4 parser: empty object before another argument. Taken: PRs #76839 and #76840 by other contributors.

## vLLM #76864 (Dec 22)

API server: `/health` returns 500 instead of 503 on engine death for apps without `init_app_state`. Taken: the reporter's PR #76871 and another, #76872. The package is in `issues/76864/`.

## vLLM #76899 (Dec 22)

Rust frontend chat renderer: absent `tools`/`documents` should be `none` (OLMo 3 Instruct gets the tools prompt). Claimed by another contributor on Dec 22 (no PR yet); don't open.

## vLLM #77003 (Dec 23)

Hermes tool parser drops a trailing `<` when streaming. Taken: PR #77227 by another contributor.

## vLLM #77397 (Dec 24)

Response parser casts string-or-number tool arguments ("007" becomes 7). Taken: PR #77457 by another contributor.

## vLLM #77489 (Dec 24)

Muse parsers lose a streamed tool call at the reasoning-to-tool handoff. Taken: PR #77492 by another contributor.

## vLLM #77571 (Dec 24)

Renderer ignores `decoder_start_token_id` in generation_config.json. Taken: PR #77586 by another contributor.

## vLLM #77675 (Dec 25)

Marlin GEMM on Turing can overwrite the bias with `use_fp32_reduce=False` (CUDA; needs a Colab T4 source build to check). Taken: PR #77828 by another contributor.

## vLLM #77872 (Dec 25)

Loading a LoRA adapter while the engine sleeps breaks wake_up. Taken: PR #77883 by another contributor.

## vLLM #77982 (Dec 26)

hunyuan_a13b tool parser loses a call when an argument contains `</tool_calls>`. Everything is in `issues/77982/`; start with its README.
