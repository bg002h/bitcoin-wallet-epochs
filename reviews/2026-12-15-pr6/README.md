# Review of pull request #6, 2026-12-15

One reviewer: Claude Fable 5.2 (claude-fable-5-2), effort max.

Target: pull request #6, "Distinguish fresh signing keys from recovered branches", branch `codex/epoch-fresh-branches` at a46bbb01e5fae23204e798f97321fc4edf147bd3, base `main` at b12271bd0abd33b94b6733ed7a6d8952ad3747d9. It was written by Astra 6.3 (daybreak blue). It adds `bip-XXXX/signer.py`, eleven tests and two theorems, and proposes three paragraphs of BIP wording in its description.

| File | What it is |
|---|---|
| review-bip-pr6-1215.md | The report. Counts on its last line: C 0 / I 5 / M 5 / N 6. Verdict: MERGE AFTER FIXES. |
| evidence/ | The scripts behind each number in the report, their outputs, the 48 planted faults, and the description of #6 as it was reviewed. |

The fixes are a separate pull request on top of #6: https://github.com/bg002h/bitcoin-wallet-epochs/pull/7. It puts the wording into `bip-XXXX.md`, adds the tests, and carries the gate the fixes were checked with (`fix-gate/` in this folder on that branch). The six script files under `evidence/` are the same, byte for byte, in both pull requests, so merging both adds each file once.

## Evidence

Everything was run on the head of #6 unless the name says otherwise.

| File | Produced by | What it shows |
|---|---|---|
| evidence/pr6-description.md | `gh pr view 6 --json body` | the description of #6 with the three proposed paragraphs, as reviewed |
| evidence/sources.sha256 | `sha256sum` | the external texts that were fetched raw and quoted |
| evidence/run_mutants.py | | plants 48 single faults in `signer.py`, one at a time, and records which test goes red |
| evidence/planted-faults/ | `run_mutants.py` | the 48 faults as diffs |
| evidence/out/mutants-pr6.md, .tsv | `run_mutants.py`, 200 runs for the two timing faults | 35 red, 13 not |
| evidence/out/mutants-fix.md, .tsv | the same on the fix branch, 60 runs | 47 red, 1 not |
| evidence/sim_signer.py | | random histories of the real `Signer` class with four properties checked after every step |
| evidence/out/sim-head-220k.md | `sim_signer.py`, 220,000 histories per environment | no violation in the eight environments where the premises hold; an index used twice in the six where one premise is broken |
| evidence/out/sim-F16-22k.md | `sim_signer.py` on planted fault F16 | without the refusal of a known repeated label an index is used twice |
| evidence/sim_planted_faults.py, out/sim-planted-faults.md | `sim_planted_faults.py`, 8,800 histories | the search alone catches 16 of the 48 faults |
| evidence/wording_probe.py, out/wording_probe.out | | what `signer.py` does in each case the proposed wording covers |
| evidence/lean_checks.py, out/lean_checks-head.out | | six changes to the two new theorem statements are each rejected; the third part of `firstReservations` builds alone |
| evidence/out/tests-pr6.out, lean-pr6.out | the two commands of the README | 37 tests pass; the model builds and replays; axioms of every theorem |
| evidence/out/recompute-pr6.out | `reviews/2026-12-15-multi-lens/fold-evidence/recompute.py` | all 341 checks in 12 groups pass: record, vectors and codec are unchanged |
| evidence/out/fold-gate-on-main.summary.txt | the gate of the earlier fold, as printed, on `main` | 25 steps, all passed |
| evidence/out/fold-gate-on-pr6.summary.txt | the same on the head of #6 | 25 steps, 3 failed |
| evidence/out/pr5-sim_random-on-pr6.out | `reviews/2026-12-15-epoch-keys/evidence/model/sim_random.py` | the random search of #5 cannot import from the tree of #6 |
| evidence/out/fix-gate-on-fix-head.summary.txt | `fix-gate/gate.sh` of the fix branch, as printed | 38 steps, all passed, on the head named in its last line |
| evidence/revert_each.sh, out/revert-each.out | on the fix branch | which commits of the fix branch revert alone |

## Run it again

From the repository root of a clone of this branch, with Python 3.10 or later, and Lean 4.36.0 on PATH for the last command:

```sh
git fetch origin pull/6/head
git worktree add ../pr6-tree \
  a46bbb01e5fae23204e798f97321fc4edf147bd3
E=reviews/2026-12-15-pr6/evidence
python3 -I -B $E/run_mutants.py ../pr6-tree \
  ../pr6-work/faults ../pr6-work/out 200
python3 -I -B $E/sim_signer.py ../pr6-tree/bip-XXXX 220000 22
python3 -I -B $E/sim_planted_faults.py ../pr6-work/faults 8800
python3 -I -B $E/wording_probe.py ../pr6-tree/bip-XXXX
python3 -I -B $E/lean_checks.py ../pr6-tree/bip-XXXX \
  ../pr6-work/lean
```

The search is seeded, and the commands fix the number of worker processes at 22, so its counts repeat on any machine. The two timing faults of `run_mutants.py` depend on thread scheduling. On the head of #6 they were green in 200 of 200 runs. The whole block takes about 4 minutes on 24 cores. It writes into `../pr6-tree` and `../pr6-work`, beside the clone, and leaves the checkout unchanged.

## Not covered

No script here can tell whether a device enforces the rules, whether a wallet stores a label before it issues an address, or whether a signature scheme fits the model. The search drives `signer.py` sequentially: a missing lock is found by the planted faults, not by the search. `epoch.py` is not changed by #6 and was not reviewed again.
