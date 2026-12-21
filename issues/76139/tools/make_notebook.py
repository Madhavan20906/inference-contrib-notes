"""Builds colab_76139.ipynb from fix-76139.patch, so the embedded patch always
matches the repo.

usage: python tools/make_notebook.py   (run from issues/76139)
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent.parent
NEW_TESTS = ("tests/v1/kv_offload/tiering/test_tiering_offloading.py "
             "-k 'failed_store_submit or failed_request_level_cascade'")
SUITE = "tests/v1/kv_offload"


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src.strip("\n").splitlines(True)}


def code(src):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": src.strip("\n").splitlines(True)}


patch = (HERE / "fix-76139.patch").read_text()
fallback = (HERE / "BASE").read_text().strip()

cells = [
md("""
# vLLM #76139 on Colab: tests before and after the fix

Runtime > Run all. No GPU is needed (any runtime works), but the vLLM install takes a while.

The last cell prints a **Result** block. Copy it into `PR.md` over the `[FILL: ...]` line.
If anything goes wrong, the cell that failed prints `NEXT STEP:` with what to do.

What it checks:
1. The two new regression tests fail on current vLLM main (the job and CPU pin leak).
2. With `fix-76139.patch`, both pass.
3. The whole `tests/v1/kv_offload` suite: no test fails only with the fix.
"""),
code(r'''
import os, re, subprocess, sys

class Stop(RuntimeError):
    pass

def fail(problem, next_step):
    print(f"\n{'=' * 70}\nPROBLEM: {problem}\nNEXT STEP: {next_step}\n{'=' * 70}")
    raise Stop(problem)

def sh(cmd, cwd=None, timeout=3600):
    p = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout + p.stderr)

rc, out = sh("git ls-remote https://github.com/vllm-project/vllm.git HEAD", timeout=60)
if rc != 0:
    fail("This notebook can't reach GitHub.", "Check the runtime has internet, then Run all again.")
print("Python", sys.version.split()[0], "| internet OK")
W = "/content"
'''),
code("%%writefile /content/fix-76139.patch\n" + patch),
md("## Install vLLM main without compiling"),
code(rf'''
REPO = f"{{W}}/vllm"
PATCH = f"{{W}}/fix-76139.patch"
FALLBACK_BASE = "{fallback}"

if not os.path.isdir(REPO):
    rc, out = sh(f"git clone -q https://github.com/vllm-project/vllm.git {{REPO}}", timeout=1200)
    if rc != 0:
        fail("git clone failed:\n" + out[-1500:], "Run this cell again; if it fails twice, send me this output.")

def check_install():
    rc, out = sh(f"{{sys.executable}} -c 'import vllm, torch; "
                 f"import vllm.v1.kv_offload.tiering.manager; print(vllm.__version__, torch.__version__)'", cwd="/")
    return rc == 0, out.strip().splitlines()[-1] if out.strip() else out

def try_install(commit):
    sh("git reset -q --hard && git clean -qfd vllm tests", cwd=REPO)
    rc, out = sh(f"git checkout -q {{commit}}", cwd=REPO)
    if rc != 0:
        return False, out
    rc, out = sh(f"git apply --check {{PATCH}}", cwd=REPO)
    if rc != 0:
        return False, "fix-76139.patch does not apply to this commit:\n" + out
    marker = f"{{W}}/.vllm-installed-{{commit}}"
    if os.path.exists(marker):
        ok, info = check_install()
        if ok:
            print(f"vLLM at {{commit[:10]}} already installed.")
            return ok, info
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

sh("git fetch -q origin main", cwd=REPO)
main_head = sh("git rev-parse origin/main", cwd=REPO)[1].strip()
ok, info = try_install(main_head)
BASE = main_head
if not ok:
    print("Install at today's main failed:\n" + info[-1200:] + f"\nFalling back to {{FALLBACK_BASE[:10]}}...")
    ok, info = try_install(FALLBACK_BASE)
    BASE = FALLBACK_BASE
if not ok:
    fail("vLLM could not be installed:\n" + info[-2000:], "Send me this whole cell's output.")
VLLM_VER, TORCH_VER = info.split()[:2]
print(f"OK: vLLM {{VLLM_VER}} at {{BASE[:8]}}, torch {{TORCH_VER}}")
'''),
md("## Helpers"),
code(rf'''
NEW_TESTS = "{NEW_TESTS}"
SUITE = "{SUITE}"

def pytest_run(args, timeout=3600):
    """Run pytest; install a missing test dependency and retry. Returns (summary, fails)."""
    for _ in range(4):
        rc, out = sh(f"{{sys.executable}} -m pytest -q -rf --tb=line -p no:cacheprovider {{args}}",
                     cwd=REPO, timeout=timeout)
        m = re.search(r"No module named '([\w\.]+)'", out)
        if m and rc != 0 and "passed" not in out:
            mod = m.group(1).split(".")[0]
            print(f"installing missing test dependency: {{mod}}")
            sh(f"{{sys.executable}} -m pip install -q {{mod}}")
            continue
        break
    fails = {{}}
    for line in out.splitlines():
        m = re.match(r"FAILED (\S+)(?: - (.*))?", line)
        if m:
            fails[m.group(1)] = (m.group(2) or "(no message)").strip()[:150]
    lines = [l for l in out.splitlines() if re.search(r"\d+ (passed|failed|skipped|error)", l)]
    summary = lines[-1].strip("= ").strip() if lines else f"no summary (exit {{rc}})"
    if not lines:
        print(out[-2500:])
    print(summary)
    return summary, fails

def set_fix(on):
    """Tests from the patch stay in; only the vllm/ source change is toggled."""
    applied = sh(f"git apply --check -R --include='vllm/*' {{PATCH}}", cwd=REPO)[0] == 0
    if on and not applied:
        rc, out = sh(f"git apply --include='vllm/*' {{PATCH}}", cwd=REPO)
    elif not on and applied:
        rc, out = sh(f"git apply -R --include='vllm/*' {{PATCH}}", cwd=REPO)
    else:
        return
    if rc != 0:
        fail("Couldn't switch the fix " + ("on" if on else "off") + ":\n" + out, "Send me this output.")

sh("git reset -q --hard && git clean -qfd vllm tests", cwd=REPO)
rc, out = sh(f"git apply --include='tests/*' {{PATCH}}", cwd=REPO)
if rc != 0:
    fail("Couldn't add the new tests:\n" + out, "Send me this output.")
r = {{}}
'''),
md("## Before the fix (main)"),
code(r'''
set_fix(False)
r["new_before"], new_fails_before = pytest_run(NEW_TESTS)
r["suite_before"], suite_fails_before = pytest_run(SUITE)
'''),
md("Expected: the 2 new tests fail (a stuck job is left in `_jobs`)."),
md("## With the fix"),
code(r'''
set_fix(True)
r["new_after"], new_fails_after = pytest_run(NEW_TESTS)
r["suite_after"], suite_fails_after = pytest_run(SUITE)
only_fix = sorted(set(suite_fails_after) - set(suite_fails_before))
fixed = sorted(set(suite_fails_before) - set(suite_fails_after))
for name in only_fix:
    print("FAILS ONLY WITH THE FIX:", name, "-", suite_fails_after[name])
'''),
md("## Result block (paste into PR.md)"),
code(r'''
problems = []
if "2 failed" not in r["new_before"]:
    problems.append(f"the new tests should fail on main, got: {r['new_before']}")
if "2 passed" not in r["new_after"] or new_fails_after:
    problems.append(f"the new tests should pass with the fix, got: {r['new_after']}")
if only_fix:
    problems.append(f"{len(only_fix)} suite test(s) fail only with the fix")

common = len(set(suite_fails_before) & set(suite_fails_after))
lines = [
    f"Tested on Google Colab, vLLM main `{BASE[:8]}`, torch {TORCH_VER}, CPU only.",
    "",
    "| Check | main | this PR |",
    "|---|---|---|",
    f"| New regression tests | {r['new_before']} | {r['new_after']} |",
    f"| `pytest tests/v1/kv_offload` | {r['suite_before']} | {r['suite_after']} |",
    "",
]
if common:
    lines.append(f"No test fails only with this PR; the {common} failure(s) above also fail on unpatched main here.")
else:
    lines.append("No test fails only with this PR.")
block = "\n".join(lines)
print(block)
open(f"{W}/RESULT-BLOCK.md", "w").write(block + "\n")
if problems:
    fail("; ".join(problems), "Don't open the PR. Send me this whole notebook output.")
print("\nAll checks passed. Copy the block above into PR.md.")
'''),
]

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "name": "python3"},
                                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
out = HERE / "colab_76139.ipynb"
out.write_text(json.dumps(nb, indent=1) + "\n")
print("wrote", out)
