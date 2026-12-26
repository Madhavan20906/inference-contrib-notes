#!/usr/bin/env bash
# Puts the #77982 fix on a branch of your vLLM fork, signed off by you.
#
# Run it inside your clone of YOUR fork (github.com/Madhavan20906/vllm):
#   bash ../inference-contrib-notes/issues/77982/apply-77982.sh
#
# It: adds the upstream remote if missing, fetches upstream main, makes the
# branch fix-77982-hunyuan-tool-calls-end from it, applies fix-77982.patch with git am,
# shows you the DCO and adds your Signed-off-by only after you type "I certify",
# runs ruff on the changed files, and prints the push command.
# It pushes nothing and touches nothing on GitHub.
set -euo pipefail

BRANCH="fix-77982-hunyuan-tool-calls-end"
UPSTREAM_URL="${UPSTREAM_URL:-https://github.com/vllm-project/vllm.git}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PATCH="$HERE/fix-77982.patch"

stop() { printf '\nPROBLEM: %s\nNEXT STEP: %s\n' "$1" "$2" >&2; exit 1; }

[ -f "$PATCH" ] || stop "Can't find $PATCH." "Run this script from inside the notes repo checkout, as shown at the top of the file."
git rev-parse --git-dir >/dev/null 2>&1 || stop "This folder is not a git repository." "cd into your clone of your vLLM fork, then run the script again."
[ -f vllm/__init__.py ] || stop "This doesn't look like a vLLM checkout." "cd into your clone of github.com/Madhavan20906/vllm."
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  stop "You have uncommitted changes here." "Commit or stash them (git stash), then run the script again."
fi

origin_url="$(git remote get-url origin 2>/dev/null || true)"
case "$origin_url" in
  *vllm-project/vllm*) stop "origin points at vllm-project/vllm, not your fork." \
    "Fork vLLM on GitHub, then: git remote set-url origin https://github.com/Madhavan20906/vllm.git" ;;
esac

name="$(git config user.name || true)"
email="$(git config user.email || true)"
[ -n "$name" ] && [ -n "$email" ] || stop "git doesn't know your name and email yet." \
  "Run: git config user.name \"Madhavan P\" && git config user.email <the email on your GitHub account, or your GitHub noreply address>"

if ! git remote get-url upstream >/dev/null 2>&1; then
  echo "Adding remote 'upstream' -> $UPSTREAM_URL"
  git remote add upstream "$UPSTREAM_URL"
fi
echo "Fetching upstream main..."
git fetch -q upstream main

SUBJECT="[Bugfix][Tool Parser] Read hunyuan_a13b tool calls past a closing tag inside a string"
if git show-ref --verify --quiet "refs/heads/$BRANCH"; then
  # Resume: a branch left by an earlier run that stopped before the sign-off.
  cur="$(git rev-parse --abbrev-ref HEAD)"
  [ "$cur" = "$BRANCH" ] || git checkout -q "$BRANCH"
  base="$(git merge-base HEAD upstream/main)"
  if [ "$(git rev-list --count "$base"..HEAD)" = "1" ] \
     && [ "$(git log -1 --format=%s | tr -d '\r')" = "$SUBJECT" ]; then
    if git log -1 --format=%B | grep -q '^Signed-off-by:'; then
      stop "Branch $BRANCH is already signed off." "Push it: git push -u origin $BRANCH"
    fi
    echo "Branch $BRANCH already has the fix commit; continuing from the sign-off."
  else
    stop "Branch $BRANCH already exists and doesn't look like this script's." "To start over: git checkout main && git branch -D $BRANCH, then run the script again."
  fi
else
  git checkout -q -b "$BRANCH" upstream/main
  echo "On new branch $BRANCH at upstream main $(git rev-parse --short HEAD)."
  if ! git am -q --3way --keep-non-patch "$PATCH"; then
    git am --abort || true
    git checkout -q - && git branch -q -D "$BRANCH"
    stop "The patch no longer applies to today's vLLM main." "Send me the lines above. Nothing was changed in your clone."
  fi
fi
got="$(git log -1 --format=%s | tr -d '\r')"
[ "$got" = "$SUBJECT" ] || stop "The commit message isn't the expected one (got: '$got')." \
  "Send me the output of: git log -1 --format=%B ; git --version"

cat <<'DCO'

------------------------------------------------------------------------
Your sign-off (Signed-off-by) certifies the Developer Certificate of Origin
(https://developercertificate.org), in short:
  (a) you wrote the contribution or have the right to submit it under the
      project's open source license, and
  (d) you understand the contribution and your sign-off are public and kept
      permanently.
The commit already discloses AI help with a Co-Authored-By line.
Read the change before you sign: git show HEAD  (in another terminal)
------------------------------------------------------------------------
DCO
read -r -p "Type 'I certify' to add: Signed-off-by: $name <$email> > " answer
if [ "$answer" != "I certify" ]; then
  echo "No sign-off added. The commit is on $BRANCH without it."
  echo "To sign later, run this script again."
  exit 0
fi
# -C HEAD reuses the message without opening an editor. --no-verify skips local
# commit hooks (vLLM's pre-commit hooks can misbehave on Windows); ruff runs below.
if ! git commit -q --amend --reset-author --signoff --no-verify -C HEAD; then
  stop "Adding the sign-off failed; the commit is unchanged." \
    "Send me the output of: git log -1 --format=%B ; git --version"
fi

echo
echo "Checking formatting with ruff on the changed files..."
files="$(git diff --name-only HEAD~1 -- '*.py')"
if command -v ruff >/dev/null 2>&1 || python3 -m ruff --version >/dev/null 2>&1; then
  RUFF="ruff"; command -v ruff >/dev/null 2>&1 || RUFF="python3 -m ruff"
  if $RUFF check $files && $RUFF format --check $files; then
    echo "ruff: OK"
  else
    echo "ruff found problems. Fix with: $RUFF check --fix $files && $RUFF format $files"
    echo "then: git add -A && git commit --amend --no-edit"
  fi
else
  echo "ruff not installed; skipped (vLLM's pre-commit CI runs it). To run it: pip install ruff"
fi

echo
git log -1 --format='Commit %h by %an <%ae>%n%n%B'
echo "Files changed:"; git show --stat --format= HEAD
cat <<EOF

Done. Next:
  1. Read every line:   git show HEAD
  2. Push:              git push -u origin $BRANCH
  3. Open:              https://github.com/vllm-project/vllm/compare/main...Madhavan20906:vllm:$BRANCH
     Paste PR.md (with the Result section filled in) as the description.
EOF
