"""Builds kaggle_74130_t4.ipynb and colab_74130_t4.ipynb from the files next to
it, so the patch and scripts embedded in the notebooks always match the repo.

usage: python tools/make_notebook.py   (run from issues/74130)
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent.parent
FALLBACK_BASE = "bded28aa0650f16a05562736c4be4169a804b146"


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src.strip("\n").splitlines(True)}


def code(src):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": src.strip("\n").splitlines(True)}


def writefile(name):
    body = (HERE / name).read_text()
    return code(f"%%writefile @@W@@/{name}\n{body}")


cells = [
md("""
# vLLM #74130 on a @@PLATFORM@@ T4: before the fix, after the fix, timing

@@SETTINGS@@
Most of the time goes to installing vLLM.

The last cell prints a **Result** block. Copy it into `PR.md` where it says
`[FILL: paste the Result block ...]`. If anything goes wrong,
the cell that failed prints `NEXT STEP:` with what to do.

What it checks:
1. On current vLLM main, prefill attention and `per_token_quant_int8` break on a tensor whose
   last row starts past 2**31 elements (illegal memory access or a wrong row).
2. With `fix-74130.patch` applied, both give the right answer and the new tests pass.
3. Timing of both kernels on normal shapes, before and after.

The two FP8 kernels (mxfp8, relu2) need SM89+/SM90 and can't run on a T4. Their tests run in
vLLM's own CI. Each GPU run goes in its own process, because an illegal memory access kills
the CUDA context.
"""),
code(r'''
import os, re, subprocess, sys, json, shutil

class Stop(RuntimeError):
    pass

def fail(problem, next_step):
    msg = f"\n{'=' * 70}\nPROBLEM: {problem}\nNEXT STEP: {next_step}\n{'=' * 70}"
    print(msg)
    raise Stop(problem)

def sh(cmd, cwd=None, timeout=3600):
    p = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout + p.stderr)

rc, out = sh("nvidia-smi --query-gpu=name,memory.total,memory.free --format=csv,noheader,nounits")
if rc != 0:
    fail("No GPU is attached to this notebook.", "@@NOGPU@@")
gpu_name, mem_total, mem_free = [s.strip() for s in out.strip().splitlines()[0].split(",")]
print(f"GPU: {gpu_name}, {mem_total} MiB total, {mem_free} MiB free")
if int(mem_free) < 9000:
    fail(f"Only {mem_free} MiB of GPU memory is free; the repros need about 9 GB.",
         "@@RESTART@@")
if "T4" not in gpu_name:
    print(f"Note: this is a {gpu_name}, not a T4. That's fine; the Result block names the GPU.")
rc, out = sh("git ls-remote https://github.com/vllm-project/vllm.git HEAD", timeout=60)
if rc != 0:
    fail("This notebook can't reach GitHub.",
         "@@NONET@@")
print("Python", sys.version.split()[0], "| internet OK")
'''),
md("## 1. Files (the patch and the scripts)"),
writefile("fix-74130.patch"),
writefile("repro_prefill_attn.py"),
writefile("repro_quant.py"),
writefile("bench_74130.py"),
md("""
## 2. Install vLLM main without compiling

`VLLM_USE_PRECOMPILED=1` downloads prebuilt binaries and installs the Python source in
editable mode, so the patch can be applied in place later. If no prebuilt wheel exists for
today's main, the cell falls back to the commit the patch was written on.
"""),
code(rf'''
REPO = "@@W@@/vllm"
FALLBACK_BASE = "{FALLBACK_BASE}"
PATCH = "@@W@@/fix-74130.patch"

if not os.path.isdir(REPO):
    rc, out = sh(f"git clone -q https://github.com/vllm-project/vllm.git {{REPO}}", timeout=1200)
    if rc != 0:
        fail("git clone of vLLM failed:\n" + out[-1500:], "Run this cell again; if it fails twice, send me this output.")

def try_install(commit):
    sh("git reset -q --hard && git clean -qfd vllm tests", cwd=REPO)
    rc, out = sh(f"git checkout -q {{commit}}", cwd=REPO)
    if rc != 0:
        return False, out
    marker = f"@@W@@/.vllm-installed-{{commit}}"
    if os.path.exists(marker):
        ok, info = check_install()
        if ok:
            print(f"vLLM at {{commit[:10]}} is already installed; skipping the install.")
            return ok, info
    rc, out = sh(f"git apply --check {{PATCH}}", cwd=REPO)
    if rc != 0:
        return False, "fix-74130.patch does not apply to this commit:\n" + out
    print(f"Installing vLLM at {{commit[:10]}} (prebuilt binaries)...")
    sh(f"{{sys.executable}} -m pip install -q uv")
    rc, out = sh(f"VLLM_USE_PRECOMPILED=1 {{sys.executable}} -m uv pip install --system -q -e .", cwd=REPO, timeout=3600)
    if rc != 0:
        print("uv install failed, trying pip:\n" + out[-800:])
        rc, out = sh(f"VLLM_USE_PRECOMPILED=1 {{sys.executable}} -m pip install -q -e .", cwd=REPO, timeout=3600)
    if rc != 0:
        return False, out[-3000:]
    ok, info = check_install()
    if ok:
        open(marker, "w").close()
    return ok, info

def check_install():
    # CUDA builds ship vllm._C_stable_libtorch (there is no vllm._C on CUDA any more).
    rc, out2 = sh(f"{{sys.executable}} -c 'import torch, triton, vllm, vllm._C_stable_libtorch; "
                  f"import vllm.v1.attention.ops.triton_prefill_attention, "
                  f"vllm.model_executor.layers.quantization.utils.int8_utils; "
                  f"print(vllm.__version__, torch.__version__, triton.__version__, torch.cuda.is_available())'", cwd="/")
    if rc != 0 or not out2.strip().endswith("True"):
        return False, out2[-3000:]
    return True, out2.strip().splitlines()[-1]

sh("git fetch -q origin main", cwd=REPO)
main_head = sh("git rev-parse origin/main", cwd=REPO)[1].strip()
ok, info = try_install(main_head)
BASE = main_head
if not ok:
    print("Install at today's main failed, last lines:\n" + info[-1200:])
    print(f"\nFalling back to {{FALLBACK_BASE[:10]}}...")
    ok, info = try_install(FALLBACK_BASE)
    BASE = FALLBACK_BASE
if not ok:
    fail("vLLM could not be installed:\n" + info[-2000:],
         "Send me this whole cell's output. Don't open the PR with [FILL] lines left.")
vllm_ver, torch_ver, triton_ver, _ = info.split()
BASE_SHORT = BASE[:8]
print(f"OK: vLLM {{vllm_ver}} at {{BASE_SHORT}}, torch {{torch_ver}}, triton {{triton_ver}}")
'''),
md("## 3. Helpers"),
code(r'''
def run(*args, timeout=1800):
    p = subprocess.run([sys.executable, *args], capture_output=True, text=True,
                       timeout=timeout, cwd=REPO)
    out = (p.stdout + p.stderr).strip()
    keep = [l for l in out.splitlines() if "Warning" not in l and "warn(" not in l]
    print(f"$ {' '.join(os.path.basename(a) for a in args)}  -> exit {p.returncode}")
    print("\n".join(keep[-8:]))
    return p.returncode, out

def classify(rc, out):
    """Short status for the PR table."""
    if rc != 0:
        low = out.lower()
        if "illegal memory access" in low:
            return "illegal memory access"
        if "out of memory" in low:
            return "OOM (not a result)"
        if rc < 0 or rc == 139:
            return f"crash (signal {-rc if rc < 0 else 11})"
        return f"error (exit {rc})"
    if "WRONG" in out:
        return "wrong output past 2**31"
    if "OK" in out:
        return "OK"
    return "no result"

def pytest_summary(args, timeout=3600):
    """Run pytest; install a missing test dependency and retry (up to 3 times)."""
    for _ in range(4):
        rc, out = sh(f"{sys.executable} -m pytest -q -rs {args}", cwd=REPO, timeout=timeout)
        m = re.search(r"No module named '([\w\.]+)'", out)
        if m and rc != 0 and "passed" not in out:
            mod = m.group(1).split(".")[0]
            print(f"installing missing test dependency: {mod}")
            sh(f"{sys.executable} -m pip install -q {mod}")
            continue
        break
    lines = [l for l in out.splitlines() if re.search(r"\d+ (passed|failed|skipped|error)", l)]
    print(out[-2500:])
    return rc, (lines[-1].strip("= ").strip() if lines else f"no summary (exit {rc})")

def failed_tests(args, timeout=3600):
    """Run pytest and return (summary line, {failing test id: first error line})."""
    rc, out = sh(f"{sys.executable} -m pytest -q -rf --tb=line -p no:cacheprovider {args}",
                 cwd=REPO, timeout=timeout)
    fails = {}
    for line in out.splitlines():
        m = re.match(r"FAILED (\S+)(?: - (.*))?", line)
        if m:
            fails[m.group(1)] = (m.group(2) or "(no message)").strip()[:150]
    lines = [l for l in out.splitlines() if re.search(r"\d+ (passed|failed|skipped|error)", l)]
    summary = lines[-1].strip("= ").strip() if lines else f"no summary (exit {rc})"
    if not lines:
        print(out[-2500:])
    print(summary)
    return summary, fails

OLD_TESTS = ("tests/kernels/attention/test_triton_prefill_attention.py "
             "tests/kernels/quantization/test_int8_kernel.py -k 'not int64'")

results = {}
'''),
md("## 4. Before the fix"),
code(r'''
results["attn_before"] = classify(*run("@@W@@/repro_prefill_attn.py", "cuda"))
results["int8_before"] = classify(*run("@@W@@/repro_quant.py", "int8", "cuda"))
print(results)
if "OOM" in results["attn_before"] + results["int8_before"]:
    fail("A repro ran out of GPU memory, so the before/after table would be wrong.",
         "Restart the session and Run all; if it repeats, send me this output.")
'''),
md("Expected: an illegal memory access or a wrong row past 2**31, not OK."),
code(r'''
def bench(label):
    rc, out = run("@@W@@/bench_74130.py", label)
    rows = [json.loads(l) for l in out.splitlines() if l.startswith("{")]
    if not rows:
        fail(f"The {label} timing run printed nothing:\n" + out[-1500:], "Send me this output.")
    return rows
before = bench("before")
'''),
md("The existing tests for these two kernels, on main. Some can fail on a T4 even without the fix; what matters is that the fix adds no new failures."),
code(r'''
results["old_before"], fails_before = failed_tests(OLD_TESTS)
'''),
md("## 5. Apply the fix"),
code(r'''
rc, out = sh(f"git apply {PATCH} && git status --short", cwd=REPO)
print(out)
if rc != 0:
    fail("The patch did not apply:\n" + out, "Send me this output.")
'''),
code(r'''
results["attn_after"] = classify(*run("@@W@@/repro_prefill_attn.py", "cuda"))
results["int8_after"] = classify(*run("@@W@@/repro_quant.py", "int8", "cuda"))
print(results)
'''),
md("Expected: OK for both."),
code(r'''
NEW_TESTS = ("tests/kernels/attention/test_triton_prefill_attention.py "
             "tests/kernels/quantization/test_int8_kernel.py "
             "tests/kernels/quantization/test_mxfp8_triton_quant.py "
             "tests/kernels/test_relu2_fp8_quant.py -k int64")
rc_new, results["new_tests"] = pytest_summary(NEW_TESTS)
'''),
md("Expected on a T4: the attention and int8 tests pass; the FP8 ones skip. Then the same existing tests as before, now with the fix:"),
code(r'''
results["old_after"], fails_after = failed_tests(OLD_TESTS)
new_fails = sorted(set(fails_after) - set(fails_before))
fixed = sorted(set(fails_before) - set(fails_after))
print(f"main: {results['old_before']}\nwith fix: {results['old_after']}")
print(f"fail only with the fix: {len(new_fails)} | fail on main too: {len(set(fails_after) & set(fails_before))}")
for n in new_fails:
    print("  NEW FAILURE:", n, "->", fails_after[n])
groups = {}
for n in sorted(set(fails_after) & set(fails_before)):
    groups.setdefault(re.sub(r"\d+(\.\d+)?", "N", fails_after[n]), []).append(n)
for msg, ns in sorted(groups.items(), key=lambda x: -len(x[1])):
    print(f"  {len(ns):3d} fail on main too: {msg}  (e.g. {ns[0].split('::', 1)[-1]})")
results["old_both"] = len(set(fails_after) & set(fails_before))
'''),
md("## 6. Timing"),
code(r'''
after = bench("after")
b = {r["case"]: r["ms"] for r in before}
a = {r["case"]: r["ms"] for r in after}
timing = [(c, b[c], a[c], (a[c] / b[c] - 1) * 100) for c in b if c in a]
print(f"{'case':44s} {'before':>9s} {'after':>9s} {'change':>8s}")
for c, x, y, d in timing:
    print(f"{c:44s} {x:9.3f} {y:9.3f} {d:+7.1f}%")
'''),
md("If a number moves by more than about 3%, run this cell and the one above again: T4 clocks vary between runs."),
md("## 7. Result block for PR.md"),
code(r'''
def result_block(gpu, base, torch_v, triton_v, r, timing_rows):
    timing = ["    | case | before (ms) | after (ms) | change |", "    |---|---|---|---|"]
    for case, x, y, d in timing_rows:
        timing.append(f"    | {case} | {x:.3f} | {y:.3f} | {d:+.1f}% |")
    return "\n".join([
        "### Result",
        "",
        f"- **Fails before, passes after**, on a {gpu} (vLLM main `{base}`, torch {torch_v}, triton {triton_v}):",
        "",
        "  | Repro | main | this PR |",
        "  |---|---|---|",
        f"  | prefill attention, sequence at token 174,763 | {r['attn_before']} | {r['attn_after']} |",
        f"  | `per_token_quant_int8`, (262145, 8192) | {r['int8_before']} | {r['int8_after']} |",
        "",
        f"- **New tests on the {gpu}:** `{r['new_tests']}`. The mxfp8 test needs SM89+ and runs in the "
        "L4 quantization step; the relu2 test needs SM90, like the rest of that file.",
        f"- **Existing tests** for the touched kernels, same {gpu}: main `{r['old_before']}`; with this PR "
        f"`{r['old_after']}`. No test fails only with this PR"
        + (f"; the {r['old_both']} failures also fail on unpatched main on this GPU." if r['old_both'] else "."),
        "- **Performance:**",
        "  - Compiled for sm75, sm80 and sm90, the prefill-attention KV loop is unchanged (within ±2 PTX "
        "instructions). The extra int64 math is in the prologue and epilogue, once per program.",
        f"  - {gpu} timing with `triton.testing.do_bench`, before → after:",
        "",
        *timing,
    ])

block = result_block(gpu_name, BASE_SHORT, torch_ver, triton_ver, results, timing)
open("@@W@@/RESULT-BLOCK.md", "w").write(block + "\n")

problems = []
if results["attn_before"] == "OK" or results["int8_before"] == "OK":
    problems.append("a repro passed on main, so it doesn't show the bug on this GPU")
if results["attn_after"] != "OK" or results["int8_after"] != "OK":
    problems.append("a repro still fails with the fix")
if rc_new != 0 or "failed" in results["new_tests"] or "error" in results["new_tests"]:
    problems.append("a new test failed")
if new_fails:
    problems.append(f"{len(new_fails)} existing test(s) fail only with the fix")
print(block)
print("\n(also saved as @@W@@/RESULT-BLOCK.md: @@OUTPUT_HINT@@)\n")
if problems:
    fail("; ".join(problems) + ".", "Don't open the PR yet. Send me this whole notebook's output.")
print("ALL CHECKS PASSED. Copy the block above into PR.md in place of the [FILL] line.")
'''),
]

TARGETS = {
    "kaggle_74130_t4.ipynb": {
        "@@W@@": "/kaggle/working",
        "@@PLATFORM@@": "Kaggle",
        "@@SETTINGS@@": "**Settings (right panel):** Accelerator **GPU T4 x1**, Internet **on**. Then **Run all**.",
        "@@NOGPU@@": "In the right panel set Accelerator to 'GPU T4 x1', then Run all again.",
        "@@NONET@@": "In the right panel turn Internet on (Kaggle may ask you to verify your phone number first), then Run all again.",
        "@@RESTART@@": "Restart the session (Run > Restart & clear cell outputs), then Run all.",
        "@@OUTPUT_HINT@@": "it's in the Output panel on the right",
    },
    "colab_74130_t4.ipynb": {
        "@@W@@": "/content",
        "@@PLATFORM@@": "Colab",
        "@@SETTINGS@@": "**Settings:** Runtime > Change runtime type > **T4 GPU** > Save. Then Runtime > **Run all**. Keep this tab open while it runs.",
        "@@NOGPU@@": "Runtime > Change runtime type > T4 GPU > Save, then Runtime > Run all. If Colab says no GPU is available, try again later: free GPUs run out at busy times.",
        "@@NONET@@": "Colab couldn't reach GitHub. Runtime > Disconnect and delete runtime, then Run all again.",
        "@@RESTART@@": "Runtime > Disconnect and delete runtime, then Runtime > Run all.",
        "@@OUTPUT_HINT@@": "open the folder icon on the left to download it",
    },
}

for name, subs in TARGETS.items():
    out = []
    for c in cells:
        src = "".join(c["source"])
        for k, v in subs.items():
            src = src.replace(k, v)
        out.append(dict(c, source=src.splitlines(True)))
    nb = {"cells": out,
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                       "language_info": {"name": "python"}, "accelerator": "GPU",
                       "colab": {"provenance": [], "gpuType": "T4"}},
          "nbformat": 4, "nbformat_minor": 5}
    (HERE / name).write_text(json.dumps(nb, indent=1) + "\n")
    print("wrote", name, len(out), "cells")
