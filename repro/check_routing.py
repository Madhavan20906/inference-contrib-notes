# Run from a vLLM checkout: PYTHONPATH=. HF_HUB_OFFLINE=1 python check_routing.py
import sys, tempfile, transformers
from vllm.platforms import current_platform
if not current_platform.device_type: current_platform.device_type = "cpu"
from vllm.config import ModelConfig
cfgs = {
 "recurrent_gemma": transformers.RecurrentGemmaConfig(vocab_size=256, hidden_size=64, intermediate_size=128, num_hidden_layers=3, num_attention_heads=4, num_key_value_heads=1, lru_width=64),
 "zamba": transformers.ZambaConfig(vocab_size=256, hidden_size=64, intermediate_size=128, num_hidden_layers=4, num_attention_heads=4, num_key_value_heads=4, attn_layer_period=2, attn_layer_offset=1),
 "xlstm": transformers.xLSTMConfig(vocab_size=256, hidden_size=64, num_hidden_layers=2, num_heads=4),
}
for name, cfg in cfgs.items():
    cfg.architectures=[{'recurrent_gemma':'RecurrentGemmaForCausalLM','zamba':'ZambaForCausalLM','xlstm':'xLSTMForCausalLM'}[name]]
    d = tempfile.mkdtemp(); cfg.save_pretrained(d)
    try:
        mc = ModelConfig(model=d, tokenizer=None, skip_tokenizer_init=True, dtype="float32")
        print(f"{name:16s} -> {mc.architectures} resolved:", mc._model_info.architecture if hasattr(mc,'_model_info') else mc.architecture)
    except Exception as e:
        print(f"{name:16s} -> ERROR {type(e).__name__}: {str(e)[-400:]}")
