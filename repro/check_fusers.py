import torch, sys
from vllm.platforms import current_platform
if not current_platform.device_type: current_platform.device_type = "cpu"
from transformers import AutoConfig, AutoModel
from vllm.model_executor.models.transformers.fusers import AttentionFuser
for mt in ["recurrent_gemma","zamba","xlstm","bailing_hybrid","inkling2_text","inkling2_loop_text","lara_mini","llama"]:
    try:
        cfg = AutoConfig.for_model(mt)
        for k,v in dict(hidden_size=64, intermediate_size=128, vocab_size=128).items():
            if hasattr(cfg,k): setattr(cfg,k,v)
        with torch.device("meta"):
            m = AutoModel.from_config(cfg)
    except Exception as e:
        print(f"{mt:20s} build failed: {type(e).__name__} {str(e)[:150]}"); continue
    tc = m.config.get_text_config() if hasattr(m.config,"get_text_config") else m.config
    n = getattr(tc,"num_hidden_layers",None)
    idx=set(); 
    for name, mod in m.named_modules():
        f = AttentionFuser.match(None, mod)
        if f is not None:
            i = f.layer_index(mod, "model."+name)
            idx.add(i)
    missing = [i for i in range(n or 0) if i not in idx]
    print(f"{mt:20s} layers={n} attn_layers={len(idx)} missing={missing[:8]}{'...' if len(missing)>8 else ''} -> {'LOUD ERROR' if missing else 'PASSES GUARD'}")
