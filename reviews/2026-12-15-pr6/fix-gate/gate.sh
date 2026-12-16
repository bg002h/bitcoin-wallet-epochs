#!/usr/bin/env bash
# The gate that the fixes to PR #6 were checked with, as one script.
#
# usage, from the repository root of a disposable full clone with no local changes:
#   bash reviews/2026-12-15-pr6/fix-gate/gate.sh <dir for fetched sources> <empty work dir>
#
# Needs: python3 (3.10 or later), lean and leanchecker 4.36.0 on PATH, curl, git, tar, and
# optionally typos (typos-cli 1.53.0; the step is reported as skipped when it is absent).
# Set PYTHON_MIN to a Python 3.10 interpreter to run the tests a second time with it.
#
# It repeats every step of the gate of the earlier fold
# (reviews/2026-12-15-multi-lens/fold-evidence/gate.sh) with that gate's own scripts, unchanged,
# and adds the checks of this review. Three steps of the earlier gate cannot pass on a tree
# that contains PR #6. They are replaced as follows.
#   lean-axioms       the earlier check wants exactly five theorems. check_fix.py wants the eight
#                     that Epoch.lean now has.
#   mutants           the two archived mutation scripts copy epoch.py, test_epoch.py and
#   mutants-pr2-list  vectors.json to a scratch folder. test_epoch.py now imports signer.py. The
#                     steps set PYTHONPATH to bip-XXXX so that the copied tests find it. The copy
#                     of epoch.py still comes first, so every mutant is the module under test.
#
# It runs each step, keeps the full output of step NN in <work dir>/out/NN-*.out, and prints
# two lines per step: the command as run, then PASS or FAIL, the step and its result line.
# A step passes when its command exits 0 and prints its result line. Exit status 1 if any
# step fails. The README's Lean command writes bip-XXXX/Epoch.olean; nothing else is written
# inside the checkout. Do not run it in a tree you commit from.
#
# What it does NOT cover: whether a device enforces the draft's rules; the prose itself
# (wording, completeness, contradictions between sentences); whether a wallet stores a label
# before it issues an address (no code here issues one); the review report; anything about a
# signature scheme. The spec step only checks that the sentences the pull request describes
# are in the draft, under the stated section. It reads no key. The steps fetch-sources,
# fetch-topic, link-controls and links need the network. The step revert-each reports and
# cannot fail.
set -u
S="$1"
W="$2"
E=reviews/2026-12-15-multi-lens
F=$E/fold-evidence
P=reviews/2026-12-15-pr6
G=$P/fix-gate
V=$P/evidence
BASE=5af0ff3d1d4fb6b00b9a3cfcbd5ed3d479da5bf0
PR6=a46bbb01e5fae23204e798f97321fc4edf147bd3
[ -f bip-XXXX.md ] && [ -d "$F" ] && [ -d "$G" ] || { echo "run from the repository root"; exit 2; }
[ -z "$(git status --porcelain | grep -v '^?? bip-XXXX/Epoch.olean$')" ] || {
  echo "the checkout has local changes"; exit 2; }
git cat-file -e "$BASE^{commit}" 2> /dev/null || { echo "needs a full clone (commit $BASE)"; exit 2; }
git cat-file -e "$PR6^{commit}" 2> /dev/null || { echo "needs the head of PR #6 (commit $PR6)"; exit 2; }
mkdir -p "$W/out" "$S" || exit 2
[ -z "$(ls -A "$W/out")" ] || { echo "work dir is not empty"; exit 2; }
fail=0
n=0
last=""

A=$(cd "$W" && pwd)
R=$(pwd)

say() {  # print a line and keep it in the summary; absolute paths are written as <work> and <repo>
  local text="${1//"$A"/<work>}"
  text="${text//"$R"/<repo>}"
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
step tests-signer '^tests: [0-9]+ ran, OK; signer tests that ran and passed: 16 of 16$' \
  python3 -I -B $G/check_fix.py tests "$last"
if [ -n "${PYTHON_MIN:-}" ]; then
  step tests-python-min '^Ran [0-9]+ tests' "$PYTHON_MIN" -B bip-XXXX/test_epoch.py -v
fi
block 2
step lean '^replaying Epoch' bash "$W/readme-block-2.sh"
step lean-axioms '^axioms: 8 theorems ' python3 -I -B $G/check_fix.py lean-axioms "$last" bip-XXXX/Epoch.lean
step lean-mutants '^lean mutants: 6, rejected: 6$' python3 -I -B $F/lean_mutants.py bip-XXXX "$W/lean"
step lean-statements '^changes tried: 8, rejected: 8$' python3 -I -B $V/lean_checks.py bip-XXXX "$W/lean-statements"
step fetch-sources '^fetched: 20 files, 0 failed$' bash $F/fetch_sources.sh "$S"
# The first post of the forum topic that Rationale cites two facts from. Not pinned: a post can be edited.
step fetch-topic '' curl -sf -L -A 'curl/8 (source check)' https://delvingbitcoin.org/raw/3666/1 \
  -o "$S/delving-3666-1.txt"
step recompute '^recompute: all [0-9]+ checks in [0-9]+ groups passed$' python3 -I -B $F/recompute.py . "$S"
step recompute-controls '^controls: 5, refused: 5$' python3 -I -B $F/controls.py . "$S" "$W/controls"
step link-controls '^link controls: 7 broken, refused: 7; 3 good, accepted: 3$' \
  python3 -I -B $F/links_control.py "$W/link-controls"
step links '^links: [0-9]+ distinct, [0-9]+ fetched, 0 failed$' python3 -I -B $F/links.py . "$W/links"
step spec '^spec: [0-9]+ sentences in place, [0-9]+ replaced phrases absent, [0-9]+ forum facts found$' \
  python3 -I -B $G/check_fix.py spec . "$S"
# The 112-byte record: codec and vectors are byte for byte those of PR #6 and of the base of PR #6.
step record-unchanged '' git diff --exit-code "$PR6" HEAD -- bip-XXXX/epoch.py bip-XXXX/vectors.json
mkdir -p "$W/pr6" && git archive "$PR6" bip-XXXX bip-XXXX.md | tar -x -C "$W/pr6" || exit 2
step signer-code '^signer.py: code equal to the one of PR #6 once docstrings are removed' \
  python3 -I -B $G/check_fix.py code "$W/pr6/bip-XXXX/signer.py" bip-XXXX/signer.py
step l3-1-rule-trials-run '^boundid_reuse +0$' python3 -B $E/l3-evidence/_l3/scripts/a1_fix_check.py . 200000
step l3-1-rule-trials '^l3-1 rule trials: ' python3 -I -B $F/check_output.py trials-rule "$last"
mkdir -p "$W/main" && git archive "$BASE" bip-XXXX | tar -x -C "$W/main" || exit 2
step l3-1-reference-trials-run '^pr2_reuse +0$' \
  python3 -B $E/astra-prs-evidence/p_a1_fix_check.py "$W/main" . 200000
step l3-1-reference-trials '^l3-1 reference trials: ' \
  python3 -I -B $F/check_output.py trials-reference "$last"
step model-check-run "p1_signed_twice" python3 -B $E/astra-prs-evidence/modelcheck_pr2.py . 14
step model-check '^model check: 6 runs' python3 -I -B $F/check_output.py model-check "$last"
step headers-without-bip54 '^accepted at height 10336608 ' bash $E/astra-prs-evidence/printed/timewarp.sh
step headers-with-bip54 '^rejected: first block of a period more than 7200 s below its predecessor' \
  bash $E/astra-prs-evidence/printed/timewarp.sh bip54
step differential \
  '^differential: .*; disagreements 0; debit_range_divergence 0; policy_strict_divergence 0$' \
  python3 -I -B $F/differential_fold.py . "$W/differential" 24 1000000 20261215
step differential-controls '^differential controls: 9, detected: 9$' \
  python3 -I -B $F/differential_fold.py . "$W/differential-controls" 8 20000 20261215 controls
step mutants '^mutants: 62, surviving: 0, not applicable: 0$' \
  env PYTHONPATH="$R/bip-XXXX" python3 -I -B $F/mutants.py bip-XXXX "$W/mutants"
# mutants_pr2.py needs an absolute scratch path: with a relative one it does not find the test
# file and counts every mutant as killed. The step after it checks that the tests did run.
step mutants-pr2-list-run '^mutants 41  killed 41  survived 0$' \
  env PYTHONPATH="$R/bip-XXXX" python3 -B $E/astra-prs-evidence/mutants_pr2.py . "$A/mutants-pr2"
step mutants-pr2-list '^mutants of the review of PR #2: 41 killed' \
  python3 -I -B $F/check_output.py mutants-pr2 "$last"
# Planted faults in signer.py. The two faults that remove the lock are run 60 times each.
step planted-faults-run '^faults 48, red 47, survivors 1$' \
  python3 -I -B $V/run_mutants.py . "$W/planted/scratch" "$W/planted/out" 60
step planted-faults '^planted faults: 48; no test red: F40-loss-mode0-only-disables; ' \
  python3 -I -B $G/check_fix.py planted "$W/planted/out/mutants.tsv"
# Can the checks of check_fix.py fail? Each one is given an input that it has to refuse.
step fix-controls '^fix controls: 8, refused: 8$' python3 -I -B $G/check_fix.py controls "$W" "$S"
# Random histories of the real signer.py, 22,000 per environment, on 22 processes.
step random-histories '^environments with every premise met that show a violation: 0$' \
  python3 -I -B $V/sim_signer.py bip-XXXX 22000 22
step wording-probe '^all results as recorded$' python3 -I -B $V/wording_probe.py bip-XXXX
step revert-each '^commits [0-9]+, revert alone clean [0-9]+, conflict [0-9]+$' \
  bash $V/revert_each.sh . "$PR6" HEAD "$W/revert-each"
if command -v typos > /dev/null; then
  step typos '' typos --config "$S/bips-typos.toml" bip-XXXX.md README.md DISCUSSION.md bip-XXXX
else
  say "SKIP typos: not installed"
fi
step whitespace '' git diff --check "$BASE" HEAD -- bip-XXXX.md README.md DISCUSSION.md bip-XXXX \
  "$F" "$P" ":(exclude)$F/out" ":(exclude)$G/out" ":(exclude)$V/out" ":(exclude)$V/planted-faults"
say "gate: $n steps, $([ "$fail" -eq 0 ] && echo all passed || echo FAILED); head $(git rev-parse HEAD); bip-XXXX.md $(git rev-parse HEAD:bip-XXXX.md), bip-XXXX/ $(git rev-parse HEAD:bip-XXXX)"
exit "$fail"
