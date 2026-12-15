**⚠ 0 Critical and 15 Important survive the refutation pass (S1 to S15). Five of the fixes need a design decision by the author (forks F1, F2, F3, F4, F6); four more have a stated alternative (F5, F7, F8, F9).**
# Refutation pass over round 1 of the review of the draft BIP "Wallet Epochs for Stateful Signatures" (refute-bip-epochs-1215)
Fable 5.2 (claude-fable-5-2), max effort. Target: github.com/bg002h/bitcoin-wallet-epochs at 5af0ff3d1d4fb6b00b9a3cfcbd5ed3d479da5bf0.

## Result in short

- Round 1 reported C 1 / I 21 / M 39 / N 32 in six lens reports (93 numbered findings). Every Critical and Important was re-run or re-read against the draft at 5af0ff3 and against the cited sources.
- **No Critical survives.** The one Critical (l3-1) is real as a defect and is downgraded to Important: the draft's own precondition at line 151 forbids the unsafe history, and the l3 report says so itself (its line 96).
- **15 Important items survive** after merging (S1 to S15 below). They come from the one Critical, 17 of the 21 round-1 Importants and two of the four parts of l6-3. Three round-1 Importants are downgraded to Minor (l3-4, l3-6, l6-1), as are the other two parts of l6-3.
- **No round-1 Critical or Important is refuted outright.** Six sub-claims and one proposed fix are refuted (section "Refuted").
- Nine design forks are marked (section "Design forks", F1 to F9). Five survivors (S6, S9, S10, S11, S13) can be fixed only by the author choosing an option. For four more (S1, S4, S8, S14) the fix text follows one option and the alternative is described. For each fork one option is recommended and written out, and the other is given as text.
- One consolidated set of replacement texts was built and run: 76 texts for `bip-XXXX.md` (Appendix A), 9 for `README.md` and `DISCUSSION.md` (Appendix B), and a patch to `epoch.py`, `test_epoch.py` and `vectors.json` (Appendix C). On the patched tree the README commands run as printed (18 tests pass, the Lean file builds and checks) and 21 single-rule mutants of `epoch.py` are all caught. On the tree at 5af0ff3 the same suite lets 12 of the 17 applicable mutants pass.

## How to read this report

- **Survivors**: each item lists its round-1 sources, the verdict, where the defect is (file and line at 5af0ff3), the failure, what was run to try to refute it, and the fix as a list of replacement ids. `R..` ids are texts for `bip-XXXX.md` in Appendix A, `O..` ids are texts for `README.md` and `DISCUSSION.md` in Appendix B. Line numbers always refer to the files at 5af0ff3.
- Each replacement text is tagged: Important fix, design fork (recommended option), Minor or Nit. The set applies with or without the fork texts (checked both ways).
- Commands are written relative to the reviewer's working copy of the repository. `_refute/` holds this pass's own scripts and outputs. `l1/` to `l6/` are the lens directories of round 1.

## Method and grading rule

1. Every executed claim of a round-1 Critical or Important was run again against a fresh copy at 5af0ff3, with outputs compared byte for byte to the outputs the lens saved. Where a lens described a hypothetical signer (not the reference code), that is said in the item.
2. Every quotation used by a surviving item was looked up in the source text: the BIPs repository at c1adae92e056679a24d0849d46a9909e5f3cbf93, Bitcoin Core v30.0 sources, RFC 8174, RFC 8391, RFC 8554, draft-ietf-pquip-hbs-state-04, McGrew et al., and the SHRINCS text the draft pins (7bfbd444) and its successor (8a7141a3, now numbered BIP 363).
3. The round-1 scale was kept. An item is **Important** when (i) a reading that a careful implementer could adopt leads to an unsafe outcome, or (ii) a required behaviour or exchange is undefined on the main path, so two conforming implementations cannot interoperate or must each invent the rule, or (iii) a stated claim is wrong and a reader would rely on it, or (iv) a test or vector reports a false pass. An item is **Minor** when every reading is safe and the divergence fails closed or is confined to unusual inputs, or when one reading is clearly the reasonable one.
4. The reviewer's standing rule says that every gap an implementer must fill is Important. The round-1 scale grades a gap that fails closed as Minor. Both are reported: such gaps are kept Minor here and carry the tag **[implementer must choose]** in the Minor list, so that the coordinator can promote them.
5. Three pull requests were opened on the repository while this pass ran (#1 codex/epoch-l3-response, #2 codex/epoch-l3-guardrails at e8a8264, #3 codex/epoch-evidence). They are reviewed by a separate pass. They were read here as data only. Where PR #2 already proposes a fix for an item, one line in the item says whether it agrees with the fix text given here. All verdicts and all fix texts are against 5af0ff3.


## Survivors (0 Critical, 15 Important, ranked)

Ranking: first the items where an adoptable reading reuses a one-time index (S1, S2), then the items where a signer signs outside the policy the owner approved (S3 to S8), then the items where a required rule or exchange is undefined (S9 to S14), then the false pass in the test vectors (S15).

### S1 (Important). The mode 1 cut is computed from whichever record the signer holds at recovery, and only a bare height is protected

- **Sources.** l3-1 (Critical), l1-safety-1 parts 2 and 3 (Important), l1-safety-11 (Nit). Noted outside their lens by l2 and l3 (for l1).
- **Verdict.** CONFIRMED as a defect. DOWNGRADED from Critical to Important.
- **Where.** `bip-XXXX.md` line 151 ("Every prior allocation under the key used the same authenticated schedule."), line 155 ("a non-clonable signing controller can record a protected maximum admitted height"), line 157 ("The signer MUST durably set the cursor to C(U)"), line 159 ("This argument requires the stated upper bound and serialized ownership."), line 82 ("Existing keys retain all prior consumption and restrictions. New stateful signing spaces SHOULD use independent keys."), line 224. `bip-XXXX/epoch.py` lines 114-124: `recover` takes the record in hand and a height.
- **Failure.** U is a height. A height bounds indices only through one schedule. The text names no protected datum that tells the signer, after the loss, which schedule the old indices were issued under. A signer built from the example at line 155 protects a height and nothing else. If the record it holds or is handed at recovery has a later start, a longer period or a smaller initial or rate, C(U) under that record is below indices already used, and the next reservation repeats one. Line 82 permits a successor record to keep the same key, so no attacker is needed.
- **Tried to refute.** Line 151, read strictly, forbids recovery when the schedules differ. That is why this is not Critical: a conforming signer cannot reach the reuse. The l3 report grades the item Critical in its heading and writes in its body (its line 96) "This is graded Important and not Critical for that reason only: a strict reader is safe, a literal reader of the example is not." l1 grades the same defect Important for the same reason (its line 84). The public reply to the l3 report (PR #1) says that the draft "already requires one authenticated schedule" and accepts the gap in the construction. The defect that remains is real: the precondition cannot be established from what the draft tells the signer to keep, and the printed example is unsafe if copied.
- **Evidence (re-run, outputs identical to the lens outputs).**
  - `python3 -I -B l3/_l3/scripts/a1_schedule_substitution.py <copy>`: honest cut `C_A(U): 34`; four substituted records give `cut C'(U) = 7`, `6`, `0`, `8`, each with `REUSED: True`.
  - `python3 -I -B l3/_l3/scripts/a1_fix_check.py 200000`: `height_reuse 931`, `ceiling_reuse 0`, `boundid_reuse 0`, `boundid_refused 99259`, `height_same_record_reuse 0` of `same_record_trials 96996`. A protected height alone reuses an index in 931 of 200,000 random histories. A height stored with the record identifier, with refusal on mismatch, reuses none.
  - `python3 -I -B l1/review-l1/py/t1_successor.py <copy>`: `S.recover(904400, ...) -> 4`, `index 4 already used under epoch 7: True   <-- REUSE`.
  - l1's `Appendix.lean` builds with Lean 4.36.0: `'successorRepeats4' does not depend on any axioms`.
- **Fix.** R15 (line 82: each stateful key is bound to one record identifier for life; a successor uses new stateful keys), R41 (line 151: the protected store names the identifier; refuse if it is missing or different), R42 (line 153: U per key, stored so that it survives the cursor), R43 (line 155: the example keeps identifier and height; interval end, never modulo 2^32), R44 (line 157: C(U) is computed from the record the protected store names), R45 (line 159), R49 (line 185), R58 (line 218), R61 (line 224), O1 and O6. Code: `recover(..., same_record, ...)` refuses unless `same_record is True`; new tests `test_other_record` and `test_stale_cursor_restore` (Appendix C). The mutant that drops the `same_record` check is caught by `test_decline` and `test_other_record`.
- **PR #2 proposes:** one identifier per one-time space for life, a protected per-key binding kept with U, and "compute C(U) under that exact record"; agrees with this fix text. It differs in two places: it keeps "truncated to the height range" and "non-clonable" at line 155 (two readings and a failing typo check, see M5), and it leaves line 159 unchanged.
- **Design fork F5** (what is protected). The fix text follows the choice stated in PR #1 and PR #2.

### S2 (Important). Several keys under one record: a missing cursor entry can be read as a fresh key, and the scope of a cut is not stated

- **Sources.** l1-safety-2 (Important).
- **Verdict.** CONFIRMED.
- **Where.** Line 37 (one space per actual key), line 39, line 82 ("Only trusted creation of a genuinely fresh key permits initializing its cursor to zero."), line 139 ("Mode 0 disables stateful use of the affected key."), line 157.
- **Failure.** A ranged descriptor gives one key, and one cursor, per address. A signer that creates cursor entries on first use cannot tell "never used" from "entry lost". Reading 1: a missing entry is a fresh key and starts at 0, so an index is used twice. Reading 2: a missing entry is a lost cursor. After the whole store is lost the signer cannot list the keys it had used. Reading 1: the cut applies to the key in the pending request and other missing keys are fresh. Reading 2: the cut is a floor for every key.
- **Tried to refute.** Line 82 forbids starting a used key at zero, so a strict reader is safe (hence Important and not Critical). But the draft never says that a missing entry is a lost cursor, and gives the signer no evidence to tell the two cases apart.
- **Evidence.** `python3 -I -B l1/review-l1/py/t3_keytable.py <copy>` (identical to the lens output): case (1a) "one entry disappears; a missing entry is read as a never-used key" ends `indices signed twice: {'child 0': [0]}   <-- REUSE`; case (2a) "whole store lost; cut written for the key in the request being signed" ends the same way; the two safe variants (1b, 2b) sign nothing twice.
- **Fix.** R06 (after line 39: one cursor per key, a protected record of which keys were initialized, a missing cursor is never zero), R36 (line 139: "every key whose cursor is lost"), R44 second paragraph (after line 157: the cut covers every initialized key through a protected floor).
- **PR #2 proposes:** a protected per-key binding and "Repeating an identical enrollment MUST NOT reset state ... or replace a missing binding"; this differs from the fix text because it does not say that a missing cursor is a lost cursor, and does not give the scope of a cut over several keys. The per-key binding of PR #2 can serve as the initialization record that R06 asks for.

### S3 (Important). The draft does not say which registration governs a request, or what a successor does to its predecessor

- **Sources.** l3-5 (Important), l1-safety-1 part 1 (Important). Noted outside their lens by l3 (for l5) and l4 (for l1 and l3).
- **Verdict.** CONFIRMED. The fix proposed by l3-5 is refuted (see "Refuted").
- **Where.** Line 35 ("Changing it gives no authority over previous outputs."), line 82, line 116 ("all inputs to belong to the registered epoch"), line 122 ("Registering a new epoch cannot bypass a limit on the old signer.").
- **Failure.** Several authentic records can bind the same descriptor pair. The three valid vectors do: one descriptor pair, epoch numbers 7, 0 and 7, different schedules and caps. A request does not say which record it is made under, and the text gives no rule. A host can cite the looser record. A signer that keeps only the newest record applies a new policy to old outputs.
- **Evidence.** `python3 -I -B l3/_l3/scripts/a5_record_selection.py <copy>` (identical): `predecessor epoch 0: max_debit 0 (no cap)`, `successor epoch 7: max_debit 250000`, `request citing the predecessor after the successor was registered: debit 100000000 allowed`.
- **Fix.** R15: a request is governed by the registration whose descriptor pair derives every one of its inputs; the signer resolves it from its own protected state; it refuses if none or more than one could govern; an earlier registration stays in force for its own outputs under its own limits.
- **PR #2 proposes:** "resolve the governing registration from protected state independently of the host's choice ... Missing, ambiguous, conflicting or retired authority MUST cause refusal" and "Registering a successor does not change the rules for old outputs"; agrees with this fix text. PR #2 also adds an irreversible retired status, which this fix text does not need.

### S4 (Important). The tip height that feeds the allowance need not be authenticated, and the chain context has no carrier

- **Sources.** l3-2 (Important), l4-2 (Important), l6-6 row "126" (Minor). Related: l4-6, l4-7 (Minor). Noted outside their lens by l2 and l6.
- **Verdict.** CONFIRMED.
- **Where.** Line 86 ("For a validated tip height H"), line 126 ("The signer MUST use a current view from a trusted validating node or equivalent local validation for the ordinary-payment checks. A hardware device relying on a node SHOULD authenticate a response bound to a fresh challenge, the complete signing request, the network, the tip hash and the relevant input state."), line 114 (deferred payments), line 212 ("No change to existing outputs, consensus, peer messages or PSBT encodings is required.").
- **Failure.** (a) C(H) is used for every reservation, including a deferred payment, but line 126 asks for a trusted view only "for the ordinary-payment checks", makes authentication a SHOULD, and lists the tip hash and not the height. A signer that takes H from its host releases every slot at once on one false height, and in mode 1 the false height raises the protected bound for good, so a later cut forfeits the remaining indices. (b) A signer needs the record, both descriptors and a chain context. BIP 174 and BIP 370 define no field for any of them, so a BIP 174 Signer working from the PSBT alone cannot follow line 126, and line 212 is wrong as written. Two implementations cannot interoperate at this step without a private format.
- **Tried to refute.** A strict reader applies "validated" (line 86) and the MUST of line 126 to H as well. That reading is safe, but the SHOULD and the words "ordinary-payment checks" support the other one.
- **Evidence.** `python3 -I -B l3/_l3/scripts/a2_height_input.py <copy>` (identical): `honest tip 904320: ceiling 34 of N=65536`; `false tip 2^32 - 1 h=4294967295: ceiling 65536 slots released at once 65502 | mode 1 later: recover() raises: exhausted`. Field names in BIP 174, 370 and 371 at c1adae92: 47 distinct `PSBT_*` names; the only ones that contain a chain quantity are `PSBT_IN_REQUIRED_HEIGHT_LOCKTIME` and `PSBT_IN_REQUIRED_HEIGHT_TIMELOCK`, which carry a required lock height and not the tip. On an offline regtest pair (Bitcoin Core 31.1), l4's lab 5 was re-run with the first valid vector (cap 250,000): `session 1: host says A=200000 B=546 -> debit seen by signer = 200546 <= cap 250000: signs`, `session 2: host says A=546 B=200000 -> ... signs`, `broadcast and mined ... real debit = 400000 sat > cap 250000`. A BIP 143 signature commits only to the amount of its own input, and here the amounts came from the host.
- **Fix.** R32 (line 126: the context is enumerated, with the numeric height, for every reservation; a signer outside a validating node's trust boundary MUST verify a context from a party enrolled with the registration; the encoding is stated to be undefined), R16 (line 86), R29 (authenticated amounts), R52 (line 204), R56 (line 212), R33 (line 128).
- **PR #2 proposes:** a MUST for every reservation including deferred payments, a view that covers the numeric height H, and authentication "to an identity enrolled through a trusted channel"; agrees with this fix text. This fix text additionally enumerates the per-input fields and the median-time-past, says that no encoding is defined, and corrects line 212, which PR #2 leaves unchanged.
- **Design fork F9** (whether to define the context message now).

### S5 (Important). The allowance is per key, so the stated bound does not hold for a pool or a signer

- **Sources.** l2-2 (Important), l4-13 (Minor). Noted outside their lens by l1 and l6.
- **Verdict.** CONFIRMED.
- **Where.** Line 17 ("A block-height schedule can limit how many indices an intact signer may use."), line 86 ("for each key"), line 173 ("A savings pool ... permits 65,536 indices per key."), line 193 ("The schedule makes the bound enforceable by a cooperating signer.").
- **Failure.** The ceiling is defined per key. With a ranged descriptor every address has its own key, cursor and ceiling. A pool with K keys can make K times C(H) signatures, and the record sets no limit on K. The Abstract and the Rationale read as a bound on the signer or the pool. A reader who relies on them overestimates what the schedule limits.
- **Evidence.** `python3 -I -B l2/_scripts/exp2_perkey.py <copy>` (identical): `K = 1 keys -> 4 reservations accepted at this one height`, `K = 1000 keys -> 4000 reservations accepted at this one height`.
- **Fix.** R01 (line 17), R07 (after line 39), R47 (line 173), R50 (line 193). A pool-wide allowance would need one counter shared by all keys of a record. That is a redesign and is not proposed here.
- **PR #2 proposes:** nothing for this item.

### S6 (Important). A signing path that uses no index is outside the allowance, and the text does not say whether an intact signer may use it

- **Sources.** l2-3 (Important).
- **Verdict.** CONFIRMED.
- **Where.** Line 98, line 143 ("When stateful use is disabled, a wallet MAY use an independently safe stateless operation permitted by the signature scheme"), line 193.
- **Failure.** In a scheme with a stateless component (the scheme the draft cites has one), signatures through that component consume no slot. Reading A: an intact signer that is out of credit may sign through it, and then the schedule limits nothing for a host that asks for that path. Reading B: the path is a fallback only, after stateful use is disabled. The two readings give different limits on what a signer will sign.
- **Evidence.** `python3 -I -B l2/_scripts/exp4_stateless_outside_allowance.py` with the pinned SHRINCS reference code: `tip 900000: ceiling 4, stateful signatures made 4, cursor 4`, `draft reference refuses another slot at this height: insufficient signing slots`, `same key, same height: 3 further valid signatures through the stateless path (5777 bytes each ...); slots consumed: 0; cursor still 4`.
- **Fix.** Design fork F3. Recommended: R20 (after line 98: a signer MUST NOT use such a path while stateful use is neither disabled nor retired, unless the owner approves the exception for the specific transaction; the transaction policy still applies) and the last sentence of R50.
- **PR #2 proposes:** "Switching algorithms MUST NOT bypass the registration or payment policy" at line 143; agrees with the last sentence of R20. It does not decide whether an intact signer may use the path, so the two readings remain.

### S7 (Important). Mixed-policy inputs: "outside this payment profile" can be read as refused or as not covered

- **Sources.** l3-3 (Important), l6-7 row "payment profile" (Minor).
- **Verdict.** CONFIRMED.
- **Where.** Line 116 ("version 1 requires all inputs to belong to the registered epoch"), line 122 ("Mixed-policy transactions are outside this payment profile.").
- **Failure.** Reading A: a transaction with any input outside the registration is refused. Reading B: such a transaction is outside the scope of these rules, so a signer may sign its own inputs through another operation or interface, with no debit check over the whole transaction.
- **Tried to refute.** Reading A is the more natural one, and the reply in PR #1 says the all-inputs rule already excludes a mixed transaction. The reference code has no route for reading B. The item survives because "outside this profile" is the usual standards wording for "not covered", and because nothing in the draft forbids signing part of such a transaction as some other operation.
- **Evidence.** `python3 -I -B l3/_l3/scripts/a3_mixed_inputs.py <copy>` (identical). The script models both readings; reading B is its own model of a signer, not the reference: `reading A: REFUSED: an input is outside the registered epoch`, `reading B: SIGNED outside the profile: debit check not run; 1000000000 sat of epoch funds leave in one transaction (cap 250000)`.
- **Fix.** R29 (line 116: MUST refuse unless every input is derived from the governing registration, decided for the whole transaction before any slot is reserved; no signature with a covered key except as a payment or a separately authorized operation), R31 (line 122: the sentence about the payment profile is replaced by an explicit refusal).
- **PR #2 proposes:** "If any input is foreign, unknown or ambiguous, the signer MUST refuse the entire request before reserving any slots ... A different interface MUST NOT allow the same enrolled key to sign the mixed transaction", and it deletes the payment-profile sentence; agrees with this fix text.

### S8 (Important). Receive and change need only differ as byte strings, so one script can be both

- **Sources.** l4-3 (Important), l6-6 row "43" (Minor), l5-9 (Nit).
- **Verdict.** CONFIRMED.
- **Where.** Line 43 ("Receive and change MUST differ. Signers MUST validate descriptor semantics and ensure unambiguous change classification before authorizing the policy."), line 122 ("Only change derived from the registered change policy qualifies ... A self-payment to a receive address counts as a debit.").
- **Failure.** Two descriptors can differ as bytes and derive the same scripts: `h` against `'` for hardened steps, added key origin information, an extended key replaced by its own child, or the two alternatives of a multipath step in swapped order. For such a pair every receive address is also a change address, so the debit rule of line 122 has no meaning. "Ensure unambiguous change classification" names no check, so one signer registers a pair that another rejects.
- **Evidence.** l4's lab 2, re-run on an offline regtest node (Bitcoin Core 31.1): four aliased pairs derive identical addresses, and the reference `descriptors()` accepts each of them. `bip-XXXX/epoch.py` lines 22-33 compare the two strings only for equality.
- **Fix.** R08, third paragraph and the two list items: receive and change MUST produce disjoint sets of scripts; a signer verifies this or rejects the pair; without ranges it derives and compares; with ranges the pair must be the BIP 389 expansion of one BIP 388 wallet policy. Design fork F7 covers the restriction on ranged pairs.
- **PR #2 proposes:** nothing for this item (line 43 is unchanged).

### S9 (Important). The gate for mode 1 cannot be decided by a signer, and "reject activation" has two readings

- **Sources.** l2-1 (Important), l6-3 part (d) (Important), l1-safety-15 (Nit).
- **Verdict.** CONFIRMED.
- **Where.** Line 147 ("A signer MUST reject activation unless the underlying scheme explicitly permits skipping unused indices and this recovery method."), line 214, `epoch.py` line 114 (`scheme_permits` is a flag set by the caller).
- **Failure.** "This recovery method" is defined in this draft, so no scheme text can "explicitly permit" it today, and the draft names no document a signer could consult. The pinned SHRINCS text and its successor forbid restoring counters and contain no provision for skipping (pinned text lines 2988 and 2998; successor lines 3011 and 3022). "Reject activation" can mean refusing to register a record with recovery byte 1, or refusing the recovery procedure. Under the first reading no record with recovery byte 1 can be registered today. Under the second it can, and the owner learns at the moment of loss that recovery is refused.
- **Tried to refute.** The word "explicitly" rules out a signer inferring permission from silence. That removes l2's permissive reading of the criterion but leaves the criterion without any text that could satisfy it, and leaves both readings of "activation".
- **Evidence.** `python3 -I -B l2/_scripts/exp5_gates.py <copy>` (identical): the outcome of `recover` follows the caller's flags (`scheme_permits=True, device_lost=False -> 34`; `scheme_permits=False ... -> refused: no stateful recovery`).
- **Fix.** Design fork F1. Recommended: R39 (line 147: the permission is a statement in the specification that defines the descriptor for the key type; a signer MUST refuse to register a record with recovery byte 1 unless every stateful key type it covers carries that statement) and R57 (line 214).
- **PR #2 proposes:** nothing for this item (line 147 is unchanged).

### S10 (Important). No rule for state that is lost without exposure of the keys; "lost device" has two readings

- **Sources.** l2-4 (Important), l6-9 part (c) (Minor).
- **Verdict.** CONFIRMED.
- **Where.** Line 17 ("Loss of the signing device always requires a new seed under this proposal."), lines 139 and 141 of the Recovery table ("Lost or untrusted cursor, device still controlled", "Lost or potentially copied signing device"), line 163 ("A wallet MUST treat the lost device's signing material and synchronized copies as exposed.").
- **Failure.** Three ordinary events have no row: a signer is erased and the same seed is entered again; a destroyed signer is replaced from the seed backup; a second signer is set up from the same seed. In each the keys are not exposed and the new signer holds no state. Reading 1: these are "lost device", so a new seed and a full migration are required, and the migration itself must be signed by the old keys without state, which the text does not say. Reading 2: these are "lost cursor, device still controlled", so mode 0 disables the keys or mode 1 is attempted on a signer that never held the protected bound. The opening scenario of the Motivation ("reopens from yesterday's backup") is not classified either.
- **Evidence.** Text only. The state guide that accompanies the SHRINCS text the draft cites treats the loss of the hardware as a loss of state and not as an exposure of the key: "If the two media disagree on the current state (e.g. if the hardware wallet is lost), then the stateful path is not usable anymore." (its line 159). The draft's fourth row gives the same event a new seed and a migration.
- **Fix.** Design fork F4. Recommended: l2's table with one row per event: R02 (line 17), R35, R36b, R36c (new row: keys restored into a signer that holds no state are keys with a lost cursor, permanently; mode 1 is unavailable; the fallback stays permitted), R37 (line 141: key material possibly exposed), R46 (line 163), R49b, O2, O9.
- **PR #2 proposes:** "Device loss always invokes the loss procedure below" and "If the governing binding itself is lost, only an independently authorized path can remain available"; this differs from the recommended option because it keeps one strict rule for every loss, and it does not say which of the three events count as loss, so the two readings remain. The alternative text in F4 closes them under the strict rule.

### S11 (Important). "Eligibility for the next block" is not a defined test

- **Sources.** l4-1 (Important). l4-4 (Minor) is fixed by the same text.
- **Verdict.** CONFIRMED.
- **Where.** Line 112 ("Ordinary payments MUST be checked for eligibility for the next block at the signer's accepted tip, assuming completion with the intended signatures."), line 114.
- **Failure.** Three tests fit the words. R1: valid under consensus in a block at height H+1, with every input confirmed. R2: the same, but inputs may be outputs of unconfirmed transactions that could be mined in the same block. R3: accepted by a node's relay policy. They decide differently for a child of an unconfirmed parent and for a transaction that pays no fee.
- **Evidence.** l4's labs 1 and 7, re-run on an offline regtest pair (Bitcoin Core 31.1). A child of an unconfirmed parent submitted alone: `missing-inputs`; submitted as a package: accepted, and both are mined in the next block. A transaction with no fee: `min relay fee not met`, yet a block containing it is valid. A zero-fee version 3 parent is rejected alone and accepted with its child. The boundaries of the lock rules reproduce as stated in R27: nLockTime equal to H is final for the next block and H+1 is not; a time lock below the median-time-past is final and one equal to it is not; a relative height lock with h + n = H + 1 is satisfied and H + 2 is not.
- **Fix.** Design fork F6. Recommended: R27 (line 112: consensus validity at height H+1 on the accepted tip, every input confirmed and unspent, the four lock rules written out, relay policy excluded) and R28b (line 114: only lock conditions may be deferred).
- **PR #2 proposes:** nothing for line 112. It adds "A deferred-payment approval can relax only the named eligibility conditions" at line 126, which agrees with R28b.

### S12 (Important). The descriptor rules cannot be tested: nobody is named to check them, and the reference checks none

- **Sources.** l5-2 (Important), l6-3 part (c) (Important), l5-3 (Minor), l4-20 (Nit).
- **Verdict.** CONFIRMED.
- **Where.** Line 43 ("Each descriptor MUST be a supported BIP 380 output descriptor including its valid eight-character checksum. Version 1 accepts printable non-space ASCII bytes ... with no annotations or private keys."), line 218 ("binding of already validated descriptors"), `epoch.py` lines 22-33.
- **Failure.** "Supported" is not defined. "Annotations" is not defined where it is used. No sentence says which party checks the checksum, annotations or private keys, and the reference and the vectors exercise none of these rules. Two implementations therefore commit to different strings: one that checks bytes only accepts a descriptor with an annotation, a wrong checksum or a private key, and computes an identifier for it; a signer with a descriptor parser rejects the same export.
- **Evidence.** `python3 -I -B _refute/m15_desc.py <copy>/bip-XXXX bip-0393.mediawiki bip-0380.mediawiki` (own transcription of the BIP 380 checksum; the example `raw(deadbeef)#89f8spxm` from the BIP verifies): seven lines end `reference ACCEPTS`: three annotated test vectors of draft BIP 393 (`descsum_check=True contains '?'=True`), a descriptor with the extended private key of BIP 32 test vector 1 and a valid checksum, a descriptor with no checksum, one with a wrong checksum, and a string that is not a descriptor. Bitcoin Core 31.1 rejects the annotated descriptor (l4 lab 2). The character `?` occurs in no code span of BIPs 379 to 390, so rejecting it cannot reject a descriptor those BIPs define.
- **Fix.** R08, second and third paragraphs: the byte rules (length, byte range, inequality, BIP 380 checksum, no `?`) bind every implementation that computes or compares `policy`; a signer additionally parses and rejects private keys, keys of another network and script types it does not implement; an implementation that only stores or forwards may treat the strings as opaque. R58 (line 218), O4. Code: `descriptors()` verifies the checksum and rejects `?`; `test_descriptor_rules`; 13 descriptor pairs in the vectors (Appendix C). The mutants that drop the checksum check, the `?` check, the space check and the inequality check are each caught.
- **PR #2 proposes:** nothing for this item.

### S13 (Important). "Pool" is undefined, so the rule that orders epoch numbers cannot be implemented

- **Sources.** l6-4 (Important). Noted outside its lens by l1.
- **Verdict.** CONFIRMED.
- **Where.** Line 35 ("A wallet can have several independent pools, each with its own sequence of epochs. An epoch number is local to its pool."), line 82 ("A successor within one pool MUST use a greater epoch number without wrapping").
- **Failure.** A pool is not in the record, not in the registration and not defined. A signer that is handed a record cannot tell whether it belongs to a pool that already holds a record, so it cannot apply the MUST of line 82. Two signers given the same two records in the same order can decide differently.
- **Evidence.** Text only. The word occurs in the draft at lines 25, 27, 35, 82 and 173, and not in the record layout, `epoch.py`, the tests or the vectors.
- **Fix.** Design fork F2. Recommended: R04 (line 35: a pool is a set of registrations under a name the owner gives at enrollment; the signer stores the name and refuses a record whose epoch number is not greater than every record already in that pool).
- **PR #2 proposes:** nothing for this item.

### S14 (Important). The export is called ordered and separable at once, and has no encoding

- **Sources.** l6-5 (Important), l5-7 (Minor). Noted outside its lens by l4.
- **Verdict.** CONFIRMED. l5 grades the same gap Minor because an import fails closed. It is kept Important because it is on the main path of the document's stated purpose (line 19: "This is a wallet interoperability proposal"): every exchange between two independent implementations meets it, not an unusual input.
- **Where.** Line 43 ("An export consists of the record and the exact public receive and change descriptors, in that order. The three items may travel separately."), line 72 ("The binary record is the interchange object. No string prefix or PSBT field is allocated.").
- **Failure.** Reading A: an export is one ordered sequence of three items. The descriptors have no delimiter, so the sequence cannot be parsed. Reading B: three separate items whose roles are conveyed by other means. The order matters for the commitment (`descriptors(c, r)` differs from `descriptors(r, c)`), so a receiver that guesses the roles computes another identifier. Nothing says how 112 binary bytes travel as text.
- **Fix.** R08 first paragraph (three byte strings, no container and no transmission order defined, the transport must deliver them unmodified and identify the role of each descriptor). Design fork F8 covers a text form for the record (R08b).
- **PR #2 proposes:** nothing for this item.

### S15 (Important). Every "invalid" test vector has the wrong length, so the suite passes with a decoder that checks only the length

- **Sources.** l5-1 (Important), l6-2 (Important). The same finding, made independently.
- **Verdict.** CONFIRMED.
- **Where.** `bip-XXXX/vectors.json`, list `invalid` (12 entries); `bip-XXXX/test_epoch.py` lines 30-33 (`test_rejections`); `bip-XXXX.md` line 222 ("malformed encodings").
- **Failure.** The twelve wires are 111, 113, 111, 111, 111, 110, 108, 108, 108, 104, 104 and 111 bytes long. A record is 112 bytes, so each is rejected by the length rule before any other rule is reached. No vector tests the magic, the version, the reserved byte, the recovery mode, the check bytes, a zero period or depth, the debit limit, or the range of initial and rate.
- **Evidence.**
  - `python3 -I -B _refute/m14_vectors.py bip-XXXX/vectors.json` (own decoder written from line 74, reporting every rule a wire violates): `wires rejected by the length rule alone: 12 of 12`; `rules of line 74 with no vector: magic, version, reserved, recovery, check, period, depth, max_debit, initial, rate`.
  - `python3 -I -B _refute/m14_mutant.py <copy>/bip-XXXX <dir>` (a copy of `Epoch.decode` that checks only the length): `Ran 14 tests ... OK`.
  - `python3 -I -B _refute/mutants_fixed.py <copy>/bip-XXXX <dir> --skip-missing`: of 17 single-rule mutants of `epoch.py` that apply to the tree at 5af0ff3, 12 pass the committed suite, among them an unchecked magic, an unchecked reserved byte, check bytes never compared, recovery modes 2 to 255, a zero period, a zero depth and a zero initial or rate.
  - On the patched tree the same command without `--skip-missing` reports `mutants: 21, surviving: 0`.
- **Fix.** Replace the `invalid` list by 18 wires that each violate exactly one rule and name it (l5's list; like l6's 14-wire list it leaves no rule of line 74 without a vector, and 12 of l6's 14 wires are identical to wires in it), add four valid records at the limits and 13 ceiling vectors, and make `test_rejections` assert the length and the reason (Appendix C). R60 (line 222). Checked: every wire of the new list violates exactly one rule, 16 of them are 112 bytes and differ from the first valid record in one field.
- **PR #2 proposes:** nothing for this item (`vectors.json` is not changed, and the twelve wrong-length wires stay).

### Downgraded from Important to Minor

- **l3-4 (check bytes can be matched by a second record).** The twin record exists: `python3 -I -B _refute/m10_twin.py <copy>/bip-XXXX l3/_l3/out/a6.txt` decodes it, with the same check bytes `5b9e5ddb` and a different epoch (936064521) and depth (1). It does not pass the check the draft requires: line 78 requires the full record identifier, and `match()` refuses the twin with `registration mismatch`. Lines 78 and 205 already say that the check bytes authenticate nothing. What remains is that the owner's list at line 78 omits the epoch number and the depth, and that line 220 prints the four bytes next to the identifier. Minor M1, fixed by R14 and R59. PR #2 proposes the same extended list and an equivalent sentence for line 220; agrees.
- **l3-6 (a batch has no bound tied to the transaction).** Confirmed by `a7_debit_and_slots.py` (`reserve(H, 0, 65536) -> [0, 65536)`). It fails closed: capacity is burnt, no index is reused and no funds move, and the lens says so. Minor M2, fixed by R22 (one slot for each signature the validated request requires; the count is not taken from the host). PR #2 proposes "the signer MUST derive k from its approved plan for this transaction ... The host MUST NOT determine k"; agrees in substance. PR #2 does not define "approved plan"; R22 derives the count from the validated request.
- **l6-1 (the safety rules lack capitalised keywords).** The census is right: 51 capitalised keywords outside line 31, none in lines 102-106, 149-155 or 116. The unsafe reading ("only capitalised sentences bind") is refuted by RFC 8174 itself, which the draft cites: "normative text does not require the use of these key words ... a lot of normative text does not use them and is still normative." Numbered imperative steps have one reasonable reading. Minor M3, fixed by rewording in R05, R09, R18, R19, R21 to R25, R28 and R40. After the patch every numbered step carries keywords, and the remaining plain sentences in the steps are statements of fact.
- **l6-3 parts (a) "unsupported range" and (b) "truncated to the height range".** Part (a) fails closed and is Minor M4. Part (b) has an unsafe reading that needs a record whose first credit interval ends above 2^32 - 1, which no ordinary record has; it is Minor M5 and is fixed inside R43.


## Design forks (the author decides; one option is recommended and written out)

The recommended option of each fork is in Appendix A, tagged "design fork". The alternative is given here as text against the same lines. S6, S9, S10, S11 and S13 are fixed only by taking one option of their fork. The replacement set without any fork text still applies cleanly (62 texts), but then leaves those five items open.

### F1 (S9). Where the permission for mode 1 lives, and what a signer refuses

- **Option A (recommended, R39 and R57).** The permission is a statement in the specification that defines the descriptor for the key type. A signer refuses to register a record with recovery byte 1 unless every stateful key type the record covers carries that statement. No key type can use mode 1 today.
- **Option B (l6-3).** A record with recovery byte 1 can be registered for any key type, and the signer refuses the recovery procedure. Text: in R39 replace the sentence that begins "A signer MUST refuse to register a record whose recovery byte is 1" by "A signer MAY register a record whose recovery byte is 1 for any key type. It MUST refuse the recovery procedure below for a key unless the descriptor specification of that key's type carries that statement." In R57 write "A signer therefore refuses the mode 1 procedure for a SHRINCS key."
- **Option C.** Remove mode 1 from version 1: the recovery byte is reserved and MUST be 0. The author's `DISCUSSION.md` asks this as its first open question.
- **Why A.** The decision is taken once, at enrollment, where the owner sees it. Under B an owner holds a record that promises bounded recovery and learns at the moment of loss that the signer refuses it. A also keeps the cost of mode 1 (raising the protected bound before every reservation) away from keys that can never use it.

### F2 (S13). What a pool is

- **Option P1 (recommended, R04).** A pool is a set of registrations under a name the owner gives at enrollment. The signer shows and stores the name and refuses a record whose epoch number is not greater than every record already in the pool. The name is local to the signer and is not in the record.
- **Option P2.** Drop the ordering. Text: at line 35 replace "An epoch number is local to its pool. Changing it gives no authority over previous outputs." by "The epoch number is a label chosen by the owner. This document attaches no ordering to it. Changing it gives no authority over previous outputs." In R15 replace the first sentence by "A successor is a separately authorized registration."
- **Why P1.** The draft uses "successor" in its migration rules (lines 163-167). Without an ordering inside a pool that word has no definition. P1 keeps the MUST the author wrote and makes it checkable. P2 is the smaller change, and is the better choice if the author does not want a signer to hold pool names.

### F3 (S6). May an intact signer use a signing path that consumes no index?

- **Option B (recommended, R20).** No, unless the owner approves the exception for the specific transaction. Once stateful use of the key is disabled or retired, the path is the fallback and this record does not limit the number of signatures. The transaction policy applies in both cases.
- **Option A.** Yes. Text: in R20 replace the third sentence by "A signer MAY sign with that key through such a path at any time. This record places no limit on the number of such signatures."
- **Why B.** If the schedule is meant to limit what a signer will sign at the request of a faulty or hostile host, an unlimited path beside it removes the limit. If the schedule is meant only to keep one-time indices safe, option A is consistent. The Motivation does not say which purpose is intended (see M32). The author's choice here should follow from that statement.

### F4 (S10). State lost without exposure of the keys

- **Option 1 (recommended: R02, R35, R36b, R36c, R37, R46, R49b, O2, O9).** One row per event. Keys restored or imported into a signer that holds no state are keys with a lost cursor, permanently. Mode 1 is unavailable for them. The fallback stays permitted, no new seed is required, and further stateful use needs fresh keys. Only possible exposure of key material requires a new seed and a migration.
- **Option 2 (strict).** Every loss requires a new seed, and the text names the events and says how the migration is signed. Text: leave line 17 as it is. Replace line 141 by "| Signer erased, destroyed, replaced, missing, stolen or possibly copied | Require a new independent seed and migration. The old keys sign the migration without their state, through a stateless operation of those keys where the scheme provides one, or through a separate authorized recovery path. Neither mode authorizes restoration of the old stateful signing space. |" Do not apply R02, R35, R36b, R36c, R37, R46, R49b, O2 or O9.
- **Why 1.** Both options are safe for one-time indices. Option 2 makes the owner rotate the seed and move every output after an event in which no key was exposed. For the scheme the draft cites, a stateless signature is 5,777 bytes against 548 for a first stateful one (l2's measurement with the pinned reference code), so that migration is costly. Option 1 keeps the old keys usable through the fallback and adds fresh stateful keys. PR #2 points towards option 2 ("Device loss always invokes the loss procedure below"). If the author keeps the strict rule, the option 2 text closes the two readings.

### F5 (S1). What is protected for the cut

- **Option A (recommended, in R15 and R41 to R45; the choice stated in PR #1 and PR #2).** Each stateful key is bound to one record identifier for life. The protected store keeps the identifier with U. The cut is C(U) under that record and is refused if the identifier is missing or different. A successor record needs new stateful keys.
- **Option B (l1-safety-1).** Protect a slot count instead of a height: a mark W that is at least every index ever reserved, written before slots are issued at a new credit level. The cut sets the cursor to W. The cut then does not depend on the record in hand, and a key can be carried into a successor record with another schedule. l1's Lean theorem `invariantMark` proves the ordering for this variant, and l3's randomized check gives `ceiling_reuse 0`.
- **Option C (l1-safety-1).** Keep the height, and allow a successor record for the same key only if its six schedule fields (start, period, initial, rate, last, recovery) are identical.
- **Why A.** It is the simplest rule to state and to verify, it matches the Lean model (one schedule per history), and it is the choice stated in PR #1 and PR #2. Option B is the more robust design, because the protected value is sufficient by itself. Storing C(U) next to U costs eight bytes and would give that property to option A as well. The reply in PR #1 calls it "an interesting alternative" and keeps the height for version 1.

### F6 (S11). The test for "next-block eligible"

- **Option R1 (recommended, R27 and R28b).** Consensus validity in a block at height H+1 on the accepted tip, with every input confirmed and unspent at that tip. Relay policy is not part of the test.
- **Option R2.** Also allow inputs created by unconfirmed transactions. Text: in R27 replace the two sentences that begin "In version 1 every input MUST spend" and "An output of an unconfirmed transaction" by "Every input MUST spend an output that is unspent at the accepted tip and either confirmed there or created by a transaction that the signer holds in full, has verified, and that is itself next-block eligible under this rule."
- **Why R1.** The chain context of S4 then needs only confirmed state, which a validating node can attest and which authenticates every amount. R2 makes the signer verify parent transactions and cannot rule out a conflicting spend of a parent. A test by relay policy (R3) is not recommended under either option: policy differs between nodes and versions, and the lab shows a transaction without a fee that the node refuses to relay (`min relay fee not met`) and that is valid in a block.

### F7 (S8). Which ranged pairs a signer accepts

- **Option in the fix text (recommended, R08).** A ranged pair must be the BIP 389 expansion of one BIP 388 wallet policy. Every other ranged pair is rejected.
- **Alternative.** Keep only the general rule. Text: delete the two list items of R08. The sentence "A signer MUST verify this before it authorizes the policy and MUST reject a pair it cannot verify." then stands alone.
- **Why the restriction.** It is the one form for which disjointness can be checked by comparing the two strings, and it is the form BIP 388 defines for signing devices. The alternative fails closed, but each signer then decides for itself which pairs it can verify, so an export that one signer registers is rejected by another.

### F8 (S14). A text form for the record

- **Option in the fix text (recommended, R08b).** When the record is exchanged as text it is 224 lowercase hexadecimal characters. No container is defined for the three items.
- **Alternatives.** (a) Define nothing: do not apply R08b. (b) Define one string for the whole export, for example `record || frame(receive) || frame(change)` shown in hexadecimal (l5-7 raises this and does not prescribe it).
- **Why R08b.** It costs one sentence, it is the form the vectors already use, and it removes the first choice every implementer meets. A single-string container is a larger decision (file, QR code, PSBT field) that can follow.

### F9 (S4). Whether to define the chain context message now

- **Option in the fix text (recommended, R32).** State the requirement and state that this version defines no encoding for the context or the challenge.
- **Alternative.** Define the message in this document: the network, tip hash, height, median-time-past, per-input state, the challenge, and how the response is authenticated.
- **Why not now.** The message needs decisions the draft has not taken (who signs the response, with what key type, how the signer's challenge reaches the node). Saying plainly that the format is missing is correct today and keeps line 212 true.
- **Related, not adopted: l4-7.** l4 proposes that a signer MAY use the transaction's own nLockTime L as the allowance height without a chain view, because consensus keeps such a transaction out of every block at height L or lower (the lock arithmetic is right, see R27). It is not recommended for version 1: L is chosen by the host, so one approved transaction with a far-future L releases every slot up to C(L) and, in mode 1, raises the protected bound for good. If the author adopts it, the owner must see L, and L must count as an admitted height.


## Refuted

No round-1 Critical or Important is refuted as a whole. These parts are refuted. Each line gives the evidence.

1. **l3-1, the grade Critical.** Line 151 ("Every prior allocation under the key used the same authenticated schedule. No use outside that schedule was possible.") makes the unsafe history a violation of the text, so no conforming signer reuses an index. The l3 report says the same in its body (its line 96, "graded Important and not Critical"), and l1 grades the same defect Important (its line 84). The defect itself is confirmed as S1.
2. **l3-4, the claim that a second record with the same check bytes can replace the enrolled one.** `python3 -I -B _refute/m10_twin.py <copy>/bip-XXXX l3/_l3/out/a6.txt`: the twin decodes and has check bytes `5b9e5ddb`, and `match()` against the enrolled identifier raises `registration mismatch`. Line 78 requires the check of "the full record identifier", and lines 78 and 205 already say that four bytes authenticate nothing. Line 220 is addressed to an implementer who tests a codec, not to an owner who authenticates a record. The remainder is Minor M1.
3. **l3-5, the proposed fix** ("Authorizing a successor MUST retire every earlier registration for the same key ... the device MUST use the one with the greatest epoch number"). It contradicts line 35 ("Changing it gives no authority over previous outputs") and line 122 ("Registering a new epoch cannot bypass a limit on the old signer"). It would let a new policy govern old outputs, and it would leave outputs of the predecessor without a signer before they are moved. The public reply to the l3 report (PR #1) rejects it for the same two reasons. S3 is fixed by R15 instead.
4. **l6-1, the reading that only capitalised sentences bind.** RFC 8174, which line 31 cites: "These words can be used as defined here, but using them is not required. Specifically, normative text does not require the use of these key words ... a lot of normative text does not use them and is still normative." (lines 143-147 of the RFC text). The census in l6-1 is correct, and the rewording is kept as Minor M3.
5. **l2-1, the permissive reading of the gate** (a signer concludes from a scheme's silence that skipping is permitted). Line 147 says "explicitly permits". The finding survives as S9 on its other grounds: no text exists that could satisfy the criterion, and "activation" has two readings.
6. **l3-8, the sentence "at a cost that does not grow with its length".** Bitcoin Core v30.0 `src/pow.cpp` lines 57-60 clamp each adjustment to a factor of four, and line 81 stops the target at the limit. A forger who dates blocks in the future pays at most about 1 + 2016/4 + 2016/16 + ... = 673 blocks of work at the checkpoint difficulty D, plus minimum-difficulty work for every further header, about m/D for m headers. The cost therefore grows with the length, by a negligible amount. The reply in PR #1 makes the same objection. The finding (a trusted time reference is required) stands as Minor M16 with another sentence (R33).
7. **l1-safety-8, "the file builds with the field deleted".** Deleting `Epoch.lean` line 11 alone does not build: `def demo` at line 69 passes a proof for the field (`lean` exits 1, "Invalid ⟨...⟩ notation"). With `, by decide` also removed from line 69 it builds and checks. Nit N1 is kept with the two-line change.


## Minors and Nits (merged, with fix texts)

One line per merged item. "R.." and "O.." are replacement texts in Appendices A and B. Where no id is given the fix text is quoted in the line, or the item needs a statement only the author can make. **[implementer must choose]** marks a gap that every implementer has to fill and that fails closed; these stay Minor on the round-1 scale and are the candidates for promotion under the stricter rule (see "Method", point 4). None of the 71 round-1 Minors and Nits was found to be wrong as a finding; three carry a correction (M20, N1, N11).

### Minors (36)

- **M1** (l3-4, downgraded). Line 78: the list the owner verifies omits the epoch number and the depth, and line 220 prints the four check bytes beside the identifier. Fix: R14, R59.
- **M2** (l3-6, downgraded). Line 103: "A batch can reserve multiple slots" sets no relation between the batch and the request, so one abandoned batch can consume all available credit. Fix: R22.
- **M3** (l6-1, downgraded). Lines 39, 45, 96, 98, 102-106, 114, 116 and 149-155: rules written without the keywords of line 31. Fix: R05, R09, R18, R19, R21, R22, R23, R24, R25, R28, R40.
- **M4** (l6-3 part (a), l5-5) **[implementer must choose]**. Line 74: "An unsupported range MUST be rejected" has no subject, so two decoders can differ on a valid record. Fix: R13 (a decoder accepts every record that passes the listed rules; scheme limits apply at registration).
- **M5** (l6-3 part (b), l1-safety-3, l1-safety-7, l6-20). Line 155: "truncated to the height range" can mean clamping (safe) or keeping the low 32 bits (unsafe: `python3 -I -B l1/review-l1/py/t2_truncate.py <copy>` gives U = 899998, cut 0 and index 0 used again, for a record whose period exceeds 2^32 - start). The first sentence of the example records a height that later heights in the same interval exceed. "non-clonable" fails the typo check of the BIPs repository (`typos` exits 2 on the draft at 5af0ff3 and 0 on the patched draft). Fix: R43. PR #2 proposes: a rewritten example that keeps both phrases; differs from this fix text because the two readings and the failing typo check remain.
- **M6** (l1-safety-4). Line 104 does not order the two writes. With the cursor written first, a power failure between the writes and a later loss of the cursor, the cut lands below a committed successor (no index is reused; l1's Lean `cursorCanDecrease`). Fix: R23, R61, and the docstring of `reserve` (Appendix C). PR #2 proposes: "A mode 1 commit MUST preserve the binding and raise U to at least the greater of its prior value and H"; agrees on what is written, and differs because the order of the two writes is still not stated.
- **M7** (l1-safety-5) **[implementer must choose]**. Line 104: "Re-establish trusted state before further stateful use" does not say what is allowed after an ambiguous commit: commit again, or treat the cursor as lost. Both are safe. Fix: R23. PR #2 proposes: "Keep any committed reservations consumed ... Re-establish trusted state before further stateful use"; differs because what re-establishing allows is still not said.
- **M8** (l1-safety-6). Line 224 says the tests include stale restores; `test_epoch.py` at 5af0ff3 has none. Fix: `test_stale_cursor_restore` (Appendix C), R61.
- **M9** (l2-5). Lines 195 and 207: where signature size grows with the index, every skipped slot enlarges every later signature of that key. Fix: R51, R55.
- **M10** (l2-6). Line 205: signatures of index-based schemes publish the index; after a cut several keys show the same index. Fix: R53.
- **M11** (l2-7). Line 157: in a multi-tree scheme the cut may have to move to a tree boundary, and it restores no upper-layer one-time state. Fix: R39, R44, R45.
- **M12** (l2-8). Lines 37 and 139-141: few-time and multi-device components do not fit the slot model. Fix: R07c.
- **M13** (l2-9, l6-6 row "143"). Line 143: a key with no stateless path and no other spending path cannot be spent after a mode 0 cursor loss, and the only guard is a SHOULD with no stated act. Fix: R38b. Author's option (l2-9): make it a rule at registration: "A signer MUST NOT register an epoch unless every output of its policy stays spendable after stateful use of the covered keys is disabled, through a stateless operation of those keys or a recovery path present in the registered descriptors."
- **M14** (l2-10, l6-18). Lines 195 and 226-231: the prior art for reserving state ahead of use is not cited, and the schemes the draft is meant for are never named. Fix: R51, R64. Still open for the author: a Rationale entry that names each scheme in scope and says whether mode 1 may be used with it. PR #2 proposes: a shorter line 195 ("Mode 1 supplements an exact cursor with a coarser upper bound that may survive its loss"); differs because the prior art is still not cited.
- **M15** (l3-7). Line 205: the schedule, debit cap and depth are plaintext in a record that is exchanged. Fix: R53. PR #2 proposes: "The schedule, debit cap and migration depth are plaintext, revealing policy choices even before a payment"; agrees.
- **M16** (l3-8, l4-9, l6-6 row "128"). Lines 128, 130 and 206: header evidence needs a trusted time reference; headers prove nothing on testnet3, testnet4, signet and regtest; a header carries no height; an inclusion proof needs the depth of the Merkle tree fixed; line 128 has a MUST inside a MAY. Fix: R33, R34, R54. PR #2 proposes: a trusted time reference and the future-time limit for header evidence, and "Without that context the device MUST NOT rely on the headers for height"; agrees. It does not cover the test networks or the depth of the Merkle tree.
- **M17** (l4-4). Line 112 names the lock rules and does not state them ("the consensus time reference", strict or inclusive comparison, coinbase maturity). Fix: R27, checked against `src/consensus/tx_verify.cpp` v30.0 lines 17-104 and against a regtest node.
- **M18** (l4-5). Line 58: the genesis hash is shared by all signets (BIP 325 line 87: "The genesis block is the same for all signet networks"). Fix: R14, second paragraph. PR #2 proposes: "The network context MUST distinguish networks sharing a genesis block, including the challenge for a custom signet"; agrees.
- **M19** (l4-6). Lines 112 and 126: amounts can be authenticated from transaction data as well as from the chain view, and an amount taken from the host is not authenticated for a version 0 witness input (BIP 143). Fix: R29.
- **M20** (l4-7). Line 128: l4 proposes the transaction's own nLockTime as an allowance height that needs no chain view. The arithmetic is right. The proposal is **not adopted** (reason in F9).
- **M21** (l4-8). Lines 98, 181 and 185, `DISCUSSION.md` line 23: a reorganization that lowers the height by one block inside a difficulty period cannot happen (903,168 = 448 x 2016 is the last adjustment before the example; both heights are in the same period). The usual cause of a lower height is a node that is behind. Fix: R19, R48, R49, O7.
- **M22** (l4-10) **[implementer must choose]**. Line 102: "the selected script paths" has no carrier in a PSBT, and a standard signer signs every leaf its key appears in. Fix: R21. PR #2 proposes: "Reserve exactly one slot per fresh one-time signing operation under that key. Count separate operations even on the same input"; agrees.
- **M23** (l4-11). Signatures that are not payments (BIP 322 messages, proofs of reserves) also consume slots and are not mentioned. Fix: R29.
- **M24** (l4-12). Lines 78 and 212: a stateless proof of registration (the BIP 388 model) cannot provide the protected binding. Fix: R14.
- **M25** (l4-14). Line 230 cites `validation.cpp` lines 139-156; `CheckFinalTxAtTip` is lines 148-168 at v30.0, and the height and median-time lines (158, 165) are outside the cited range. Fix: R63.
- **M26** (l4-15). Several signers: no way to test a request without consuming slots, and no rule for a request that already carries this signer's signature. Fix: R26. PR #2 proposes: "Duplicate requests, retransmissions and speculative future work add no slots ... If no new signature is required, reserve nothing"; agrees with the last sentence of R26. It has no check without a reservation.
- **M27** (l5-4, l1-safety-13, l2-13) **[implementer must choose]**. Lines 74 and 86: the domain of H is not stated (the reference refuses heights above 2^32 - 1), and the MUST about exhaustion at N = 2^64 cannot be reached: the largest ceiling of any record is 2^64 - 2^32 (`_refute/inspect_vectors.py` prints 18446744069414584320). Fix: R13, R16.
- **M28** (l5-6) **[implementer must choose]**. Line 122: the domain of the debit computation and whether a debit equal to the cap is allowed are not stated. Fix: R31 (it states what the reference does).
- **M29** (l6-6, rows "37", "108, 78" and "163, 165, 167"). Requirements on properties no test observes. Fix texts from l6, for the author to settle: line 37 "A signer MUST keep one cursor per actual secret key. It MUST refuse a registration that would give a key it already holds a second cursor."; lines 108 and 78: keep both under a heading "Requirements on the signer platform" and name the attacker once, "a party that can read, copy, replace or roll back every store outside the signer's protected memory"; lines 163-167: "have the owner confirm a restore test of the new backup", "a transaction the owner approved on the signer", "the outpoints the wallet has found for the registered descriptors up to its scan height". The other rows of l6-6 are fixed by R14 (78), R28 (114), R32 (126), R33 (128), R08 (43), R38b (143) and R44 (157).
- **M30** (l6-7). Only three terms are defined; the roles (signer, device, host, wallet, owner), "session", "admitted" and the protected bound are not. Fix: R07b, with `start` for "the origin" in R18 and "check bytes" in R14 and R53.
- **M31** (l6-8). One word with two meanings: "eligible" (R05), "check" and "checksum" (R14, R53), "pool" in `DISCUSSION.md` (O5). No text is proposed for "successor", "exclusive" and the three time words; R04a covers "epoch".
- **M32** (l6-9 parts (a), (b), (d)). Motivation, lines 23-27. (d) Fix: R03. (a) The purpose of the schedule is never stated; l6's paragraph, for the author to confirm, after line 25: "A schedule tied to block height serves two purposes. It rations the one-time capacity of a key, so that a faulty or hostile host cannot use it up at once. And every index used so far lies below the ceiling of some past height, so a signer that still holds an upper bound on those heights can skip every used index after losing its exact cursor." (b) Line 27 promises to "recognize an incompatible restore" and to "explain what remains spendable"; name the rule behind each or drop the phrase. Part (c) is in S10.
- **M33** (l6-10). Three code blocks and the record table are wider than a phone screen. Fix: R11, R12, R17, R30 (formatting only; the table keeps its 14 rows and byte ranges, checked by script).
- **M34** (l6-11). Line 5: the address in the Authors header cannot receive mail (its domain does not resolve). The author must supply one.
- **M35** (l6-12). `DISCUSSION.md` lines 42, 45 and 46 and `README.md` line 20 ask as open questions what the draft fixes with MUST. l6's texts, if the questions stay open: after line 112 "Open question: whether next-block eligibility should be a requirement or a default that the owner can change is not settled. See question 4 in DISCUSSION.md."; at line 147 after the first sentence "Open question: whether version 1 should include this mode at all. See question 1 in DISCUSSION.md."
- **M36** (l6-13). Scope and type: one document covers eight topics, and only the codec can be implemented today. No replacement text. The author either adds a Rationale entry on why the debit cap and the migration depth share a record with the slot schedule, or splits the document.

### Nits (22)

- **N1** (l1-safety-8). `Epoch.lean` line 11 `pos : 0 < period` is used by no proof. To remove it, delete line 11 and `, by decide` in line 69 (builds and checks). Keeping it is also fine: it mirrors the decoder rule.
- **N2** (l1-safety-9). `Epoch.lean` line 1 `import Std` is not needed (the file builds and checks without it).
- **N3** (l1-safety-10). `mustWait` is a statement about `bound` alone. l1's `noCommitAtOrBelowCut` states it for a history after a cut (it builds: `'noCommitAtOrBelowCut' depends on axioms: [propext, Quot.sound]`).
- **N4** (l1-safety-12, l6-15). `DISCUSSION.md` lines 19 and 27 overstate the Lean model and omit the stateless fallback. Fix: O6, O8.
- **N5** (l1-safety-14). `README.md` lines 33-35 are three unchained commands; after a failed build an old `Epoch.olean` still checks. Fix: O3 (run as printed: exit 0).
- **N6** (l1-safety-16). A record with recovery 1 and initial equal to N can only report exhaustion at a cut. Text, added to line 207: "An exporter SHOULD NOT emit a record with recovery mode 1 whose initial value equals N."
- **N7** (l1-safety-17). `epoch.py` line 123 reports an exhausted cut with the same exception type as a refused recovery. Fix: class `Exhausted(ValueError)` and `test_exhausted_is_distinct` (Appendix C).
- **N8** (l2-11). Line 214 pins a SHRINCS text that was superseded on 2026-12-15 and is now numbered BIP 363; both state rules are unchanged in it. Fix: R57b.
- **N9** (l2-12). "Epoch" already means a signing period in hash-based signatures. Fix: R04a.
- **N10** (l2-14). Line 143: the stateless operation has its own signature limit. Fix: R38.
- **N11** (l4-16). Line 230 pins Bitcoin Core v30.0, whose binaries were withdrawn. No change is needed: the link is to source at the tag and resolves, and the lens says the tag is fine for source.
- **N12** (l4-17, l6-14 first item). The draft links BIPs through bips.dev, and BIP 393 at `master`. Fix for BIP 393: R49c. Converting the other links to the style of the BIPs repository is left to the author; the texts added here use the draft's present style.
- **N13** (l4-18). The tagged hash of lines 49-53 is that of BIP 340; cite it and the other BIPs the text now relies on. Fix: R10, R64.
- **N14** (l4-19, l5-12). Line 45 "change checksum spelling": a BIP 380 checksum has one spelling. Fix: R09.
- **N15** (l4-21). Line 58: l4 notes that Lightning's `chain_hash` uses the opposite byte order (not re-checked here). Giving the mainnet value makes the order unambiguous. Fix: R12 or R12b (value from `chainparams.cpp` line 140 at v30.0).
- **N16** (l4-22). Line 229: BIP 174 describes roles, not stages. Fix: R62.
- **N17** (l5-8). Line 74: the range of initial and rate stands outside the decoder sentence, and encoders are not mentioned. Fix: R13.
- **N18** (l5-10, l6-16). Lines 185 and 220: the quick check cannot be run from the prose, the example record uses mode 1 although line 134 advises mode 0, and "would repeat index 33" skips a step. Fix: R59, R49.
- **N19** (l5-11). Line 222 does not describe the keys of `vectors.json`. Fix: R60.
- **N20** (l6-14, other items). Conventions of the BIPs repository: a working-title file name instead of `bip-XXXX.md`, a licence link that works inside that repository, the vectors also under CC0-1.0, and "WSE" expanded once. No text is proposed; each needs the author's choice.
- **N21** (l6-17). The note on AI assistance is in `README.md` only, and a draft travels as one file. No text is proposed.
- **N22** (l6-19). Ten one-line sentences state a conclusion without its case (lines 112, 114, 122, 159, 165, 169, 197, 204, 206). l6's example for line 122: "A label or address-book entry that names an output as the owner's does not make it change. Only an output whose script the signer derives from the registered change descriptor counts as change."

### Where every round-1 finding went

| Lens | Findings | Destination |
|---|---|---|
| l1 | l1-safety-1, -2 | S1 and S3, S2 |
| l1 | l1-safety-3 to -7 | M5, M6, M7, M8, M5 |
| l1 | l1-safety-8 to -17 | N1, N2, N3, S1, N4, M27, N5, S9, N6, N7 |
| l2 | l2-1 to l2-4 | S9, S5, S6, S10 |
| l2 | l2-5 to l2-10 | M9, M10, M11, M12, M13, M14 |
| l2 | l2-11 to l2-14 | N8, N9, M27, N10 |
| l3 | l3-1 to l3-6 | S1, S4, S7, M1, S3, M2 |
| l3 | l3-7, l3-8 | M15, M16 |
| l4 | l4-1 to l4-3 | S11, S4, S8 |
| l4 | l4-4 to l4-15 | M17, M18, M19, M20, M21, M16, M22, M23, M24, S5, M25, M26 |
| l4 | l4-16 to l4-22 | N11, N12, N13, N14, S12, N15, N16 |
| l5 | l5-1, l5-2 | S15, S12 |
| l5 | l5-3 to l5-7 | S12, M27, M4, M28, S14 |
| l5 | l5-8 to l5-12 | N17, S8, N18, N19, N14 |
| l6 | l6-1 to l6-5 | M3, S15, S9 and S12 and M4 and M5, S13, S14 |
| l6 | l6-6 to l6-13, l6-18 | M29 (rows also in S4, S8, M1, M13, M16), M30 (one row in S7), M31, M32 (part (c) in S10), M33, M34, M35, M36, M14 |
| l6 | l6-14 to l6-17, l6-19, l6-20 | N12 and N13 and N20, N4, N18, N21, N22, M5 |


## Misses (for calibration)

A lens is listed against a survivor when the lens's own question, as set in the round-1 brief, covers the text and the lens did not report the item, or reported it at Minor or Nit. A note in a lens's "Outside my lens" section counts as passing the item on, not as a miss.

**Not reported by a lens that had the text in scope**

- S2 (missing cursor entry read as a fresh key): l3. Deleting or rolling back one entry of the cursor store is "storage rollback", which its brief names.
- S5 (allowance per key): l3. A host that spreads requests over many keys is a way round the allowance. l3's report mentions the per-key definition once and draws no conclusion.
- S6 (index-free signing path): l3. The same reason as S5.
- S7 (mixed-policy inputs): l4. Lines 116 and 122 are transaction policy, and a PSBT with inputs of other parties is ordinary in the multi-signer flows its brief names.
- S8 (receive and change can derive one script): l3. Its brief names "change classification" and "substitution of ... a descriptor"; its "What holds" section records change spoofing as failing closed.
- S11 (next-block eligibility undefined): l6. "Undefined terms" is in its brief, and l6-8 lists five uses of "eligible" without noting that the test of line 112 is not defined.
- S12 (descriptor rules untested): l3. A host that supplies an annotated descriptor or one with a private key is a substitution of a descriptor.
- S1 (cut under another record): l6. Lines 149-157 are in l6-1 and l6-6, and neither notes that the condition of line 151 names nothing a signer could check.

**Reported below Important by one lens and at Important by another**

- S4: l6-6 row "126" (Minor) against l3-2 and l4-2.
- S5: l4-13 (Minor) against l2-2.
- S7: l6-7 row "payment profile" (Minor) against l3-3.
- S8: l6-6 row "43" (Minor) and l5-9 (Nit) against l4-3. l5's grade is right inside its own question, which is the codec.
- S9: l1-safety-15 (Nit) against l2-1 and l6-3. l1's grade is right inside its own question, which is index safety: both readings are safe there.
- S10: l6-9 part (c) (Minor) against l2-4.
- S12: l4-20 (Nit) against l5-2 and l6-3. Descriptor rules are named in l4's brief.
- S14: l5-7 (Minor) against l6-5.

**Graded above what survives**

- l3-1 (Critical, with a body that says Important): Important.
- l3-4, l3-6 and l6-1 (Important): Minor. l6-3 (Important): two of its four parts are Minor.

**No miss found for** S3, S13 and S15: every lens whose question covers them reported them or passed them on.

## Appendix A. Replacement texts for `bip-XXXX.md` (line numbers at 5af0ff3)

76 texts: 22 fix an Important, 14 are the recommended option of a design fork, 33 fix Minors and 7 fix Nits. They were applied to the draft by a script that stops unless each replaced sentence occurs exactly once at its line. Where two texts name the same line, each replaces a different sentence and both apply. "Replace the whole paragraph" means the whole of that line of the Markdown source. R12b is for use only where R12 is not applied (R12 contains it). A text that depends on a fork is tagged as such, and its alternative is in "Design forks".

**R01** (Important fix; S5 (l2-2, l4-13)). At line 17, replace the sentence "A block-height schedule can limit how many indices an intact signer may use.":

````
A block-height schedule can limit how many indices an intact signer may use from each key.
````

**R02** (design fork, recommended option; S10 fork F4 (l2-4)). At line 17, replace the sentence "Loss of the signing device always requires a new seed under this proposal.":

````
A signer that may be in another party's hands always requires a new seed under this proposal. A signer that is erased, destroyed or replaced requires fresh keys for further stateful use.
````

**R03** (Minor; l6-9(d)). At line 23, replace the sentence "For a scheme with one-time signing keys, the two histories require different treatment.":

````
For a scheme with one-time signing keys the two histories differ in what may be signed next, and chain data cannot tell them apart. A signer therefore has to treat the index as used in both.
````

**R04a** (Nit; l2-12). At line 35, replace the sentence "An **epoch** is one registered receive/change policy and its signing rules.":

````
An **epoch** is one registered receive/change policy and its signing rules. It is a policy generation, not a span of time.
````

**R04** (design fork, recommended option; S13 fork F2 (l6-4)). At line 35, replace the sentence "An epoch number is local to its pool. Changing it gives no authority over previous outputs.":

````
A **pool** is a named set of registrations that one signer holds for funds with one purpose. The owner names the pool when enrolling a record. The signer MUST show that name with the record at enrollment and MUST store it with the registration. Two registrations are in the same pool exactly when their stored names are byte-identical. A signer MUST refuse to enroll a record into a pool that already holds a record with an equal or greater epoch number. Epoch numbers are not compared across pools or across signers. Changing the epoch number gives no authority over previous outputs.
````

**R07c** (Minor; l2-8). At new paragraph after line 37:

````
This document covers key types in which each signature uses one index of a one-time space and a repeated index is fatal. It defines no accounting for few-time or budgeted components, whose state is a count of signatures and which may be designed for use from several devices.
````

**R05** (Minor; l6-1, l6-8). At line 39, replace the whole paragraph ("The **cursor** is the smallest index still eligi..."):

````
The **cursor** of a key is the smallest index that has never been reserved or skipped. A signer MUST NOT decrease the cursor and MUST NOT allocate an index below it. The value one past the last index means exhausted.
````

**R06** (Important fix; S2 (l1-safety-2)). At new paragraph after line 39:

````
A signer keeps one cursor for each actual key. A descriptor that derives many keys has many cursors. At enrollment the signer creates an initialization record that marks no key as initialized. Before the first reservation under a key the signer MUST durably mark that key as initialized, in storage that does not fail together with the cursor store. The highest initialized child index of each descriptor is enough: a key above it is fresh, and a key at or below it that has no trusted cursor has a lost cursor. A cursor that is missing, unreadable or unauthenticated is a lost cursor. It is never zero. If the initialization record is itself missing or unreadable, every key covered by the registration has a lost cursor.
````

**R07** (Important fix; S5 (l2-2, l4-13)). At new paragraph after line 39:

````
The allowance is counted separately for each actual key. With a ranged descriptor every derived key is a separate actual key with its own slot space, cursor and ceiling. A pool with K keys can therefore use K times as many indices as the per-key ceiling allows, and this record sets no limit on K. The signer keeps durable state for every derived key it has signed with. The allowance bounds a pool as a whole only when one stateful key controls every output of the pool.
````

**R07b** (Minor; l6-7). At new paragraph after line 39:

````
**Signer**: the hardware or software that holds the secret keys, the cursors and the registrations, and that enforces the rules of this document. A **device** is a signer in its own hardware. **Host**: software that prepares transactions and talks to the signer. The signer does not trust it. **Wallet**: the host and its signers together, as the owner sees them. **Owner**: the person who controls the signer.

**Session**: the time during which one signer process holds the only right to reserve slots for a key. It ends at power loss, reset or explicit close.

**Admitted height**: a tip height H that a signer has used in a reservation check `n + k <= C(H)` or as the bound of a recovery cut. **Protected bound**: a value U kept by the signer that never decreases and is at least every admitted height.
````

**R08** (Important fix; S14 (l6-5, l5-7); S12 (l5-2, l6-3c, l5-3, l4-20); S8 (l4-3, l5-9)). At line 43, replace the whole paragraph ("An export consists of the record and the exact p..."):

````
An export is three byte strings: the 112-byte record, the receive descriptor and the change descriptor. This document defines no container and no transmission order for them. A transport MUST deliver each byte string unmodified and MUST identify which descriptor is receive and which is change.

Each descriptor MUST be a [BIP 380](https://bips.dev/380/) output descriptor with its eight-character checksum. Version 1 accepts only bytes `0x21` through `0x7e`. Each string, including `#` and its checksum, is at most 65,535 bytes. The two byte strings MUST differ. Before computing or comparing `policy`, every implementation MUST reject a descriptor string whose BIP 380 checksum does not verify, or which contains the byte `0x3f` (`?`, the annotation delimiter of draft BIP 393). An implementation that only stores or forwards an export MAY treat the two strings as opaque bytes.

A signer MUST additionally parse both descriptors under BIP 380 before it authorizes the policy. It MUST reject a pair in which any key expression is a private key (a WIF key or an extended private key), in which an extended key carries the BIP 32 version bytes of another network (`xpub` on mainnet, `tpub` on every other network), or whose script type it does not implement. Receive and change MUST produce disjoint sets of output scripts. A signer MUST verify this before it authorizes the policy and MUST reject a pair it cannot verify. Byte inequality of the two strings is necessary and not sufficient.

* If neither descriptor is ranged, the signer derives every script of both descriptors and rejects the pair if a script appears in both.
* If either descriptor is ranged, the pair MUST be the two descriptors obtained from one BIP 388 wallet policy by taking, in every key expression, the first alternative of its `/<M;N>/*` step for receive and the second for change (the BIP 389 expansion, in that order), each written with its own checksum. The BIP 388 rules on distinct keys and disjoint `{M, N}` sets apply. A signer rejects every other ranged pair.
````

**R09** (Minor; l6-1, l4-19, l5-12). At line 45, replace the whole paragraph ("The ordered pair must be supplied at registratio..."):

````
The ordered pair MUST be supplied at registration. A device MAY retrieve either descriptor from an authenticated local copy. Implementations MUST use the exact exported bytes. They MUST NOT trim, sort, re-spell hardened markers, add or drop key origin information, normalize derivation paths or recompute the checksum. Equivalent scripts can have different registration identifiers.
````

**R10** (Nit; l4-18, l6-14). At line 47, replace the sentence "For an ASCII tag `t` define":

````
T is the tagged hash of BIP 340. For an ASCII tag `t` define
````

**R11** (Minor; l6-10). At lines 49-53, replace the block:

````
```
T(t, x)  = SHA256(SHA256(t) ||
                  SHA256(t) || x)
frame(x) = uint16(len(x)) || x
policy   = T(
  "WalletEpoch/Descriptors",
  frame(receive) || frame(change))
```
````

**R12** (Minor; l6-10; l4-21). At lines 55-70, replace the block:

````
Byte ranges are half-open.

| Bytes | Field | Meaning |
|---|---|---|
| 0:4 | magic | Hex `57534501`, ASCII WSE followed by version byte 1 |
| 4:36 | genesis | Genesis block hash in the byte order of the displayed block hash, leftmost byte first. Mainnet is `000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f` |
| 36:68 | policy | Descriptor commitment above |
| 68:72 | epoch | Local epoch number |
| 72:76 | start | First eligible tip height |
| 76:80 | period | Blocks per credit interval |
| 80:84 | initial | Number of slots available at start |
| 84:88 | rate | Additional slots per complete interval |
| 88:96 | last | Largest permitted index, inclusive |
| 96:104 | max_debit | Per-transaction debit cap in satoshis, zero for no cap |
| 104:106 | depth | Minimum confirmations for reporting migration |
| 106:107 | recovery | 0 for conservative recovery, 1 for bounded recovery |
| 107:108 | reserved | Zero |
| 108:112 | check | First four bytes of the record identifier |
````

**R12b** (Nit; l4-21). At line 58, replace the sentence "| 4 | 32 | genesis | Genesis block hash in the byte order of the displayed block hash, leftmost byte first |":

````
| 4 | 32 | genesis | Genesis block hash in the byte order of the displayed block hash, leftmost byte first. Mainnet is `000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f` |
````

**R08b** (design fork, recommended option; S14 fork F8 (l6-5)). At line 72, replace the sentence "Byte strings are shown in lowercase hexadecimal in the vectors.":

````
Byte strings are shown in lowercase hexadecimal in the vectors. When the record is exchanged as text it MUST be written as 224 lowercase hexadecimal characters with no prefix or separator.
````

**R13** (Minor; l5-8, l5-5, l6-3(a), l5-4, l1-safety-13, l2-13). At line 74, replace the whole paragraph ("A decoder MUST reject any other length, magic, v..."):

````
Let `N = last + 1`. A decoder MUST reject any other length, magic, version, reserved value or recovery mode, a bad check, a zero period or depth, a debit limit above 2,100,000,000,000,000 satoshis, and an initial or rate outside `[1, N]`. An encoder MUST NOT emit a record that a decoder is required to reject. A decoder MUST accept every record that passes these rules; the limits of a particular signature scheme are applied at registration, not by the decoder. Tip heights are integers from 0 through 4,294,967,295, and an implementation MUST reject a height outside that range. Arithmetic MUST be exact or checked and saturating at N. Within the height range `initial + rate * periods` is at most 2^64 - 2^32, so unsigned 64-bit arithmetic is exact. Only `N = last + 1` can need a 65th bit, and comparing against `last` avoids it.
````

**R14** (Minor; l3-4 (downgraded), l6-6 row 78, l4-12, l4-5). At line 78, replace the whole paragraph ("For signing, the device MUST independently check..."):

````
For signing, the device MUST independently check the network, both descriptors, the policy commitment and the full record identifier against the authenticated registration. At enrollment the signer MUST show the network, the spending paths, the change policy and every field of the record (epoch number, schedule, last index, debit cap, depth and recovery mode) through a channel the host cannot alter, and MUST NOT complete the registration until the owner confirms them. The approval binds the full 32-byte identifier. The four check bytes, a prefix of the identifier, or an identifier supplied by the same untrusted host do not authenticate a policy. The device MUST keep the resulting binding in its own storage and protect it against rollback and substitution. A proof of registration that is returned to the host and presented again later (the stateless model of BIP 388) does not satisfy this requirement: the signer could not tell which of two validly registered records a key is bound to. Unrecognized metadata MUST NOT enable a fallback to unregistered signing.

The genesis hash does not identify a signet: all signets share one genesis block (BIP 325). For a signet, the enrollment MUST also fix the challenge script, and the signer MUST refuse a chain context for a different challenge.
````

**R15** (Important fix; S1 (l3-1, l1-safety-1); S3 (l3-5, l1-safety-1 part 1)). At line 82, replace the whole paragraph ("A successor within one pool MUST use a greater e..."):

````
A successor within one pool MUST use a greater epoch number without wrapping and a separately authorized registration. Version 1 binds each one-time signing space, that is each actual stateful key, to one record identifier for the life of the key. Its schedule and recovery mode are those of that record. A signer MUST reject a registration that covers a key already bound to a different identifier, even if the epoch number is greater. A successor therefore uses new stateful keys. An earlier registration stays in force for its own outputs, under its own limits. A later registration can neither loosen nor tighten it. A request is governed by the registration whose descriptor pair derives every one of its inputs, and the signer resolves that registration from its own protected state, never from the host's choice. If no registration, or more than one, could govern a request, the signer MUST refuse it. A restored or imported record MUST NOT be taken as evidence of a never-used key. Only trusted creation of a genuinely fresh key permits initializing its cursor to zero.
````

**R16** (Minor; l5-4, l4-2). At line 86, replace the sentence "For a validated tip height H, the exclusive ceiling C(H) for each key is":

````
For a validated tip height H (see Chain evidence), the exclusive ceiling C(H) for each key is
````

**R17** (Minor; l6-10). At lines 88-94, replace the block:

````
```
if H < start:
  C(H) = 0
else:
  periods = floor((H - start)
                  / period)
  C(H) = min(N, initial
                + rate * periods)
```
````

**R18** (Minor; l6-1, l6-7). At line 96, replace the whole paragraph ("Credit accumulates without a write at each block..."):

````
Credit accumulates without a write at each block. A signer MUST NOT change the cursor except by an irreversible reservation or by the recovery operation below. Unused credit permits bursts. The ceiling limits total allocations since `start`. It does not enforce a rolling spending rate or a minimum delay between two signatures.
````

**R19** (Minor; l6-1, l4-8). At line 98, replace the whole paragraph ("Reserving k consecutive slots (k > 0) at cursor ..."):

````
A signer MUST NOT reserve k consecutive slots (k > 0) at cursor n unless `n + k <= C(H)`, where H is its validated tip height. A reservation consumes exactly `[n, n+k)` and MUST set the cursor to `n + k`. If the accepted tip height falls so that the ceiling is below the current cursor (a lagging or different node, an invalidated block, or a reorganization onto a branch with more work and fewer blocks), the signer MUST keep the cursor and suspend further stateful reservations until credit is available. It MUST NOT reinterpret the new chain as evidence that an old signature disappeared.
````

**R20** (design fork, recommended option; S6 fork F3 (l2-3)). At new paragraph after line 98:

````
The ceiling counts one-time indices. If the scheme gives a key a signing path that uses no index, such as a stateless component, signatures through that path consume no slot and are not counted by this record. While stateful use of a key is neither disabled nor retired, a signer MUST NOT sign with that key through such a path, whether or not credit is available, unless the owner separately approves that exception for the specific transaction. The fallback under Recovery applies once stateful use of the key is disabled or retired (lost cursor, exhaustion). From then on this record places no limit on the number of signatures made with that key. The transaction policy still applies.
````

**R21** (Minor; l6-1, l4-10). At line 102, replace the whole paragraph ("1. Validate the registration, transaction and si..."):

````
1. The signer MUST validate the registration, the transaction and the signing mode. It MUST group the required signatures by actual key. It MUST reject an incomplete view of the inputs, outputs or spending paths. Each signature uses its own slot, including signatures by one key for several inputs or for several spending paths of one input. A signer SHOULD refuse a request that does not select one spending path for each input.
````

**R22** (Minor; l6-1, l3-6 (downgraded)). At line 103, replace the whole paragraph ("2. Serialize the full signing operation for each..."):

````
2. The signer MUST serialize the full signing operation for each key across all callers. It MUST check the current cursor and the available credit inside that exclusion boundary. A batch reserves one slot for each signature that the validated request requires under that key. The signer MUST derive that count from the validated request and MUST NOT take it from a separate number supplied by the host.
````

**R23** (Minor; l6-1, l1-safety-4, l1-safety-5). At line 104, replace the whole paragraph ("3. Before any one-time secret is used, durably a..."):

````
3. Before any one-time secret is used, the signer MUST durably and irreversibly commit, in this order, first the protected recovery bound of a mode 1 record raised to cover H (see Mode 1), then the successor cursor or exhaustion. One atomic write of both is equivalent. If the commit result is ambiguous, the signer MUST NOT use a one-time secret or release a signature. It MAY commit the same successor or a larger one again and continue once that commit is confirmed durable. It MUST NOT continue from a smaller value. A cursor whose commit cannot be confirmed is a lost cursor.
````

**R24** (Minor; l6-1). At line 105, replace the whole paragraph ("4. Use each reserved index at most once. On inte..."):

````
4. The signer MUST NOT use a reserved index for more than one signature. On interruption it MUST discard all unreturned reservations, including unused ones. The next operation MUST start at the committed successor. The signer MUST NOT resume a snapshot of an in-progress signing session.
````

**R25** (Minor; l6-1). At line 106, replace the whole paragraph ("5. A fresh signing invocation, including a retry..."):

````
5. A fresh signing invocation, including a retry or a replacement, MUST use a fresh slot. Re-transmitting previously produced signature bytes unchanged uses no slot. The signer MUST NOT return a slot to the available range after a mempool rejection, a failure to finalize a [PSBT](https://bips.dev/174/) or a dropped transaction.
````

**R26** (Minor; l4-15). At new paragraph after line 108:

````
A signer SHOULD offer a check that evaluates a request completely, including the credit available for every key it would use, and reports the result without reserving a slot. A coordinator SHOULD obtain a positive check from every intended signer before any of them signs. If a request already carries a valid signature by a covered key over the same signature hash, the signer SHOULD keep that signature and reserve no slot for it.
````

**R27** (design fork, recommended option; S11 fork F6 (l4-1); l4-4). At line 112, replace the whole paragraph ("Ordinary payments MUST be checked for eligibilit..."):

````
Ordinary payments MUST be next-block eligible at the signer's accepted tip. The signer MUST check input availability and amounts, absolute and relative locks, the selected script paths, output scripts, signature commitments and fees. Let H be the height of the accepted tip and M its median-time-past, the median of the header timestamps of the eleven blocks ending at H (BIP 113). A transaction is next-block eligible when, with the intended signatures added, it would be valid under consensus rules in a block of height H+1 built on that tip. In version 1 every input MUST spend an output that is confirmed and unspent at the accepted tip. An output of an unconfirmed transaction is not available, even when that transaction is itself eligible. Eligibility is a consensus test. It does not require that the transaction satisfy any node's relay policy. The signer MUST compute the fee as the sum of the input amounts minus the sum of the output amounts and MUST reject a negative fee. It SHOULD warn when the fee rate, an output or the transaction weight would fail its configured relay policy.

* Absolute lock. The transaction is final if nLockTime is 0, or every input has nSequence 0xffffffff, or nLockTime is below 500,000,000 and nLockTime <= H, or nLockTime is 500,000,000 or more and nLockTime < M.
* Relative lock (BIP 68). For a transaction of version 2 or higher and each input whose nSequence has bit 31 clear, let n be the low 16 bits of nSequence and h the height of the block that confirmed the spent output. If bit 22 is clear the input requires h + n <= H + 1. If bit 22 is set it requires MTP(h - 1) + 512 * n <= M, where MTP(h - 1) is the median-time-past of block h - 1.
* Coinbase maturity. An input that spends a coinbase output confirmed at height h requires H + 1 - h >= 100.
* Script locks. The arguments of OP_CHECKLOCKTIMEVERIFY (BIP 65) and OP_CHECKSEQUENCEVERIFY (BIP 112) on the selected script path MUST be satisfied by the transaction's nLockTime and by that input's nSequence.

A nonzero locktime alone does not imply a future payment.
````

**R28** (Minor; l6-6 row 114, l6-1). At line 114, replace the whole paragraph ("A signer MAY support a separately authorized def..."):

````
A signer MAY support a separately authorized deferred-payment operation. The signer MUST show which conditions are deferred. It MUST NOT sign until the user approves that exception for the specific transaction. A deferred payment MUST NOT waive registration, debit limits, signature accounting or key exclusivity. The policy cannot tell when a user will broadcast a transaction that is already eligible.
````

**R28b** (design fork, recommended option; S11 fork F6 (l4-1)). At line 114, in the replacement text given for that line, replace the sentence "It MUST NOT sign until the user approves that exception for the specific transaction.":

````
It MUST NOT sign until the user approves that exception for the specific transaction. Only lock conditions may be deferred: an absolute lock, a relative lock or coinbase maturity that is not yet satisfied. The existence, amount and epoch membership of every input may not be deferred.
````

**R29** (Important fix; S7 (l3-3); l4-11; l4-6). At line 116, replace the whole paragraph ("For ordinary and deferred payments, version 1 re..."):

````
For ordinary and deferred payments, a version 1 signer MUST refuse a transaction unless every input is derived from the descriptor pair of the governing registration and the signatures commit to all inputs and outputs. It MUST decide this for the whole transaction before it reserves any slot, whichever inputs the host asks it to sign. A signer MUST NOT sign with a covered key except as an ordinary payment, a deferred payment or another operation that the owner separately authorizes (a signed message, a BIP 322 proof, a proof of reserves), and every such signature that uses a one-time index reserves its slot through the procedure above. The signer MUST take the amount and output script of every input from data it can authenticate: the chain context, the full previous transaction whose hash equals the input's outpoint txid, or a signature hash that commits to the amounts and scripts of all inputs, as BIP 341 does. An amount supplied only in `PSBT_IN_WITNESS_UTXO` for a version 0 witness input is not authenticated. Compute
````

**R30** (Minor; l6-10). At lines 118-120, replace the block:

````
```
debit = sum(input amounts)
      - sum(outputs independently
            verified as change)
```
````

**R31** (Important fix; S7 (l3-3); l5-6). At line 122, replace the whole paragraph ("Only change derived from the registered change p..."):

````
Only change derived from the registered change policy qualifies. A recipient label is insufficient. Debit includes the fee. Amounts are integers in satoshis. A signer MUST refuse if the input total exceeds 2,100,000,000,000,000 or if verified change exceeds the input total. If max_debit is nonzero, the signer MUST refuse when debit is greater than max_debit. A debit equal to max_debit is permitted. A self-payment to a receive address counts as a debit. A transaction that spends any input not derived from the governing registration is not a version 1 payment. A signer MUST NOT produce any signature for it with a covered key, and it does not sign part of a mixed-policy transaction under this record and the rest under another. A migration to another policy is an external debit. Where an independent recovery path is needed to move a larger balance, it must have been provided for in the original spending policy. Registering a new epoch cannot bypass a limit on the old signer.
````

**R32** (Important fix; S4 (l3-2, l4-2, l6-6 row 126)). At line 126, replace the whole paragraph ("The signer MUST use a current view from a truste..."):

````
The signer MUST take a current chain context from its own validation of the chain or from a validating node it trusts. For every reservation, including one for a deferred payment, the context is the network and the hash and height H of the accepted tip. For a payment, ordinary or deferred, it also includes, for each input, the outpoint, amount, output script, confirmation height and coinbase flag, with a statement that the output is unspent at that tip. For an ordinary payment it also includes the median-time-past of that tip. A signer that validates the chain itself, or that runs inside the same trust boundary as a validating node, takes the context from that validation. Any other signer MUST verify that the context was produced by a party enrolled with the registration, through a key or channel fixed at enrollment and protected like the binding itself, and that it covers a fresh challenge issued by the signer and the complete signing request. A context relayed by the host without that verification is untrusted input. A challenge prevents replay of an old response. It cannot make a stale node current. If the signer cannot establish the context that a request needs it MUST refuse the request.

This version does not define the encoding of the context or of the challenge. BIP 174 and BIP 370 have no field for them or for the record. Until a format is specified, two implementations interoperate at this step only by private agreement.
````

**R33** (Minor; l4-9, l6-6 row 128, l3-8). At line 128, replace the whole paragraph ("A device MAY additionally verify linked block he..."):

````
A device MAY additionally verify linked block headers from a trusted checkpoint, a block hash together with its height, with the necessary difficulty and time context. A device that does so MUST verify, for every header, the link to its predecessor, the required target, the proof of work and that the timestamp is later than the median of the previous eleven, and it MUST compare accumulated work when selecting between branches. A header carries no height: the height is the checkpoint height plus the number of verified links. A device without a trusted time reference cannot apply the rule that rejects timestamps more than two hours ahead, so a forger can lower the difficulty at every adjustment by dating blocks in the future. Such a device MUST NOT rely on headers for a height. On testnet3, testnet4, signet and regtest, headers MUST NOT be relied on. A height supplied by a PSBT alone is insufficient.
````

**R34** (Minor; l4-9). At line 130, replace the sentence "A transaction inclusion proof can demonstrate that a specific sweep appears under a header.":

````
A transaction inclusion proof can demonstrate that a specific sweep appears under a header, provided the verifier also fixes the depth of the Merkle tree, for example with a second proof for the coinbase transaction of the same block.
````

**R35** (design fork, recommended option; S10 fork F4 (l2-4)). At line 134, replace the sentence "Both modes distinguish four events.":

````
Both modes distinguish five events.
````

**R36** (Important fix; S2 (l1-safety-2)). At line 139, replace the sentence "Mode 0 disables stateful use of the affected key.":

````
Mode 0 disables stateful use of every key whose cursor is lost.
````

**R36b** (design fork, recommended option; S10 fork F4 (l2-4)). At line 139, replace the sentence "| Lost or untrusted cursor, device still controlled |":

````
| Cursor lost or untrusted on a signer that still holds the keys and was not erased or re-initialized |
````

**R36c** (design fork, recommended option; S10 fork F4 (l2-4)). At insert directly after line 139 (same table or list):

````
| Keys restored or imported into a signer that holds no state for them, key material not exposed (an erased signer is re-initialized, a destroyed or retired signer is replaced, or a further signer is added) | That signer treats every such key as a key with a lost cursor, permanently. Mode 1 is unavailable. The fallback below (a stateless operation of those keys where the scheme provides one, or a separate authorized recovery path) remains permitted. A new seed is not required. New stateful keys must be created as Registration requires. Re-deriving a key that an earlier signer could have derived is not creation of a fresh key. |
````

**R37** (design fork, recommended option; S10 fork F4 (l2-4)). At line 141, replace the whole paragraph ("/ Lost or potentially copied signing device / Re..."):

````
| Key material possibly exposed (the signer is missing, stolen, or copied outside the owner's control) | Require a new independent seed and migration. Neither mode authorizes restoration of the old stateful signing space. |
````

**R38** (Nit; l2-14). At line 143, replace the sentence "a wallet MAY use an independently safe stateless operation permitted by the signature scheme,":

````
a wallet MAY use an independently safe stateless operation permitted by the signature scheme, within that operation's own signature limit,
````

**R38b** (Minor; l6-6 row 143, l2-9). At line 143, replace the sentence "A wallet SHOULD demonstrate the availability and fee requirements of its recovery path before accepting dep...":

````
Before it issues a receive address, a wallet SHOULD build a transaction that spends through its recovery path and show the owner its size and fee.
````

**R39** (design fork, recommended option; S9 fork F1 (l2-1, l6-3(d), l1-safety-15); l2-7). At line 147, replace the whole paragraph ("This mode is experimental. A signer MUST reject ..."):

````
This mode is experimental. A signer never infers from the text of a signature scheme that the scheme permits it. A key type may use mode 1 only if the specification that defines the descriptor for that key type (the binding described under Registration) states that bounded recovery under this BIP is permitted for it, and gives the cursor to use after a cut, including any alignment the scheme needs. No such specification exists at the time of writing, so no key type can use mode 1 yet. A signer MUST refuse to register a record whose recovery byte is 1 unless the descriptor specification of every stateful key type the record covers carries that statement. Mode 0 is available for every scheme.
````

**R40** (Minor; l6-1). At line 149, replace the whole paragraph ("A device that still has exclusive control but ha..."):

````
A device that still has exclusive control but has lost its cursor MUST NOT perform this recovery unless it can establish all of the following.
````

**R41** (Important fix; S1 (l3-1, l1-safety-1)). At line 151, replace the whole paragraph ("* Every prior allocation under the key used the ..."):

````
* The protected store that holds U also names the one record identifier this key is bound to, written before the first slot of the key was used, and the record registered for the key has that identifier. Every prior allocation under the key therefore used that record's schedule, and no use outside that schedule was possible. The signer MUST refuse recovery if that store names no identifier for the key or names a different one, or if the signer cannot establish that the entry was written before the first slot of the key was used.
````

**R42** (Important fix; S1 (l1-safety-1 part 2); l6-1). At line 153, replace the whole paragraph ("* An independently protected upper bound U cover..."):

````
* An independently protected upper bound U covers **every height ever admitted** for a reservation under the key and every earlier recovery cut, including heights on abandoned branches. U is kept per actual key. One U may serve several keys bound to the same record, provided every reservation under any of them raises it. U MUST be stored so that it survives the loss of the cursor and cannot be rolled back together with it. Neither a static backup nor today's height suffices.
````

**R43** (Important fix; S1 (l3-1); l1-safety-3, l1-safety-7, l6-3(b), l5-4, l6-20). At line 155, replace the whole paragraph ("For example, a non-clonable signing controller c..."):

````
For example, a signing controller that cannot be cloned can keep, for each record, the record identifier and a protected maximum admitted height. Before issuing any slots for a credit interval above the highest recorded so far, it records the last height of that interval, or 4,294,967,295 if that height is larger. It never reduces the value modulo 2^32. A height alone is not a bound on indices: the same height gives a lower ceiling under a record with a later start, a longer period, a smaller initial value or a smaller rate. If the cursor store and the protected store can be rolled back together, this construction is insufficient.
````

**R44** (Important fix; S1 (l3-1, l1-safety-1); S2 (l1-safety-2); l2-7; l6-6 row 157). At line 157, replace the whole paragraph ("The signer MUST durably set the cursor to C(U), ..."):

````
The signer MUST compute C(U) from the record whose identifier the protected store names. It MUST durably set the cursor to C(U), or to the larger value, not above N, that the key type's descriptor specification requires for alignment, preserving or advancing the protected bound to U, before opening the new session. An implementation MUST refuse this operation if any evidence it trusts contradicts the proposed bound, for example a record of a reservation or a cut at a height above U. When the new cursor equals N the key is exhausted. Otherwise a subsequent stateful signature requires a height H for which C(H) exceeds the new cursor. The recovery procedure discards unused credit.

When the lost store held several cursors, the cut covers every key that had been initialized under the record, including keys the signer can no longer list. The cut value of a key is C(U) for the bound U that covers that key. Where one U serves several keys, the signer MUST write C(U) once as a protected floor for the record and start each of those keys from the floor. A key starts at zero after a cut only if the protected initialization record shows that it was never initialized. If that record is also lost, every key covered by the registration starts from the floor.
````

**R45** (Important fix; S1 (l3-1, l1-safety-11); l2-7). At line 159, replace the sentence "This argument requires the stated upper bound and serialized ownership.":

````
This argument requires the stated upper bound, one schedule for every old index and for the cut, and serialized ownership. A cut restores no other one-time state the scheme keeps, such as signatures already made by upper-layer keys of a multi-tree scheme.
````

**R46** (design fork, recommended option; S10 fork F4 (l2-4)). At line 163, replace the sentence "A wallet MUST treat the lost device's signing material and synchronized copies as exposed.":

````
Where key material may be exposed, a wallet MUST treat that signing material and its synchronized copies as exposed.
````

**R47** (Important fix; S5 (l2-2)). At line 173, replace the sentence "A savings pool starts at height 900,000 with four credits, adds one every 144 blocks and permits 65,536 ind...":

````
A savings pool whose outputs all use one stateful key starts at height 900,000 with four credits for that key, adds one every 144 blocks and permits 65,536 indices.
````

**R48** (Minor; l4-8). At line 181, replace the whole paragraph ("/ 904,319 / 33 / A reorganization reduces credit..."):

````
| 904,319 | 33 | The accepted tip drops one block: the signer now asks a node that is one block behind. Keep cursor 34 and protected height at least 904,320. |
````

**R49** (Important fix; S1 (l3-1); l4-8, l6-16). At line 185, replace the whole paragraph ("If the cursor alone was lost after the fourth ro..."):

````
If the cursor alone was lost after the fourth row, an eligible mode 1 signer whose protected store names this record and holds U = 904,320 would also restart at 34. Using the lower tip 904,319 instead would set the cursor to 33, and the next reservation would repeat index 33. The same U under a record with period 1,440 would give 7, which is why the cut is refused unless the identifier matches. Losing the device requires a new seed in either mode.
````

**R49b** (design fork, recommended option; S10 fork F4 (l2-4)). At line 185, in the replacement text given for that line, replace the sentence "Losing the device requires a new seed in either mode.":

````
A signer that may be in another party's hands requires a new seed in either mode.
````

**R49c** (Nit; l4-17). At line 191, replace the sentence "[Draft BIP 393](https://github.com/bitcoin/bips/blob/master/bip-0393.mediawiki)":

````
[Draft BIP 393](https://github.com/bitcoin/bips/blob/c1adae92e056679a24d0849d46a9909e5f3cbf93/bip-0393.mediawiki)
````

**R50** (Important fix; S5 (l2-2); S6 (l2-3)). At line 193, replace the sentence "The schedule makes the bound enforceable by a cooperating signer.":

````
The schedule makes a bound on the one-time indices of each key enforceable by a cooperating signer. It bounds a pool only when the pool has a single stateful key. It counts no signature made through a path that uses no index.
````

**R51** (Minor; l2-10, l2-5). At line 195, replace the whole paragraph ("**Why retain a protected bound?** An operator ca..."):

````
**Why retain a protected bound?** An operator can keep the exact counter or reserve blocks of slots in advance. Reserving in advance is the state reservation strategy of McGrew et al.: the value in protected storage is an upper bound, and the unused remainder is discarded after a crash. Mode 1 is that strategy with the reserved block defined by a block-height interval, as in the time-based state management of the IETF state and backup management draft, restricted here to the same signer. The trade is lost capacity, possibly a wait for the next interval, and, where signature size grows with the index, larger signatures from that key from then on. The scheme's own state rules take precedence.
````

**R52** (Important fix; S4 (l3-2)). At line 204, replace the sentence "A time lock does not expire another spending path.":

````
A time lock does not expire another spending path. The schedule limits a signer only as far as its tip height is authentic. One accepted false height releases every slot up to its ceiling and, in mode 1, raises the protected bound for good.
````

**R53** (Minor; l3-7, l2-6, l6-8). At line 205, replace the whole paragraph ("* The record, descriptors and identifiers can co..."):

````
* The record, descriptors and identifiers can correlate addresses, reveal holdings and disclose recovery plans. The schedule, debit cap and depth are plaintext and reveal the policy directly. Exchange them privately. Do not publish them on chain. The four check bytes detect accidental corruption. They do not prevent an attacker from replacing the record. Signatures of index-based schemes disclose the index used. Gaps disclose abandoned attempts. After a recovery cut the first signature of each affected key carries the same index, which can link those keys to one signer.
````

**R54** (Minor; l4-9). At line 206, replace the sentence "Manufactured headers have an expected cost in work.":

````
Manufactured headers have an expected cost in work on mainnet, for a verifier with a trusted time reference.
````

**R55** (Minor; l2-5). At insert directly after line 208 (same table or list):

````
* Where signature size depends on the index, as in an unbalanced tree, every slot that is reserved and not used enlarges every later signature of that key. This includes slots discarded after an interruption and all slots skipped by a recovery cut. One cut applies to every key that shares the protected bound.
````

**R56** (Important fix; S4 (l4-2)). At line 212, replace the sentence "No change to existing outputs, consensus, peer messages or PSBT encodings is required.":

````
No change to existing outputs, consensus rules or peer messages is required, and no PSBT field is defined. A signer that follows this proposal needs data that a PSBT does not carry (the record, both descriptors and a chain context), so it cannot act as a BIP 174 Signer that works from the PSBT alone.
````

**R57** (design fork, recommended option; S9 fork F1 (l2-1)). At line 214, replace the sentence "A scheme without compatible recovery semantics cannot activate mode 1.":

````
A record with recovery byte 1 therefore cannot be registered for a SHRINCS key.
````

**R57b** (Nit; l2-11). At line 214, replace the sentence "[SHRINCS 0.2.0 state rules](https://github.com/SHRINCS/bips/blob/7bfbd444c4dd8b3899413509b4c0fec5a5c3a1de/b...":

````
[SHRINCS (draft BIP 363) state rules](https://github.com/SHRINCS/bips/blob/8a7141a37562aecf460ffef9d3bd8fdcc7371a3b/bip-0363.md#on-managing-state)
````

**R58** (Important fix; S1 (l1-safety-1); S12 (l5-3)). At line 218, replace the whole paragraph ("The [Python reference](bip-XXXX/epoch.py) implem..."):

````
The [Python reference](bip-XXXX/epoch.py) implements binary encoding, the byte rules and the commitment for a descriptor pair, ceilings, debit calculations and pure reservation and recovery transitions. It does not parse descriptors and does not implement a signing device. Callers must establish exclusive ownership, the binding of the key to this record and the upper bound independently.
````

**R59** (Minor; l3-4 (downgraded), l5-10, l6-16). At line 220, replace the whole paragraph ("For a quick interoperability check, the first re..."):

````
For a quick interoperability check, the first record in vectors.json (regtest, epoch 7, debit limit 250,000, depth 6, recovery mode 1, with the two descriptors given there) has identifier `5b9e5ddb639dc831511997f677961a57a1c55965f2d7eda1773b58dec744b0ba`. Its check bytes `5b9e5ddb` are the first four bytes of that identifier and detect only accidental corruption. It encodes the schedule in the worked example and uses mode 1 because the example shows a mode 1 cut.
````

**R60** (Important fix; S15 (l5-1, l6-2); S12 (l5-3); l5-11). At line 222, replace the whole paragraph ("The [vectors](bip-XXXX/vectors.json) include ind..."):

````
The [vectors](bip-XXXX/vectors.json) include independent regtest records, malformed encodings, descriptor pairs and ceiling boundaries. Every invalid record except the two length cases is exactly 112 bytes, differs from the first valid record in one field, and carries recomputed check bytes unless the check is the field under test. Each names the single rule it violates. The conventional descriptors exercise the byte format only. They provide no stateful cryptography. Never send funds to these example keys. Numeric fields named `last` and expected ceilings are decimal strings in JSON for exact representation. Each ceiling vector is `[zero-based record index, height, result]`. Each entry of `invalid` has the record in `wire`, the violated `rule` and a free-text `reason`. Each entry of `descriptor_pairs` has `receive` (or `receive_repeat`, a string and the number of times it is repeated), `change`, the `rule` it violates, the decision of the byte rules in `codec` and, where given, the expected `policy`.
````

**R61** (Important fix; S1 (l1-safety-11); l1-safety-4, l1-safety-6). At line 224, replace the whole paragraph ("The [tests](bip-XXXX/test_epoch.py) include stal..."):

````
The [tests](bip-XXXX/test_epoch.py) include a stale cursor restore, a record other than the one the key is bound to, duplicate sessions, transient interruptions, saturation and fork changes. A [Lean model](bip-XXXX/Epoch.lean) proves monotonicity, strict ordering of committed indices in a serialized history, and the necessary wait after a recovery cut. A batch is modeled as consecutive single-index commits. The proof assumes one history per actual key, one schedule and an unused start for that key, and a protected upper bound that never decreases and is advanced no later than each commit. It does not establish that a particular device enforces these assumptions.
````

**R62** (Nit; l4-22). At line 229, replace the sentence "describes the stages of a partially signed Bitcoin transaction":

````
describes the roles that handle a partially signed Bitcoin transaction
````

**R63** (Minor; l4-14). At line 230, replace the sentence "[Bitcoin Core's finality check](https://github.com/bitcoin/bitcoin/blob/v30.0/src/validation.cpp#L139-L156)...":

````
[Bitcoin Core's finality check](https://github.com/bitcoin/bitcoin/blob/v30.0/src/validation.cpp#L148-L168) shows the candidate height and median-time calculation, and [its lock functions](https://github.com/bitcoin/bitcoin/blob/v30.0/src/consensus/tx_verify.cpp#L17-L104) the absolute and relative lock rules.
````

**R64** (Minor; l2-10, l4-18, l4-3, l4-5). At insert directly after line 231 (same table or list):

````
* McGrew, Kampanakis, Fluhrer, Gazdag, Butin and Buchmann, [State Management for Hash-Based Signatures](https://eprint.iacr.org/2016/357) (section 5, a state reservation strategy), and the IETF draft [Hash-based Signatures: State and Backup Management](https://www.ietf.org/archive/id/draft-ietf-pquip-hbs-state-04.txt) (section 5.8, time-based state management, and section 5.9, interval-based approaches) describe the reservation of state ahead of use.
* [BIP 340](https://bips.dev/340/) defines the tagged hash. [BIP 388](https://bips.dev/388/) and [BIP 389](https://bips.dev/389/) define the receive and change pair of a wallet policy. [BIP 325](https://bips.dev/325/) defines the shared signet genesis block. [BIP 341](https://bips.dev/341/) defines a signature hash that commits to all input amounts.
````

## Appendix B. Replacement texts for `README.md` and `DISCUSSION.md` (line numbers at 5af0ff3)

9 texts, applied by the same script.

**O1** (lockstep with an Important fix; S1 lockstep (l3-1, l1-safety-1)). README.md line 16, replace:

````
An experimental mode requires a protected upper bound and exclusive control.
````

with:

````
An experimental mode requires exclusive control and a protected upper bound that is stored with the identifier of the one record the key is bound to.
````

**O2** (design fork, recommended option; S10 fork F4 lockstep (l2-4)). README.md line 17, replace:

````
| Lost or potentially copied device | Create a new seed and track the migration of each affected output. |
````

with:

````
| Keys restored into a signer that holds no state for them (erased or replaced device, keys not exposed) | The old keys sign only through the fallback. Further stateful use needs fresh keys. |
| Key material possibly exposed (device missing, stolen or copied) | Create a new seed and track the migration of each affected output. |
````

**O3** (Nit; l1-safety-14). README.md line 33, replace:

````
cd bip-XXXX
lean -DwarningAsError=true -o Epoch.olean Epoch.lean
LEAN_PATH=. leanchecker --verbose Epoch
````

with:

````
cd bip-XXXX && rm -f Epoch.olean && lean -DwarningAsError=true -o Epoch.olean Epoch.lean && LEAN_PATH=. leanchecker --verbose Epoch
````

**O4** (lockstep with an Important fix; S12 lockstep (l5-2, l5-3)). README.md line 38, replace:

````
None of the code generates signatures, stores keys, implements a full descriptor parser or talks to a Bitcoin node.
````

with:

````
None of the code generates signatures, stores keys, parses descriptors beyond their byte rules and checksum, or talks to a Bitcoin node.
````

**O5** (Nit; l6-8). DISCUSSION.md line 13, replace:

````
It must never return that slot to the available pool.
````

with:

````
It must never make that slot available again.
````

**O6** (lockstep with an Important fix; S1 lockstep (l3-1, l1-safety-1); l1-safety-12, l6-15). DISCUSSION.md line 19, replace:

````
This requires a compatible signature scheme, a hard ceiling on every allocation, and proof that no other session can use the key. The [Lean model](bip-XXXX/Epoch.lean) makes those assumptions explicit.
````

with:

````
This requires a compatible signature scheme, one schedule for the whole life of the key, a hard ceiling on every allocation, and proof that no other session can use the key. The [Lean model](bip-XXXX/Epoch.lean) makes the last two explicit and assumes the second.
````

**O7** (Minor; l4-8). DISCUSSION.md line 23, replace:

````
* A chain reorganization can lower today's height below a height the signer used yesterday.
````

with:

````
* The height a signer is shown today can be lower than a height it used yesterday. The node it asks may be behind, or the chain may have reorganized.
````

**O8** (Nit; l6-15). DISCUSSION.md line 27, replace:

````
Sweep through an available independent recovery path and verify the destination and confirmations.
````

with:

````
Sweep through the scheme's stateless operation or an independent recovery path and verify the destination and confirmations.
````

**O9** (design fork, recommended option; S10 fork F4 lockstep (l2-4)). DISCUSSION.md line 27, replace:

````
For a lost device, the proposed rule is simpler.
````

with:

````
For a device that may be in another party's hands, the proposed rule is simpler.
````

## Appendix C. Patch to the reference code and the vectors

What changes: `descriptors()` verifies the BIP 380 checksum and rejects `?` (S12); `recover` takes `same_record` and refuses unless it is `True` (S1); an exhausted cut raises `Exhausted`, a subclass of `ValueError` (N7); the docstring of `reserve` names the order of the two writes (M6). The tests gain `test_descriptor_rules`, `test_stale_cursor_restore`, `test_other_record` and `test_exhausted_is_distinct`, and `test_rejections` asserts the length of each wire and the reason for its rejection (S15). `vectors.json`: the `invalid` list is replaced by 18 single-rule wires, four valid records and 13 ceilings are appended (the existing three records and twelve ceilings are unchanged), and a list `descriptor_pairs` with 13 entries is added. The record vectors and twelve of the descriptor pairs are those proposed by l5; this pass added the pair "space in receive, checksum valid" and the `codec` key. `Epoch.lean` is not changed by any fix; N1 and N2 are optional.

### C.1 `bip-XXXX/epoch.py`

````diff
--- a/bip-XXXX/epoch.py
+++ b/bip-XXXX/epoch.py
@@ -19,8 +19,48 @@
     return sha256(t + t + message).digest()
 
 
+INPUT_CHARSET = ("0123456789()[],'/*abcdefgh@:$%{}IJKLMNOPQRSTUVWXYZ&+-.;<=>?!^_|~"
+                 "ijklmnopqrstuvwxyzABCDEFGH`#\"\\ ")
+CHECKSUM_CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
+GENERATOR = (0xf5dee51989, 0xa9fdca3312, 0x1bab10e32d, 0x3706b1677a, 0x644d626ffd)
+
+
+def checksum_ok(text):
+    """BIP 380 descsum_check: text ends in '#' and the eight checksum characters."""
+    if len(text) < 9 or text[-9] != "#":
+        return False
+    symbols, groups = [], []
+    for c in text[:-9]:
+        value = INPUT_CHARSET.find(c)
+        if value < 0:
+            return False
+        symbols.append(value & 31)
+        groups.append(value >> 5)
+        if len(groups) == 3:
+            symbols.append(groups[0] * 9 + groups[1] * 3 + groups[2])
+            groups = []
+    if groups:
+        symbols.append(groups[0] if len(groups) == 1 else groups[0] * 3 + groups[1])
+    for c in text[-8:]:
+        value = CHECKSUM_CHARSET.find(c)
+        if value < 0:
+            return False
+        symbols.append(value)
+    chk = 1
+    for value in symbols:
+        top = chk >> 35
+        chk = (chk & 0x7ffffffff) << 5 ^ value
+        for i, g in enumerate(GENERATOR):
+            if (top >> i) & 1:
+                chk ^= g
+    return chk == 1
+
+
 def descriptors(receive, change):
-    """Commit to two already validated, public, checksummed descriptor strings."""
+    """Commit to two public descriptor strings. Applies the byte rules only: the pair
+    differs, 1 to 65535 bytes each, bytes 0x21..0x7e, no '?' and a valid BIP 380
+    checksum. Nothing is parsed. Private keys, supported script types and disjoint
+    receive and change scripts are the signer's checks."""
     if receive == change:
         raise ValueError("same descriptor")
     pair = bytearray()
@@ -28,6 +68,8 @@
         b = text.encode("ascii")
         if not 1 <= len(b) <= 65535 or any(c < 33 or c > 126 for c in b):
             raise ValueError("descriptor framing")
+        if "?" in text or not checksum_ok(text):
+            raise ValueError("descriptor checksum or annotation")
         pair.extend(len(b).to_bytes(2, "big"))
         pair.extend(b)
     return tagged("WalletEpoch/Descriptors", pair)
@@ -37,6 +79,10 @@
     if type(x) is not int or not low <= x <= high:
         raise ValueError("integer range")
     return x
+
+
+class Exhausted(ValueError):
+    """A recovery cut equal to N. The caller durably retires stateful use of the key."""
 
 
 @dataclass(frozen=True)
@@ -103,7 +149,9 @@
         return min(self.last + 1, self.initial + self.rate * periods)
 
     def reserve(self, height, next_index, count=1):
-        """Compute [first, successor). Persist successor BEFORE signing."""
+        """Compute [first, successor). BEFORE signing persist, in this order, the
+        protected recovery bound for this key (a height whose ceiling is at least
+        successor, such as height) when recovery is 1, then successor."""
         unsigned(next_index, 0, self.last + 1)
         unsigned(count, 1, self.last + 1)
         successor = next_index + count
@@ -111,16 +159,18 @@
             raise ValueError("insufficient signing slots")
         return next_index, successor
 
-    def recover(self, upper_height, *, exclusive, scheme_permits, device_lost):
-        """Assumes an independently verified upper bound on ALL old admissions."""
+    def recover(self, upper_height, *, exclusive, scheme_permits, same_record, device_lost):
+        """Assumes an independently verified upper bound on ALL old admissions of
+        this key. same_record: the protected store that holds the bound names this
+        record's identifier as the only record the key was ever admitted under."""
         if device_lost is not False:
             raise ValueError("new seed required")
         if (self.recovery != 1 or exclusive is not True or scheme_permits is not True
-                or upper_height is None):
+                or same_record is not True or upper_height is None):
             raise ValueError("no stateful recovery")
         floor = self.ceiling(upper_height)
         if floor > self.last:
-            raise ValueError("exhausted")
+            raise Exhausted("exhausted")
         return floor
 
     def debit(self, inputs, verified_change):
````

### C.2 `bip-XXXX/test_epoch.py`

````diff
--- a/bip-XXXX/test_epoch.py
+++ b/bip-XXXX/test_epoch.py
@@ -4,14 +4,19 @@
 from pathlib import Path
 import unittest
 
-from epoch import Epoch, MAX_SATS, U32, U64, descriptors
+from epoch import Epoch, Exhausted, MAX_SATS, U32, U64, checksum_ok, descriptors
 
 VECTORS = json.loads(Path(__file__).with_name("vectors.json").read_text())
 GOOD = VECTORS["valid"]
-A, B, LARGE = [Epoch.decode(bytes.fromhex(v["wire"])) for v in GOOD]
+RECORDS = [Epoch.decode(bytes.fromhex(v["wire"])) for v in GOOD]
+A, B, LARGE = RECORDS[:3]
+RULE_ERROR = {"length": "record length", "check": "checksum",
+              "magic": "unsupported version or reserved byte",
+              "version": "unsupported version or reserved byte",
+              "reserved": "unsupported version or reserved byte"}
 H = 904_320
 NEXT = H + 144
-BOUNDS = dict(exclusive=True, scheme_permits=True, device_lost=False)
+BOUNDS = dict(exclusive=True, scheme_permits=True, same_record=True, device_lost=False)
 
 
 class Wire(unittest.TestCase):
@@ -28,9 +33,34 @@
             x.match(x.genesis, v["receive"], v["change"], bytes.fromhex(v["id"]))
 
     def test_rejections(self):
+        # Only the two length cases may differ from 112 bytes. Every other wire
+        # must reach the rule it names and be refused for that reason.
         for v in VECTORS["invalid"]:
-            with self.subTest(v["reason"]), self.assertRaises(ValueError):
+            if v["rule"] != "length":
+                self.assertEqual(len(bytes.fromhex(v["wire"])), 112, v["reason"])
+            error = RULE_ERROR.get(v["rule"], "integer range")
+            with self.subTest(v["reason"]), self.assertRaisesRegex(ValueError, error):
                 Epoch.decode(bytes.fromhex(v["wire"]))
+
+    def test_descriptor_rules(self):
+        # The byte rules of the "Interchange format" section for the two strings.
+        self.assertTrue(checksum_ok("raw(deadbeef)#89f8spxm"))  # BIP 380 test vector
+        self.assertFalse(checksum_ok("raw(deadbeef)#89F8SPXM"))
+        r, c = GOOD[0]["receive"], GOOD[0]["change"]
+        self.assertNotEqual(descriptors(c, r), descriptors(r, c))  # order matters
+        for v in VECTORS["descriptor_pairs"]:
+            receive = v["receive"] if "receive" in v else v["receive_repeat"][0] * v["receive_repeat"][1]
+            with self.subTest(v["comment"]):
+                if v["codec"] == "accept":
+                    policy = descriptors(receive, v["change"])
+                    if "policy" in v:
+                        self.assertEqual(policy.hex(), v["policy"])
+                else:
+                    with self.assertRaises(ValueError):
+                        descriptors(receive, v["change"])
+        for pair in [(r, c + " "), (r, c + "\t"), (r + "\x7f", c), (r, "")]:
+            with self.assertRaises(ValueError):
+                descriptors(*pair)
 
     def test_full_binding(self):
         r, c = GOOD[0]["receive"], GOOD[0]["change"]
@@ -52,7 +82,7 @@
 class Signing(unittest.TestCase):
     def test_boundaries(self):
         for case, height, result in VECTORS["ceilings"]:
-            record = [A, B, LARGE][case]
+            record = RECORDS[case]
             self.assertEqual(record.ceiling(height), int(result))
 
     def test_psbt_abort_and_retry(self):
@@ -116,6 +146,31 @@
         self.assertEqual(A.reserve(H, unsafe), old)
         self.assertGreater(A.recover(H, **BOUNDS), old[0])
 
+    def test_stale_cursor_restore(self):
+        # A restored backup supplies an old cursor. The pure transition hands
+        # out the SAME range again. Only a durable, rollback-proof cursor
+        # outside this function prevents that.
+        self.assertEqual(A.reserve(H, 31, 2), A.reserve(H, 31, 2))
+
+    def test_other_record(self):
+        # The key served record A up to cursor 34. Another record for the same
+        # key starts later. Its ceiling at an honest bound is below used indices,
+        # so a cut is refused unless the protected store names this record.
+        other = replace(A, epoch=A.epoch + 1, start=904_400)
+        self.assertLess(other.ceiling(904_400), 34)
+        with self.assertRaises(ValueError):
+            other.recover(904_400, **{**BOUNDS, "same_record": False})
+
+    def test_exhausted_is_distinct(self):
+        # A cut that lands on N is reported apart from a refused recovery, so a
+        # caller can durably retire the key.
+        full = replace(A, last=3)
+        with self.assertRaises(Exhausted):
+            full.recover(H, **BOUNDS)
+        with self.assertRaises(ValueError) as refused:
+            full.recover(H, **{**BOUNDS, "exclusive": False})
+        self.assertNotIsInstance(refused.exception, Exhausted)
+
     def test_small_domains(self):
         for size in range(1, 10):
             for r in range(1, size + 1):
````

### C.3 `bip-XXXX/vectors.json` (the complete new file)

````json
{
  "note": "Independent codec cases only. The regtest public keys are well known. Never fund them. Fields.last and ceiling results are decimal strings for exact uint64 handling. Every invalid wire except the two length cases is exactly 112 bytes, differs from the first valid record in one field, and carries recomputed check bytes unless the check is under test. Each invalid entry names the single rule it violates. Each descriptor pair names the rule it violates and what the byte rules of the codec decide; a pair with a private key passes the byte rules and is rejected by a signer's descriptor parser.",
  "valid": [
    {
      "genesis": "0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206",
      "receive": "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak",
      "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
      "fields": {
        "epoch": 7,
        "start": 900000,
        "period": 144,
        "initial": 4,
        "rate": 1,
        "last": "65535",
        "max_debit": 250000,
        "depth": 6,
        "recovery": 1
      },
      "policy": "a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d66170",
      "id": "5b9e5ddb639dc831511997f677961a57a1c55965f2d7eda1773b58dec744b0ba",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d090000601005b9e5ddb"
    },
    {
      "genesis": "0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206",
      "receive": "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak",
      "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
      "fields": {
        "epoch": 0,
        "start": 900000,
        "period": 10,
        "initial": 2,
        "rate": 3,
        "last": "7",
        "max_debit": 0,
        "depth": 6,
        "recovery": 0
      },
      "policy": "a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d66170",
      "id": "73788adec426532863da889182e1741090ef488d2dcb3e6383926e138ea1bd34",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000000000dbba00000000a0000000200000003000000000000000700000000000000000006000073788ade"
    },
    {
      "genesis": "0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206",
      "receive": "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak",
      "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
      "fields": {
        "epoch": 7,
        "start": 0,
        "period": 1,
        "initial": 4294967295,
        "rate": 4294967295,
        "last": "18446744073709551615",
        "max_debit": 250000,
        "depth": 6,
        "recovery": 0
      },
      "policy": "a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d66170",
      "id": "7ae5c0c34825ea16c38d720b7e5ffe144a52b7ac4588bdd109bc8293aaa0ae39",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d66170000000070000000000000001ffffffffffffffffffffffffffffffff000000000003d090000600007ae5c0c3"
    },
    {
      "comment": "debit limit exactly 2100000000000000",
      "genesis": "0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206",
      "receive": "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak",
      "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
      "fields": {
        "epoch": 7,
        "start": 900000,
        "period": 144,
        "initial": 4,
        "rate": 1,
        "last": "65535",
        "max_debit": 2100000000000000,
        "depth": 6,
        "recovery": 1
      },
      "policy": "a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d66170",
      "id": "f0dfd3365392d48aadff84241783a40bd19c7378865b544130691520d98b6d39",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000775f05a07400000060100f0dfd336"
    },
    {
      "comment": "initial = rate = N = 4",
      "genesis": "0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206",
      "receive": "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak",
      "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
      "fields": {
        "epoch": 7,
        "start": 900000,
        "period": 144,
        "initial": 4,
        "rate": 4,
        "last": "3",
        "max_debit": 250000,
        "depth": 6,
        "recovery": 1
      },
      "policy": "a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d66170",
      "id": "c05523daca7f0cfd00acd6f00f507106d0a1c53ef225dbd51296d21479a1ba6d",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba00000009000000004000000040000000000000003000000000003d09000060100c05523da"
    },
    {
      "comment": "N = 1",
      "genesis": "0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206",
      "receive": "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak",
      "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
      "fields": {
        "epoch": 0,
        "start": 900000,
        "period": 1,
        "initial": 1,
        "rate": 1,
        "last": "0",
        "max_debit": 0,
        "depth": 1,
        "recovery": 0
      },
      "policy": "a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d66170",
      "id": "d94be4e2d4491ea022509db17a2929ee6eca16565400909cd952ff2a2cedb102",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000000000dbba00000000100000001000000010000000000000000000000000000000000010000d94be4e2"
    },
    {
      "comment": "every field at its maximum",
      "genesis": "0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206",
      "receive": "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak",
      "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
      "fields": {
        "epoch": 4294967295,
        "start": 4294967295,
        "period": 4294967295,
        "initial": 4294967295,
        "rate": 4294967295,
        "last": "18446744073709551615",
        "max_debit": 2100000000000000,
        "depth": 65535,
        "recovery": 1
      },
      "policy": "a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d66170",
      "id": "ffdb18b48c083c5fb10a3f47c1c39221c26ac7ad6909d16359a056534239e093",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d66170ffffffffffffffffffffffffffffffffffffffffffffffffffffffff000775f05a074000ffff0100ffdb18b4"
    }
  ],
  "ceilings": [
    [
      0,
      899999,
      "0"
    ],
    [
      0,
      900000,
      "4"
    ],
    [
      0,
      900143,
      "4"
    ],
    [
      0,
      900144,
      "5"
    ],
    [
      0,
      904319,
      "33"
    ],
    [
      0,
      904320,
      "34"
    ],
    [
      0,
      904463,
      "34"
    ],
    [
      0,
      904464,
      "35"
    ],
    [
      1,
      900019,
      "5"
    ],
    [
      1,
      900020,
      "8"
    ],
    [
      1,
      900030,
      "8"
    ],
    [
      2,
      4294967295,
      "18446744069414584320"
    ],
    [
      0,
      0,
      "0"
    ],
    [
      0,
      4294967295,
      "65536"
    ],
    [
      2,
      0,
      "4294967295"
    ],
    [
      2,
      1,
      "8589934590"
    ],
    [
      3,
      900720,
      "9"
    ],
    [
      4,
      899999,
      "0"
    ],
    [
      4,
      900000,
      "4"
    ],
    [
      4,
      900144,
      "4"
    ],
    [
      5,
      899999,
      "0"
    ],
    [
      5,
      900000,
      "1"
    ],
    [
      5,
      4294967295,
      "1"
    ],
    [
      6,
      4294967294,
      "0"
    ],
    [
      6,
      4294967295,
      "4294967295"
    ]
  ],
  "invalid": [
    {
      "reason": "truncated to 111 bytes",
      "rule": "length",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d090000601005b9e5d"
    },
    {
      "reason": "one trailing byte, 113 bytes",
      "rule": "length",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d090000601005b9e5ddb00"
    },
    {
      "reason": "wrong magic XSE",
      "rule": "magic",
      "wire": "585345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d090000601003bf218ed"
    },
    {
      "reason": "version 0",
      "rule": "version",
      "wire": "575345000f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d09000060100e5ce1d3b"
    },
    {
      "reason": "version 2",
      "rule": "version",
      "wire": "575345020f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d090000601000d12c09b"
    },
    {
      "reason": "reserved byte 1",
      "rule": "reserved",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d090000601017dfae642"
    },
    {
      "reason": "recovery mode 2",
      "rule": "recovery",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d09000060200f41674ab"
    },
    {
      "reason": "recovery mode 255",
      "rule": "recovery",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d0900006ff00f573cd2d"
    },
    {
      "reason": "zero depth",
      "rule": "depth",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d09000000100199f718c"
    },
    {
      "reason": "zero period",
      "rule": "period",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000000000000400000001000000000000ffff000000000003d0900006010061ba22c1"
    },
    {
      "reason": "zero initial",
      "rule": "initial",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000000000001000000000000ffff000000000003d09000060100c996f6d4"
    },
    {
      "reason": "zero rate",
      "rule": "rate",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000000000000000000ffff000000000003d09000060100d9327d71"
    },
    {
      "reason": "initial 4 exceeds N = 3 (last = 2)",
      "rule": "initial",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba00000009000000004000000010000000000000002000000000003d0900006010036b04e37"
    },
    {
      "reason": "rate 65537 exceeds N = 65536",
      "rule": "rate",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400010001000000000000ffff000000000003d090000601002a3fe3f8"
    },
    {
      "reason": "debit limit 2100000000000001",
      "rule": "max_debit",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000775f05a074001000601004360c240"
    },
    {
      "reason": "debit limit 2^64-1",
      "rule": "max_debit",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffffffffffffffffffff00060100842b5510"
    },
    {
      "reason": "stale check: epoch 7 -> 9, check bytes not recomputed",
      "rule": "check",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000009000dbba0000000900000000400000001000000000000ffff000000000003d090000601005b9e5ddb"
    },
    {
      "reason": "check bytes with the lowest bit flipped",
      "rule": "check",
      "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d090000601005b9e5dda"
    }
  ],
  "descriptor_pairs": [
    {
      "comment": "valid pair longer than 255 bytes each (376 and 376)",
      "rule": "none",
      "receive": "wsh(sortedmulti(2,xpub661MyMwAqRbcFtXgS5sYJABqqG9YLmC4Q1Rdap9gSE8NqtwybGhePY2gZ29ESFjqJoCu1Rupje8YtGqsefD265TMg7usUDFdp6W1EGMcet8/0/*,xpub68Gmy5EdvgibQVfPdqkBBCHxA5htiqg55crXYuXoQRKfDBFA1WEjWgP6LHhwBZeNK1VTsfTFUHCdrfp1bgwQ9xv5ski8PX9rL2dZXvgGDnw/0/*,xpub6ASuArnXKPbfEwhqN6e3mwBcDTgzisQN1wXN9BJcM47sSikHjJf3UFHKkNAWbWMiGj7Wf5uMash7SyYq527Hqck2AxYysAA7xmALppuCkwQ/0/*))#mwez7kx8",
      "change": "wsh(sortedmulti(2,xpub661MyMwAqRbcFtXgS5sYJABqqG9YLmC4Q1Rdap9gSE8NqtwybGhePY2gZ29ESFjqJoCu1Rupje8YtGqsefD265TMg7usUDFdp6W1EGMcet8/1/*,xpub68Gmy5EdvgibQVfPdqkBBCHxA5htiqg55crXYuXoQRKfDBFA1WEjWgP6LHhwBZeNK1VTsfTFUHCdrfp1bgwQ9xv5ski8PX9rL2dZXvgGDnw/1/*,xpub6ASuArnXKPbfEwhqN6e3mwBcDTgzisQN1wXN9BJcM47sSikHjJf3UFHKkNAWbWMiGj7Wf5uMash7SyYq527Hqck2AxYysAA7xmALppuCkwQ/1/*))#rwk692sc",
      "policy": "5d4276dd4841c727f64d86b7787e66c81356edab0a61597d2981fde8fecb7fd4",
      "codec": "accept"
    },
    {
      "comment": "empty receive",
      "rule": "length 1..65535",
      "receive": "",
      "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
      "codec": "reject"
    },
    {
      "comment": "receive of 65536 bytes",
      "rule": "length 1..65535",
      "receive_repeat": [
        "a",
        65536
      ],
      "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
      "codec": "reject"
    },
    {
      "comment": "receive of 65535 bytes, no checksum",
      "rule": "valid checksum",
      "receive_repeat": [
        "a",
        65535
      ],
      "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
      "codec": "reject"
    },
    {
      "comment": "space in receive",
      "rule": "bytes 0x21..0x7e",
      "receive": "wsh(multi(1,0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798, 02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5))",
      "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
      "codec": "reject"
    },
    {
      "comment": "space in receive, checksum valid",
      "rule": "bytes 0x21..0x7e",
      "receive": "wsh(multi(1,0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798, 02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5))#d2y2qq6l",
      "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
      "codec": "reject"
    },
    {
      "comment": "byte 0x7f in receive",
      "rule": "bytes 0x21..0x7e",
      "receive": "wpkh(\u007f279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak",
      "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
      "codec": "reject"
    },
    {
      "comment": "non-ASCII in receive",
      "rule": "bytes 0x21..0x7e",
      "receive": "wpkh(\u00e9279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak",
      "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
      "codec": "reject"
    },
    {
      "comment": "identical pair",
      "rule": "receive and change differ",
      "receive": "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak",
      "change": "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak",
      "codec": "reject"
    },
    {
      "comment": "receive without checksum",
      "rule": "valid checksum",
      "receive": "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)",
      "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
      "codec": "reject"
    },
    {
      "comment": "receive with a wrong checksum",
      "rule": "valid checksum",
      "receive": "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gaq",
      "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
      "codec": "reject"
    },
    {
      "comment": "receive with a BIP 393 annotation, checksum valid",
      "rule": "no annotations",
      "receive": "wpkh(0260b2003c386519fc9eadf2b5cf124dd8eea4c4e68d5e154050a9346ea98ce600)?bh=150000#8kehtsrj",
      "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
      "codec": "reject"
    },
    {
      "comment": "receive with an extended private key, checksum valid",
      "rule": "no private keys",
      "receive": "wpkh(xprv9s21ZrQH143K3QTDL4LXw2F7HEK3wJUD2nW2nRk4stbPy6cq3jPPqjiChkVvvNKmPGJxWUtg6LnF5kejMRNNU3TGtRBeJgk33yuGBxrMPHi/0/*)#9amsg4f8",
      "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99",
      "codec": "accept"
    }
  ]
}
````

### C.4 sha256 of the files of the patched tree (all replacement texts applied, forks at their recommended option)

```
cf2cd79e53dfb3bdc1da9c871c9379c7acfae14bfd8a185789d238ac5071d963  bip-XXXX.md
5a006d206383091acaeb18ccf0c4ff7ca137908793639c8fa65a30ec3df39cec  README.md
637bac52ca215cff1a0f305dd19f796a726c425ed56945949e3d5112b38c6a7e  DISCUSSION.md
c4ce50265b4bc8c2df48befeec0ad36b9d99a87d98fd8c1b7bd540ea99610ac5  bip-XXXX/epoch.py
106360f37b5d653da7f41d294b61f6a4881a6117b2ec072dc12e7fe239ea7e2a  bip-XXXX/test_epoch.py
90ab38723a21e83170c80ae254550974cec6fd599d79c18167e708ca2287e678  bip-XXXX/vectors.json
```

## Appendix D. What was run, and how to repeat it

All commands were run in a fresh clone at 5af0ff3d1d4f (the files there have sha256 prefixes `bip-XXXX.md` 8efa532c, `epoch.py` de8735a7, `test_epoch.py` c4ddae76, `vectors.json` 72a343cd, `Epoch.lean` b9645e67, `README.md` de150585, `DISCUSSION.md` f83fbfac). The clone is unmodified. Scripts written by this pass are under `_refute/` in the reviewer's copy; lens scripts were run from the lens directories with their output sent to `_refute/out/`. Python was run with `-I -B`. Nothing was posted or pushed.

**Baseline.** `python3 -B bip-XXXX/test_epoch.py -v`: `Ran 14 tests ... OK`. README Lean commands with Lean 4.36.0: three lines `depends on axioms: [propext, Quot.sound]`, `replaying Epoch`, exit 0.

**Lens scripts re-run, output compared with the saved lens output (all identical).** l3: `a1_schedule_substitution.py`, `a2_height_input.py`, `a3_mixed_inputs.py`, `a5_record_selection.py`, `a7_debit_and_slots.py`; `a1_fix_check.py 200000` (same counts). l1: `t1_successor.py`, `t2_truncate.py`, `t3_keytable.py`; `Appendix.lean` and `Check1.lean` build. l2: `exp2_perkey.py`, `exp5_gates.py` identical; `exp4_stateless_outside_allowance.py` re-run with the pinned SHRINCS reference code gives the same three stateless signatures and cursor. l4: `lab1.py`, `lab2.py`, `lab5.py`, `lab7.py` re-run on this pass's own offline regtest nodes (Bitcoin Core 31.1; the nodes were stopped afterwards) with the results quoted in S4, S8 and S11.

**Own checks.**

| Script (under `_refute/`) | What it does | Result |
|---|---|---|
| `m14_vectors.py` | Decoder written from line 74 that reports every rule a wire violates | committed list: 12 of 12 rejected by length alone, 10 rules without a vector; proposed list: 18 of 18 violate exactly one rule, no rule without a vector |
| `m14_mutant.py` | Runs the suite against a decoder that checks only the length | committed suite: `Ran 14 tests ... OK`; l6's list: 12 failures; l5's list and test: 16 failures |
| `mutants_fixed.py` | 21 single-rule mutants of `epoch.py`, each run against the unmodified suite | tree at 5af0ff3 (`--skip-missing`): 17 apply, 12 pass; patched tree: 21 apply, 0 pass |
| `m10_twin.py` | Decodes l3's twin record and runs `match()` | same check bytes, `registration mismatch` |
| `m15_desc.py` | Own BIP 380 checksum; what the reference `descriptors()` accepts | seven malformed or forbidden strings accepted |
| `quotes.py` | Looks up every quoted fragment in the fetched source texts | 64 fragments present (three needed a manual search because of markup) |
| `build_fixed.py` | Builds the patched `epoch.py`, `test_epoch.py`, `vectors.json`; every replacement must match exactly once | `Ran 18 tests ... OK` |
| `draft_fix_apply.py` | Applies the texts of Appendices A and B; every old text must occur exactly once at its line | 76 texts applied (236 to 285 lines), 62 without the fork texts; 9 texts for README and DISCUSSION |
| `verify_fixed.py` | Checks on the patched tree | 16 invalid wires of 112 bytes, each differing from the first valid record in one field; three tables with consistent columns |
| `lean_nits.py` | Builds the variants of N1 and N2 | N2 builds; N1 builds only with line 69 changed as well |
| `fork_alternatives_check.py` | Applies the alternative option of each fork to the patched draft as the report describes it | every anchor found exactly once |

**Mutation gate, tree at 5af0ff3** (`python3 -I -B _refute/mutants_fixed.py <copy>/bip-XXXX <dir> --skip-missing`):

```
none (unmodified)                          passes  [Ran 14 tests in 0.001s | OK]
decode: length is the only check           passes  [Ran 14 tests in 0.001s | OK]
decode: magic and version not checked      passes  [Ran 14 tests in 0.001s | OK]
decode: reserved byte not checked          passes  [Ran 14 tests in 0.001s | OK]
decode: check bytes not compared           passes  [Ran 14 tests in 0.001s | OK]
recovery mode 2..255 accepted              passes  [Ran 14 tests in 0.001s | OK]
zero period accepted                       passes  [Ran 14 tests in 0.001s | OK]
zero depth accepted                        passes  [Ran 14 tests in 0.001s | OK]
debit limit not checked                    KILLED by test_reject_unencodable  [Ran 14 tests in 0.002s | FAILED (
debit limit off by one                     passes  [Ran 14 tests in 0.001s | OK]
zero initial or rate accepted              passes  [Ran 14 tests in 0.001s | OK]
initial or rate above N accepted           passes  [Ran 14 tests in 0.001s | OK]
descriptors: identical pair accepted       passes  [Ran 14 tests in 0.001s | OK]
descriptors: space accepted                passes  [Ran 14 tests in 0.001s | OK]
descriptors: checksum not verified         not applicable to this tree
descriptors: annotation delimiter accepted not applicable to this tree
descriptors: order ignored                 KILLED by test_full_binding  [Ran 14 tests in 0.002s | FAILED (failur
recover: same_record not required          not applicable to this tree
recover: exclusive not required            KILLED by test_decline  [Ran 14 tests in 0.002s | FAILED (failures=1)
ceiling: no saturation at N                KILLED by test_boundaries, test_final_slot, test_small_domains  [Ran
recover: exhausted cut raised as a plain ValueError not applicable to this tree
debit: cap exclusive                       KILLED by test_debit_includes_fee  [Ran 14 tests in 0.002s | FAILED (
mutants: 21, surviving: 12
```

**Mutation gate, patched tree** (`python3 -I -B _refute/mutants_fixed.py _refute/fixed/bip-XXXX <dir>`):

```
none (unmodified)                          passes  [Ran 18 tests in 0.005s | OK]
decode: length is the only check           KILLED by test_rejections  [Ran 18 tests in 0.007s | FAILED (failures
decode: magic and version not checked      KILLED by test_rejections  [Ran 18 tests in 0.006s | FAILED (failures
decode: reserved byte not checked          KILLED by test_rejections  [Ran 18 tests in 0.005s | FAILED (failures
decode: check bytes not compared           KILLED by test_rejections  [Ran 18 tests in 0.005s | FAILED (failures
recovery mode 2..255 accepted              KILLED by test_rejections  [Ran 18 tests in 0.005s | FAILED (failures
zero period accepted                       KILLED by test_rejections  [Ran 18 tests in 0.005s | FAILED (failures
zero depth accepted                        KILLED by test_rejections  [Ran 18 tests in 0.005s | FAILED (failures
debit limit not checked                    KILLED by test_reject_unencodable, test_rejections  [Ran 18 tests in
debit limit off by one                     KILLED by test_rejections  [Ran 18 tests in 0.005s | FAILED (failures
zero initial or rate accepted              KILLED by test_rejections  [Ran 18 tests in 0.005s | FAILED (failures
initial or rate above N accepted           KILLED by test_rejections  [Ran 18 tests in 0.005s | FAILED (failures
descriptors: identical pair accepted       KILLED by test_descriptor_rules  [Ran 18 tests in 0.005s | FAILED (fa
descriptors: space accepted                KILLED by test_descriptor_rules  [Ran 18 tests in 0.005s | FAILED (fa
descriptors: checksum not verified         KILLED by test_descriptor_rules  [Ran 18 tests in 0.004s | FAILED (fa
descriptors: annotation delimiter accepted KILLED by test_descriptor_rules  [Ran 18 tests in 0.005s | FAILED (fa
descriptors: order ignored                 KILLED by test_descriptor_rules, test_full_binding  [Ran 18 tests in
recover: same_record not required          KILLED by test_decline, test_other_record  [Ran 18 tests in 0.005s |
recover: exclusive not required            KILLED by test_decline, test_exhausted_is_distinct  [Ran 18 tests in
ceiling: no saturation at N                KILLED by test_boundaries, test_final_slot, test_small_domains  [Ran
recover: exhausted cut raised as a plain ValueError KILLED by test_exhausted_is_distinct  [Ran 18 tests in 0.005
debit: cap exclusive                       KILLED by test_debit_includes_fee  [Ran 18 tests in 0.005s | FAILED (
mutants: 21, surviving: 0
```

**Checks on the patched draft.** Capitalised keywords outside line 31: 51 before (MUST 35, MUST NOT 7, MAY 5, SHOULD 4), 121 after (MUST 79, MUST NOT 27, MAY 8, SHOULD 7). None of the phrases "truncated to the height range", "non-clonable", "An unsupported range", "reject activation", "outside this payment profile" and "the affected key" remains. All 22 distinct external links of the patched draft answer HTTP 200. `typos` 1.53.0 with the configuration of the BIPs repository exits 0 on the patched `bip-XXXX.md`, `README.md` and `DISCUSSION.md`, and 2 on the draft at 5af0ff3. The two command blocks of the patched `README.md` were run as printed from the root of the patched tree: `Ran 18 tests ... OK`; the Lean line prints the three axiom lines and `replaying Epoch` and exits 0.

**External facts checked at the source.** BIP 380 checksum algorithm and its eight checksum test vectors (the new `checksum_ok` agrees with all eight). BIP 393 is a Draft and uses `?` as its delimiter; no code span of BIPs 379 to 390 contains `?`. BIP 325 line 87 (one genesis block for all signets). BIP 341 lines 108-109 (`sha_amounts`, `sha_scriptpubkeys`). BIP 143 (a version 0 signature commits to the amount of its own input only). BIP 113 and BIP 68 with Bitcoin Core v30.0 `src/consensus/tx_verify.cpp` lines 17-104 and `src/validation.cpp` lines 148-168 (lock arithmetic of R27; the time-based relative lock counts from "the median time past of the block prior"). `src/pow.cpp` lines 57-60 and 81 (adjustment clamp and target limit). `src/kernel/chainparams.cpp` line 140 (mainnet genesis hash). RFC 8174 lines 143-147. McGrew et al., section 5 "A State Reservation Strategy" (ePrint 2016/357). draft-ietf-pquip-hbs-state-04 sections 5.8 "Time-based State Management" and 5.9 "Interval-based Approaches". SHRINCS at 7bfbd444 (lines 2988, 2998) and at 8a7141a3, where it is numbered BIP 363 (lines 3011, 3022; the words "skip" and "jump" do not occur). `bitcoin/bips` master has no `bip-0363.md` yet.

**Not re-checked.** l4's statements about Lightning's `chain_hash` byte order (N15) and about vendor documentation; l2's reading of NIST SP 800-208; the withdrawal notice for the Bitcoin Core 30.0 binaries (the release directory does answer 404). None of these carries a surviving Important.

This pass is not a re-review of a fix commit, so no finding here comes from one.

SECRET none

C 0 / I 15 / M 36 / N 22
