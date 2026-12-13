"""Show that RecurrentGemma's recurrent layers give wrong output when called the way
vLLM's Transformers backend calls every model: use_cache=False, all scheduled tokens of
all requests packed into one [1, num_tokens] row, decode steps fed only the new token.

Pure Hugging Face, CPU, tiny random weights. Compares the hidden state that the first
recurrent block (temporal_block of layer 0) produces for given tokens:
  reference : the request run alone, whole prompt at once (what HF itself computes)
  decode    : the last token fed alone, as a vLLM decode step would
  packed    : request B packed after request A in one row, as a vLLM batch would
"""
import torch
from transformers import RecurrentGemmaConfig, RecurrentGemmaForCausalLM

torch.manual_seed(0)
cfg = RecurrentGemmaConfig(vocab_size=256, hidden_size=64, intermediate_size=128,
                           num_hidden_layers=3, num_attention_heads=4, num_key_value_heads=1,
                           lru_width=64, attention_window_size=16, conv1d_width=4,
                           block_types=["recurrent", "recurrent", "attention"])
model = RecurrentGemmaForCausalLM(cfg).eval()
block = model.model.layers[0].temporal_block  # RecurrentGemmaRecurrentBlock
emb = model.model.embed_tokens

def run(ids):
    x = emb(torch.tensor([ids])) * cfg.hidden_size ** 0.5
    pos = torch.arange(len(ids))[None]
    with torch.no_grad():
        return block(x, pos, None, use_cache=False)[0][0]

a = [5, 17, 99, 3, 42, 8, 61, 200]
b = [7, 33, 150, 9, 77, 12]

ref_a = run(a)
dec_last = run(a[-1:])
d1 = (ref_a[-1] - dec_last[0]).abs().max().item()

ref_b = run(b)
packed = run(a + b)[len(a):]
d2 = (ref_b - packed).abs().max().item()

scale = ref_a.abs().max().item()
print(f"output scale                          : {scale:.4f}")
print(f"decode step vs reference (last token) : max |diff| = {d1:.4f}")
print(f"request B packed after A vs alone     : max |diff| = {d2:.4f}")
print("STATE LOST" if d1 > 1e-3 else "ok", "|", "STATE LEAKS ACROSS REQUESTS" if d2 > 1e-3 else "ok")
