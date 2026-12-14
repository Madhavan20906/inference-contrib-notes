"""#74130 repro for the three quantization kernels. Each input has its last row
(or last element) past 2**31 elements; the check compares that row with a torch
reference, plus row 0 as a control.

usage: python repro_quant.py {int8|mxfp8|relu2} [cpu|cuda]
int8 runs on CPU with TRITON_INTERPRET=1 (~7 GB RAM, ~11 min). mxfp8 and
relu2 need an FP8-capable GPU (SM89+ or ROCm).
"""
import os, sys
import torch

which = sys.argv[1]
dev = sys.argv[2] if len(sys.argv) > 2 else "cpu"
if dev == "cpu":
    os.environ.setdefault("TRITON_INTERPRET", "1")
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
    from vllm.platforms import current_platform
    if not current_platform.device_type:
        current_platform.device_type = "cpu"
    import vllm.platforms as _p
    _p.vllm_version_matches_substr = lambda s: False  # source checkout

N = 8192
M = 2**31 // N + 1          # 262145 rows: row M-1 starts at 2**31 elements
torch.manual_seed(0)

def fill(x):
    x[0].normal_(); x[-1].normal_(); return x

def report(name, err, tol):
    print(f"{name:28s} max|err| = {err:.4g}  {'OK' if err <= tol else 'WRONG'}")

if which == "int8":
    from vllm.model_executor.layers.quantization.utils import int8_utils as u
    if dev == "cpu":  # the interpreter has no libdevice.round; same rounding
        from vllm.triton_utils import tl, triton

        @triton.jit
        def _round_int8(x):
            return tl.where(x >= 0, tl.floor(x + 0.5), tl.ceil(x - 0.5)).to(tl.int8)

        u.round_int8 = _round_int8
    x = fill(torch.zeros(M, N, dtype=torch.float16, device=dev))
    xq, s = u.per_token_quant_int8(x)
    for name, r in (("row 0 (control)", 0), ("row 262144 (>= 2**31)", M - 1)):
        report(name, (xq[r].float() * s[r].float() - x[r].float()).abs().max().item(), 0.05)
elif which == "mxfp8":
    from vllm.model_executor.layers.quantization.utils import mxfp8_utils as u
    x = fill(torch.zeros(M, N, dtype=torch.bfloat16, device=dev))
    xq, s = u._mxfp8_e4m3_quantize_triton(x)
    for name, r in (("row 0 (control)", 0), ("row 262144 (>= 2**31)", M - 1)):
        scale = torch.exp2(s[r].float() - 127).repeat_interleave(32)
        report(name, ((xq[r].float() * scale) - x[r].float()).abs().max().item() / x[r].float().abs().max().item(), 0.07)
elif which == "relu2":
    from vllm.model_executor.layers.fusion import relu2_fp8_quant as u
    from types import SimpleNamespace
    x = fill(torch.zeros(M, N, dtype=torch.bfloat16, device=dev))
    lin = SimpleNamespace(input_scale=torch.tensor([0.05], dtype=torch.float32, device=dev))
    out = u.relu_squared_static_fp8_quant(x, lin).data
    for name, r in (("row 0 (control)", 0), ("row 262144 (>= 2**31)", M - 1)):
        ref = (torch.relu(x[r].float()) ** 2 / 0.05).clamp(-448, 448)
        report(name, ((out[r].float() - ref).abs() / (ref.abs() + 1)).max().item(), 0.07)
if dev != "cpu":
    torch.cuda.synchronize()
