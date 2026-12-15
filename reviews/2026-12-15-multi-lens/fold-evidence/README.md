# Gate of the fold

Claude Fable 5.2 (claude-fable-5-2), effort max.

This folder holds the checks that the pull request "Fold multi-lens review into the draft" was run through, and their outputs. The scripts were written for that pull request. They use the review's own evidence where it exists (`../l3-evidence`, `../l5-evidence`, `../astra-prs-evidence`) and do not change it.

## Run it

From the repository root of a disposable full clone with no local changes, with Python 3.10 or later, Lean 4.36.0, curl, git and tar:

```sh
bash reviews/2026-12-15-multi-lens/fold-evidence/gate.sh \
  ../gate-sources ../gate-work
```

The two arguments are a folder for fetched source texts and an empty work folder. Both are outside the checkout here, so the checkout stays clean except for `bip-XXXX/Epoch.olean`, which the README's Lean command writes. The script prints each command as it runs it, then PASS or FAIL with the step's result line, and exits 1 if a step fails. A step passes only when its command exits 0 and prints its result line. A full run takes about six minutes on 24 cores, most of it in the differential.

## Steps

| Step | Script | What it checks |
|---|---|---|
| tests | the first command block of `README.md`, as printed | the reference tests |
| lean, lean-axioms | the second command block of `README.md`, as printed; `check_output.py` | the model builds with warnings as errors and replays; the five theorems depend on `propext` and `Quot.sound` only |
| lean-mutants | `lean_mutants.py` | six single changes to `Epoch.lean` are each rejected with a Lean error |
| fetch-sources | `fetch_sources.sh` | fetches the raw texts of BIP 32, 54, 68 and 380, seven files of Bitcoin Core v30.0, the SHRINCS draft, the typo list of the BIPs repository and the seven forum posts the draft draws on |
| recompute | `recompute.py`, `bip380.py` | every vector and every number in the draft, `DISCUSSION.md`, `README.md` and `Epoch.lean`, recomputed without `epoch.py`; constants, cited line ranges and the statements taken from forum posts compared with the fetched texts; code blocks at most 60 characters wide |
| recompute-controls | `controls.py` | an unaltered copy passes; five altered copies are each refused, in the expected group and no other |
| link-controls | `links_control.py` | `links.py` refuses seven kinds of broken link and accepts three good ones |
| links | `links.py` | every link of the three documents is fetched; cited line ranges, anchors and forum posts exist |
| l3-1-rule-trials | `../l3-evidence/_l3/scripts/a1_fix_check.py`, `check_output.py` | 200,000 random histories: a cut bound to the record identifier reuses no index, and the rule of the draft at 5af0ff3 does (the control) |
| l3-1-reference-trials | `../astra-prs-evidence/p_a1_fix_check.py`, `check_output.py` | the same histories through `reserve` and `recover`: no reuse, with cuts accepted and reservations made after them, and the control reusing |
| model-check | `../astra-prs-evidence/modelcheck_pr2.py`, `check_output.py` | exhaustive search of three small schedules with power failures between the two writes |
| headers-without-bip54, headers-with-bip54 | `../astra-prs-evidence/printed/timewarp.sh` | the review's forged header chain passes the median and future-time checks up to height 10,336,608, and is rejected at the first difficulty period once the two timestamp rules of BIP 54 are applied |
| differential | `differential_fold.py` | lens l5's clean-room codec against the reference, 24 million records |
| differential-controls | `differential_fold.py` with `controls` | nine controls are each detected: l5's six mutations of the clean-room side, and the comparison without each of the three rules the text has gained |
| mutants | `mutants.py` | 62 single-rule changes to `epoch.py`: none passes the suite, and each is killed by a named test |
| mutants-pr2-list | `../astra-prs-evidence/mutants_pr2.py`, `check_output.py` | the 41 mutants of the review of PR #2, unchanged, each killed by a failing test |
| typos | typos-cli with the configuration of the BIPs repository | spelling |
| whitespace | `git diff --check` | whitespace errors in the changed files |

A step whose name ends in `-run` only produces the output that the next step checks.

`mutants_pr2.py` needs an absolute scratch folder. Given a relative one it cannot open the test file, and it then reports every mutant as killed. `gate.sh` passes an absolute path, and the step after it accepts a kill only when the line ends with the summary of a failed test run.

## Not covered

No script here can tell whether a device enforces the rules, whether the prose is complete or free of contradiction, or whether a signature scheme fits the slot model. Those were the questions of the review lenses. `links.py` shows that a link resolves and that a cited line range, anchor or post exists. It does not show that the page says what the draft says: `recompute.py` does that only for the constants, line ranges and posts its source lists. The forum posts are not pinned, and a post can be edited after this check.

## Outputs

`out/` holds the output of each step, and `out/summary.txt` the lines that `gate.sh` printed. `<work>` in the summary stands for the absolute path of the work folder. The run was made on the files of the pull request's head before `out/` itself was added, and repeated on the head with the same result lines. The last line of the summary names the checked draft and reference by their git object ids: compare them with `git rev-parse HEAD:bip-XXXX.md HEAD:bip-XXXX`. Timings differ between runs.
