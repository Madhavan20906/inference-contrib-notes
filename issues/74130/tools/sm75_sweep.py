"""Compile vLLM's triton_prefill_attention._fwd_kernel for sm75 (T4) for every
existing-test config and report shared memory vs the T4's 64 KiB limit."""
import importlib.util, os, sys
os.environ["CUDA_VISIBLE_DEVICES"] = ""
import triton
from triton.backends.compiler import GPUTarget
from triton.compiler import ASTSource
path = sys.argv[1]
spec = importlib.util.spec_from_file_location("tpa", path)
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
T4_SMEM = 65536
def block_for(dt, D):
    el = 4 if dt == "fp32" else 2
    b = 32 if dt == "fp32" else 64          # get_block_size on sm75
    if D >= 512: b = min(b, 32)
    d2 = triton.next_power_of_2(D)
    while b > 16 and el * b * (2 * d2 + b) > T4_SMEM: b //= 2
    return b
def comp(dt, D, hkv, causal, swq, swk):
    ty = {"fp32": "*fp32", "bf16": "*bf16"}[dt]
    sig = {"Q": ty, "K": ty, "V": ty, "Sinks": ty, "sm_scale": "fp32",
           "B_Start_Loc": "*i32", "B_Seqlen": "*i32", "Out": ty}
    for s in ["stride_qbs","stride_qh","stride_kbs","stride_kh","stride_vbs","stride_vh","stride_obs","stride_oh"]:
        sig[s] = "i32"
    B = block_for(dt, D)
    const = dict(kv_group_num=32 // hkv, BLOCK_M=B, BLOCK_DMODEL=triton.next_power_of_2(D),
                 BLOCK_DMODEL_TAIL=0, BLOCK_N=B, IS_CAUSAL=causal, SLIDING_WINDOW_Q=swq,
                 SLIDING_WINDOW_K=swk, SINKS_BIAS_KEY0=False, USE_SINKS=False, Lk=D,
                 HEAD_STRIDE_ALIGNED_8=False)
    s = dict(sig); s.update({k: "constexpr" for k in const})
    try:
        k = triton.compile(ASTSource(fn=m._fwd_kernel, signature=s, constexprs=const),
                           target=GPUTarget("cuda", 75, 32),
                           options={"num_warps": 4 if D <= 64 else 8, "num_stages": 1})
        return B, k.metadata.shared, None
    except Exception as e:
        return B, None, type(e).__name__ + ": " + str(e).splitlines()[0][:80]
over = []
cases = []
for dt in ("fp32", "bf16"):
    for D in (64, 72, 80, 96, 128, 256, 512):
        for causal in (True, False):
            for hkv in (32, 8):
                cases.append(("test_context_attention", dt, D, hkv, causal, 0, 0))
    for D in (64, 72, 80, 96, 128):
        for sw in ((32, 32), (32, 0), (0, 32)):
            for hkv in (32, 8):
                cases.append(("sliding_window", dt, D, hkv, False, *sw))
seen = {}
for c in cases:
    key = c[1:]
    if key[:4] + key[4:] not in seen:
        seen[key] = comp(c[1], c[2], c[3], c[4], c[5], c[6])
    B, sh, err = seen[key]
    bad = err is not None or sh > T4_SMEM
    if bad: over.append((c, B, sh, err))
print(f"{len(cases)} attention test cases; {len(over)} need more than 64 KiB shared memory or fail to compile on sm75")
import collections
g = collections.Counter((c[0], c[1], c[2], B, sh) for c, B, sh, err in over)
for (t, dt, D, B, sh), n in sorted(g.items()):
    print(f"  {n:2d} x {t} {dt} D={D} BLOCK={B} shared={sh}")
for c, B, sh, err in over:
    if err: print("  ERR", c, err)
