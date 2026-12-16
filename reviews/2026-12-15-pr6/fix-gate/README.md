# Gate of the fixes to PR #6

Claude Fable 5.2 (claude-fable-5-2), effort max.

This folder holds the checks that the pull request "Review fixes for PR #6" was run through, and their outputs. `gate.sh` repeats every step of the gate of the earlier fold (`../../2026-12-15-multi-lens/fold-evidence/gate.sh`) with that gate's own scripts, unchanged, and adds the checks of this review. The scripts of the review are in `../evidence`.

The archived output in `out/` records PR #7. The follow-up to that review adds a direct check of the mode 0 retirement flag. The current gate therefore requires all 48 faults to be caught, including F40. See [the response](../astra-response.md).

## Run it

From the repository root of a disposable full clone with no local changes, with Python 3.10 or later, Lean 4.36.0, curl, git and tar:

```sh
bash reviews/2026-12-15-pr6/fix-gate/gate.sh \
  ../gate-sources ../gate-work
```

The whole gate takes about 5 minutes on 24 cores. The two arguments are a folder for fetched source texts and an empty work folder. Both are outside the checkout here, so the checkout stays clean except for `bip-XXXX/Epoch.olean`, which the README's Lean command writes. The clone has to contain the head of PR #6, commit `a46bbb01`, which every branch built on that pull request does. The scripts of the review run under Python 3.10 as well as under later versions: the format in which the test runner names a test changed in 3.11, and `run_mutants.py` reads both.

## Why the earlier gate is not enough

The earlier gate was written for the tree of its own pull request. On the head of PR #6 three of its 25 steps fail, each for a reason that PR #6 introduces.

| Step of the earlier gate | Why it fails on PR #6 | What this gate does |
|---|---|---|
| lean-axioms | it wants exactly five theorems, and PR #6 adds two | `check_fix.py lean-axioms` wants the eight that `Epoch.lean` has now, and that every theorem that is not private is printed |
| mutants | `mutants.py` copies `epoch.py`, `test_epoch.py` and `vectors.json`; the tests now import `signer.py`, so the unchanged suite cannot start | the step sets `PYTHONPATH` to `bip-XXXX`; the copied, mutated `epoch.py` still comes first on the path |
| mutants-pr2-list | the same, in `mutants_pr2.py` | the same |

No archived script is changed.

## Steps

Steps of the earlier gate keep their names and scripts. See its README for what each one checks. The steps below are new or replaced.

| Step | Script | What it checks |
|---|---|---|
| tests-signer | `check_fix.py tests` | the run is OK and the sixteen tests of the signer example ran and passed |
| lean-axioms | `check_fix.py lean-axioms` | the eight theorems depend on `propext` and `Quot.sound` at most |
| lean-statements | `../evidence/lean_checks.py` | eight single changes to the statements of `distinctKeys`, `firstReservations` and `safeTogether` are each rejected by Lean; the third part of `firstReservations` builds alone, without the history model |
| fetch-topic | curl | fetches the first post of the forum topic that Rationale cites two facts from |
| spec | `check_fix.py spec` | each sentence that the pull request describes is in `bip-XXXX.md` exactly once and under the stated section; the two phrases it replaced are absent; the two cited facts are in the fetched post |
| record-unchanged | `git diff --exit-code` | `epoch.py` and `vectors.json` are byte for byte those of PR #6 |
| signer-code | `check_fix.py code` | `signer.py` differs from the one of PR #6 in its module docstring only |
| mutants, mutants-pr2-list | the archived scripts, with `PYTHONPATH` set | 62 and 41 single changes to `epoch.py`, each killed by a failing test |
| planted-faults | `../evidence/run_mutants.py`, `check_fix.py planted` | 48 single changes to `signer.py`; all 48 must turn a test red, including the two that remove the lock in 60 of 60 runs each |
| fix-controls | `check_fix.py controls` | each check of `check_fix.py` is run on an input that it has to refuse: the files of PR #6, or an output of this run with one fact altered; 8 of 8 are refused |
| random-histories | `../evidence/sim_signer.py` | 22,000 random histories of the real `signer.py` in each of 14 environments; no index used twice and no retired key returning while the premises of `signer.py` hold |
| wording-probe | `../evidence/wording_probe.py` | what `signer.py` does in each case that the new sentences cover, asserted result by result |
| revert-each | `../evidence/revert_each.sh` | reports, for each commit on top of PR #6, whether `git revert` of that commit alone applies; it cannot fail |

## Not covered

No script here can tell whether a device enforces the rules, whether the prose is complete or free of contradiction, or whether a signature scheme fits the slot model. No code in the repository issues an address, so the rule on storing a label before a branch receives is text only. The spec step checks that sentences are present. It does not check that they are right. The random histories are sequential: a missing lock is found by the planted-faults step, not by them.

## Outputs

`out/` holds the output of each step, and `out/summary.txt` the lines that `gate.sh` printed. `<work>` and `<repo>` in the summary stand for the absolute paths of the work folder and the checkout. The run was made on the commit before `out/` itself was added. The last line of the summary names that commit, the draft and the reference by their git object ids. The gate was run again on the head of the pull request, and the description of the pull request gives those result lines. The two runs differ in their timings, in the commit id, and in the number of commits that `revert-each` counts.
