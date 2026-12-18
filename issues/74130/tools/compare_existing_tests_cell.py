# Compare the existing tests on main vs with the fix (same Colab session).
import re, subprocess, sys, collections
REPO, PATCH = "/content/vllm", "/content/fix-74130.patch"
TESTS = ("tests/kernels/attention/test_triton_prefill_attention.py "
         "tests/kernels/quantization/test_int8_kernel.py -k 'not int64'")

def git(args):
    return subprocess.run(f"git {args}", shell=True, cwd=REPO, capture_output=True, text=True).returncode

def run_tests(label):
    p = subprocess.run(f"{sys.executable} -m pytest -q -rf --tb=line -p no:cacheprovider {TESTS}",
                       shell=True, cwd=REPO, capture_output=True, text=True)
    out = p.stdout + p.stderr
    fails = {}
    for line in out.splitlines():
        m = re.match(r"FAILED (\S+)(?: - (.*))?", line)
        if m:
            fails[m.group(1)] = (m.group(2) or "(no message)").strip()[:150]
    summ = [l for l in out.splitlines() if re.search(r"\d+ (passed|failed)", l)]
    print(f"{label:10s} {summ[-1].strip('= ') if summ else 'no summary: ' + out[-500:]}")
    return fails

fix_applied = git(f"apply --check -R {PATCH}") == 0
if not fix_applied and git(f"apply {PATCH}") != 0:
    raise SystemExit("NEXT STEP: the patch doesn't apply here. Send me this output.")
with_fix = run_tests("with fix")
if git(f"apply -R {PATCH}") != 0:
    raise SystemExit("NEXT STEP: couldn't remove the patch. Send me this output.")
on_main = run_tests("main")
git(f"apply {PATCH}")  # put the fix back

only_fix = sorted(set(with_fix) - set(on_main))
only_main = sorted(set(on_main) - set(with_fix))
both = sorted(set(with_fix) & set(on_main))
print(f"\nfail with fix only: {len(only_fix)} | fail on main only: {len(only_main)} | fail in both: {len(both)}")

def groups(names, src):
    g = collections.defaultdict(list)
    for n in names:
        g[re.sub(r"\d+(\.\d+)?", "N", src[n])].append(n)
    for msg, ns in sorted(g.items(), key=lambda x: -len(x[1])):
        print(f"  {len(ns):3d} x {msg}\n        e.g. {ns[0].split('::', 1)[-1]}")

if only_fix:
    print("\nFAIL ONLY WITH THE FIX (these matter):"); groups(only_fix, with_fix)
if both:
    print("\nFail on main too (not caused by the fix):"); groups(both, on_main)
if only_main:
    print("\nFail on main only:"); groups(only_main, on_main)
print("\nVERDICT:", "the fix breaks nothing: every failure also happens on main." if not only_fix
      else "the fix changes test results. Don't open the PR; send me this output.")
