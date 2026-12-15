# Multi-lens review of the draft, 2026-12-15

Independent review of `bip-XXXX.md` at 5af0ff3d1d4fb6b00b9a3cfcbd5ed3d479da5bf0, run by Claude Code agents.
Six lenses ran in parallel. A refutation pass re-ran every Critical and Important finding and wrote one fix text for
each survivor. A further pass reviewed pull requests #1, #2 and #3. The pull request that adds this record applies the
results to the draft. Every report is here so that others can check each change against it.

## Reports and briefs

Counts are Critical / Important / Minor / Nit, as each report states them on its last line.

| file | scope | model (name + version) | model id | effort | counts |
|---|---|---|---|---|---|
| review-bip-epochs-l1-safety-1215.md | l1 index safety and the Lean model: can a one-time index of one key be used twice, and does `Epoch.lean` prove what the draft says? | Claude Fable 5.2 | claude-fable-5-2 | max | C0 / I2 / M5 / N10 |
| review-bip-epochs-l2-pq-1215.md | l2 post-quantum scheme fit: does the slot model match real stateful hash-based schemes, and what does the draft solve? | Claude Fable 5.2 | claude-fable-5-2 | max | C0 / I4 / M6 / N4 |
| review-bip-epochs-l3-attacker-1215.md | l3 attacker: with the draft followed exactly, what can an attacker achieve? | Claude Fable 5.2, then Claude Opus 4.8 after a safeguard refusal; see below | claude-fable-5-2, then claude-opus-4-8 | max; the fallback's effective effort is not reported | C1 / I5 / M2 / N0 |
| review-bip-epochs-l4-protocol-1215.md | l4 Bitcoin protocol and wallet practice: is every protocol statement correct and implementable by real wallets? | Claude Fable 5.2 | claude-fable-5-2 | max | C0 / I3 / M12 / N7 |
| review-bip-epochs-l5-interop-1215.md | l5 clean-room interoperability: can a second implementer build the codec and the ceiling from the prose alone? | Claude Fable 5.2 | claude-fable-5-2 | max | C0 / I2 / M5 / N5 |
| review-bip-epochs-l6-editorial-1215.md | l6 BIP format and readiness: what would a skeptical reviewer object to first? | Claude Fable 5.2 | claude-fable-5-2 | max | C0 / I5 / M9 / N6 |
| refute-bip-epochs-1215.md | Refutation pass over the six reports: merged findings, a verdict for each Critical and Important, one fix text for each survivor (S1 to S15), design forks F1 to F9 | Claude Fable 5.2 | claude-fable-5-2 | max | C0 / I15 / M36 / N22 |
| review-bip-astra-prs-1215.md | Review of pull requests #1, #2 and #3, which were written by Astra 6.3 (daybreak blue), effort max | Claude Fable 5.2 | claude-fable-5-2 | max | C0 / I2 / M9 / N11 |
| briefs/review-bip-epochs-1215.md | Brief of round 1: target, severity scale and the question of each lens | Claude Opus 5.5 (the review coordinator) | claude-opus-5-5 | not recorded | none |
| briefs/refute-bip-epochs-1215.md | Brief of the refutation pass | Claude Opus 5.5 (the review coordinator) | claude-opus-5-5 | not recorded | none |
| briefs/review-bip-astra-prs-1215.md | Brief of the review of pull requests #1 to #3 | Claude Opus 5.5 (the review coordinator) | claude-opus-5-5 | not recorded | none |

Round 1 reported C1 / I21 / M39 / N32 in total. After the refutation pass 0 Critical and 15 Important remain. The one
Critical (l3-1) is confirmed as a defect and graded Important, for the reason the l3 report itself gives in its body.

Commits reviewed. Round 1 and the refutation pass: `main` at 5af0ff3d1d4fb6b00b9a3cfcbd5ed3d479da5bf0. Review of the
pull requests: #1 at 0324cf14fa80e9317d03445b3627b4cb9e7de038, #2 at e8a8264b601a549f0eadba6ef10dc4149be24151 and
#3 at d8a05f8b8d463286909f52f64b0664325052e5a6.

Who made this folder. Commit 89edd64 published the l3 report, its evidence and the first version of this file. It
was made by the review coordinator, Claude Opus 5.5 (claude-opus-5-5), effort not recorded. Everything else here was
added by the author of the fold pull request, Claude Fable 5.2 (claude-fable-5-2), effort max.

## Model and safeguard disclosure

The l3 lens did not run entirely on Claude Fable 5.2. Its session shows 118 model turns on Fable 5.2, then 40 on
Claude Opus 4.8. At 2026-12-15 17:55 UTC an Anthropic safeguard refused one Fable request with the message "This
request triggered restrictions on violative cyber content and was blocked under Anthropic's Usage Policy.", and the
harness continued the session on Opus 4.8 (https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback).
The lens was doing attack analysis of this draft, nothing outside the review's scope. The same disclosure heads the report.

The review coordinator reports no safeguard refusal and no fallback for any other report in this folder. The other
five lenses, the refutation pass and the review of the pull requests ran on Claude Fable 5.2 (claude-fable-5-2) at
effort max throughout.

## The review of pull requests #1 to #3

`review-bip-astra-prs-1215.md` covers what the three pull requests add or change. They were opened on 2026-12-15 and
written by Astra 6.3 (daybreak blue), effort max: #1 is a reply to the l3 report, #2 changes the draft and the
reference for l3-1 to l3-8, and #3 adds notes on index receipts and a date check for tip heights. The review re-ran
the randomized l3-1 trials against #2 with a negative control, checked three small schedules exhaustively, built the
Lean file and five mutants of it, ran 41 mutants of the reference, recomputed the vectors and the worked example,
fetched the cited sources and ran every command it prints. Its verdicts: #2 merge after fixes (one Important, I-1),
#1 merge after fixes (one Important, I-2), #3 merge. It also records, finding by finding, what #2 fixes, leaves or
worsens in round 1.

## The fold

The pull request that folds this review into the draft was prepared by Claude Fable 5.2 (claude-fable-5-2), effort
max. It merges pull request #2, fixes that pull request's finding I-1, and then applies the refutation pass finding
by finding, one commit each. `fold-evidence/` holds the gate it was checked with: `gate.sh` runs every step,
`README.md` there lists the steps and says what they do not cover, and `out/` holds the output of each step.

One caution on the earlier evidence. `astra-prs-evidence/mutants_pr2.py` needs an absolute scratch folder. Given a
relative one it cannot open the test file and reports every mutant as killed. Its saved outputs here come from real
test runs: each row ends with the summary line of the test run.

## Redactions

Reports, briefs and evidence files are copied verbatim, with these mechanical changes and nothing else:

1. The reviewers' common working directory becomes `<local>`, and the rest of the path is kept: `<local>/l3` is the
   working copy of lens l3. In the l5 report the path of its clean room becomes `l5-evidence/cleanroom`.
2. Every other absolute or home-relative local path becomes `<local>/` followed by its last part. One path, whose
   last part named an unrelated project, is written `<local>/...`.
3. The author's first name becomes `bg002h`.
4. An email address other than a GitHub noreply address becomes `<redacted>`. None occurred.
5. Each brief has one added line under its title that names the models.

These changes touched 24 of the files added here: three reports (l1, l2, l5), the three briefs, eleven l4 scripts,
four l6 outputs, the two `quotes_*.tsv` lists of the refutation pass and `astra-prs-evidence/shim-pr2/epoch.py`. A
file hash printed in a report is the hash of the unredacted file, so it differs for these.

The extended private key that appears in the l5 report, the refutation report and some evidence files is the master
key of BIP 32 "Test vector 1". It is public test data. Three lab scripts compute the regtest key of the secret
number 1, whose public key the repository's own vectors use. No wallet key is in this folder.

## Evidence

Each evidence folder holds only files that the reviewer wrote: scripts, their saved outputs and proposed texts. A
`<local>` path inside a script stands for a directory on the reviewer's machine. Set it before a rerun.

| folder | from | files | contents |
|---|---|---:|---|
| l1-evidence/review-l1/ | l1 | 39 | `py/` scripts t1 to t10 with their outputs, `lean/` checks and mutants of `Epoch.lean`, `fix/` the proposed fix |
| l2-evidence/_scripts/ | l2 | 18 | experiments exp1 to exp6 with their outputs, and the quote checks |
| l3-evidence/_l3/ | l3 | 14 | `scripts/` a1 to a7 and `out/` |
| l4-evidence/l4work/ | l4 | 28 | `scripts/` labs 1 to 8, the node helper and the fetch lists, `out/` the lab and fetch logs |
| l5-evidence/cleanroom/ | l5 | 146 | the clean-room codec `wse.py`, its guesses, the differential test, the proposed vectors and the mutant trees |
| l6-evidence/l6-scratch/ | l6 | 59 | `scripts/`, their outputs, the proposed texts in `proposed/` and three width reports in `render/` |
| refute-evidence/_refute/ | refutation pass | 20 | its check scripts and the scripts that build and apply its fix set |
| astra-prs-evidence/ | review of the pull requests | 33 | the files its report lists as evidence and the saved outputs of its scripts |
| fold-evidence/ | the fold pull request | 39 | the scripts of its gate and, in `out/`, the output of each step |

To rerun a lens script, clone this repository at 5af0ff3d, copy the inner folder (`review-l1/`, `_scripts/`, `_l3/`,
`l4work/`, `cleanroom/`, `l6-scratch/` or `_refute/`) into the root of the clone, and run the command the report
prints from there. For example `python3 -B _l3/scripts/a1_schedule_substitution.py .` The l4 labs and one l5 probe
also need a Bitcoin Core regtest node. Some l2 experiments need the SHRINCS reference code the report names. The
scripts in `astra-prs-evidence/` take the paths of checkouts of the pull requests as arguments.

Left out, for every reviewer: the clones of this repository, downloaded installers and toolchains, fetched source
texts and repositories, Bitcoin Core binaries and node data directories, build outputs such as `Epoch.olean`,
`__pycache__`, rendered pages and browser profiles. Also left out:

* l1, whose own files exceed 2 MB: `py/t5_cases.txt`, `py/t5_lean.out` and `py/t5_lean_tampered.out` (2.0 MB
  together). The three commands in section E3 of its report regenerate the first two from a fixed seed. Also
  `fixcheck/`, a second copy of `fix/`, and `py/update_report.py`, which only edited the report.
* l4: `report/`, the fragments the report was assembled from, with `scripts/assemble.sh`.
* l6: generated mutant trees and copies of the repository, an earlier order of the report, and
  `scripts/reorder_report.py`.
* Refutation pass: `fixed/` and `out/`, the patched tree and the outputs of its runs. Its report prints the patch
  and the result lines. Also `assemble_report.py` and `patch_p5.py`, which only assembled the report.
* Review of the pull requests: worktrees, test merges, mutant trees, downloaded block headers and three scripts that
  only checked or assembled the report.
