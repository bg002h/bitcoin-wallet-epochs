#!/usr/bin/env bash
# Can each commit of a branch be reverted alone?
#
# Review of PR #6 (review-bip-pr6-1215). Not part of the proposal.
#
# usage: bash revert_each.sh <repository> <base commit> <head commit> <empty work dir>
#
# Clones the repository into the work dir, checks out the head, and tries
# `git revert --no-commit` for every commit in base..head, one at a time,
# each time starting again from the head. Prints one line per commit:
# "clean" or "CONFLICT". It changes nothing in the repository it reads and
# contacts no remote. Exit status 0 always: a conflict is a fact to report,
# not a failure.
#
# It does not check that the tree still passes its tests after a revert.
set -u
repo="$1"; base="$2"; head="$3"; work="$4"
mkdir -p "$work" || exit 2
if [ -n "$(ls -A "$work")" ]; then echo "work dir must be empty" >&2; exit 2; fi
git clone -q --no-hardlinks "$repo" "$work/clone" || exit 2
cd "$work/clone" || exit 2
git config user.name revert-check
git config user.email revert-check@example.invalid
git checkout -q --detach "$head" || exit 2
clean=0; conflict=0
for c in $(git rev-list --reverse "$base..$head"); do
  subject=$(git log -1 --format=%s "$c")
  if git revert --no-commit "$c" > /dev/null 2>&1; then
    echo "clean     $(git rev-parse --short "$c")  $subject"; clean=$((clean + 1))
  else
    echo "CONFLICT  $(git rev-parse --short "$c")  $subject"; conflict=$((conflict + 1))
  fi
  git revert --abort > /dev/null 2>&1
  git reset -q --hard "$head"
done
echo "commits $((clean + conflict)), revert alone clean $clean, conflict $conflict"
