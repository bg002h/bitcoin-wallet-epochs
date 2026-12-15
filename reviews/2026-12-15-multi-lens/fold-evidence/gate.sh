#!/usr/bin/env bash
# The gate this branch was checked with, as one script.
#
# usage, from the repository root of a disposable full clone with no local changes:
#   bash reviews/2026-12-15-multi-lens/fold-evidence/gate.sh <dir for fetched sources> <empty work dir>
#
# Needs: python3 (3.10 or later), lean and leanchecker 4.36.0 on PATH, curl, git, tar, and
# optionally typos (typos-cli 1.53.0; the step is reported as skipped when it is absent).
# Set PYTHON_MIN to a Python 3.10 interpreter to run the tests a second time with it.
#
# It runs each step, keeps the full output of step NN in <work dir>/out/NN-*.out, and prints
# two lines per step: the command as run, then PASS or FAIL, the step and its result line.
# A step passes when its command exits 0 and prints its result line. Exit status 1 if any
# step fails. The README's Lean command writes bip-XXXX/Epoch.olean; nothing else is written
# inside the checkout. Do not run it in a tree you commit from.
#
# What it does NOT cover: whether a device enforces the draft's rules; the prose itself
# (wording, completeness, contradictions between sentences); the review reports; anything
# about a signature scheme. It reads no key. The steps fetch-sources, link-controls and links
# need the network.
set -u
S="$1"
W="$2"
E=reviews/2026-12-15-multi-lens
F=$E/fold-evidence
BASE=5af0ff3d1d4fb6b00b9a3cfcbd5ed3d479da5bf0
[ -f bip-XXXX.md ] && [ -d "$F" ] || { echo "run from the repository root"; exit 2; }
[ -z "$(git status --porcelain | grep -v '^?? bip-XXXX/Epoch.olean$')" ] || {
  echo "the checkout has local changes"; exit 2; }
git cat-file -e "$BASE^{commit}" 2> /dev/null || { echo "needs a full clone (commit $BASE)"; exit 2; }
mkdir -p "$W/out" "$S" || exit 2
[ -z "$(ls -A "$W/out")" ] || { echo "work dir is not empty"; exit 2; }
fail=0
n=0
last=""

A=$(cd "$W" && pwd)

say() {  # print a line and keep it in the summary; the absolute work path is written as <work>
  local text="${1//"$A"/<work>}"
  printf '%s\n' "$text"
  printf '%s\n' "$text" >> "$W/out/summary.txt"
}

step() {  # step <name> <pattern of the result line, or '' for the exit status alone> <command...>
  n=$((n + 1))
  local name pattern rc line
  name=$(printf '%02d-%s' "$n" "$1"); pattern="$2"; shift 2
  last="$W/out/$name.out"
  say "\$ $(printf '%q ' "$@" | sed 's/ $//')"
  "$@" > "$last" 2>&1
  rc=$?
  if [ -n "$pattern" ]; then
    line=$(grep -E -- "$pattern" "$last" | tail -1)
  else
    line="exit status $rc, $(wc -l < "$last") lines of output"
  fi
  if [ "$rc" -eq 0 ] && [ -n "$line" ]; then
    say "PASS $name: $line"
  else
    say "FAIL $name (exit $rc): ${line:-no result line}"
    fail=1
  fi
}

# The two fenced sh blocks of README.md are run exactly as printed.
step readme-blocks '^readme blocks: 2 written$' python3 -I -B $F/check_output.py readme-blocks "$W"
block() {  # show a README block in the summary, as comment lines
  say "# readme-block-$1.sh is command block $1 of README.md:"
  while IFS= read -r text; do say "#   $text"; done < "$W/readme-block-$1.sh"
}

block 1
step tests '^Ran [0-9]+ tests' bash "$W/readme-block-1.sh"
if [ -n "${PYTHON_MIN:-}" ]; then
  step tests-python-min '^Ran [0-9]+ tests' "$PYTHON_MIN" -B bip-XXXX/test_epoch.py -v
fi
block 2
step lean '^replaying Epoch' bash "$W/readme-block-2.sh"
step lean-axioms '^axioms: ' python3 -I -B $F/check_output.py lean-axioms "$last"
step lean-mutants '^lean mutants: 6, rejected: 6$' python3 -I -B $F/lean_mutants.py bip-XXXX "$W/lean"
step fetch-sources '^fetched: 20 files, 0 failed$' bash $F/fetch_sources.sh "$S"
step recompute '^recompute: all [0-9]+ checks in [0-9]+ groups passed$' python3 -I -B $F/recompute.py . "$S"
step recompute-controls '^controls: 5, refused: 5$' python3 -I -B $F/controls.py . "$S" "$W/controls"
step link-controls '^link controls: 7 broken, refused: 7; 3 good, accepted: 3$' \
  python3 -I -B $F/links_control.py "$W/link-controls"
step links '^links: [0-9]+ distinct, [0-9]+ fetched, 0 failed$' python3 -I -B $F/links.py . "$W/links"
step l3-1-rule-trials-run '^boundid_reuse +0$' python3 -B $E/l3-evidence/_l3/scripts/a1_fix_check.py . 200000
step l3-1-rule-trials '^l3-1 rule trials: ' python3 -I -B $F/check_output.py trials-rule "$last"
mkdir -p "$W/main" && git archive "$BASE" bip-XXXX | tar -x -C "$W/main" || exit 2
step l3-1-reference-trials-run '^pr2_reuse +0$' \
  python3 -B $E/astra-prs-evidence/p_a1_fix_check.py "$W/main" . 200000
step l3-1-reference-trials '^l3-1 reference trials: ' \
  python3 -I -B $F/check_output.py trials-reference "$last"
step model-check-run "p1_signed_twice" python3 -B $E/astra-prs-evidence/modelcheck_pr2.py . 14
step model-check '^model check: 6 runs' python3 -I -B $F/check_output.py model-check "$last"
# The review's forged header chain: accepted by the median and future-time checks alone, as the
# draft now says, and rejected once the two timestamp rules of BIP 54 are applied.
step headers-without-bip54 '^accepted at height 10336608 ' bash $E/astra-prs-evidence/printed/timewarp.sh
step headers-with-bip54 '^rejected: first block of a period more than 7200 s below its predecessor' \
  bash $E/astra-prs-evidence/printed/timewarp.sh bip54
step differential \
  '^differential: .*; disagreements 0; debit_range_divergence 0; policy_strict_divergence 0$' \
  python3 -I -B $F/differential_fold.py . "$W/differential" 24 1000000 20261215
step differential-controls '^differential controls: 9, detected: 9$' \
  python3 -I -B $F/differential_fold.py . "$W/differential-controls" 8 20000 20261215 controls
step mutants '^mutants: 62, surviving: 0, not applicable: 0$' \
  python3 -I -B $F/mutants.py bip-XXXX "$W/mutants"
# mutants_pr2.py needs an absolute scratch path: with a relative one it does not find the test
# file and counts every mutant as killed. The step after it checks that the tests did run.
step mutants-pr2-list-run '^mutants 41  killed 41  survived 0$' \
  python3 -B $E/astra-prs-evidence/mutants_pr2.py . "$A/mutants-pr2"
step mutants-pr2-list '^mutants of the review of PR #2: 41 killed' \
  python3 -I -B $F/check_output.py mutants-pr2 "$last"
if command -v typos > /dev/null; then
  step typos '' typos --config "$S/bips-typos.toml" bip-XXXX.md README.md DISCUSSION.md bip-XXXX
else
  say "SKIP typos: not installed"
fi
step whitespace '' git diff --check "$BASE" HEAD -- bip-XXXX.md README.md DISCUSSION.md bip-XXXX \
  "$F" ":(exclude)$F/out"
say "gate: $n steps, $([ "$fail" -eq 0 ] && echo all passed || echo FAILED); bip-XXXX.md $(git rev-parse HEAD:bip-XXXX.md), bip-XXXX/ $(git rev-parse HEAD:bip-XXXX)"
exit "$fail"
