"""#74130 repro for context_attention_fwd: second sequence starts at a token
offset whose element offset (start * stride_qbs) crosses 2**31.

Interleaved QKV like the issue (32 heads x 128, stride(0) = 12288). Only 2 x 16
tokens are computed, so the cost is memory (~6 GB), not compute.
Run on CPU with TRITON_INTERPRET=1, or on a GPU.
"""
import os, sys
import torch

dev = sys.argv[1] if len(sys.argv) > 1 else "cpu"
if dev == "cpu":
    os.environ.setdefault("TRITON_INTERPRET", "1")
    from vllm.platforms import current_platform
    if not current_platform.device_type:
        current_platform.device_type = "cpu"
    # Source checkout without an installed vllm dist: keep Triton enabled.
    import vllm.platforms as _p
    _p.vllm_version_matches_substr = lambda s: False
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
from vllm.v1.attention.ops.triton_prefill_attention import context_attention_fwd

H, D, L = 32, 128, 16
STRIDE = 3 * H * D                       # 12288 elements per token row
S = int(os.environ.get("REPRO_START", (2**31) // STRIDE + 1))  # 174763: first start with S*STRIDE >= 2**31
T = S + L
torch.manual_seed(0)
qkv = torch.empty(T, STRIDE, dtype=torch.float16, device=dev)
for s0 in (0, S):                        # only the rows we use need values
    qkv[s0:s0 + L].normal_()
q = qkv[:, : H * D].view(T, H, D)
k = qkv[:, H * D : 2 * H * D].view(T, H, D)
v = qkv[:, 2 * H * D :].view(T, H, D)
assert q.stride(0) == STRIDE
o = torch.zeros(T, H, D, dtype=torch.float16, device=dev)
b_start = torch.tensor([0, S], dtype=torch.int32, device=dev)
b_len = torch.tensor([L, L], dtype=torch.int32, device=dev)

context_attention_fwd(q, k, v, o, b_start, b_len, max_input_len=L, is_causal=True)
if dev != "cpu":
    torch.cuda.synchronize()

def ref(s0):
    qs, ks, vs = (x[s0:s0 + L].transpose(0, 1).float() for x in (q, k, v))
    return torch.nn.functional.scaled_dot_product_attention(qs, ks, vs, is_causal=True).transpose(0, 1)

for name, s0 in (("control seq (offset 0)", 0), ("seq at offset >= 2**31", S)):
    err = (o[s0:s0 + L].float() - ref(s0)).abs().max().item()
    print(f"{name:26s} max|err| = {err:.4g}  {'OK' if err < 2e-2 else 'WRONG'}")
