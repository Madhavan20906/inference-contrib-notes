"""Run the new test's cases on CPU with TRITON_INTERPRET=1. The test skips
without a GPU, and vllm.triton_utils hands out a placeholder when no GPU is
present, so load metadata.py with the real triton instead."""
import itertools, sys, types
sys.path.insert(0, ".")
src = open("vllm/v1/attention/ops/metadata.py").read().replace(
    "from vllm.triton_utils import tl, triton",
    "import triton\nimport triton.language as tl")
mod = types.ModuleType("metadata_cpu"); exec(compile(src, "metadata.py", "exec"), mod.__dict__)
import tests.v1.attention.test_token_to_req_indices as t
t.DEVICE_TYPE = "cpu"
t.compute_token_to_req_indices = mod.compute_token_to_req_indices
fails = 0
for q, step in itertools.product([[2, 3, 3, 2], [1] * 300, [0, 5, 0, 4]], [1, 2, 3]):
    try:
        t.test_token_to_req_indices_strided_out(q, step)
        print("PASS", len(q), step)
    except AssertionError as e:
        fails += 1
        print("FAIL", len(q), step, str(e).splitlines()[0][:100])
print("fails:", fails)
