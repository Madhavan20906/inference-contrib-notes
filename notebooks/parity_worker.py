"""Run one model through HF transformers and vLLM (greedy + top-5 logprobs) and write JSON."""
import gc, json, sys, time, traceback

model_id, out_path = sys.argv[1], sys.argv[2]
PROMPTS = [
    "The capital of France is",
    "def fibonacci(n):\n    ",
    "In 1969, the first humans to walk on the Moon were",
    "Here is a short poem about the sea:\n",
]
MAX_NEW, TOPK = 32, 5
res = {"model": model_id}

def hf_run():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForCausalLM.from_pretrained(model_id, dtype=torch.float16).cuda().eval()
    outs = []
    for p in PROMPTS:
        ids = tok(p, return_tensors="pt").input_ids.cuda()
        g = model.generate(ids, max_new_tokens=MAX_NEW, do_sample=False,
                           output_scores=True, return_dict_in_generate=True)
        toks = g.sequences[0, ids.shape[1]:].tolist()
        tops = []
        for s in g.scores:
            lp = torch.log_softmax(s[0].float(), -1)
            v, i = lp.topk(TOPK)
            tops.append(dict(zip(map(int, i.tolist()), map(float, v.tolist()))))
        outs.append({"prompt_ids": ids[0].tolist(), "tokens": toks, "top": tops,
                     "text": tok.decode(toks)})
    res["hf_class"] = type(model).__name__
    del model; gc.collect(); torch.cuda.empty_cache()
    return outs

def vllm_run(hf_outs):
    from vllm import LLM, SamplingParams
    from vllm.inputs import TokensPrompt
    llm = LLM(model=model_id, dtype="float16", enforce_eager=True,
              max_model_len=1024, gpu_memory_utilization=0.6, seed=0)
    sp = SamplingParams(temperature=0, max_tokens=MAX_NEW, logprobs=TOPK)
    gens = llm.generate([TokensPrompt(prompt_token_ids=o["prompt_ids"]) for o in hf_outs], sp)
    outs = []
    for g in gens:
        c = g.outputs[0]
        tops = [{int(k): float(v.logprob) for k, v in d.items()} for d in c.logprobs]
        outs.append({"tokens": list(c.token_ids), "top": tops, "text": c.text})
    return outs

def compare(h, v):
    """Like vLLM's check_logprobs_close: equal up to the first divergence, where each
    side's chosen token must be in the other side's top-k."""
    rows = []
    for i, (a, b) in enumerate(zip(h, v)):
        div = next((j for j, (x, y) in enumerate(zip(a["tokens"], b["tokens"])) if x != y), None)
        ok = True
        if div is not None:
            ok = a["tokens"][div] in b["top"][div] and b["tokens"][div] in a["top"][div]
        # max |logprob diff| on the shared prefix for the chosen token
        n = div if div is not None else min(len(a["tokens"]), len(b["tokens"]))
        d = max((abs(a["top"][j].get(a["tokens"][j], -99) - b["top"][j].get(a["tokens"][j], -99))
                 for j in range(n)), default=0.0)
        rows.append({"prompt": i, "first_divergence": div, "close": ok,
                     "max_logprob_diff": round(d, 4), "hf": a["text"], "vllm": b["text"]})
    return rows

try:
    t = time.time(); hf = hf_run(); res["hf_s"] = round(time.time() - t, 1)
except Exception:
    res["status"] = "hf_failed"; res["error"] = traceback.format_exc()[-3000:]
    json.dump(res, open(out_path, "w")); sys.exit(0)
try:
    t = time.time(); v = vllm_run(hf); res["vllm_s"] = round(time.time() - t, 1)
    res["rows"] = compare(hf, v)
    res["status"] = "match" if all(r["close"] for r in res["rows"]) else "MISMATCH"
except Exception:
    res["status"] = "VLLM_FAILED"; res["error"] = traceback.format_exc()[-3000:]
json.dump(res, open(out_path, "w"), indent=1)
