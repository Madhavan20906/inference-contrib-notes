# Issue landscape (scanned 2026-12-12)

## Numbers
- Open PRs right now: vLLM about 9,000, SGLang about 7,300.
- Since 2026-11-11: vLLM merged about 1,700 PRs and closed about 660 unmerged; SGLang merged about 2,070 and closed about 860 unmerged.
- Of 96 open scheduler / KV-cache / radix-cache / mem-cache issues created after 2026-11-10 (hardware-specific ones filtered out), 88 already have at least one PR that mentions them. Raw data: `data/issue-scan-2026-12-12.tsv` (first column = number of PRs mentioning the issue).
- Older `good first issue` items have several closed attempts each (SGLang #9889, #6357, #5979, #12562, #6531 among them).

The 8 with no PR are mostly GPU- or model-specific (GB10 FA4 failure, Qwen3.5 GDN logprob drift, HiSparse P/D on hybrid models) or design issues owned by an active contributor.

## Checked by hand and ruled out
| Issue | Reason |
|---|---|
| vLLM #73756 (CPU offload store sizing) | Reporter says they are sending the PR |
| vLLM #71499 | Not reproducible on current main |
| vLLM #60552 (reset_prefix_cache raises with remote KV) | PRs #60573, #70763 |
| vLLM #63465 | PR #63464 |
| vLLM #72619 (fp8_e5m2 query quant assert) | Real bug, claimed in thread; related PRs #65700, #71013 |
| vLLM #40004 (priority preemption) | 4 open PRs |
| vLLM PriorityRequestQueue perf | 3 earlier lazy-deletion PRs closed (#39495, #42015, #43101); #67766 open |
| SGLang #48623 | PRs #49974, #48939, #38371 |
| SGLang #56109 (HiCache stale KV after weight update) | PR #56127 |
| SGLang #57157 | Looks fixed on main |
| SGLang #56396 (linker prefetch eviction) | Design issue owned by an active contributor; needs GPU + Mooncake |

## Bug hunting by randomized tests (CPU)
- `tools/fuzz_cpu_manager.py`: 200 seeds x {LRU, ARC} x store_threshold {0, 2} against vLLM's `CPUOffloadingManager`, checking chunk-id uniqueness, free list consistency and evictable / pending counters. 0 failures.
- `tools/fuzz_scheduler.py`: 60 randomized runs of the v1 `Scheduler` with prefix caching on/off, FCFS and priority, chunked prefill, n-gram spec decode, small KV pools (preemption heavy) and random aborts. After draining, checks every block is free and no ref count is left. 0 failures.

Conclusion: the core scheduler and offload paths are well covered upstream. New bugs in these areas tend to need a GPU, a specific model, or a distributed setup.
