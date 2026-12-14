"""#74130: compile each kernel from main and from the fix for an NVIDIA
target on a machine with no GPU, and list the integer type of every pointer
offset (tt.addptr) in Triton's IR. A row-scaled offset that is i32 can wrap
past 2**31 elements; i64 cannot."""
import importlib.util, os, re, collections
os.environ["CUDA_VISIBLE_DEVICES"] = ""
import vllm.platforms as P
P.vllm_version_matches_substr = lambda s: False
import triton
from triton.backends.compiler import GPUTarget
from triton.compiler import ASTSource

here = os.path.dirname(os.path.abspath(__file__))

def load(stem, ver):
    spec = importlib.util.spec_from_file_location(f"{stem}_{ver}", f"{here}/{stem}_{ver}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def cx(sig, const):
    s = dict(sig); s.update({k: "constexpr" for k in const}); return s

KERNELS = {
    "per_token_quant_int8": ("int8_utils", lambda m: m._per_token_quant_int8,
        {"x_ptr": "*fp16", "xq_ptr": "*i8", "scale_ptr": "*fp32", "stride_x": "i32", "stride_xq": "i32", "N": "i32"},
        {"BLOCK": 8192}),
    "per_token_group_quant_int8 (off CUDA only)": ("int8_utils", lambda m: m._per_token_group_quant_int8,
        {"y_ptr": "*fp16", "y_q_ptr": "*i8", "y_s_ptr": "*fp32", "y_stride": "i32", "N": "i32", "eps": "fp32",
         "int8_min": "fp32", "int8_max": "fp32"}, {"BLOCK": 128}),
    "mxfp8 quant": ("mxfp8_utils", lambda m: m._mxfp8_quant_triton_kernel(),
        {"x_ptr": "*bf16", "xq_ptr": "*fp8e4nv", "s_ptr": "*u8", "M": "i32", "K": "i32",
         **{k: "i32" for k in ["sxm", "sxk", "sqm", "sqk", "ssm", "ssk"]}},
        {"BLOCK_M": 4, "BLOCK_K": 512, "FP8_MAX": 448.0, "TINY": 1.17e-38, "DEQUANT": False}),
    "relu2 fp8 quant": ("relu2_fp8_quant", lambda m: m._relu_squared_static_fp8_quant_kernel,
        {"x_ptr": "*bf16", "scale_ptr": "*fp32", "output_ptr": "*fp8e4nv", "num_elements": "i64"},
        {"FP8_MIN": -448.0, "FP8_MAX": 448.0, "BLOCK_SIZE": 1024}),
}

def ttir(fn, sig, const):
    # Only the first lowering (Triton IR) is needed; it is target-independent.
    from triton.compiler.compiler import make_backend
    from triton._C.libtriton import ir
    target = GPUTarget("cuda", 90, 32)
    backend = make_backend(target)
    src = ASTSource(fn=fn, signature=sig, constexprs=const)
    options = backend.parse_options({})
    ctx = ir.context(); ir.load_dialects(ctx); backend.load_dialects(ctx)
    codegen_fns = backend.get_codegen_implementation(options)
    module_map = backend.get_module_map()
    mod = src.make_ir(target, options, codegen_fns, module_map, ctx)
    stages = {}
    backend.add_stages(stages, options, src.language)
    return str(stages["ttir"](mod, {}))


import subprocess, sys
if len(sys.argv) == 1:  # each version in its own process: the modules register torch ops
    for ver in ("main", "fix"):
        subprocess.run([sys.executable, __file__, ver], check=True)
    sys.exit()
ver = sys.argv[1]
for name, (stem, get, sig, const) in KERNELS.items():
    if True:
        fn = get(load(stem, ver))
        fn = getattr(fn, "fn", fn) if not hasattr(fn, "arg_names") else fn
        kinds = collections.Counter(re.findall(r"tt\.addptr .*?: [^,]+, (?:tensor<[^>]*x)?(i32|i64)",
                                               ttir(fn, cx(sig, const), const)))
        print(f"{name:42s} {ver:4s}  pointer offsets: {dict(kinds)}")
