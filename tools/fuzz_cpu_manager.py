import random, sys
from vllm.v1.kv_offload.base import ReqContext, StoreTrigger, make_offload_key, get_offload_group_idx
from vllm.v1.kv_offload.cpu.manager import CPUOffloadingManager

def check(m, tag):
    pol = m._policy
    chunks = {}
    for k in list(pol_keys(pol)):
        chunks[k] = pol.get(k)
    ev = sum(1 for c in chunks.values() if c.ref_cnt == 0)
    pend = sum(1 for c in chunks.values() if not c.is_ready)
    ids = [c.chunk_id for c in chunks.values()]
    assert len(ids) == len(set(ids)), (tag, "dup chunk ids")
    free = set(m._free_list)
    assert len(free) == len(m._free_list), (tag, "dup free")
    assert not (free & set(ids)), (tag, "free overlaps used", free & set(ids))
    assert free | set(ids) == set(range(m._num_allocated_chunks)), (tag, "leak", m._num_allocated_chunks, len(free), len(ids))
    assert m._num_evictable_cache_chunks == ev, (tag, "evictable", m._num_evictable_cache_chunks, ev)
    assert m._num_write_pending_chunks == pend, (tag, "pending", m._num_write_pending_chunks, pend)

def pol_keys(pol):
    for name in ("cache", "_cache", "t1", "t2", "_t1", "_t2", "blocks"):
        pass
    d = getattr(pol, "_chunks", None) or getattr(pol, "chunks", None)
    if d is not None: return list(d.keys())
    out = []
    for attr in vars(pol).values():
        if isinstance(attr, dict):
            for k, v in attr.items():
                if hasattr(v, "chunk_id"): out.append(k)
    return out

def run(seed, policy, thr):
    rng = random.Random(seed)
    m = CPUOffloadingManager(num_chunks=rng.randint(2, 8), cache_policy=policy, store_threshold=thr)
    keys = [make_offload_key(bytes([i]) * 4, rng.choice([0, 0, 1])) for i in range(16)]
    reqs = {}
    pending_stores = []  # (ctx, keys)
    pending_loads = []
    for step in range(200):
        op = rng.random()
        if op < 0.35 or not reqs:
            rid = f"r{rng.randint(0,4)}"
            if rid not in reqs:
                pos = {k: i * 16 for i, k in enumerate(rng.sample(keys, 8))}
                reqs[rid] = ReqContext(req_id=rid, _offload_key_positions=pos)
                m.on_new_request(reqs[rid])
            ctx = reqs[rid]
            ks = rng.sample(list(ctx._offload_key_positions), rng.randint(1, 4))
            out = m.prepare_store(ks, ctx, trigger=StoreTrigger.ON_COMPUTE if hasattr(StoreTrigger,'ON_COMPUTE') else list(StoreTrigger)[0], drain=rng.random() < 0.3)
            if out is not None and out.keys_to_store:
                pending_stores.append((ctx, list(out.keys_to_store)))
            check(m, ("store", step))
        elif op < 0.55 and pending_stores:
            ctx, ks = pending_stores.pop(rng.randrange(len(pending_stores)))
            m.complete_store(ks, ctx, trigger=list(StoreTrigger)[0], success=rng.random() < 0.85)
            check(m, ("cstore", step))
        elif op < 0.7:
            ctx = rng.choice(list(reqs.values()))
            ready = [k for k in ctx._offload_key_positions if m.lookup(k, ctx).name == "HIT"]
            if ready:
                ks = rng.sample(ready, rng.randint(1, len(ready)))
                m.prepare_load(ks, ctx)
                pending_loads.append((ctx, ks))
            check(m, ("load", step))
        elif op < 0.82 and pending_loads:
            ctx, ks = pending_loads.pop(rng.randrange(len(pending_loads)))
            m.complete_load(ks, ctx)
            check(m, ("cload", step))
        elif op < 0.9 and reqs:
            rid = rng.choice(list(reqs))
            if not any(c.req_id == rid for c, _ in pending_stores + pending_loads):
                m.on_request_finished(reqs.pop(rid))
                check(m, ("finish", step))
        else:
            m.on_schedule_end(None) if False else None

fails = 0
for policy in ("lru", "arc"):
    for thr in (0, 2):
        for seed in range(int(sys.argv[1]) if len(sys.argv) > 1 else 300):
            try:
                run(seed, policy, thr)
            except AssertionError as e:
                fails += 1
                if fails <= 8: print(policy, thr, seed, repr(e)[:300])
print("fails", fails)
