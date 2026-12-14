"""Compile triton_prefill_attention._fwd_kernel from main and from the fix for
an NVIDIA target, on a machine with no GPU, and compare the generated code."""
import importlib.util, os, re, sys
os.environ["CUDA_VISIBLE_DEVICES"] = ""
import vllm.platforms as P
P.vllm_version_matches_substr = lambda s: False
import triton
from triton.backends.compiler import GPUTarget
from triton.compiler import ASTSource

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

here = os.path.dirname(os.path.abspath(__file__))
mods = {n: load(f"{here}/tpa_{n}.py", f"tpa_{n}") for n in sys.argv[1:] or ["main", "fix", "fix2"]}

sig = {"Q": "*fp16", "K": "*fp16", "V": "*fp16", "Sinks": "*fp16", "sm_scale": "fp32",
       "B_Start_Loc": "*i32", "B_Seqlen": "*i32", "Out": "*fp16"}
for s in ["stride_qbs","stride_qh","stride_kbs","stride_kh","stride_vbs","stride_vh","stride_obs","stride_oh"]:
    sig[s] = "i32"

def compile_one(mod, cap, block, causal):
    const = dict(kv_group_num=1, BLOCK_M=block, BLOCK_DMODEL=128, BLOCK_DMODEL_TAIL=0,
                 BLOCK_N=block, IS_CAUSAL=causal, SLIDING_WINDOW_Q=0, SLIDING_WINDOW_K=0,
                 SINKS_BIAS_KEY0=False, USE_SINKS=False, Lk=128, HEAD_STRIDE_ALIGNED_8=False)
    s = dict(sig); s.update({k: "constexpr" for k in const})
    fn = mod._fwd_kernel
    src = ASTSource(fn=fn, signature=s, constexprs=const)
    return triton.compile(src, target=GPUTarget("cuda", cap, 32), options={"num_warps": 8, "num_stages": 1})

def count(ptx):
    lines = [l.split("//")[0].strip() for l in ptx.splitlines()]
    instr = lambda ls: [l for l in ls if l and l.endswith(";") and not l.startswith(("//", "."))]
    # loop body: from the label targeted by a backward branch to that branch
    labels = {l[:-1]: i for i, l in enumerate(lines) if l.startswith("$L") and l.endswith(":")}
    body = []
    for i, l in enumerate(lines):
        m = re.search(r"bra(?:\.uni)?\s+(\$L\w+);", l)
        if m and m.group(1) in labels and labels[m.group(1)] < i:
            body = lines[labels[m.group(1)]:i + 1]
    is64 = lambda l: re.search(r"\.(s|u|b)64|mul\.wide", l)
    a, b = instr(lines), instr(body)
    return len(a), sum(map(bool, map(is64, a))), len(b), sum(map(bool, map(is64, b)))

print("kernel variant: total PTX instr / 64-bit, loop-body PTX instr / 64-bit")
for cap in (75, 80, 90):
    for block in (64, 128):
        for causal in (True, False):
            parts = []
            for name, mod in mods.items():
                t, t64, l, l64 = count(compile_one(mod, cap, block, causal).asm["ptx"])
                parts.append(f"{name} {t}/{t64} loop {l}/{l64}")
            print(f"sm{cap} BLOCK={block} causal={causal}: " + " | ".join(parts))
