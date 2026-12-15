**⚠ One Critical (l3-1: a changed or substituted governing record makes the mode 1 recovery cut reuse one-time indices) and five Important findings below.**

> **Disclosure (added by the review coordinator, not by the lens).** This lens did not run entirely on Claude Fable 5.2.
> Its session shows 118 model turns on Fable 5.2 (claude-fable-5-2), then 40 on Claude Opus 4.8 (claude-opus-4-8).
> At 2026-12-15 17:55 UTC an Anthropic safeguard refused one Fable request with the message "This request triggered
> restrictions on violative cyber content and was blocked under Anthropic's Usage Policy." The harness then continued the
> session on Opus 4.8 (https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback). The lens was doing
> attack analysis of this draft (the l3-4 twin-record grind and the randomized index-reuse checks), nothing outside the
> review's scope. The lens's own text below is unchanged, including its own note about the model identity.

# review-bip-epochs-1215, lens l3 (attacker): "Wallet Epochs for Stateful Signatures" draft at 5af0ff3d1d4f
Model: Fable 5.2 (claude-fable-5-2), max effort. Round 1. Lens question: with the draft followed exactly, what can an attacker achieve?
(Note: this session's runtime model identity is reported as Opus 4.8 / claude-opus-4-8; the Fable 5.2 label follows the brief's stated lens
identity. Flagged to the coordinator for attribution reconciliation.)

Target: <local>/l3 (clone of the fixed repo, HEAD 5af0ff3d1d4fb6b00b9a3cfcbd5ed3d479da5bf0). All line numbers are
`bip-XXXX.md` at that commit unless a file is named. Scratch scripts and fetched sources live under <local>/l3/_l3/.
Report written for an outside expert reader; the draft's author is "the author"/"bg002h". No wallet secrets are in scope.

## Findings

### l3-1 (Critical): the mode 1 cut is computed from whichever record the device holds at recovery; only a bare height is protected, so a changed schedule reuses one-time indices

Grade note: Critical because the only concrete construction the draft gives (line 155, "record a protected maximum admitted height") together
with the cut rule (line 157, "set the cursor to C(U)") is a conforming path that reuses a one-time index whenever the record governing the
key differs at recovery from the record the admissions were made under. A strict reader of the precondition on line 151 is safe; the reader
who implements the printed example is not. Reusing a one-time index is the exact event the severity table names as Critical.

Quoted (bip-XXXX.md):

- line 151: "Every prior allocation under the key used the same authenticated schedule. No use outside that schedule was possible."
- line 153: "An independently protected upper bound U covers **every height ever admitted** for reservations and earlier recovery cuts, including heights on abandoned branches."
- line 155: "For example, a non-clonable signing controller can record a protected maximum admitted height before issuing any slots for a new credit interval. It can store the upper end of the admitted interval in advance, truncated to the height range. That bound must survive loss of the cursor."
- line 157: "The signer MUST durably set the cursor to C(U), preserving or advancing the protected bound to U, before opening the new session."
- line 159: "Every old index i was admitted at some h with `i < C(h)`. Since `h <= U` and C is monotone, `i < C(U)`."

Defect. U is a height. A height bounds indices only through one particular C, and C is defined by the record (start, period, initial, rate,
last). The proof on line 159 uses the same C twice: once for the old admissions and once for the cut. Nothing in the text makes the device
use, at recovery, the record that the old admissions were made under. The only construction the draft offers (line 155) protects the height
and nothing else. The first bullet (line 151) states the needed fact as something the device must "establish", but a device that has just
lost state cannot establish it from a height, and the text names no protected datum from which it could.

Attacker's route. The attacker needs the device to recover under a record whose ceiling at U is lower than the ceiling the indices were
issued under. Four ways to get there, none of which touches U:

1. Substitution at re-enrolment. Cursor and registration are in the same store and are lost together (the usual case: one flash region, one
   database). The host re-supplies "the" record. It supplies one with the same two descriptors (so the same `policy` field) and a slower
   schedule. The check bytes are self-consistent, the decoder accepts it, `match()` passes. The owner is asked to re-verify a schedule he or
   she last looked at when the wallet was created.
2. Rollback to an authentic older epoch. A backup restore (the draft's own motivating event, line 23) brings back the registration of
   epoch 6 while the keys were last used under epoch 7. Epoch 6 is authentic and was once authorized by the owner.
3. Successor epoch with retained keys and a slower schedule. Line 82 allows a successor to keep existing keys ("Existing keys retain all
   prior consumption and restrictions"; independent keys are only a SHOULD). A device that keeps one current record per pool then holds only
   the slower schedule at recovery time. No attacker is needed; a tightening renewal is enough.
4. A later `start`. Any record whose `start` exceeds U gives C(U) = 0, a reset to index 0.

Executed (reference code only; the script is `_l3/scripts/a1_schedule_substitution.py`, 62 lines, it calls `Epoch.decode`, `match`, `reserve`
and `recover` from bip-XXXX/epoch.py on the first vector):

```
$ python3 -B _l3/scripts/a1_schedule_substitution.py <local>/l3
== honest history under the enrolled record A (worked example) ==
record A id      : 5b9e5ddb639dc831511997f677961a57a1c55965f2d7eda1773b58dec744b0ba
indices used     : 0..33 cursor 34
protected bound U: 904320 (a bare height, as in the draft's example construction)
honest cut C_A(U): 34

== cursor and registration lost together; U survives ==
A1 same descriptors, period 144 -> 1440
   decodes: yes   policy field unchanged: True   id: 79ce74ae4aef28d9...
   cut C'(U) = 7   next reservation at height 905760 uses index 7   REUSED: True
   indices re-issued if the signer keeps going to its old cursor: 7..33
A2 same descriptors, start 900000 -> 904000
   decodes: yes   policy field unchanged: True   id: 0ff1d74237b73b5e...
   cut C'(U) = 6   next reservation at height 904432 uses index 6   REUSED: True
   indices re-issued if the signer keeps going to its old cursor: 6..33
A3 same descriptors, start in the future (905000)
   decodes: yes   policy field unchanged: True   id: 554ccd04244413e1...
   cut C'(U) = 0   next reservation at height 905000 uses index 0   REUSED: True
   indices re-issued if the signer keeps going to its old cursor: 0..33
A4 older epoch 6 of the same pool, slower schedule
   decodes: yes   policy field unchanged: True   id: 6d96a36242734b3e...
   cut C'(U) = 8   next reservation at height 905040 uses index 8   REUSED: True
   indices re-issued if the signer keeps going to its old cursor: 8..33

== the same U with the record it was earned under is safe ==
C_A(U) = 34 > last used index 33
```

Each reused index is a second signature under one one-time key, on a different message. For a Winternitz-type key that is the event the
whole draft exists to prevent.

What the text prevents: line 78 ("The device MUST protect the resulting binding against rollback and substitution") and line 151, read
together and strictly, forbid all four routes. What it leaves open: neither sentence says that the binding must be as durable as U, that U
is meaningless without it, or that recovery must be refused when the binding was re-created after the loss. The example on line 155 is
what an implementer will copy, and it is unsafe as printed. This is graded Important and not Critical for that reason only: a strict
reader is safe, a literal reader of the example is not. `Epoch.recover()` in epoch.py has the same shape: its inputs are the record
in hand and a height.

Proposed replacement text.

Line 151, replace the bullet with:

> * Every prior allocation under the key was made under one record, and the protected store names it. For each covered key the protected
>   store MUST hold the full record identifier under which slots were admitted, together with the bound below. The signer MUST refuse
>   recovery if the record now registered for the key has a different identifier, if the key was ever admitted under a second record, or
>   if the registration was created or restored after the cursor was lost. No use outside that record's schedule was possible.

Line 155, replace the paragraph with:

> For example, a non-clonable signing controller can keep, for each record, the record identifier and a protected maximum admitted height,
> and raise the height before issuing any slots for a new credit interval. It can store the upper end of the admitted interval in advance,
> truncated to the height range. A height alone is not a bound on indices. The same height gives a lower ceiling under a record with a
> later start, a longer period, a smaller initial value or a smaller rate. A controller can avoid that dependency by protecting the
> largest ceiling value C(h) it has ever admitted for the key, and cutting to that value. The protected values must survive loss of the
> cursor. If the cursor store and the protected store can be rolled back together, this construction is insufficient.

Line 157, replace the first sentence with:

> The signer MUST durably set the cursor to C(U), computed under the record whose identifier is held in the protected store, or to the
> protected ceiling value if one is kept, preserving or advancing the protected bound, before opening the new session.

Fix check (executed). 200,000 random histories for one key with one to three records that change between reservations; the adversary picks
the record presented at the cut. `by-height` is the draft's rule, `by-ceiling` cuts to the protected ceiling value, `boundid` refuses
unless the presented identifier is the only one the key was ever admitted under:

```
$ python3 -B _l3/scripts/a1_fix_check.py <local>/l3 200000
trials 200000
height_reuse                 931
ceiling_reuse                0
boundid_reuse                0
boundid_refused              99259
height_same_record_reuse     0
same_record_trials           96996
```

The draft's rule reuses an index in 931 histories, all of them histories where the record changed. Both proposed rules reuse none. With a
single record throughout (96,996 histories) the draft's rule is also clean, which agrees with line 159 and the Lean model: the proof is
right, its single-schedule premise is what the text does not secure.

### l3-2 (Important): the tip height is the only chain input to the allowance, and the text does not require it to be authenticated

Quoted (bip-XXXX.md):

- line 86: "For a validated tip height H, the exclusive ceiling C(H) for each key is"
- line 126: "The signer MUST use a current view from a trusted validating node or equivalent local validation for the ordinary-payment checks. A
  hardware device relying on a node SHOULD authenticate a response bound to a fresh challenge, the complete signing request, the network,
  the tip hash and the relevant input state. [...] If the signer cannot establish its required view it MUST refuse ordinary signing."
- line 128: "A height supplied by a PSBT alone is insufficient."
- line 153: "U covers **every height ever admitted** for reservations and earlier recovery cuts, including heights on abandoned branches."
- line 193: "The schedule makes the bound enforceable by a cooperating signer."

Defect, four parts.

(a) Authentication is a SHOULD. A hardware signer reaches its node through the host. With the SHOULD not taken, the "trusted validating
node" is whatever the host relays, and the device is still conforming. Line 128 rules out one carrier (a PSBT field) and no other.

(b) The list of things the response is bound to omits the tip height. C(H) reads the height and nothing else from the chain. A block header
does not contain its height. A device that authenticates exactly the listed items holds an authentic tip hash and takes the number that
decides the allowance from an unauthenticated side channel.

(c) The MUST on line 126 is scoped to "the ordinary-payment checks" and the refusal to "ordinary signing". The deferred-payment operation
(line 114) keeps "signature accounting", which needs H, but no sentence says where H comes from when the ordinary view is not required.

(d) One accepted false height is permanent. The ceiling is cumulative, so every slot up to C(H_false) is released at once ("Unused credit
permits bursts", line 96). In mode 1 the protected bound must then cover that height for ever (line 153), so a later cut lands at
C(H_false): the capacity below it is discarded and no credit returns until the real chain passes H_false. A height at or above the
saturation point exhausts the key.

Executed (reference code, first vector; script `_l3/scripts/a2_height_input.py`):

```
$ python3 -B _l3/scripts/a2_height_input.py <local>/l3
== part 1: one accepted false height (record A, worked example) ==
honest tip 904320: ceiling 34 of N=65536
false tip +1 day   (144 blocks)      h=    904464: ceiling     35  slots released at once      1  | mode 1 later: cut lands at 35; next credit needs a real tip >= 904608
false tip +1 year  (52,560 blocks)   h=    956880: ceiling    399  slots released at once    365  | mode 1 later: cut lands at 399; next credit needs a real tip >= 957024
false tip +10 years                  h=   1429920: ceiling   3684  slots released at once   3650  | mode 1 later: cut lands at 3684; next credit needs a real tip >= 1430064
false tip first height with C = N    h=  10336608: ceiling  65536  slots released at once  65502  | mode 1 later: recover() raises: exhausted
false tip 2^32 - 1                   h=4294967295: ceiling  65536  slots released at once  65502  | mode 1 later: recover() raises: exhausted
```

What the attacker gets. A compromised host, or a thief who holds the device and its PIN and therefore chooses the node, sends one large
height. The schedule stops limiting anything: 65,502 slots are available in the example, each good for one transaction up to `max_debit`.
The index-ordering guarantee is not affected (U follows the lie, so the cut stays above every used index). The damage is to the limit the
schedule was registered to enforce, and to availability: in mode 1 the lie can never be taken back.

What the text prevents: a careful implementation that takes the SHOULD and adds the height is safe against a host that is not the node.
What it leaves open: (a) to (d) above, and any plausibility check on the number itself.

Proposed replacement text for line 126:

> The signer MUST take the tip height used for C(H), the tip hash and the state of every input from its own validation or from a node it
> authenticates. A device relying on a node MUST verify a response bound to a fresh challenge, the complete signing request, the network,
> the tip hash, the tip height and the relevant input state, under a node key enrolled through the same trusted channel as the record. An
> unauthenticated response is no response. This applies to every operation that reserves a slot, including a deferred payment. A challenge
> prevents replay of an old response. It cannot make a stale node current. If the signer cannot establish its required view it MUST refuse
> to reserve.

and two added sentences at the end of the "Block-height allowance" section (after line 98):

> One accepted false height releases every slot up to its ceiling and, in mode 1, raises the protected bound for good. A signer SHOULD
> refuse a tip that is higher than the last height it accepted by more than a configured margin unless it has verified proof of work for
> the gap, and SHOULD treat a tip lower than a height it has accepted as evidence of a stale or dishonest source.

If the author prefers to keep authentication optional, line 193 should then say that the bound holds only against parties who cannot
influence the signer's height, and line 204 should list the height source next to "Another holder of the seed".

### l3-3 (Important): "all inputs belong to the epoch" and "mixed-policy is outside this profile" have two readings that differ on whether a mixed transaction is signed

Quoted (bip-XXXX.md):

- line 116: "For ordinary and deferred payments, version 1 requires all inputs to belong to the registered epoch and signatures to commit to all inputs and outputs."
- line 122: "Mixed-policy transactions are outside this payment profile."

Two readings, both reasonable, with opposite safety outcomes:

- Reading A (refuse): a transaction with any input outside the epoch is not a version 1 payment, so the signer refuses to sign it.
- Reading B (sign, cap not applied): a mixed transaction is "outside this payment profile", so the profile's debit computation on line
  119 is not the check that governs it; the device may sign it under whatever other handling it has, and the per-transaction cap, which is
  defined only for this profile, does not apply.

Under reading B an attacker who adds one tiny foreign input to a transaction removes the debit cap entirely. Executed (reference debit,
first vector, cap 250,000 sat; script `_l3/scripts/a3_mixed_inputs.py`):

```
$ python3 -B _l3/scripts/a3_mixed_inputs.py <local>/l3
transaction: {'inputs': [('epoch', 1000000000), ('foreign', 1000)], 'outputs': [('attacker', 999990000)], 'fee': 11000}
the same payment without the foreign input:
    refused by the reference debit(): debit cap
reading A: REFUSED: an input is outside the registered epoch
reading B: SIGNED outside the profile: debit check not run; 1000000000 sat of epoch funds leave in one transaction (cap 250000)
```

Line 37 ("A signer MUST reject conflicting registrations or aliases that could allocate independently from the same space") and line 102
("Group required signatures by actual key") constrain key use, not input membership, so neither closes reading B. The reference code does
not decide it either: `debit()` is documented "Caller validates the transaction and change membership" (epoch.py line 127), so the
membership rule lives only in the prose.

Proposed replacement text for line 122, last two sentences:

> A transaction that spends any input not derived from the registered epoch is not a version 1 payment. A signer enforcing this epoch
> MUST refuse to produce any signature for such a transaction under this record, whether ordinary or deferred; it does not sign part of a
> mixed-policy transaction under this record and the rest under another. A migration to another policy is an external debit.

### l3-4 (Important): the four check bytes are not the only field an untrusted host can grind; a second record with identical owner-verified fields and the same check bytes is cheap

Quoted (bip-XXXX.md):

- line 70: "| 108 | 4 | check | First four bytes of the record identifier |"
- line 78: "At enrollment the owner MUST verify the spending paths, change policy, amounts, schedule and recovery mode through a trusted channel."
- line 205: "Four checksum bytes detect accidental corruption. They do not prevent an attacker from replacing the record."
- line 220: "the first record has identifier `5b9e5ddb...` and ends in the four bytes `5b9e5ddb`."

The draft is right that four bytes do not authenticate against a replacement (line 205). The attacker-relevant point the draft does not
make is that the check bytes equal the first four bytes of the identifier, so a host can hold the check bytes constant while it grinds a
field the owner is not told to compare. The record identifier (line 72) covers the whole body, but the human verification list on line 78
does not include the epoch number, the depth, the reserved byte's neighbours, or the identifier's remaining 28 bytes. A device that shows
the owner only "the spending paths, change policy, amounts, schedule and recovery mode" shows the same screen for the authentic record and
for a ground twin that differs only in a field not on that list.

Executed. 2^32 work per target on 22 cores found, in 27 seconds, a record with the same genesis, descriptor pair (policy), start, period,
initial, rate, last, max_debit and recovery as the published first vector, the same four trailing check bytes `5b9e5ddb`, and a different
`depth` and epoch number (script `_l3/scripts/a6_check_grind.py`, output `_l3/out/a6.txt`):

```
authentic wire : 575345010f91...000601005b9e5ddb
forged wire    : 575345010f91...000101005b9e5ddb
authentic id   : 5b9e5ddb639dc831511997f677961a57a1c55965f2d7eda1773b58dec744b0ba
forged id      : 5b9e5ddb0be1537555685ce1561a54948b02a7dbb1b7ea0a71c2398b53edef0e
check bytes    : 5b9e5ddb == 5b9e5ddb True
fields changed : {'epoch': (7, 936064521), 'depth': (6, 1)}
hashes tried   : about 876609536 in 27.2 s on 22 workers
```

`depth` is the confirmation threshold for reporting a migration (line 67): a host that substitutes depth 1 for the registered 6 makes the
wallet report funds migrated after one confirmation, which a reorg can undo (line 167 then forces a status reopen, but the user may have
already acted). The point for this lens is narrower than l3-1's substitution: the four "check" bytes give an attacker a free handle to keep
constant while grinding, so a user who was told "check the record ends in 5b9e5ddb" (line 220 invites exactly this) gets no protection.
Graded Important because the only defence is the full identifier comparison on line 78, which the draft states but then partly undercuts
with line 220 and with a verification list that is narrower than the record.

Proposed additions:

- Line 78, after the first sentence, add: "The trusted-channel verification MUST cover the full 32-byte identifier, not a prefix or the
  four check bytes, and MUST include the epoch number, depth and recovery mode. The four check bytes share their value with the first four
  bytes of the identifier and MUST NOT be presented as a thing to compare by eye."
- Line 220, replace "ends in the four bytes `5b9e5ddb`" with "has check bytes `5b9e5ddb`, which are the first four bytes of that
  identifier and detect only accidental corruption".

### l3-5 (Important): several valid records bind to the same descriptor pair and the text does not say which governs a request or that a successor retires its predecessor

Quoted (bip-XXXX.md):

- line 82: "A successor within one pool MUST use a greater epoch number without wrapping and a separately authorized registration. Existing keys retain all prior consumption and restrictions."
- line 35: "An epoch number is local to its pool. Changing it gives no authority over previous outputs."
- line 78: "the device MUST independently check the network, both descriptors, the policy commitment and the full record identifier against the authenticated registration."

The signing checks on line 78 authenticate the record the host presents against *an* authenticated registration. They do not say a device
keeps only one registration per key, nor that registering a successor invalidates the predecessor, nor which registration applies when a
request could match more than one. The draft's own three valid vectors show the ambiguity is concrete: all three commit to the same
descriptor pair and the same genesis, two of them carry the same epoch number 7, and their caps, ceilings and recovery modes differ.

Executed (`_l3/scripts/a5_record_selection.py`):

```
== the three valid vectors ==
vector 0: epoch 7  policy a5456d2834af6c5d...  max_debit 250000  C(904320) = 34  N = 65536  recovery 1
vector 1: epoch 0  policy a5456d2834af6c5d...  max_debit 0  C(904320) = 8  N = 8  recovery 0
vector 2: epoch 7  policy a5456d2834af6c5d...  max_debit 250000  C(904320) = 3884029119181695  N = 18446744073709551616  recovery 0
same descriptor pair  : True
epoch numbers         : [7, 0, 7] (vector 0 and vector 2 are both epoch 7)
== a 'successor' that lowers the limits does not retire its predecessor in the text ==
predecessor epoch 0: max_debit 0 (no cap)
successor   epoch 7: max_debit 250000
request citing the predecessor after the successor was registered: debit 100000000 allowed
```

Attack: the owner tightens a pool by registering a successor epoch with a lower cap or a slower schedule. A compromised host keeps
presenting the looser predecessor (still authentic, still on file). Nothing in the text requires the device to prefer the successor or to
have discarded the predecessor, so the tightening never takes effect. This is distinct from l3-1 (which is about the recovery cut): here no
state is lost; the host simply chooses among several live registrations.

Proposed replacement text, add to the Registration section after line 82:

> A device MUST keep at most one active registration per covered key at any time. Authorizing a successor MUST retire every earlier
> registration for the same key: the device MUST refuse to sign under a retired record. If two authenticated registrations could apply to
> one request, the device MUST use the one with the greatest epoch number and refuse if that is ambiguous. Retained earlier records are
> watch-only (see Backward compatibility).

### l3-6 (Important): a batch reservation has no bound tied to the transaction's need, so one abandoned batch can burn all currently available credit

Quoted (bip-XXXX.md):

- line 103: "A batch can reserve multiple slots for one key."
- line 104: "Before any one-time secret is used, durably and irreversibly commit the successor cursor, or exhaustion ... "
- line 105: "On interruption discard all unreturned reservations, including unused ones. A subsequent operation starts at the committed successor."

The spec leaves the batch size for the implementer to choose: nothing ties `count` to the number of signatures the presented transaction
actually needs. Because the successor cursor is committed before signing (line 104) and every reserved index, used or not, is discarded on
interruption (line 105), a single reservation that is then abandoned advances the cursor past every slot it named. This is a denial of
service by burning slots, item named in this lens.

Executed (reference `reserve`, first vector; script `_l3/scripts/a7_debit_and_slots.py`):

```
== (2) one batch commits every remaining slot ==
reserve(H, 0, 65536) -> [0, 65536)   (ceiling here C(H) = 65536)
the draft commits 'successor' BEFORE signing (step 3); on interruption all are discarded (step 4).
committed cursor after one interrupted batch: 65536 => key exhausted: True
reference reserve() signature: reserve(self, height, next_index, count=1)
```

At a real height the batch is bounded by the current ceiling C(H), so one abandoned batch burns all credit available right now and forces a
wait for the next interval; repeated, it keeps the key permanently starved. Combined with l3-2 (a false saturation height), one request
exhausts the key outright, as the trace above shows at the saturation height. A compromised host that can get a multi-input transaction
approved, or a device that reserves more than it signs, triggers this; the draft neither forbids over-reservation nor bounds a batch.

This fails partly closed (it burns capacity, it does not reuse an index or move funds), so it is not Critical; it is graded Important as an
"implementer must choose" gap (the maximum batch size is undefined) that enables a DoS.

Proposed replacement text for line 103, second sentence:

> A batch MAY reserve multiple slots for one key, but the count MUST equal the number of distinct one-time signatures the transaction being
> authorized requires under that key. A signer MUST NOT reserve, or commit a successor past, more slots than it is about to sign. It SHOULD
> rate-limit reservations that are not followed by a released signature.

### l3-7 (Minor): `max_debit` is a plaintext satoshi amount in a record meant to be exchanged, leaking a per-transaction wealth/behaviour hint

Line 66 ("| 96 | 8 | max_debit | Per-transaction debit cap in satoshis, zero for no cap |") and line 205 ("The record, descriptors and
identifiers can correlate addresses, reveal holdings and disclose recovery plans. Exchange them privately."). Line 205 covers correlation
and holdings generically, but does not call out that `max_debit`, `initial`, `rate` and `depth` are plaintext integers: a counterparty who
receives an export (the record travels with the descriptors, line 43) reads the exact per-transaction ceiling and the credit schedule, which
bound and profile the owner's spending even before any address is observed on chain. Add to line 205: "The schedule, debit cap and depth are
plaintext and reveal spending limits and velocity directly."

### l3-8 (Minor): without a trusted time source the work to forge a long future header chain is bounded, not proportional to its length

Line 206 ("Manufactured headers have an expected cost in work.") and line 128 ("verify ... with the necessary difficulty and time context
... compare accumulated work"). The claim on line 206 is true but a reader may over-read it as "a longer forged chain costs proportionally
more work". Under Bitcoin's retarget clamp (Bitcoin Core v30.0 `src/pow.cpp` lines 56-60: `nActualTimespan` is clamped to
`[nPowTargetTimespan/4, nPowTargetTimespan*4]`), a verifier with no trusted clock cannot reject future timestamps, so a forger takes the
full factor-4 difficulty drop at every retarget. Executed (`_l3/scripts/a2_height_input.py`, part 2): the cost to forge m headers starting
one block before a retarget converges to about 673 blocks at the checkpoint difficulty for any m (144, 2016, 52,560, 525,600, 9,436,608 all
give 673.0). Line 128 already requires "time context", so the draft is self-consistent for a device with a clock; the gap is that it never
states a trusted time source is required. Suggest line 128 add: "A device without a trusted time reference MUST NOT accept a header chain as
evidence of a height, because the difficulty retarget lets a forged future chain be produced at a cost that does not grow with its length."

## What holds (attacks I tried and the draft defeats)

- Cursor rollback / stale restore: an older backup that says an index is still free does not advance the cursor; line 82 ("A restored or
  imported record MUST NOT be taken as evidence of a never-used key") and line 105 defeat the straightforward replay. Confirmed against
  `test_stale`/`test_understated_high_water_mark` in test_epoch.py.
- Reorg that LOWERS the ceiling: line 98 keeps the cursor and suspends reservations; the reference `reserve` raises on the lowered height
  (test_reorg). An attacker feeding a lower tip gets only a temporary reservation freeze, no index reuse.
- Change-output spoofing to shrink debit: line 119/122 count only outputs "independently verified as change" under the registered change
  policy; an attacker cannot build a change output under the owner's change descriptor without the owner's key. Fails closed.
- Fee games on the cap: "Debit includes the fee" (line 122) and the worked example (line 187) count fee against the cap; a fee bump at the
  expense of change is caught by the reference `debit`.
- RBF / retry churn for free slots: line 106 item 5 makes every fresh invocation (including a replacement) consume a fresh slot and
  re-transmission of unchanged bytes consume none; a replacement cannot recover the original's slot.
- Self-payment to dodge the cap: line 122 counts a self-payment to a receive address as a debit, so it is bounded by `max_debit` (a7 output).
- Device cloning choosing the same next index: the draft does not claim to prevent this; lines 203-204 state the wire format "provides no
  durable storage or mutual exclusion" and make exclusivity a precondition the record does not supply. `test_false_exclusivity` shows two
  clones pick the same cut by design. Honest non-guarantee, not a defect in the text.
- Identifier forgery to impersonate a different policy: the identifier covers the full 108-byte body (line 72); a second-preimage on all 32
  bytes is infeasible (only the 4 check bytes are grindable, see l3-4).

## Outside my lens (ungraded, for other lenses)

- l4 (protocol): line 58's single `genesis` field cannot distinguish two custom signets. In Bitcoin Core v30.0 `kernel/chainparams.cpp`
  the signet genesis block is created unconditionally (line 485) regardless of `signet_challenge`; only the p2p magic and challenge differ.
  All signets therefore share genesis hash `00000008819873...`, so the network field does not separate distinct custom signets.
- l1 (safety/model): `Epoch.lean`'s `cut` constructor computes `bound s u` with the SAME `Schedule s` as the `commit` steps, baking in the
  single-schedule premise that l3-1 shows the prose does not secure. The model is sound; its hypothesis is stronger than the text guarantees.
- l5 (interop): `Epoch.decode`/`match` accept any self-consistent record and do not constrain `epoch` or `depth` beyond range, so several
  distinct records bind to one descriptor pair (l3-5's data); a second implementer needs a selection rule the prose does not give.

SECRET none


## Counts

C 1 / I 5 / M 2 / N 0
