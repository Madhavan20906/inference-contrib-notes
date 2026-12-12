"""Randomized end-to-end fuzzer for vLLM v1 Scheduler + KV cache manager (CPU only).
Checks: after all requests finish/abort, every KV block is back in the free pool,
no block has ref_cnt>0, and scheduler bookkeeping is empty."""
import os, sys, random, traceback
sys.path.insert(0, "/home/claude/vllm-project/vllm")
sys.path.insert(0, "/home/claude/vllm-project/vllm/tests/v1/core")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
from vllm.platforms import current_platform
if not current_platform.device_type:
    current_platform.device_type = "cpu"  # test-only: UnspecifiedPlatform in this sandbox
from tests.v1.core.utils import create_scheduler, EOS_TOKEN_ID
from vllm.sampling_params import SamplingParams
from vllm.utils.hashing import get_hash_fn_by_name
from vllm.v1.core.kv_cache_utils import get_request_block_hasher, init_none_hash
from vllm.v1.outputs import ModelRunnerOutput
from vllm.v1.request import Request, RequestStatus

def mkreq(rng, sched, i, prefixes):
    bs = sched.vllm_config.cache_config.block_size
    n = rng.randint(1, 300)
    if prefixes and rng.random() < 0.6:
        p = rng.choice(prefixes)
        toks = p[: rng.randint(1, len(p))] + rng.choices(range(100), k=rng.randint(0, 40))
    else:
        toks = rng.choices(range(100), k=n)
        prefixes.append(toks)
    toks = toks[:1000] or [1]
    sp = SamplingParams(ignore_eos=rng.random() < 0.5, max_tokens=rng.randint(1, 120))
    sp.update_from_generation_config({}, EOS_TOKEN_ID)
    hf = get_hash_fn_by_name(sched.vllm_config.cache_config.prefix_caching_hash_algo)
    init_none_hash(hf)
    return Request(request_id=f"r{i}", prompt_token_ids=toks, sampling_params=sp,
                   pooling_params=None, arrival_time=rng.random(),
                   priority=rng.randint(-2, 2),
                   block_hasher=get_request_block_hasher(bs, hf))

def mock_exec(rng, so, nspec):
    ids = [r.req_id for r in so.scheduled_new_reqs] + list(so.scheduled_cached_reqs.req_ids)
    out = []
    for rid in ids:
        k = 1 + (rng.randint(0, nspec) if nspec else 0)
        out.append([EOS_TOKEN_ID if rng.random() < 0.03 else rng.randint(0, 99) for _ in range(k)])
    return ModelRunnerOutput(req_ids=ids, sampled_token_ids=out, logprobs=None,
                             prompt_logprobs_dict={}, pooler_output=[])

def check_drained(sched):
    assert not sched.requests, f"requests left {list(sched.requests)[:5]}"
    assert len(sched.running) == 0 and len(sched.waiting) == 0
    for bp_owner in [sched.kv_cache_manager]:
        bp = bp_owner.block_pool
        total = bp.num_gpu_blocks - 1  # null block
        free = bp.get_num_free_blocks()
        assert free == total, f"leak: free={free} total={total}"
        bad = [b.block_id for b in bp.blocks if not b.is_null and b.ref_cnt != 0]
        assert not bad, f"ref_cnt!=0 blocks {bad[:10]}"

def run(seed, cfg):
    rng = random.Random(seed)
    random.seed(seed)
    sched = create_scheduler(max_num_seqs=cfg["seqs"], num_blocks=cfg["blocks"],
                             max_num_batched_tokens=cfg["mbt"],
                             enable_prefix_caching=cfg["apc"],
                             long_prefill_token_threshold=cfg["lpt"],
                             num_speculative_tokens=cfg["nspec"],
                             scheduling_policy=cfg["policy"],
                             max_model_len=2048)
    prefixes, i = [], 0
    for step in range(cfg["steps"]):
        if step < cfg["steps"] - 400:
            for _ in range(rng.choice([0, 0, 1, 2])):
                sched.add_request(mkreq(rng, sched, i, prefixes)); i += 1
            if sched.requests and rng.random() < 0.08:
                rid = rng.choice(list(sched.requests))
                sched.finish_requests(rid, RequestStatus.FINISHED_ABORTED)
        so = sched.schedule()
        mo = mock_exec(rng, so, cfg["nspec"])
        sched.update_from_output(so, mo)
        if cfg["nspec"]:
            from vllm.v1.outputs import DraftTokenIds
            ids = list(mo.req_ids)
            sched.update_draft_token_ids(DraftTokenIds(req_ids=ids,
                draft_token_ids=[[rng.randint(0, 99) for _ in range(rng.randint(0, cfg["nspec"]))] for _ in ids]))
    # drain: abort remaining
    rem = list(sched.requests)
    if rem:
        sched.finish_requests(rem, RequestStatus.FINISHED_ABORTED)
    so = sched.schedule(); sched.update_from_output(so, mock_exec(rng, so, 0))
    check_drained(sched)

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    fails = 0
    for seed in range(n):
        rng = random.Random(10_000 + seed)
        cfg = dict(seqs=rng.choice([4, 16, 64]), blocks=rng.choice([60, 200, 2000]),
                   mbt=rng.choice([256, 2048]), apc=rng.random() < 0.7,
                   lpt=rng.choice([0, 64]), nspec=rng.choice([None, None, 2]),
                   policy=rng.choice(["fcfs", "priority"]), steps=rng.choice([600, 1500]))
        if cfg["mbt"] < 2048: cfg["mbt"] = 2048  # >= max_model_len
        try:
            run(seed, cfg)
        except Exception as e:
            fails += 1
            print("FAIL seed", seed, cfg, repr(e)[:300]); traceback.print_exc(limit=3)
    print("done", n, "fails", fails)
