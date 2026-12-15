# Brief: review-bip-astra-prs-1215: review of BIP PRs #1, #2, #3 (one Fable agent, max effort), 2026-12-15

> Published copy. Written by the review coordinator, Claude Opus 5.5 (claude-opus-5-5), effort not recorded. It dispatched one agent as Claude Fable 5.2 (claude-fable-5-2), effort max.

C = <local>/coordinator. Repo github.com/bg002h/bitcoin-wallet-epochs (public). Report:
C/agent-reports/review-bip-astra-prs-1215.md (write as you go). bg002h asked: "Dispatch another fable max effort agent to review the pull
requests Astra made on our BIP". The author (bg002h) granted all permissions for this review: installs under <local>/cache, fetches, compute.
You post NOTHING to GitHub (no comments, reviews, pushes, merges); the coordinator relays your report.

## Targets (pin these heads; if a head moved, review the new head and say so)
- PR #1 `codex/epoch-l3-response` head 0324cf14, base `review/fable-1215` (89edd64c): adds reviews/2026-12-15-multi-lens/response-bip-epochs-l3-1215.md,
  a response to all eight findings of the l3 attacker report.
- PR #2 `codex/epoch-l3-guardrails` head e8a8264b, base main 5af0ff3d: "Require the original protected registration for recovery and signing";
  changes bip-XXXX.md, bip-XXXX/epoch.py, bip-XXXX/test_epoch.py, bip-XXXX/Epoch.lean, README.md, DISCUSSION.md (+269/-72).
- PR #3 `codex/epoch-evidence` head d8a05f8b, base main 5af0ff3d: "Show how to document signature indices and sanity-check tip heights";
  adds bip-XXXX/evidence.md and changes DISCUSSION.md (+75).
Work in a fresh clone: `git clone https://github.com/bg002h/bitcoin-wallet-epochs <local>/astra-prs/repo`, then
`git -C <repo> fetch origin pull/1/head:pr1 pull/2/head:pr2 pull/3/head:pr3`. Lean 4.36.0 is installed under <local>/elan (use it;
`ELAN_HOME=<local>/elan`, never touch $HOME).

## Context (read what each question needs; do not re-review the round-1 draft)
- Round-1 brief (severity scale for a BIP, rules): C/briefs/review-bip-epochs-1215.md. Six round-1 reports:
  C/agent-reports/review-bip-epochs-{l1-safety,l2-pq,l3-attacker,l4-protocol,l5-interop,l6-editorial}-1215.md. The l3 report's first block
  ("Disclosure (added by the review coordinator...)") is not a finding.
- Lens evidence to re-run against the PR heads: l3 <local>/l3/_l3/scripts (e.g. a1_fix_check.py runs the randomized
  index-reuse trials: `python3 -B <script> <repo dir> 200000`), l1 <local>/l1/review-l1/, l5 clean-room codec
  <local>/l5/cleanroom/ (differential.py), l6 <local>/l6/l6-scratch/scripts/.
- A separate Fable refutation pass over round 1 is running against 5af0ff3d (C/agent-reports/refute-bip-epochs-1215.md when done). Do not
  duplicate it: your scope is what the three PRs change.

## Questions
1. PR #2 (normative). For each round-1 finding it claims to address (any lens, not only l3): does the change fix it? Re-run that finding's
   evidence against pr2 (paste command and result line; l3-1's randomized trials must show zero reuse under the PR's rule, with the draft's
   rule as the negative control). Does PR #2 create a new index-reuse path, a signature outside policy, a false stated guarantee, or a rule
   two implementations would read differently (Critical/Important per the round-1 scale)? Does it make any other lens's finding worse
   (in particular l1-safety-1/2, l2-1..l2-4, l4-1..l4-3, l5-1/l5-2, l6-1..l6-5)? Gate pr2 yourself: `python3 -B bip-XXXX/test_epoch.py -v`,
   the Lean build and replay exactly as its README says (axioms listed), an independent recompute of any changed vector or worked-example
   value, every new or changed link fetched.
2. PR #1 (response document). For each of the eight responses: is every factual claim true against the draft, PR #2 and PR #3 (quote and
   check)? Is any finding dismissed or downgraded with a wrong argument (show the counter-run)? A false claim in a published response is a
   finding.
3. PR #3 (evidence document). Are the documented procedures correct and safe to follow as written (signature-index records, tip-height
   sanity checks)? Check every Bitcoin Core or BIP claim against the source text; run any command it prints.
4. Per PR: MERGE / MERGE AFTER FIXES (list the fix texts) / DO NOT MERGE (why), and the merge order you recommend relative to each other and
   to the pending fold PR (it will be built on `review/fable-1215` from the refutation's survivors).
Each finding: quoted lines (file:line at the PR head), executed evidence, and replacement text. Grade on the round-1 scale.

## Report
Line 1 title; line 2 "Claude Fable 5.2 (claude-fable-5-2), effort max". Sections: Verdicts per PR; Findings (ranked); Round-1 findings each PR fixes,
leaves or worsens (one table); Gate results; Merge order. `SECRET none`. Final action: bold ⚠ first line if any C/I; counts line last
(`C n / I n / M n / N n`). Return only a short summary plus the path.
Your report will be published in the public BIP repo: write for an outside expert; call the draft's author "the author" or "bg002h"; identify
PRs #1-#3 as "Astra 6.3 (daybreak blue), effort max" (their own text; effort per bg002h 12-15; bg002h 12-15 wants model, version and effort named), never a first name; no emails; local paths are redacted on publishing.
Rules: no heredocs (Write tool; `git commit -F` if ever needed), `git -C`, no `rm -rf`, exact-PID kills only, no sudo, never a wait loop whose
condition can never change, never bare git stash. Text with backticks goes in single quotes or a file, never inside "..." on a command line.
Never touch <local>/.bitcoin, bitcoin.service, <local>/bin or <local>/...
