# Brief: review-bip-epochs-1215: multi-lens review of the draft BIP "Wallet Epochs for Stateful Signatures", round 1 (six Fable lenses), 2026-12-15

> Published copy. Written by the review coordinator, Claude Opus 5.5 (claude-opus-5-5), effort not recorded. It dispatched the six lenses as Claude Fable 5.2 (claude-fable-5-2), effort max. Lens l3 continued on Claude Opus 4.8 (claude-opus-4-8) after a safeguard refusal (see README.md).

C = <local>/coordinator. bg002h (bg002h) wrote this draft with Codex (Astra). He believes it solves an important
problem in post-quantum Bitcoin wallet state backup and recovery, and wants a very hard, deep review before it goes further. All agents are Fable
5.2 (claude-fable-5-2) at max effort, at his request. You are ONE lens; five other lenses run in parallel and a refutation pass follows. Stay on your
lens's question.

## Target (fixed; read-only)
- Public repo github.com/bg002h/bitcoin-wallet-epochs, commit 5af0ff3d1d4fb6b00b9a3cfcbd5ed3d479da5bf0. Local clone: <local>/repo.
  Make your own copy first: `git clone -q <local>/repo <local>/<lens>` (lens = l1..l6) and
  `git -C <copy> checkout -q 5af0ff3d1d4f`. Work only there and in the same directory for scratch files. Never edit <local>/repo.
- Files: bip-XXXX.md (the draft, 236 lines), DISCUSSION.md, README.md, bip-XXXX/epoch.py (reference codec and transitions), bip-XXXX/test_epoch.py,
  bip-XXXX/vectors.json, bip-XXXX/Epoch.lean.
- NO push, no GitHub issues, PRs, comments, stars or forks, on this repo or any other. Nothing leaves this machine. Do not commit anything in C.

## Settled (machine-verified by the coordinator; do not re-derive or re-report)
- `python3 -B bip-XXXX/test_epoch.py -v` from the repo root: 14 tests, OK.
- An independent recompute (coordinator's own script, not epoch.py) of every `valid` vector in vectors.json: identifier =
  T("WalletEpoch/Record", wire[0:108]), check bytes = wire[108:112] = id[0:4], policy = T("WalletEpoch/Descriptors", frame(receive)||frame(change))
  = wire[36:68], length 112: all 3 match. The first id equals the BIP's printed 5b9e5ddb639dc831511997f677961a57a1c55965f2d7eda1773b58dec744b0ba.
  vectors.json has 3 valid, 12 invalid, 12 ceiling vectors.
- Lean is NOT installed on this machine (lens 1 installs it; see l1).
- The draft is a public, unnumbered discussion draft. Status Draft. No submission to the BIPs repo yet.

## Severity for this review
- Critical: following the text as written lets a conforming implementation reuse a one-time index, sign outside the registered policy, lose or
  misreport funds, or a guarantee the text states (or its proof claims) is false.
- Important: a real defect: a missing case or unsound assumption that matters for safety; an ambiguity where two reasonable readings lead to
  different security or interoperability outcomes (name both readings); a factual or cited claim that is wrong and that a reader would rely on.
- Minor: a defect that fails closed or needs two or more unusual conditions (list them); unclear text with one reasonable reading. Nit: wording.
- Every C/I needs: the exact quoted line(s) with bip-XXXX.md line numbers (or file:line) at 5af0ff3; a concrete counterexample or scenario, EXECUTED
  where it can be (a script, a Lean snippet, a vector), with the command and its output pasted; and a proposed replacement text for the draft.
- External protocol facts (BIPs, RFCs, NIST SPs, SHRINCS, Bitcoin Core) are checked against the authoritative source text, fetched and cited
  (URL plus section). Never from memory alone. Say "unverified" when you could not fetch a source.

## The lenses (each agent does ONLY its own)
- l1 Index safety and the Lean model. One question: does the draft truly guarantee that no one-time index of one actual key is ever used twice,
  and that the mode 1 cut is sound, across: interruption and ambiguous commits, batches, reorganizations, several keys per transaction, a key in
  several pools, policies or successor epochs, schedule fields at their extremes (start > 0, N = 2^64, saturation, rate or initial = N, U
  "truncated to the height range"), and recovery repeated more than once? And does Epoch.lean prove what the draft (lines 224 and 159) says it
  proves; does the model's History match the prose; is any hypothesis vacuous or stronger than the prose? Build and check the proof exactly as
  README.md says. Install Lean only under <local>/cache: elan with ELAN_HOME=<local>/elan and `--no-modify-path` (no edits to shell
  profiles or anything under $HOME; put $ELAN_HOME/bin on PATH per command), toolchain leanprover/lean4:v4.36.0; if that version does not exist, say so and use the nearest release,
  naming it. Also check epoch.py's reservation and recovery transitions against the prose. Try to construct counter-histories (as Lean examples or
  Python traces).
- l2 Post-quantum scheme fit and the claim. One question: does the slot/cursor model, durable reservation and mode 1 (skipping unused indices up
  to C(U)) match how real stateful and few-time hash-based schemes work, and is it safe for them? Check against the primary texts: SHRINCS 0.2.0
  (the commit the draft pins, line 214), XMSS/XMSS^MT (RFC 8391), LMS/HSS (RFC 8554, including section 9.2), NIST SP 800-208 (state management,
  section 8 and its hardware requirements), SLH-DSA (FIPS 205) as the stateless fallback, and any SHRINCS successor text you can find. Include:
  does skipping indices cost signature size or security in each scheme; does the draft's reading of SHRINCS's state rules match SHRINCS; what
  prior art exists for reserve-ahead, coarse-bound or clock/height-bound index recovery (e.g. McGrew et al., "State Management for Hash-Based
  Signatures", and later work); is anything here new. Then give an honest, reasoned verdict on bg002h's claim: what problem in post-quantum wallet
  state backup and recovery does this draft solve, what does it not solve, and how important is it compared with the alternatives.
- l3 Attacker. One question: with the draft followed exactly, what can an attacker achieve? Consider a malicious or compromised host, a stale or
  lying node, forged or withheld headers, storage rollback or cloning of the device, substitution of the record or a descriptor (4-byte check,
  identifier, untrusted host channel), the debit cap (change classification, fee games, RBF and CPFP, splitting one payment across many
  transactions, self-payment, mixed-policy inputs), faked or premature migration status, reorg games that raise or lower the ceiling, denial of
  service by burning slots, and privacy leaks from the record. For each attack say what the draft's text prevents and what it leaves open.
- l4 Bitcoin protocol and wallet practice. One question: is every Bitcoin-protocol statement and requirement correct and implementable by real
  wallets? Check next-block eligibility (lines 112-114) against BIPs 65, 68, 112, 113 and Bitcoin Core validation.cpp v30.0 (the cited lines);
  the chain-evidence section (lines 124-130) against SPV and header-chain facts; the PSBT flow (BIP 174, BIP 370) with several signers and a
  coordinator; how air-gapped hardware signers work today; the relation to BIP 380, BIP 388 and draft BIP 393 (is a separate record justified,
  or should this extend BIP 388?); the network field (genesis hash) per network; descriptor rules (charset, checksum, BIP 382 sample). Fetch and
  check every reference link in the draft: does it say what the draft says it says?
- l5 Clean-room interoperability. One question: can a second implementer build an interoperable codec and ceiling function from the prose alone?
  BEFORE reading epoch.py or test_epoch.py, write your own codec (Python 3 stdlib, in your copy, with the Write tool) from bip-XXXX.md only:
  encode, decode with every rejection rule, identifier, policy commitment, C(H), debit. Log every point where the prose forced a guess. Then run
  it against vectors.json. Only then read epoch.py and run a differential test between the two (edge values and at least 100000 random records
  and heights, including N = 2^64, saturation and every rejection rule). Every disagreement or forced guess is a finding; grade it by whether two
  implementations could disagree on accept/reject, identifier or ceiling.
- l6 BIP format and readiness. One question: is this draft ready for a bitcoin-dev mailing-list post as a BIP draft, and what would a skeptical
  expert reviewer object to first? Check the preamble and sections against BIP 3 (fetch bip-0003 from github.com/bitcoin/bips; BIP 2 if BIP 3 is
  not active), normative-language consistency (RFC 2119 words, lowercase must/should used normatively, MUSTs that cannot be tested),
  undefined terms, internal contradictions between sections, the worked example (recompute every number in lines 173-187), and whether
  README.md and DISCUSSION.md say anything the draft does not support.

Each report may end with an "Outside my lens" section of at most 3 items, ungraded, one line each.

## Report
Your report: `C/agent-reports/review-bip-epochs-<lens>-1215.md` (lens = l1-safety, l2-pq, l3-attacker, l4-protocol, l5-interop, l6-editorial).
Line 1 title; line 2 your model name and id (Fable 5.2, claude-fable-5-2). Write findings as you go (compaction can drop context). Each finding:
id (<lens>-<n>), grade, quoted line(s), scenario with executed evidence, proposed replacement text. A short "What holds" section: what you tried
to break and could not (one line each). `SECRET none` (no wallet secrets are in scope). Final action: bold ⚠ first line if any C/I; counts line
last (`C n / I n / M n / N n`). Return only a short summary plus the path.

Rules: no heredocs (write files with the Write tool; run them by path), use `git -C`, no `rm -rf`, never kill by pattern (exact PID only), never
bare git stash, never sudo, no builds or installs under /tmp or $HOME (use <local>/<lens>), run Python on downloaded data
with `-I` where it does not break the repo's own imports. Never print bg002h's email or any secret. Test keys only; never real wallet data.

## Added after dispatch
- l6 only (bg002h reported, 12-15): the fenced block at lines 49-53 is cut off on iOS Safari (no-wrap pre, line 52 is 72 chars, hidden scroll bar); l6 lists every code line and table too wide for a phone with narrower texts.
- All lenses (bg002h 12-15: "100% effort and all permissions granted for BIP review"): install any tool, toolchain or package you need under <local>/cache, fetch any source, build any reference implementation, use the 24 cores freely. Still off: anything posted or pushed to GitHub.
- All lenses (bg002h 12-15: "Review reports should go in the repo for others to review as well."): your report will be published in the public BIP repo. Write it for an outside expert: call the author "the author" or "bg002h", never a first name; no emails; local paths will be redacted mechanically.
