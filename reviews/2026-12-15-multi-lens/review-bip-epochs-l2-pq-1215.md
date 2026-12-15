**⚠ 0 Critical, 4 Important (l2-1 to l2-4). The claim made for the draft is not supported as stated.**

# review-bip-epochs-1215, lens l2: post-quantum scheme fit and the claim (round 1)
Model: Fable 5.2 (claude-fable-5-2), max effort. Lens l2 only.

Target: github.com/bg002h/bitcoin-wallet-epochs at 5af0ff3d1d4fb6b00b9a3cfcbd5ed3d479da5bf0 (local copy
<local>/l2, read-only). Line numbers are `bip-XXXX.md` at that commit unless a file is named.

## Summary

The lens question: do the slot and cursor model, durable reservation and mode 1 (skipping unused indices up to C(U)) match how real
stateful and few-time hash-based schemes work, are they safe for those schemes, and is the claim made for the draft supported?

- **Slot and cursor.** They fit XMSS, LMS and both SHRINCS tree shapes. They do not fit HSS as specified (one counter per level, lower
  keys generated fresh) or few-time components, whose state is a count and not an index (l2-7, l2-8).
- **Durable reservation.** It matches or is stricter than RFC 8391, RFC 8554, SP 800-208, the IETF state and backup management draft and
  SHRINCS. No defect found.
- **Mode 1.** For the keys that sign messages, the cut is sound in every index-based scheme examined when the bound is true (E6). No
  scheme specification permits it. The SHRINCS specification forbids it at the pinned commit and in its successor, which is now numbered
  BIP 363, although its companion state guide accepts a similar jump when redundant stores disagree (l2-1). In an unbalanced tree each
  skipped index costs 16 or 17 bytes on every later signature of that key (E1, l2-5).
- **SHRINCS reading.** Line 214 states the SHRINCS state rules exactly.
- **Prior art.** Reserve-ahead is McGrew et al. (2016). Index windows tied to a clock, with recovery by waiting for the next window,
  are in the IETF draft since February 2024. New here: block height as the clock with a correct rule for reorganizations, unused credit
  that carries over, and one protected bound for many keys.
- **The claim.** Not supported as stated. The draft does not make signing state recoverable from a backup. Its answer to a lost signer is
  a new seed and a sweep, which costs more than what the cited scheme and its authors' follow-up proposals provide. Mode 1 is its one
  distinctive contribution; it serves one narrow event (the same signer loses its cursor and keeps its protected bound) and no scheme
  allows it today. The reasoning is under "Verdict on the claim".

Findings: 0 Critical, 4 Important, 6 Minor, 4 Nit. The Importants are l2-1 (the mode 1 gate cannot be decided), l2-2 (the allowance is
per key), l2-3 (a stateless path is outside the allowance) and l2-4 (no rule for state lost without key exposure).

Sections: Sources (S1 to S8), Executed evidence (E1 to E6), Findings, Per-scheme answers, Prior art, What holds, Verdict on the claim,
Outside my lens.

## Sources fetched (primary texts; raw files under <local>/l2/_src)

### S1. SHRINCS, the commit the draft pins (line 214)
- URL: https://github.com/SHRINCS/bips/blob/7bfbd444c4dd8b3899413509b4c0fec5a5c3a1de/bip-XXXX.md (raw fetched with curl; sha256
  79c808ad...3615; 3447 lines; preamble `Version: 0.2.0`; commit dated 2026-12-10). Line numbers below are of that file.
- State rules, section "On Managing State" (lines 2974-3000), quoted:
  - 2980-2981: "This counter tracks the number of signatures previously issued by the keypair. It increments once for every stateful FXMSS
    signature created, and _must never decrement._"
  - 2988: "State counters must not be backed up and restored by any mechanism."
  - 2990: "State counters must not be exported and imported into other software."
  - 2991: "Implementations must not allow concurrent signing."
  - 2992: "...signers must increment the state counter in persistent storage _before_ returning an FXMSS signature to the caller."
  - 2993: "...signers must record exhaustion in persistent storage _before_ signing with that counter."
  - 2995: "Implementations MUST ensure that a state counter is not modified, accidentally or maliciously, other than by the updates specified
    in this section."
  - 2998: "If correct state is not available for any reason, such as when restoring from a static backup, then a SHRINCS implementation MUST
    refuse to sign with the stateful path, and utilize only the stateless signing path."
- The text contains no reserve-ahead, skip or jump-forward provision (grep for skip|jump|reserv|advance|gap|ahead: no state-related hit).
- Tree shapes (lines 2196-2275): UXMSS (unbalanced, budget depth+1, at most 256) and BXMSS (balanced, 2^depth). Line 2239: UXMSS
  "subsequent signatures will grow larger at a rate of 16 or 17 bytes per signature issued". Sizes (lines 86-88): stateful 548-4619 bytes,
  stateless 5777 bytes, public key 48 bytes.
- Stateful signing is deterministic (shrincs_sign, lines 3139-3237: `R = PRF_msg_sf(sk_prf, pk_seed, leaf_height, leaf_index, bound_message)`;
  line 3155 "The stateful path ignores this argument [opt_rand]"); the leaf position (height and index) is encoded in every stateful
  signature.
- Companion guide `bip-XXXX/docs/state.md` at the same commit (199 lines; line numbers of that file): deployment model "one UXMSS SHRINCS
  key per address ... potentially thousands or millions of used SHRINCS keys whose state must be tracked" (line 51); "most counters
  staying between 0 and 2" (line 190); "an artificial limit of 4 stateful signatures per keypair ... 2 bits of state per key" (line 186);
  redundancy rule "she must use the highest of the n counters, or else use the stateless signing path" (line 154); an adversary who
  increments a remote counter can "in the case of UXMSS, force the signer to create a larger-than-expected stateful signature" (line 168).

### S2. SHRINCS successor text (same repository, branch `shrincs-bip`, tip 8a7141a37562aecf460ffef9d3bd8fdcc7371a3b, 2026-12-15)
- Seven commits after the pin, all dated 2026-12-15. The proposal is now numbered: preamble `BIP: 363`, `Assigned: 2026-12-15`; the file
  is `bip-0363.md`. The preamble still says `Version: 0.2.0` and the changelog is unchanged, so "SHRINCS 0.2.0" now names two different
  texts; only the commit hash disambiguates.
- Changes that touch this draft (diff of pin against tip):
  - bip-0363.md line 3015: increment "in persistent storage _before_ computing an FXMSS signature" (was "before returning ... to the caller").
  - bip-0363.md line 3020 (new): "If incrementing and persisting the state counter fails for any reason, the signer must abort signing or
    switch to the stateless path."
  - `FXMSS_INDEX_BITS` and `BXMSS_MAX_DEPTH` reduced from 64 to 32 ("breaking: ... to match security proof"); new rationale: "The concrete
    bound for the stateful path in the security analysis weakens as the number of WOTS+C leaves in the FXMSS tree grows." Maximum stateful
    signature 4615 bytes (was 4619).
  - Rules at pin lines 2988, 2995 and 2998 are unchanged at the tip (lines 3011, 3018, 3022).

### S3. RFC 8391 (XMSS, XMSS^MT), https://www.rfc-editor.org/rfc/rfc8391.txt
- Section 1.1: "If a secret key state is used twice, no cryptographic security guarantees remain."
- Section 4.1.9: "Finally, the private key is updated, i.e., idx is incremented. An implementation MUST NOT output the signature before the
  private key is updated." Algorithm 12 sets `setIdx(SK, idx_sig + 1)` before computing the signature and derives the randomizer from
  the index alone (`r = PRF(getSK_PRF(SK), toByte(idx_sig, 32))`), so signing is deterministic per (index, message).
- The text has no reservation, skip or recovery provision. Verification takes `idx_sig` from the signature and accepts any index in range.

### S4. RFC 8554 (LMS, HSS), https://www.rfc-editor.org/rfc/rfc8554.txt
- Section 5.4.1: "Before releasing the signature, the leaf number q in the LMS private key MUST be incremented ... If the LMS private key is
  maintained in nonvolatile memory, then the implementation MUST ensure that the incremented value has been stored before releasing the
  signature."
- Section 4.5, Algorithm 3 step 4: "Set C to a uniformly random n-byte string" (LM-OTS signing is randomized).
- Section 6.2 (HSS): when a lower-level tree is exhausted "a new LMS public and private key pair with a new identifier is generated ... then
  the public key pub[i] is signed with prv[i-1], and sig[i-1] is set to the resulting value."
- Section 9.2 (the section the draft cites, line 231): durable-write advice (O_SYNC, drive caches), a pointer to [STMGMT] (the McGrew et al.
  paper, S6), and "an easy way to minimize the private key synchronization issues is to have the private key for the second-level resident in
  RAM only and never write that value into nonvolatile memory. A new second-level public/private key pair will be generated whenever the
  application (re)starts ... Implementations SHOULD use this approach wherever possible."

### S5. NIST SP 800-208, https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-208.pdf (sha256 9ac6bee3...465f)
- Section 8.1: key generation and signing "shall only be validated for use within hardware cryptographic modules ... FIPS 140-2 or FIPS 140-3
  [19] Level 3 or higher physical security"; "The cryptographic module shall not allow for the export of private keying material."; "the
  cryptographic module shall increment the leaf index of the private key ... and shall store the incremented leaf index value in nonvolatile
  storage before exporting a signature value or accepting another request to sign a message."
- Section 8.1 footnote 9: re-signing the same tree root with an OTS key recreates "the same signature (as long as the randomizer value is
  the same each time). However ... such implementations are vulnerable to fault injection attacks. Implementations compliant with this
  publication must sign the root of each tree only once."
- Section 7: "in the case of stateful HBS schemes, simply copying the private key would create a risk of OTS key reuse"; the two approved
  answers to device failure are several independent keys on separate modules, and a distributed multi-tree key.
- Section 9.1, last paragraph: "Some hardware cryptographic modules implement monotonic counters, which are guaranteed to increment each
  time the counter's value is read. When available, using the current value of a monotonic counter to determine which OTS key to use for a
  signature may be very helpful in avoiding unintentional reuse of an OTS key."

### S6. McGrew, Kampanakis, Fluhrer, Gazdag, Butin, Buchmann, "State Management for Hash-Based Signatures" (SSR 2016, ePrint 2016/357)
- Fetched from the Internet Archive copy of https://eprint.iacr.org/2016/357.pdf (the live URL answers 403 to curl); 17 pages.
- Section 5 "A State Reservation Strategy": "writing back into storage the private key that is u signatures ahead of the current signature ...
  If the signer crashes while it is using the X keys to sign the messages, the remaining keys in the reservation will not be used, which
  reduces the maximum number of signed messages, but there is no change [sic] of key reuse since the key state has already been updated in
  nonvolatile storage."
- Section 5.1: volatile lower levels; "the root level must be nonvolatile, but it only rarely performs signing". "However, the reservation
  strategy and hierarchical signature schemes do not address the nonvolatile cloning problem."
- Section 6: hybrid of a stateless few-time root and stateful lower levels; "there may be some natural bounds on the number of signatures
  that a system could create ... even if a restart or reboot occurs every hour, it would take seven years to reach N = 2^16 root-level
  signatures".

### S7. IETF Internet-Draft "Hash-based Signatures: State and Backup Management", draft-ietf-pquip-hbs-state-04 (27 February 2026)
- https://www.ietf.org/archive/id/draft-ietf-pquip-hbs-state-04.txt (Informational, PQUIP working group). First published as
  draft-wiggers-hbs-state-00 on 19 February 2024; that first version already contains section 5.8 with the recovery text quoted below.
- Section 4: "the system must not release a signature without irrevocably and correctly updating the state"; ACID properties.
- Section 5.8 "Time-based State Management": "it is in theory possible to base the selection of one-time signature indexes on the current
  date and time ... 1024 total signatures ... broken up into 8 groups of 128 OTS instances each, with the first 128 allowed to be used in the
  first time window ... Time on signing devices must not be allowed to ever move backwards, as this can cause double-signing ... Time on
  signing devices should not be allowed to be moved forward maliciously or accidentally, which would allow for a simple denial-of-service
  attack by skipping over portions of the signature space ... If a signing device needs to be replaced, the replacement device must be set up
  with its time in sync with or ahead of the device it is to replace. This implies the current time on signing devices should be
  continuously recorded." Recovery: "Time-based systems can be backed up by simply recording the private keys and the configuration of the
  time windows. In case of loss of a signing device, a time-based state management system can be recovered by using this information to
  bring online a new device in the next time window. This approach may also be used as a recovery mechanism in the case of (suspected)
  state consistency problems during a time window ... Waiting until the start of the next time window avoids double signing, as the OTS
  keys assigned to future time windows are guaranteed to have not yet been used."
- Section 5.9 "Interval-based Approaches": the McGrew reservation strategy; "the reserved OTS keys are kept in dynamic memory so they will be
  lost if the signing device loses power or is reset, resulting in a reduction in the number of usable signatures".
- Section 5.7 "Pre-assigning States": indices assigned from an external monotone numbering; "This may require skipping version numbers".

### S8. Other texts consulted
- FIPS 205, https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.205.pdf: section 8, "FORS is a few-time signature scheme ... the security of a
  FORS key degrades gradually as the number of signatures increases"; section 11: the twelve parameter sets hold "when each key pair is used
  to sign at most 2^64 messages", and the limited-use sets of SP 800-230 "are more limited in the number of signatures that may be
  generated"; SLH-DSA-SHA2-128s signatures are 7,856 bytes and 128f 17,088 bytes (Table 2).
- Kudinov and Nick, "Hash-based Signature Schemes for Bitcoin" (ePrint 2025/2203, revision 2025-12-05, Internet Archive copy): section on HD
  wallets, "we did not find a way that non-hardened derivation could work" and, separately, "the most straightforward solution is for the
  hardware wallet to precompute multiple public keys ... and transmit them to the software wallet"; Appendix B cites the IETF draft of S7
  for state management.
- Drake, Khovratovich, Kudinov, Wagner, "Hash-Based Multi-Signatures for Post-Quantum Ethereum" (ePrint 2025/055, Internet Archive copy):
  XMSS used as "a synchronized (sometimes called stateful) signature scheme [GR06], where signing and verification are tied to specific
  epochs, with at most one signature per epoch".
- Cisco `hash-sigs` (LMS/HSS reference code by one of the RFC 8554 authors), https://github.com/cisco/hash-sigs, file `hss.h` at HEAD
  77688282: `hss_reserve_signature` ("make sure that (at least) N signatures are reserved; that is, we won't need to actually call the
  update function for the next N signatures") and `hss_set_autoreserve`.
- Delving Bitcoin (raw posts fetched from https://delvingbitcoin.org/raw/<topic>): topic 2158, "SHRINCS: 324-byte stateful post-quantum
  signatures with static backups" (2025-12-11; post 21 of 2026-06-29 proposes a public per-device identifier; post 22: "the signer needs to
  be absolutely sure that nothing and nobody else has ever used the same stateful keys before. The only way to do that is to generate the
  keys yourself"); topic 2355, "SHRIMPS: 2.5 KB post-quantum signatures across multiple stateful devices" (first post dated 2026-04-03);
  topic 3583, "Deriving SHRINCS keys from a BIP39 seed phrase" (2026-12-12); topic 3666, "SHRINCS: subaccounts for stateful signatures
  after a seed restore" (2026-12-14).
- SHRINCS working repository, https://github.com/SHRINCS/shrincs-bip (master b1bcde4, 2026-12-15): no reservation, skip or time-window
  text in its specification or state guide. Issue 8 of that repository ("examine possible upgrades to seed phrase import flow with
  SHRINCS", opened 2026-06-15, read through the public API): comments of 2026-09-26 by one of the SHRINCS authors, "A recovering wallet
  cannot tell from blockchain state alone if a given epoch has been used before", "On-chain transaction data from your own transactions
  is not a robust state storage medium", and a proposal to move state between two live devices over a two-way protocol.
- Bitcoin Core v30.0, `src/policy/policy.h` line 34 and `src/consensus/consensus.h` line 21 (constants used in E3).
- BIP 380, https://github.com/bitcoin/bips/blob/master/bip-0380.mediawiki (bips master c1adae92), Key Expressions: "Optionally followed
  by a single `/*` or `/*h` final step to denote all direct unhardened or hardened children ... an output script will be produced for
  every child key index."

## Executed evidence (scripts and outputs under the reviewer's scratch copy, `_scripts/`)

### E1. What a skipped index costs in SHRINCS (reference implementation of the pinned commit)
Command: `python3 -I _scripts/exp1_shrincs_sizes.py <pinned shrincs.py>`. The script generates keys from a fixed test seed, signs at
non-consecutive state counters with the normative `shrincs_sign`, verifies each with `shrincs_verify`, and checks the size formula read
from the specification against the real signature length. Output:

```
reference constants: FXMSS_HEIGHT=255 FXMSS_INDEX_BITS=64 BXMSS_MAX_DEPTH=64 SF_MIN=548 SF_MAX=4619 SL=5777
UXMSS depth 255 keygen 1.4s, budget 256 stateful signatures
state counter                   bytes  formula   verify
UXMSS q=0                         548      548     True
UXMSS q=1                         564      564     True
UXMSS q=2                         580      580     True
UXMSS q=3                         596      596     True
UXMSS q=33                       1080     1080     True
UXMSS q=34                       1096     1096     True
UXMSS q=133                      2683     2683     True
UXMSS q=254                      4619     4619     True
UXMSS q=255                      4619     4619     True
UXMSS q=256 (exhausted)          5777        -     True   (4.8s, stateless path)
same message, same counter, signed twice -> identical bytes: True
BXMSS depth 8 keygen 1.0s
BXMSS-8 q=0                       660      660     True
BXMSS-8 q=34                      660      660     True
BXMSS-8 q=255                     660      660     True

formula check passed for every sampled counter; derived sizes (bytes):
  BXMSS depth  8 (2^8 signatures): 660
  BXMSS depth 10 (2^10 signatures): 693
  BXMSS depth 16 (2^16 signatures): 789
  BXMSS depth 20 (2^20 signatures): 854
  UXMSS-255 first signature: 548, growth to q=33: +532, to q=34: +548
  cost of jumping from q=3 to q=34 (DISCUSSION.md: three used, skip to 34): +500 bytes on the next and every later signature of that key
```

Reading: the verifier accepts any unused leaf, so skipping never costs validity or security. In the unbalanced shape every skipped index
adds 16 or 17 bytes to every later signature of that key; in the balanced shape a skip costs capacity only.

The same script run against the successor implementation (S2, `FXMSS_INDEX_BITS=32`) gives 1,079, 1,095, 2,679 and 4,615 bytes at q=33,
34, 133 and 254, one to four bytes less, because the index field is narrower. The conclusions are unchanged. Sizes quoted in this report
are those of the pinned text.

### E2. The per-key ceiling against one key per address (the draft's own `epoch.py` for every ceiling, reservation and cut)
Command: `python3 -I _scripts/exp2_perkey.py bip-XXXX/epoch.py`. Sizes use the formula E1 checked. Output:

```
A. The ceiling is per key: K keys under one record
   worked-example record, tip 900000, C(H) = 4
   K =    1 keys ->     4 reservations accepted at this one height
   K =   20 keys ->    80 reservations accepted at this one height
   K = 1000 keys ->  4000 reservations accepted at this one height
   a fifth reservation on any single key is refused: insufficient signing slots

B. One protected height cuts every key: SHRINCS unbalanced keys (256 slots each)
   draft worked example: 4 + 1 per 144 blocks
   blocks after start         C(U)    next signature of EVERY key  vs unused
   0                             4                      612 bytes        +64
   4320                         34                     1096 bytes       +548
   20000                       142                     2827 bytes      +2279
   36288                       256 exhausted -> stateless 5777 bytes      +5229
   52560                       256 exhausted -> stateless 5777 bytes      +5229
   262800                      256 exhausted -> stateless 5777 bytes      +5229
   525600                      256 exhausted -> stateless 5777 bytes      +5229

   slow schedule: 3 + 1 per 52,560 blocks
   blocks after start         C(U)    next signature of EVERY key  vs unused
   0                             3                      596 bytes        +48
   4320                          3                      596 bytes        +48
   20000                         3                      596 bytes        +48
   36288                         3                      596 bytes        +48
   52560                         4                      612 bytes        +64
   262800                        8                      677 bytes       +129
   525600                       13                      757 bytes       +209

C. Keys with the four-slot budget of the SHRINCS state guide
   1 + 1 per 144 blocks: ceiling reaches N=4 at height 900432
     cut at U=900000 -> cursor 1 of 4; next reservation possible at height: 900144
     cut at U=900432 -> exhausted
     cut at U=4294967295 -> exhausted
   2, start 900,000, period 2^32-1 (no interval can complete): ceiling reaches N=4 at height None
     cut at U=900000 -> cursor 2 of 4; next reservation possible at height: never (no height up to 2^32-1 admits it)
     cut at U=900432 -> cursor 2 of 4; next reservation possible at height: never (no height up to 2^32-1 admits it)
     cut at U=4294967295 -> cursor 2 of 4; next reservation possible at height: never (no height up to 2^32-1 admits it)

D. Cursor store lost, device kept: cost of the next spend from each of 20 keys (bytes of signature)
   SHRINCS rule / draft mode 0 (stateless)          5777 per input,  115540 for 20 inputs
   mode 1, slow schedule, C(U)=5                     628 per input,   12560 for 20 inputs
   mode 1, worked-example schedule, C(U)=256        5777 per input,  115540 for 20 inputs
   state never lost (counter 0)                      548 per input,   10960 for 20 inputs
```

### E3. Cost of a forced migration (answers DISCUSSION.md question 3 for the cited scheme)
Command: `python3 -I _scripts/exp3_migration_cost.py`. Lower bound: each input is 41 non-witness bytes plus a witness of one signature and
one 48-byte public key; the script overhead of a future output type is not counted. Limits from Bitcoin Core v30.0:
`MAX_STANDARD_TX_WEIGHT{400000}` (src/policy/policy.h line 34), `WITNESS_SCALE_FACTOR = 4` (src/consensus/consensus.h line 21). Output:

```
signature                                   inputs  weight (WU)     vbytes  std txs fee @10 sat/vB
SHRINCS stateful, counter 0                      1          979        245        1           2450
SHRINCS stateful, counter 0                     10         7864       1966        1          19660
SHRINCS stateful, counter 0                    100        76714      19179        1         191790
                                           most inputs in one standard transaction: 522
SHRINCS stateful, counter 5 (after a cut)        1         1059        265        1           2650
SHRINCS stateful, counter 5 (after a cut)       10         8664       2166        1          21660
SHRINCS stateful, counter 5 (after a cut)      100        84714      21179        1         211790
                                           most inputs in one standard transaction: 473
SHRINCS stateful, balanced depth 16              1         1220        305        1           3050
SHRINCS stateful, balanced depth 16             10        10274       2569        1          25690
SHRINCS stateful, balanced depth 16            100       100814      25204        1         252040
                                           most inputs in one standard transaction: 397
SHRINCS stateless (state lost)                   1         6208       1552        1          15520
SHRINCS stateless (state lost)                  10        60154      15039        1         150390
SHRINCS stateless (state lost)                 100       599828     149957        2        1499570
                                           most inputs in one standard transaction: 66
SLH-DSA-SHA2-128s (FIPS 205)                     1         8287       2072        1          20720
SLH-DSA-SHA2-128s (FIPS 205)                    10        80944      20236        1         202360
SLH-DSA-SHA2-128s (FIPS 205)                   100       807942     201986        3        2019860
                                           most inputs in one standard transaction: 49
```

### E4. The allowance and a scheme with a stateless path
Command: `python3 -I _scripts/exp4_stateless_outside_allowance.py bip-XXXX/epoch.py <pinned shrincs.py>`. Output:

```
tip 900000: ceiling 4, stateful signatures made 4, cursor 4
draft reference refuses another slot at this height: insufficient signing slots
same key, same height: 3 further valid signatures through the stateless path (5777 bytes each, 14s); slots consumed: 0; cursor still 4
```

### E5. Who decides the two recovery gates
Command: `python3 -I _scripts/exp5_gates.py bip-XXXX/epoch.py`. Output:

```
1. The recovery byte is part of the registered identity
   recovery byte 0: decodes, identifier 855b6915efda54a2...
   recovery byte 1: decodes, identifier 44ec834916dd5a11...
2. Mode 1 record: the outcome is set by caller-supplied flags
   scheme_permits=True,  device_lost=False                    -> 34
   scheme_permits=False, device_lost=False                    -> refused: no stateful recovery
   scheme_permits=True,  device_lost=True                     -> refused: new seed required
3. Mode 0 record
   scheme_permits=True,  device_lost=False                    -> refused: no stateful recovery
   scheme_permits=True,  device_lost=True                     -> refused: new seed required
```

Search of every scheme text for a skip, reserve or jump provision (lines matching `skip|reserv|jump|non-?consecutive|out of order`, less
registry "Reserved" entries, copyright lines and the word "preserve"):

```
shrincs-pinned/bip-XXXX.md: 0
shrincs-tip/bip-0363.md: 0
shrincs-tip/state.md: 0
rfc8391/rfc8391.txt: 0
rfc8554/rfc8554.txt: 0
sp800-208/sp800-208-raw.txt: 1
```

The one hit is SP 800-208 section 7.2.2 footnote 7: "While the signing cryptographic module should use its one-time keys sequentially ...
there is a small chance that an internal glitch in the signing cryptographic module will cause it to skip over one or more key indices".

### E6. Would the cut be safe on SHRINCS-shaped keys if the scheme allowed it?
Command: `python3 -I _scripts/exp6_cut_on_shrincs_leaves.py bip-XXXX/epoch.py <pinned shrincs.py>`. Random histories of reservations,
reorganizations, interrupted batches and losses of every cursor run through the draft's `reserve` and `recover`; each used index is
mapped to the leaf that the SHRINCS reference `shrincs_sf_leaf_select` gives; the check is that no key uses a leaf twice. The same 3,000
histories (one to five keys each, fixed random seed) are replayed on each tree shape. The negative control understates the protected
bound by one credit interval and must show reuse. Output:

```
bound covers every admitted height
   unbalanced depth 255   histories 3000, cuts  47492, leaves used   211867, leaf reuses 0
   balanced depth 8       histories 3000, cuts  47492, leaves used   211867, leaf reuses 0
NEGATIVE CONTROL: bound understated by one interval
   unbalanced depth 255   histories 3000, cuts  47406, leaves used   250207, leaf reuses 14135
   balanced depth 8       histories 3000, cuts  47406, leaves used   250207, leaf reuses 14135
```

This is a test of the cut on this scheme's leaf selection, not a proof, and it takes the bound as given. Whether a device can keep such
a bound is outside it.

### Checks on the quotations in this report
- `python3 -I _scripts/check_lines.py <this report> <copy>`: 33 quotations that carry a line number (25 of the draft, 8 of the pinned
  SHRINCS text) occur on the stated line. 0 misses.
- `python3 -I _scripts/check_quotes.py <copy>`: 71 (file, line, text) pairs for the draft, README.md, DISCUSSION.md, the pinned SHRINCS
  text, its state guide and the successor. 0 misses.
- `python3 -I _scripts/check_quotes2.py <copy>`: 76 quotations of the external texts (RFC 8391, RFC 8554, SP 800-208, FIPS 205, McGrew
  et al., the IETF draft in its first and its current version, the two ePrint papers, the hash-sigs header, the forum posts, issue 8,
  BIP 380, Bitcoin Core). 0 misses.
- `python3 -I _scripts/check_quotes3.py <this report> <copy>`: all 142 strings in double quotes of 24 characters or more were looked up
  in the reviewed files and the fetched sources. 145 fragments were found and 28 were not. Of those 28, 17 are replacement text
  proposed in this report. The other 11 were checked by hand: one commit title (git log), four forum topic titles and one issue title
  (fetched JSON), and five sentences that the source file interrupts with a link, a tag, a footnote, a figure caption or a superscript
  lost in text extraction.

The scripts and their outputs are in the reviewer's scratch copy (`_scripts/`), not in the reviewed repository.

## Findings

Grades follow the review brief. Each Important names both readings where the defect is an ambiguity, gives executed evidence, and proposes
replacement text. Replacement text that settles a design choice is marked as the author's decision.

### l2-1 (Important). Mode 1's activation test cannot be decided, and no scheme text can satisfy it

Lines:
- 147: "This mode is experimental. A signer MUST reject activation unless the underlying scheme explicitly permits skipping unused indices
  and this recovery method. Mode 0 remains available for schemes with stricter requirements."
- 214: "A scheme without compatible recovery semantics cannot activate mode 1."
- 74: "A decoder MUST reject any other length, magic, version, reserved value or recovery mode" (a recovery byte of 1 decodes).

Evidence. E5: no scheme specification examined has a provision for moving a durable index forward past unused values. The SHRINCS
specification forbids it at the pin and at its successor: no counter change "other than by the updates specified in this section", and
stateless signing whenever "correct state is not available for any reason" (S1 lines 2995 and 2998, S2). The nearest thing to a
permission is in the SHRINCS state guide, which the specification offers as guidance (S1 line 3000): a signer whose redundant stores
disagree "must use the highest of the n counters" (guide line 154), and an attacker who raises a remote counter can only "force the
signer to create a larger-than-expected stateful signature" (guide line 168). That accepts a forward jump to a value that some store
holds. It does not let a signer compute a counter from a schedule. SP 800-208 expects sequential use (7.2.2 footnote 7) and a
per-request increment and store (8.1). RFC 8391 is silent. RFC 8554 has no such provision within a tree; its section 9.2 recommends
discarding a whole lower-level tree at each restart, which is a different mechanism (a fresh tree under the next upper leaf, the upper
index kept exactly). No existing text can "explicitly permit ... this recovery method", because the method is defined by this draft
and those texts predate it. E5 also shows that the reference reduces the test to a boolean, `scheme_permits`, which the implementer
sets.

Two readings.
- Reading A (literal): the scheme's own specification must name both skipping and this recovery method. Nothing qualifies today, so mode 1
  is inert for every key type. The draft then gives no rule for a record whose recovery byte is 1: "reject activation" can mean refusing to
  register the record, or registering it and never running the procedure. The record identifier commits to the byte (E5 part 1), so two
  signers that choose differently disagree on whether one exported policy can be enrolled at all.
- Reading B (semantic): a scheme "permits" a skip when its verifier accepts any unused index and its text does not forbid a jump. XMSS and
  LMS then qualify by silence, and an implementer can cite RFC 8554 section 9.2 (unused lower-level keys are discarded at a restart) and
  the IETF draft's section 5.8 (S7), which describes window-based recovery for these schemes as an operational option. A signer on this
  reading runs mode 1 on keys whose governing text expects sequential use, and, for multi-tree keys, in a position where a cut is
  hazardous (l2-7).

Proposed replacement for line 147 (the choice between refusing and downgrading is the author's decision; the text below refuses):

> This mode is experimental. A signer never infers from the text of a signature scheme that the scheme permits it. A key type may use
> mode 1 only if the specification that defines the descriptor for that key type (the binding described under Registration) states that
> bounded recovery under this BIP is permitted for it, and gives the cursor to use after a cut, including any alignment the scheme
> needs. No such specification exists at the time of writing, so no key type can use mode 1 yet. A signer MUST refuse to register a
> record whose recovery byte is 1 unless every covered key type carries that statement. Mode 0 is available for every scheme.

and for the last sentence of line 214: "A record with recovery byte 1 therefore cannot be registered for a SHRINCS key."

Cases the replacement reaches. Recovery byte 1 and every covered key type carries the statement: registered, mode 1 available. Recovery
byte 1 and any covered key type without it: registration refused by every conforming signer, and the owner re-issues the policy with
recovery byte 0. No binding at all (line 80): the record can still be exchanged for analysis or watch-only use, which needs no
registration. Recovery byte 0: unchanged.

### l2-2 (Important). The allowance is counted per key; with one key per address it bounds nothing at pool level

Lines:
- 86: "For a validated tip height H, the exclusive ceiling C(H) for each key is"
- 96: "The ceiling limits total allocations since the origin."
- 173: "A savings pool starts at height 900,000 with four credits, adds one every 144 blocks and permits 65,536 indices per key."
- 193: "Neither counts signatures made offline. Even a wallet spending once a year can exceed an annual average in one afternoon. The
  schedule makes the bound enforceable by a cooperating signer."
- 37: "A key used in several inputs, descriptors, devices, processes or networks still has only one such space."

Two readings of what a pool is.
- Reading A: one stateful key controls every output of the pool (the worked example: one key, two inputs, 65,536 indices). The ceiling is
  then a pool-wide bound. In the cited scheme this is the balanced shape that its text assigns to "Address reuse; L2 protocols; persistent
  identity" (S1 line 334): 789-byte signatures (E1), and 34,502,142 SHA-256 compressions to generate the key and 34,209,599 for an uncached
  signature (S1 lines 144 and 167). At the rate measured on one current microcontroller (about 292,000 compressions in 0.70 s, Delving
  topic 3583) that is roughly 80 seconds for each.
- Reading B: each address has its own key, as BIP 380 key expressions with a final `/*` give ("an output script will be produced for every
  child key index") and as the SHRINCS state guide assumes ("one UXMSS SHRINCS key per address", "most counters staying between 0 and 2",
  S1). The ceiling then applies address by address. Even the draft's own vectors have two keys in a pool: the receive and change
  descriptors name different fixed keys.

Evidence. E2 part A runs the draft's own `reserve` on the worked-example record at height 900,000, where line 173 gives the pool "four
credits": 1,000 keys are granted 4,000 reservations at that one height, and the number of keys has no limit in the record. Under reading B the
schedule does not bound "signatures made offline" for the wallet, which is what line 193 says it makes enforceable. An owner who verifies
the "schedule" at enrollment (line 78) under reading A and a signer that implements reading B hold different limits for the same record.

Proposed replacement (documents the per-key reading that line 86 states; a pool-wide limit for many-key pools would need a new mechanism
and is the author's decision). Add to "Scope and units":

> The allowance is counted separately for each actual key. It bounds a pool as a whole only when one stateful key controls every output of
> the pool. Where the descriptors give each address its own key, a pool with K keys can make K times the per-key ceiling, and this record
> sets no limit on K.

Line 173: "A savings pool whose outputs all use one stateful key starts at height 900,000 with four credits for that key, adds one every
144 blocks and permits 65,536 indices." Line 193, last sentence: "The schedule makes a bound on the one-time indices of each key
enforceable by a cooperating signer. It bounds a pool only when the pool has a single stateful key."

### l2-3 (Important). A scheme's stateless path lies outside the allowance, and the draft does not say whether a signer may use it

Lines:
- 98: "Reserving k consecutive slots (k > 0) at cursor n requires `n + k <= C(H)` ... the signer MUST keep the cursor and suspend further
  stateful reservations until credit is available."
- 143: "When stateful use is disabled, a wallet MAY use an independently safe stateless operation permitted by the signature scheme, or a
  separate authorized recovery path. Otherwise it MUST decline signing."
- 193: "The schedule makes the bound enforceable by a cooperating signer."

Evidence. E4: a SHRINCS key whose cursor has reached the ceiling is refused another slot by the draft's reference, and the same key then
produces three further valid signatures at the same height through the scheme's stateless component, consuming no slot. Every SHRINCS key
has that component (S1 line 301). The draft states the fallback for the case "stateful use is disabled" (lost cursor, exhaustion). It does
not say whether a signer that is only out of credit may use it.

Two readings.
- Reading A: the ceiling limits indices and nothing else (line 17). An intact, cooperating signer that is out of credit signs through the
  stateless path. The schedule then prices extra signatures at 5,777 bytes; it does not prevent them, and line 193 is false for every
  scheme that has a stateless path. After a mode 0 cursor loss the signer has no slot accounting at all.
- Reading B: the schedule is a signing limit, so an out-of-credit signer must refuse an ordinary payment whatever path the scheme offers.

The two readings give different answers to the question the owner is asked to verify at enrollment.

Proposed replacement, to follow line 98 (the choice is the author's decision; the text below makes the allowance a signing limit for an
intact signer, which is reading B):

> The ceiling counts one-time indices. If the scheme gives a key a signing path that uses no index, such as a stateless component,
> signatures through that path consume no slot and are not counted by this record. While stateful use of a key is neither disabled nor
> retired, a signer MUST NOT sign with that key through such a path, whether or not credit is available. It MAY do so as a separately
> authorized exception that the owner approves for the specific transaction. The fallback under Recovery applies once stateful use of
> the key is disabled or retired (lost cursor, exhaustion). From then on this record places no limit on the number of signatures made
> with that key.

and append to the replacement for the last sentence of line 193 given in l2-2: "It counts no signature made through a path that uses
no index." That sentence is true under both readings.

Cases the replacement reaches. Credit available: the stateful path, or the owner-approved exception. Out of credit, or waiting for
credit after a mode 1 cut: no signature except the owner-approved exception. Cursor lost under mode 0, key exhausted, or old keys of a
lost device: the fallback of line 143, without limit. The prohibition has to cover the case where credit is available. Otherwise a
signer keeps its credit, signs through the stateless path, and the ceiling bounds nothing.

If the author chooses reading A instead, the third to sixth sentences are replaced by: "This record places no limit on signatures made
through such a path."

### l2-4 (Important). No rule for state lost without key exposure; "lost" has two readings with opposite costs

Lines:
- 17: "Loss of the signing device always requires a new seed under this proposal."
- 139: "Lost or untrusted cursor, device still controlled | Mode 0 disables stateful use of the affected key. ..."
- 141: "Lost or potentially copied signing device | Require a new independent seed and migration. Neither mode authorizes restoration of the
  old stateful signing space."
- 163: "A wallet MUST treat the lost device's signing material and synchronized copies as exposed. It MUST provision a fresh independent
  seed for the replacement, verify its backup, and exclude exposed keys and their descendants from all successor paths ... An epoch change
  derived solely from an exposed ancestor is insufficient."

Three ordinary events that the four-row table does not name.
1. The device is erased (failed PIN attempts, firmware reset) and the same seed is re-entered into the same device.
2. The device is destroyed or retired and the seed backup is restored into a new device.
3. A second device is initialized from the same seed while the first stays in use.

In each, the signer that now holds the keys has no cursor for them, and no other party holds the keys. E5 shows the reference turning
the distinction into one boolean, `device_lost`, that the implementer must set.

Two readings of "Lost or potentially copied signing device" (line 141).
- Reading A: lost means the owner no longer has the working device, for any reason, and copied means that a second signer holds the
  keys. Event 1 is then a lost cursor (row 2), while events 2 and 3 require a new independent seed and a sweep of every output, and line
  163 forbids successor keys derived from the old seed.
- Reading B: lost and copied mean possibly in another party's hands. Events 1 to 3 are then all a lost cursor (row 2, mode 0): no
  further stateful use of the old keys, stateless use permitted, no migration.

The scheme sees no difference between event 1 and event 2. Reading A gives them opposite outcomes.

What the cited scheme does in these events: "use the stateless component when signing state is unavailable (lost, uncertain, or
intentionally reset, e.g. after seed recovery)" (S1 line 52) and "a keypair restored from its seed can always sign with the stateless
component" (S1 line 301). Its authors' follow-up keeps one seed and has the restored device derive fresh keys from that seed and a public
random identifier it generates itself (Delving topic 2158 post 21; a draft BIP along these lines, topic 3666, 2026-12-14, describes the
new-seed route as "not great UX, especially since most hardware wallets can't have two seeds"). Under reading A a wallet cannot follow
both this draft and that design, because the fresh keys descend from the old seed.

Cost of reading A, from E3 (lower bounds, cited scheme): the forced sweep of 10 outputs is at least 15,039 vbytes and of 100 outputs at
least 149,957 vbytes in two standard transactions (at most 66 stateless inputs fit in one), against no on-chain action under reading B,
plus a new seed backup. The safety outcome is the same under both readings for a scheme with a stateless path: the replacement never uses
an index of an old key.

Proposed replacement for rows 2 and 4 of the table (lines 139 and 141); whether to relax the rule for unexposed keys is the author's
decision, and if the stricter rule is kept the table should name events 1 to 3 and state the cost:

```
| Cursor lost or untrusted on a signer that still holds the keys and was not erased or re-initialized | Mode 0 disables stateful use of the affected key. Mode 1 permits the procedure below only if all conditions hold. |
| Keys restored or imported into a signer that holds no state for them, key material not exposed (an erased signer is re-initialized, a destroyed or retired signer is replaced, or a further signer is added) | That signer treats every such key as a key with a lost cursor, permanently. Mode 1 is unavailable. The fallback below (a stateless operation of those keys where the scheme provides one, or a separate authorized recovery path) remains permitted. A new seed is not required. New stateful keys must be created as Registration requires. Re-deriving a key that an earlier signer could have derived is not creation of a fresh key. |
| Key material possibly exposed (the signer is missing, stolen, or copied outside the owner's control) | Require a new independent seed and migration. Neither mode authorizes restoration of the old stateful signing space. |
```

Cases the replacement reaches, calling the three new rows (a), (b) and (c) in the order printed. Event 1 (erased, same seed
re-entered) and event 2 (replacement device) are (b): the signer holds no state, so the old keys sign only through the fallback and no
coin has to move. Event 3 is (b) for the added device; the first device keeps its own cursor and nothing is shared. A corrupted cursor
store on a device that was not reset is (a). A missing device is (c), as today. The last two sentences of (b) carry the safety
condition: two signers that derive the same "next" key from one seed would each start it at index zero, so a key that an earlier
signer could derive is never fresh.

Line 17, last sentence: "A signer that may be in another party's hands always requires a new seed under this proposal. A signer that is
erased, destroyed or replaced requires fresh keys for further stateful use." Line 163, first sentence: "Where key material may be
exposed, a wallet MUST treat that signing material and its synchronized copies as exposed."

### Minor findings

- **l2-5 (Minor). The cost of a skipped slot is understated.** Lines 195 ("The trade is lost capacity and possibly a wait for the next
  interval."), 157 ("The recovery procedure discards unused credit.") and 25. In an unbalanced tree every reserved slot that goes unused,
  whether discarded after an interruption or skipped by a cut, adds 16 or 17 bytes to every later signature of that key (S1 line 2239; E1:
  +500 bytes for the case in DISCUSSION.md lines 17 to 19, three indices used and a skip to 34). One cut moves every key that shares the
  bound (E2 part B: with the draft's example schedule every 256-slot key signs at 1,096 bytes once the epoch is 30 intervals old and is
  exhausted, hence 5,777 bytes, from interval 252; with one credit per 52,560 blocks the cost stays under 760 bytes for 525,600 blocks).
  Fix, line 195: "The trade is lost capacity, possibly a wait for the next interval, and, where signature size grows with the index,
  larger signatures from that key from then on." Add to Security considerations: "Where signature size depends on the index, as in an
  unbalanced tree, every slot that is reserved and not used enlarges every later signature of that key. This includes slots discarded
  after an interruption and all slots skipped by a recovery cut. One cut applies to every key that shares the protected bound."
- **l2-6 (Minor). Signatures publish the index; a cut is visible and links keys.** Line 205 lists what the record, descriptors and
  identifiers reveal and omits the signatures. Index-based signatures carry the index in clear (RFC 8391 section 4.1.8, "the index idx_sig
  ... (4 bytes)"; RFC 8554 `u32str(q)`; SHRINCS leaf height and index), and in an unbalanced tree the length alone gives it (E1). Gaps show
  abandoned attempts. After a cut the first signature of every affected key carries the same unusual index C(U); that links those
  addresses and, with a guessed schedule, dates the cut. Fix, add to line 205: "Signatures of index-based schemes disclose the index used.
  Gaps disclose abandoned attempts. After a recovery cut the first signature of each affected key carries the same index, which can link
  those keys to one signer."
- **l2-7 (Minor). In multi-tree schemes the cut argument covers only the keys that sign messages.** Lines 157 ("The signer MUST durably
  set the cursor to C(U)") and 159 ("Every new index is at least C(U)."). In XMSS^MT and HSS a signature at index i also depends on
  upper-layer one-time keys, each shared by a whole subtree. Harm needs three conditions: (1) a multi-tree key type is allowed mode 1;
  (2) the stored upper-layer signature is lost with the cursor; (3) re-signing is randomized (RFC 8554 Algorithm 3 step 4; HSS lower
  keys are generated fresh, section 6.2) or disturbed by a fault. SP 800-208 section 8.1 footnote 9 says re-signing a root is harmless
  only "as long as the randomizer value is the same each time" and that compliant implementations "must sign the root of each tree only
  once". The draft requires exactly C(U), which can fall inside a subtree whose root was already signed. Fix, line 157: "The signer MUST
  durably set the cursor to C(U), or to the larger value, not above N, that the key type's descriptor specification requires for
  alignment, ..."; add after line 159: "A cut restores no other one-time state the scheme keeps, such as signatures already made by
  upper-layer keys of a multi-tree scheme. The descriptor specification for such a key type must say how the cursor is aligned so that
  no upper-layer one-time key signs a second, different value." A cursor above C(U) keeps the cut argument (every old index is below
  C(U)) and, where it exceeds the current ceiling, suspends reservations as line 98 already provides.
- **l2-8 (Minor). Few-time and multi-device components do not fit the slot model, and line 37 forbids their intended use.** Lines 37
  ("A signer MUST reject conflicting registrations or aliases that could allocate independently from the same space.") and 23. Few-time
  and budgeted components have no index. Their state is a count, and security degrades gradually with it (FIPS 205 section 8 on FORS;
  the limited-use sets named in section 11). SHRIMPS is built so that "a static seed backup can be loaded into many independent stateful
  signing devices", and "A device that loses its state and re-initializes from the seed will use the compact path again" (Delving topic
  2355). Line 37 and table rows 2 and 4 forbid exactly that. The draft is safe for such schemes and removes their benefit. Fix, add to
  Scope: "This BIP covers key types in which each signature uses one index of a one-time space and a repeated index is fatal. It defines
  no accounting for few-time or budgeted components, whose state is a count of signatures and which may be designed for use from several
  devices."
- **l2-9 (Minor). A key with no stateless component and no other spending path is unspendable after a mode 0 cursor loss, and the only
  guard is a SHOULD.** Lines 143 ("A wallet SHOULD demonstrate the availability and fee requirements of its recovery path before
  accepting deposits.") and 208. XMSS and LMS as specified have no stateless component. The SHRINCS text calls a stateful key "without a
  usable recovery path" "a footgun" (S1 line 307) and was designed to exclude it. The draft fails closed here, which is why this is
  Minor. Fix: "A signer MUST NOT register an epoch unless every output of its policy stays spendable after stateful use of the covered
  keys is disabled, through a stateless operation of those keys or a recovery path present in the registered descriptors. The wallet
  MUST show the owner that path and its fee cost before issuing a receive address." E3 gives that cost for the cited scheme.
- **l2-10 (Minor). The prior art for both recovery ideas is not cited, and the rationale splits one mechanism into two.** Lines 195 and
  226 to 231; README line 20. Missing: McGrew et al. section 5 (state reservation; RFC 8554 section 9.2, which the draft does cite,
  defers to that paper), SP 800-208 section 9.1 (a monotonic counter selects the one-time key), and the IETF state and backup management
  draft, sections 5.8 and 5.9 (time windows of indices, and recovery by waiting for the next window, published since February 2024).
  Line 195 lists "reserve blocks of slots in advance" and "preserve a coarser upper bound and discard the remainder after a crash" as
  separate cases; in McGrew et al. they are the same mechanism. Fix: add the three texts to References, and replace the second and third
  sentences of line 195 with: "Reserving blocks of slots in advance is the state reservation strategy of McGrew et al.: the value in
  protected storage is an upper bound, and the unused remainder is discarded after a crash. Mode 1 is that strategy with the reserved
  block defined by a block-height interval, as in the time-based state management of the IETF state and backup management draft,
  restricted here to the same signer."

### Nits

- **l2-11 (Nit).** Line 214: the pinned SHRINCS text was superseded on 2026-12-15 and is now numbered BIP 363; both texts carry "Version:
  0.2.0" (S2). The two rules the draft cites are unchanged. Re-pin to the numbered text and drop the bare version label.
- **l2-12 (Nit).** "Epoch" already has a meaning in hash-based signatures: the period in which a key may sign once ("tied to specific
  epochs, with at most one signature per epoch", Drake et al., S8). Here it names a policy generation. One sentence in Scope would
  prevent the misreading.
- **l2-13 (Nit).** Line 74, "Implementations MUST represent exhaustion even when N is 2^64": no cited scheme reaches it (SHRINCS
  successor 2^32 for a balanced tree; RFC 8391 at most 2^60; the SHRINCS rationale puts a practical single-tree budget near 115 million,
  S1 line 362), while the rule obliges every implementation to carry 65-bit arithmetic.
- **l2-14 (Nit).** Line 143, "independently safe stateless operation": the stateless component of the cited scheme has its own signature
  limit (2^40, lower where a hardware signer prunes the hypertree, S1 lines 385 to 388). Say "within its own signature limit".

## Per-scheme answers: does skipping an index cost size or security?

| Scheme (text) | How the index appears | Size cost of a skipped index | Security cost | What the text says about reservation or skipping |
|---|---|---|---|---|
| XMSS (RFC 8391) | 4-byte `idx_sig` in the signature; any index in range verifies | none, every authentication path has length h | none found; capacity is lost | nothing; "MUST NOT output the signature before the private key is updated" |
| XMSS^MT (RFC 8391) | one global index over d layers | none | none for message keys; a cut inside a subtree needs the upper-layer signature reproduced unchanged (l2-7) | nothing |
| LMS (RFC 8554) | 4-byte `q`; any q below 2^h verifies | none | none found | nothing in the RFC; the reference code implements reservation (`hss_reserve_signature`, S8) |
| HSS (RFC 8554) | one `q` per level; lower keys generated fresh | none | upper-level signing is randomized, so a lost stored signature cannot be remade safely (l2-7) | section 9.2 SHOULD: keep the second level in RAM and generate a new one at each restart, which abandons the rest of the old subtree |
| SP 800-208 modules | as LMS and XMSS | none | none | modules "should use [their] one-time keys sequentially" (7.2.2 fn 7); increment and store per request (8.1); a monotonic counter may select the key (9.1) |
| SHRINCS, unbalanced tree | 1-byte leaf height and index in the signature; length also reveals it | 16 or 17 bytes on every later signature per skipped index; past the last leaf the key signs statelessly at 5,777 bytes (E1) | none found | the specification forbids any counter change except one increment per signature and has no reservation text (S1, S2); its state guide accepts the highest of several disagreeing stores and names the cost, a larger signature |
| SHRINCS, balanced tree | as above | none, size is fixed by the depth (E1) | none found; the successor caps the tree at 2^32 leaves because the proof bound weakens with tree size, not with the pattern of use (S2) | as above |
| SLH-DSA (FIPS 205) | no index | not applicable | a limit on the number of signatures per key (2^64), no per-signature state | not applicable |
| Few-time compact paths (SHRIMPS; limited-use SLH-DSA sets) | no index | not applicable | depends on the total count over all devices, not on any index | state is a count; several devices by design (l2-8) |

"None found" means: no examined text conditions security on consecutive use, every verifier accepts any unused index (E1 for SHRINCS; RFC
8391 Algorithm 14 and RFC 8554 Algorithm 6a take the index from the signature), and the one size-dependent bound SHRINCS states depends on
the number of leaves in the tree, which a skip does not change.

## Prior art, and what is new

| Idea in the draft | Earlier text | What the draft adds |
|---|---|---|
| Commit the successor state before the one-time key is used; never refund | RFC 8391 4.1.9; RFC 8554 5.4.1; SP 800-208 8.1 and 9.1; IETF draft section 4; SHRINCS state rules | the same rule stated for PSBT flows: failed finalization, mempool rejection, replacement and several inputs per key (lines 102 to 106) |
| Reserve several indices with one durable write; discard the rest after a crash | McGrew et al. 2016, section 5; Cisco `hash-sigs`; IETF draft 5.9 | nothing new in mechanism |
| Keep a coarse upper bound; restart above it | the same reservation strategy seen from the store's side; SP 800-208 9.1 (monotonic counter); SHRINCS state guide ("use the highest of the n counters") | the bound is a height and one bound serves every key of the epoch |
| Tie index use to a clock; recover by waiting for the next window | IETF draft 5.8 (since February 2024), which also allows a replacement device to start in the next window; synchronized signatures (one signature per epoch) | block height as the clock, with the rule that the protected bound must cover heights on abandoned branches (line 153); credit that carries over while state is intact; restriction to the same signer |
| Do not trust the chain or a backup as evidence of unused indices | SHRINCS state rules; SHRINCS authors in issue 8 of their repository ("A recovering wallet cannot tell from blockchain state alone if a given epoch has been used before") | the unbroadcast-PSBT example (line 23) and the reorganization example (line 185) |
| Fresh keys, never a restored cursor | SHRINCS Restore sets the state to LOST; "The only way to do that is to generate the keys yourself" (Delving 2158 post 22) | line 82 states it as a registration rule |

New in this draft, as far as the texts above show: (1) block height as the reservation clock, with a correct treatment of
reorganizations, where the IETF text says only that time "must not be allowed to ever move backwards"; (2) a cumulative ceiling, so
that unused credit is kept
while state is intact and given up only at a cut; (3) the observation, implicit in "for each key", that one protected integer bounds the
cursor of every key under a schedule; (4) a wallet record that a signer must understand before it signs. None is a new cryptographic
result. Items 1 and 3 are useful engineering observations.

Not verified from a fetched source: the forward-secure signature literature (keys that evolve per time period) is an older relative of
the clock-bound idea. It is mentioned from memory only.

## What holds (tried to break, could not)

- Line 214's reading of the SHRINCS state rules is exact, at the pinned commit and at the successor (S1 lines 2988 and 2998; S2).
- The commit-before-use order of line 104 is at least as strict as every scheme text. The SHRINCS pin said "before returning"; its
  successor now says "before computing", which the draft already required.
- "A fresh signing invocation, including a retry ... needs a fresh slot" (line 106) is necessary for LMS, whose signing is randomized, and
  only conservative for XMSS and SHRINCS, whose signing is deterministic (E1). It agrees with SP 800-208's reason for never re-running a
  one-time signature (8.1 footnote 9).
- Skipping an index costs no validity and no security in any scheme examined (table above; E1).
- Discarding the unused remainder of an interrupted batch (line 105) is the rule of McGrew et al. section 5 and IETF draft 5.9.
- "Neither a static backup nor today's height suffices" (line 153) is correct and is stricter than the IETF text, which lets a
  replacement device start in the next window on the strength of its clock.
- Line 82 ("Only trusted creation of a genuinely fresh key permits initializing its cursor to zero") is the principle the SHRINCS authors
  state for their own recovery designs.
- Line 197 (no counter in a mnemonic) agrees with SHRINCS lines 2988 and 2990.
- The numbers in DISCUSSION.md lines 17 and 25 (34 indices after 30 intervals; capacity reached after 252 intervals with 256 slots)
  reproduce with the draft's `epoch.py` (E2 part B).
- Line 231 describes RFC 8554 section 9.2 accurately.
- For the keys that sign messages, a jump to an authenticated upper bound is the same argument as the SHRINCS state guide's "highest of
  the n counters" and SP 800-208's monotonic counter. No scheme was found in which that jump is unsafe for those keys. On SHRINCS leaf
  selection, 3,000 random histories with 47,492 cuts, replayed on both tree shapes, reused no leaf, and the negative control did (E6).

## Verdict on the claim

The claim under review is that the draft solves an important problem in post-quantum Bitcoin wallet state backup and recovery. On the evidence
above the claim is not supported as stated. The draft tells a wallet what to do when signing state is lost: refuse, fall back, migrate
and report. It does not recover the state, and for a lost signer it does not try to. It is careful and honest about its limits, but the
problem it solves is narrower than the claim, and most of what it specifies restates established practice.

**What the draft does solve.**
1. It writes down, as wallet rules, the discipline every stateful scheme already demands of a signer, and applies it to Bitcoin
   conditions the scheme texts do not discuss: a PSBT that never returns, a replacement transaction, several inputs under one key, and a
   reorganization that lowers a height-derived credit. This is a useful codification. Its rules match or exceed every text examined.
2. It defines a record with no counter in it that a signer can be required to understand. This is sound, and it is early: the draft
   assigns no descriptor for a post-quantum key (line 214), and hash-based keys have no public derivation ("we did not find a way that
   non-hardened derivation could work", Kudinov and Nick, S8), so a descriptor with one key per address would have to list every key.
3. It gives rules for reporting a migration per outpoint. These are wallet practice and independent of the signature scheme.
4. Mode 1 gives a conditional way for the same signer to resume stateful signing with the same keys after losing its cursor. This is the
   only part that addresses recovery of state.

**What it does not solve.**
1. Restoring from a static backup, which is the problem that makes stateful signatures hard for wallets. The draft's answer is a new seed
   and a sweep. That is the fallback that existed before the draft, and it is stricter and costlier than what the cited scheme offers
   (l2-4, E3).
2. Its own research question. Whether a coarse bound can be kept more reliably than the cursor is left open, and both NIST and the IETF
   draft point to the same hardware, a rollback-resistant monotonic counter, for the cursor itself (SP 800-208 section 9.1; IETF draft
   section 4). A signer that has such a counter needs mode 1 only when the per-key cursors are too many or too frequently written to
   live in it. SP 800-208 section 8.1 goes further and confines these schemes to Level 3 hardware modules that never export private
   keys, a model in which a seed backup cannot exist. Every wallet proposal discussed here, this draft included, works outside it.
3. Mode 1 cannot be used today. The one scheme the draft names forbids it, at the pin and at its successor, and no other scheme text
   grants the permission the draft requires (l2-1).
4. The allowance does not bound a wallet's signatures in the deployment the cited scheme documents (l2-2, l2-3).

**How the draft compares with the alternatives, event by event** (sizes for the cited scheme; "compact" means the stateful path):

| Event | SHRINCS as specified | Per-device identifier or subaccounts (proposed, Delving 2158 and 3666) | SHRIMPS (proposed, Delving 2355) | IETF time windows | This draft |
|---|---|---|---|---|---|
| Power fails after a reservation, state intact | next counter; one leaf wasted | same | not applicable | same | same rule, stated for PSBT flows |
| Cursor store lost, same signer | stateless for the affected keys, 5,777 bytes per input | stateless for old coins; fresh compact keys for new receipts | compact path again, about 2,564 bytes, within a bounded number of re-initializations | wait for the next window | mode 0: as SHRINCS. Mode 1: resume at C(U), 628 bytes per input in E2 part D, if a scheme permits it and the bound survived |
| Signer destroyed or replaced, seed restored | stateless for the affected keys; no migration required | fresh compact keys from the same seed; old coins spend statelessly once; the identifier must be backed up | compact path from any restored device | a new device starts in the next window | new seed and a sweep of every output, at least about 1,500 vbytes per output (E3) |

A stolen or copied signer is a key-exposure question that none of the scheme texts treats; there the draft's rule (new seed, sweep,
per-outpoint reporting) is the ordinary answer for any wallet.

The draft is as conservative as any entry in every row, and the most expensive in the third row, the event for which the per-device
identifier, subaccount and SHRIMPS proposals were written. Its one distinctive payoff is in the second row. After a cursor loss on the
same signer, mode 1 would return existing coins to stateful signatures: 628 bytes per input in E2 part D, against about 2,564 bytes
for the SHRIMPS compact path and 5,777 bytes for the stateless path. It is the IETF window recovery applied to a wallet. That payoff
depends on a slow schedule. With the draft's own example schedule a 256-slot key is exhausted once the epoch is 252 intervals old
(36,288 blocks), and mode 1 then recovers nothing.

**Where the idea could matter.** The SHRINCS state guide describes a hardware signer that keeps only a commitment to its counters and
leaves the counters on the host ("store a **commitment** to the state counters, and offload the raw state counters to an untrusted
*host* device", state guide line 59), and says of that design: "If the two media disagree on the current state ... then the stateful
path is not usable anymore" (state guide line 159). The loss of every current copy of the host's file then disables the compact path for every key
at once. A single protected height in the signer, bounding every key's counter through a public schedule, would let the signer re-base
all counters without moving a coin. That is constant protected state for an unbounded number of keys, and it is the strongest
argument for mode 1. The draft does not make it, because its examples assume one key per pool. The idea also has a natural home in the
scheme's own guidance: a second, coarse, robust storage medium, with the existing rule "use the highest of the n counters".

**Is the refusal to restore the old signing space after device loss right?** Yes. The IETF text allows a replacement device to start in
the next time window, which assumes a trustworthy clock and a dead predecessor. A consumer signer takes its height from a host, and its
owner cannot prove that a missing device is dead. A recovery that is wrong once can let anyone who sees both signatures forge. Fresh keys
need no such assumption and are the better tool, and the SHRINCS authors reached the same conclusion (S8). What the draft adds beyond
that refusal, a new seed even when no key is exposed, is the part that l2-4 questions.

**Importance.** As a contribution to the post-quantum debate the draft's value is the question it poses to scheme authors, "will you
permit a jump to an authenticated upper bound, and at what cost in signature size?", and the costs it asks every proposal to state
(DISCUSSION.md question 3, answered for SHRINCS in E3). As a solution to state backup and recovery it is a modest, conditional
improvement for one narrow event (the same signer loses its cursor and keeps its protected bound), built on a mechanism published in
2016 and extended to time windows in 2024, and gated on a permission that no scheme has given. A description that the evidence
supports would be: a wallet-layer policy record and signer discipline for stateful keys, with an experimental, scheme-gated,
same-signer recovery mode based on height-window reservation.

**What would raise its value.** Name the target deployment (one key per address, or one key per pool) and write the schedule guidance
for it; cite McGrew et al., SP 800-208 and the IETF draft; publish the size and fee tables; ask the SHRINCS authors whether a coarse
protected bound qualifies as a redundant storage medium; and separate the allowance as a recovery bound from the allowance as a spending
control, since only the first survives a stateless path.

## Outside my lens

- When signature size depends on the index, a host cannot size or fee a PSBT without knowing the signer's cursor for each key (l4).
- One inflated height admitted by the signer raises the ceiling and, in mode 1, every later cut; the IETF text names forward clock movement as a denial of service (l3).
- Mode 1's first condition (line 151, one schedule for every prior allocation) cannot be checked from the current record when a key is carried into a successor epoch with another schedule, which line 82 allows (l1).

SECRET none

C 0 / I 4 / M 6 / N 4
