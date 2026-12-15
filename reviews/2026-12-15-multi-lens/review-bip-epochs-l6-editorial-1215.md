**⚠ 0 Critical, 5 Important. Not ready to post as a BIP draft; ready as a first sketch for the mailing list once l6-2 and l6-1 are fixed. l6-1: the rules that keep a one-time index from being used twice (ceiling check, commit before use, use at most once) are not written with the draft's own MUST keywords. l6-2: ten of the twelve invalid test vectors are the wrong length, so a decoder that checks only the length passes the whole reference suite. l6-3: four accept-or-reject rules hang on undefined words. l6-4: "pool" is undefined, so the MUST that orders epoch numbers cannot be implemented. l6-5: an export is called ordered and separable at once, and no encoding is defined for it.**

# Review of the draft BIP "Wallet Epochs for Stateful Signatures": BIP format and readiness (lens l6, round 1)
Model: Fable 5.2 (claude-fable-5-2), maximum effort. One of six parallel review lenses; this one covers format, normative language, terms, internal consistency, the worked example and the companion documents only.

## Verdict

**As a BIP draft: not ready. As a first sketch put to the mailing list for discussion: ready once l6-2 and l6-1 are fixed.** BIP 3 has both steps: an idea and then "a first sketch of the proposal" go to the mailing list (bip-0003.md lines 204-221), and a finished draft goes to the BIPs repository as a pull request (lines 233-237). All five Important findings stand between this text and the second step. For the first step the two cheap ones are enough (l6-2 is a file and a test, l6-1 is a rewording), provided the post names the choices of l6-3, l6-4 and l6-5 as open questions. This verdict covers format and readiness only. The other five lenses judge the substance.

Format is not the obstacle. The preamble and the section set pass every mechanical check of BIP 3, and the BIPs repository's table and link scripts accept the file once a number and a date are filled in (see "What holds"). Its typo check fails on one word (l6-20).

What a skeptical expert would object to first, in the order a reader meets it:

1. "What can I implement?" The draft adds no signature algorithm (line 19), assigns no descriptor for a post-quantum key (line 214) and calls its new mode experimental (line 147), and by its own account the one scheme it names rules that mode out (line 214). `Type: Specification` means implementations can comply; today only the codec can (l6-13). The post should say so in its first paragraph, not at line 214.
2. "What is the schedule for?" The Motivation never says why signing capacity should follow block height (l6-9).
3. "Do the vectors work?" Ten of the twelve invalid vectors are the wrong length. A decoder that checks nothing but the length passes the whole reference suite (l6-2). Anyone who prints the length of each vector, or the reason for each rejection, sees it at once, and it costs trust out of proportion to the fix.
4. "Where is the rule that forbids reusing an index?" It is an imperative in a numbered list. None of the 42 sentences with MUST or MUST NOT states it (l6-1).
5. "What is a pool, and what does the epoch number do?" The first is never defined. The second has no behaviour that can be implemented, and the title is built on it (l6-4). Five more rules leave a choice to the implementer (l6-3, l6-5).
6. "Is this one BIP, and is it settled?" Eight topics in one document, two record fields unrelated to one-time indices (l6-13), and a discussion brief that asks whether one rule the draft states with MUST, and the whole of mode 1, should be there at all (l6-12).

Suggested order of work: l6-2 and l6-1 before any post; l6-9, l6-12 and l6-18 next, because they shape the post itself; then l6-4, l6-3 and l6-5, which need the author's decisions and can be informed by the replies.

| Id | Grade | Finding | Where |
|---|---|---|---|
| l6-1 | Important | The index-safety rules are not written as requirements | lines 31, 39, 45, 96, 98, 102-106, 116, 149 |
| l6-2 | Important | Ten of twelve invalid vectors are the wrong length; the suite passes a length-only decoder | `vectors.json`, `test_epoch.py` 30-33 |
| l6-3 | Important | Accept-or-reject rules hang on undefined words | lines 43, 74, 147, 155 |
| l6-4 | Important | "Pool" is undefined; the epoch ordering rule cannot be implemented | lines 35, 82 |
| l6-5 | Important | An export is called ordered and separable; no encoding is defined | lines 43, 45, 72 |
| l6-6 | Minor | Requirements on people or on unobservable properties | lines 37, 43, 78, 108, 114, 126, 128, 143, 157, 163-167 |
| l6-7 | Minor | Vocabulary and role names without definitions | throughout |
| l6-8 | Minor | One word, two meanings | line 39 against 182-183, and others |
| l6-9 | Minor | The Motivation gives no purpose for the schedule | lines 23-27, 193 |
| l6-10 | Minor | Code blocks and the record table are cut off on a phone | lines 4, 5, 50, 52, 92, 93, 119, 55-70 |
| l6-11 | Minor | The author address cannot receive mail | line 5 |
| l6-12 | Minor | Companion documents ask what the draft fixes with MUST | `DISCUSSION.md` 42-46, `README.md` 20 |
| l6-13 | Minor | Scope and type | lines 19, 80, 147, 214 |
| l6-18 | Minor | No related-work entry; no scheme is named | lines 214, 231 |
| l6-14 | Nit | Conventions of the BIPs repository | links, file name, licence |
| l6-15 | Nit | Two overstatements in `DISCUSSION.md` | `DISCUSSION.md` 19, 27 |
| l6-16 | Nit | Worked example wording | lines 185, 220 |
| l6-17 | Nit | The note on AI assistance is in `README.md` only | `README.md` 44 |
| l6-19 | Nit | Ten one-line conclusions without their case | lines 112-206 |
| l6-20 | Nit | One word fails the BIPs repository's typo check | line 155 |

## Scope and method

- Target: repository `bg002h/bitcoin-wallet-epochs` at commit `5af0ff3d1d4fb6b00b9a3cfcbd5ed3d479da5bf0`, read-only. Files: `bip-XXXX.md` (the draft), `README.md`, `DISCUSSION.md`, `bip-XXXX/epoch.py`, `bip-XXXX/test_epoch.py`, `bip-XXXX/vectors.json`, `bip-XXXX/Epoch.lean`.
- Line numbers are those of `cat -n bip-XXXX.md` at that commit (235 lines) unless another file is named. Quotations are verbatim, except that Markdown link targets are left out and "[...]" marks an omission.
- The one question of this lens: is the draft ready for a bitcoin-dev mailing-list post as a BIP draft, and what would a skeptical expert reviewer object to first?
- Authoritative texts were fetched and grepped, not recalled: BIP 3 (`bip-0003.md`, version 1.4.0, Status Deployed) and the BIPs repository at commit `c1adae92e056679a24d0849d46a9909e5f3cbf93` (2026-12-09); RFC 2119 and RFC 8174 from rfc-editor.org. BIP 2 is Closed in the repository README, so BIP 3 is the process in force.
- Every number below comes from a script that was run; the scripts are in the reviewer's scratch directory `l6-scratch/scripts/` and are small enough to re-create from the descriptions given.
- Grades: Critical (following the text lets a conforming implementation reuse a one-time index, sign outside the policy or lose funds, or a stated guarantee is false); Important (a real defect, or an ambiguity where two reasonable readings give different security or interoperability outcomes); Minor (fails closed, or unclear text with one reasonable reading); Nit (wording). Out of scope for this lens, and left to the other five: index-safety proofs, post-quantum scheme fit, attacks, Bitcoin protocol facts, clean-room codec interoperability.

SECRET none

## Findings

### l6-1 (Important) The rules that carry the index-safety guarantee are not written as requirements under the draft's own convention

Quoted lines.

- Line 31: "The words MUST, MUST NOT, SHOULD and MAY have their meanings in [RFC 2119] and [RFC 8174] when written in capitals."
- Line 98: "Reserving k consecutive slots (k > 0) at cursor n requires `n + k <= C(H)`. It consumes exactly `[n, n+k)`."
- Line 96: "The signer's next index advances only by irreversible reservation or the recovery operation below."
- Line 104: "Before any one-time secret is used, durably and irreversibly commit the successor cursor, or exhaustion, and any protected recovery bound required below. If the commit result is ambiguous, release no signature."
- Line 105: "Use each reserved index at most once. On interruption discard all unreturned reservations, including unused ones. A subsequent operation starts at the committed successor. Never resume a snapshot of an in-progress signing session."
- Line 106: "A fresh signing invocation, including a retry or a replacement, needs a fresh slot."
- Line 149: "A device that still has exclusive control but has lost its cursor may recover only if it can establish all of the following."
- Line 116: "For ordinary and deferred payments, version 1 requires all inputs to belong to the registered epoch and signatures to commit to all inputs and outputs."
- Line 45: "The ordered pair must be supplied at registration. [...] Use the exact exported bytes. Do not trim, sort, normalize derivation paths or change checksum spelling."

Defect. The draft declares capitalised keywords and uses them 51 times. It does not use them for the rules on which its guarantee rests: the ceiling check, the rule that the cursor never goes back, commit before use, use at most once, no refund, and the gate on mode 1 recovery. The debit cap has the same gap: the cap itself is a MUST (line 122), but the rule that the signatures cover the outputs it was computed from (line 116) is not. Those are written as imperatives, as plain statements, or with lowercase "must", "may recover only if" and "requires". Lowercase "must" appears 8 times (lines 17, 45, 122, 155, 191, 199, 203, 218), of which lines 45, 122, 155, 203 and 218 read as requirements.

RFC 8174, which the draft cites, says both things that matter here (rfc8174.txt lines 143-153): "normative text does not require the use of these key words [...] a lot of normative text does not use them and is still normative", and "When these words are not capitalized, they have their normal English meanings and are not affected by this document." So the cited convention does not settle the status of an uncapitalised sentence, and the draft has no other statement that does. The same plain voice is used for requirements ("Use each reserved index at most once.", line 105), for permissions ("A batch can reserve multiple slots for one key.", line 103), for observations ("Unused credit permits bursts.", line 96) and for advice ("Exchange them privately.", line 205).

Two readings.

- Reading A: every imperative or declarative sentence in the Specification binds an implementation. Then "Unused credit permits bursts" (line 96) and "The policy cannot tell when a user will broadcast a transaction that is already eligible" (line 114) are requirements too, which they cannot be, and a conformance checklist cannot be extracted.
- Reading B: only the capitalised sentences are conformance requirements, as line 31 suggests; the rest explains. Then none of the 42 sentences with MUST or MUST NOT requires a signer to stay below the ceiling in the ordinary case, to commit the cursor before it uses a one-time secret, or to use an index only once. A signer could meet every capitalised requirement and still reuse an index after a power failure.

A compliance statement or an audit test plan built from the keywords follows reading B. The author clearly intends reading A for the numbered steps.

Executed evidence.

```
$ python3 -I l6-scratch/scripts/section_counts.py bip-XXXX.md 102-106 149-155
lines 102-106: 16 sentences, 0 with a capitalised keyword, 16 without
lines 149-155: 11 sentences, 0 with a capitalised keyword, 11 without

$ python3 -I l6-scratch/scripts/normative_census.py bip-XXXX.md    (then grep)
sentences with a capitalised MUST or MUST NOT, outside line 31: 42
of those, sentences mentioning commit / durabl / once / C(H) / reserv / cursor:
  74  ... MUST reject any other length, magic, version, reserved value ...      (matches "reserved value" only)
  78  ... MUST independently check the network, both descriptors, the policy commitment ...  (matches "commitment" only)
  98  If a reorganization reduces the ceiling below the current cursor, the signer MUST keep the cursor and suspend further stateful reservations until credit is available.
 157  The signer MUST durably set the cursor to C(U), preserving or advancing the protected bound to U, before opening the new session.

capitalised keywords per section (outside line 31, 51 in all): Scope and units 2, Interchange format 8, Registration 10,
Block-height allowance 2, Signing and interruption 1 (line 108, after the steps), Transaction policy 5, Chain evidence 6,
Recovery 4, Mode 1 3, Loss and migration 8, Backward compatibility 2
```

The only two capitalised requirements about the cursor cover the reorganization case (line 98) and the mode 1 cut (line 157). The section on reporting a migration has eight capitalised requirements; the five signing steps have none.

Proposed replacement text. First make reading B explicit, then state every safety rule with a keyword.

Line 31:

> The words MUST, MUST NOT, SHOULD and MAY have their meanings in [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119) and [RFC 8174](https://www.rfc-editor.org/rfc/rfc8174) when written in capitals. In this document a sentence states a requirement only if it contains one of these words in capitals. Every other sentence defines a term, explains a rule or gives an example.

"In this document" rather than "in this section", because two capitalised requirements sit outside the Specification, in "Backward compatibility" (line 212). They belong with the last sentence of line 78 and would be easier to find there. The security list has the reverse case: line 203 says an implementation "must account for cloned sessions, rollback of host files, ambiguous storage failures, loss of power after allocation, and signing from multiple devices" in lowercase.

Line 39 (this also removes the conflict reported in l6-8):

> The **cursor** of a key is the smallest index that has never been reserved or skipped. A signer MUST NOT decrease the cursor and MUST NOT allocate an index below it. The value one past the last index means exhausted.

Line 45:

> The ordered pair MUST be supplied at registration. A device MAY retrieve either descriptor from an authenticated local copy. Implementations MUST use the exact exported bytes. They MUST NOT trim, sort, normalize derivation paths or alter the checksum characters. Equivalent scripts can have different registration identifiers.

Line 96, second sentence:

> A signer MUST NOT change the cursor except by an irreversible reservation or by the recovery operation below.

Line 98:

> A signer MUST NOT reserve k consecutive slots (k > 0) at cursor n unless `n + k <= C(H)`, where H is its validated tip height. A reservation consumes exactly `[n, n+k)` and MUST set the cursor to `n + k`. If a reorganization reduces the ceiling below the current cursor, the signer MUST keep the cursor and suspend further stateful reservations until credit is available. It MUST NOT reinterpret the new chain as evidence that an old signature disappeared.

Lines 102-106:

> 1. The signer MUST validate the registration, the transaction and the signing mode. It MUST group the required signatures by actual key. It MUST reject an incomplete view of the inputs, outputs or spending paths.
> 2. The signer MUST serialize the full signing operation for each key across all callers. It MUST check the current cursor and the available credit inside that exclusion boundary. A batch MAY reserve multiple slots for one key.
> 3. Before any one-time secret is used, the signer MUST durably and irreversibly commit the successor cursor, or exhaustion, and any protected recovery bound required below. If the commit result is ambiguous, the signer MUST NOT release a signature. It MUST re-establish trusted state before further stateful use.
> 4. The signer MUST NOT use a reserved index for more than one signature. On interruption it MUST discard all unreturned reservations, including unused ones. The next operation MUST start at the committed successor. The signer MUST NOT resume a snapshot of an in-progress signing session.
> 5. A fresh signing invocation, including a retry or a replacement, MUST use a fresh slot. Re-transmitting previously produced signature bytes unchanged uses no slot. The signer MUST NOT return a slot to the available range after a mempool rejection, a failure to finalize a [PSBT](https://bips.dev/174/) or a dropped transaction.

Line 116, first sentence:

> For ordinary and deferred payments, a version 1 signer MUST refuse a transaction unless all inputs belong to the registered epoch and the signatures commit to all inputs and outputs.

Line 149:

> A device that still has exclusive control but has lost its cursor MUST NOT perform this recovery unless it can establish all of the following.

Line 155, the sentence "That bound must survive loss of the cursor." is a condition, not part of the example. Move it into the third bullet at line 153 as: "U MUST be stored so that it survives the loss of the cursor and cannot be rolled back together with it."

The replacements were applied to a copy and recounted:

```
$ python3 -I l6-scratch/scripts/make_normative.py bip-XXXX.md l6-scratch/proposed normative.md
$ python3 -I l6-scratch/scripts/section_counts.py normative.md 102-106 98-98 116-116 149-149
lines 102-106: 16 sentences, 15 with a capitalised keyword, 1 without
   106: Re-transmitting previously produced signature bytes unchanged uses no slot.
lines 98-98: 4 sentences, 4 with a capitalised keyword, 0 without
lines 116-116: 2 sentences, 1 with a capitalised keyword, 1 without
   116: Compute
lines 149-149: 1 sentences, 1 with a capitalised keyword, 0 without
keyword totals before: 6 MAY, 36 MUST, 8 MUST NOT, 5 SHOULD;  after: 8 MAY, 50 MUST, 18 MUST NOT, 5 SHOULD
```

Not graded Critical: the natural reading of numbered steps is that they bind, and no sentence tells an implementer to skip one. It is graded Important because the conformance target is undefined exactly where a mistake costs a key.

### l6-2 (Important) Ten of the twelve "invalid" test vectors are the wrong length, so no decoder rule except the length rule is tested

Quoted lines.

- Draft line 222: "The [vectors](bip-XXXX/vectors.json) include independent regtest records, malformed encodings and ceiling boundaries."
- Draft line 74: "A decoder MUST reject any other length, magic, version, reserved value or recovery mode, a bad check, a zero period or depth, and a debit limit above 2,100,000,000,000,000 satoshis. Let `N = last + 1`. Both initial and rate MUST be in `[1, N]`."
- `bip-XXXX/vectors.json` lines 133-172: the entries with `"reason"` "wrong version", "reserved byte", "unknown recovery mode", "zero depth", "zero period", "zero initial", "zero rate", "initial exceeds capacity", "amount over limit" and "stale checksum".
- `bip-XXXX/test_epoch.py` lines 30-33: `with self.subTest(v["reason"]), self.assertRaises(ValueError): Epoch.decode(bytes.fromhex(v["wire"]))`.

Defect. A record is 112 bytes. Every one of those ten vectors is 104, 108, 110 or 111 bytes long. Each is therefore rejected by the first check in the decoder ("record length") and never reaches the rule its label names. The pattern suggests the generator replaced the labelled field and then dropped an equal number of bytes after it. The test only asserts that some `ValueError` is raised, so it passes for the wrong reason. The file was checked against the committed blob (`git show HEAD:bip-XXXX/vectors.json`, SHA-256 `72a343cd2138d11193561971e5b2b66c0474bd883c4a279e1a384565a802c6cd`), so this is not an artefact of the working copy.

Consequence. A decoder that enforces only the length, and none of the other ten rule classes of line 74, passes all twelve invalid vectors and the whole reference test suite. A second implementer who uses these vectors to check a decoder gets no evidence that it rejects an unknown version, a nonzero reserved byte, an unknown recovery mode, bad check bytes, a zero period (which later divides by zero in the ceiling), a zero depth, an out-of-range initial or rate, or a debit limit above the cap. The reference decoder itself does enforce these rules (shown below); the vectors and the test do not show it.

Executed evidence 1: length of each committed vector and the error the reference raises.

```
$ python3 -I -B l6-scratch/scripts/invalid_vectors.py <repo>
truncated                  len 111  reference error: record length
trailing byte              len 113  reference error: record length
wrong version              len 111  reference error: record length
reserved byte              len 111  reference error: record length
unknown recovery mode      len 111  reference error: record length
zero depth                 len 110  reference error: record length
zero period                len 108  reference error: record length
zero initial               len 108  reference error: record length
zero rate                  len 108  reference error: record length
initial exceeds capacity   len 104  reference error: record length
amount over limit          len 104  reference error: record length
stale checksum             len 111  reference error: record length
```

Executed evidence 2: an independent decoder written from line 74 that names every violated rule, next to a decoder that checks the length only.

```
$ python3 -I l6-scratch/scripts/vectors_teeth.py bip-XXXX/vectors.json
  wrong version              111 bytes  length-only decoder rejects  rules violated: ['length']  labelled rule: 'version'  -> DOES NOT test its rule
  zero period                108 bytes  length-only decoder rejects  rules violated: ['length']  labelled rule: 'zero period'  -> DOES NOT test its rule
  stale checksum             111 bytes  length-only decoder rejects  rules violated: ['length']  labelled rule: 'bad check'  -> DOES NOT test its rule
  (the other seven mislabelled vectors print the same way)
  a decoder that checks only the length rejects 12 of 12 invalid vectors
  vectors that do not test the rule in their label: 10 of 12
  rules of line 74 with at least one vector that isolates them: ['length']
  rules of line 74 with none: ['magic', 'version', 'reserved', 'recovery mode', 'bad check', 'zero period', 'zero depth', 'debit limit', 'initial not in [1, N]', 'rate not in [1, N]']
```

Executed evidence 3: a mutation test of the repository's own suite. `Epoch.decode` in a copy of `epoch.py` was replaced by a decoder that enforces only the length (no magic, version, reserved, recovery, check, period, depth, initial, rate or debit rule). The unmodified `test_epoch.py` with the committed vectors still passes.

```
$ python3 -I l6-scratch/scripts/make_mutant.py <repo>/bip-XXXX mutant-committed
$ python3 -B mutant-committed/test_epoch.py -v
test_rejections (__main__.Wire.test_rejections) ... ok
Ran 14 tests in 0.001s
OK
```

Proposed replacement. Replace the `"invalid"` list in `vectors.json` with the list below. "truncated" and "trailing byte" are unchanged. Each of the other vectors is exactly 112 bytes and differs from the first valid record only in the labelled field, with the check bytes recomputed; "stale checksum" changes the epoch from 7 to 9 and keeps the old check on purpose. "initial exceeds capacity" sets `last` to 2, so that `initial` 4 is exactly N + 1. Two vectors are added for rules that had none: "wrong magic" (`wse` in lowercase) and "rate exceeds capacity" (`last` 3, `rate` 5, again exactly N + 1). "amount over limit" is the limit plus one satoshi.

```
truncated
  575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d090000601005b9e5d
trailing byte
  575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d090000601005b9e5ddb00
wrong magic
  777365010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d09000060100e0b235f1
wrong version
  575345020f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d090000601000d12c09b
reserved byte
  575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d090000601017dfae642
unknown recovery mode
  575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d09000060200f41674ab
zero depth
  575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d09000000100199f718c
zero period
  575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000000000000400000001000000000000ffff000000000003d0900006010061ba22c1
zero initial
  575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000000000001000000000000ffff000000000003d09000060100c996f6d4
zero rate
  575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000000000000000000ffff000000000003d09000060100d9327d71
initial exceeds capacity
  575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba00000009000000004000000010000000000000002000000000003d0900006010036b04e37
rate exceeds capacity
  575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba00000009000000004000000050000000000000003000000000003d09000060100b3768e0e
amount over limit
  575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000775f05a074001000601004360c240
stale checksum
  575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000009000dbba0000000900000000400000001000000000000ffff000000000003d090000601005b9e5ddb
```

Proposed addition to `test_epoch.py`, in class `Wire`, so the mistake cannot return:

```
    def test_invalid_vectors_reach_their_rule(self):
        # Only the two length cases may differ from 112 bytes. A vector of the
        # wrong length is rejected for its length and never reaches the rule
        # named in its reason.
        for v in VECTORS["invalid"]:
            wrong_length = len(bytes.fromhex(v["wire"])) != 112
            with self.subTest(v["reason"]):
                self.assertEqual(wrong_length, v["reason"] in ("truncated", "trailing byte"))
```

The proposal was run, not only written.

```
$ python3 -I l6-scratch/scripts/fix_vectors.py bip-XXXX/vectors.json vectors.fixed.json
$ python3 -I l6-scratch/scripts/vectors_teeth.py vectors.fixed.json
  a decoder that checks only the length rejects 2 of 14 invalid vectors
  vectors that do not test the rule in their label: 0 of 14
  rules of line 74 with none: []

(1) unmodified epoch.py and test_epoch.py, corrected vectors:      Ran 14 tests ... OK
(2) length-only mutant, unmodified test_epoch.py, corrected vectors: FAILED (failures=12), all in Wire.test_rejections
(3a) new guard test with the committed vectors (must fail):         FAILED (failures=10)
(3b) new guard test with the corrected vectors:                     Ran 15 tests ... OK

reference error for each corrected vector:
wrong magic, wrong version, reserved byte        -> unsupported version or reserved byte
unknown recovery mode, zero depth, zero period, zero initial, zero rate,
initial exceeds capacity, rate exceeds capacity, amount over limit -> integer range
stale checksum                                   -> checksum
```

A script confirmed the shape of the mistake: each of the ten vectors equals the first valid record with k bytes replaced at the labelled field and the next k bytes missing (k = 1, 2, 4 or 8), followed by four check bytes.

Related gap, not graded separately: no vector and no test exercises the descriptor rules of line 43 (a space, an empty string, a 65,536-byte string, an identical pair), and all three valid records use the same descriptor pair. A mutation sweep of `epoch.py` shows the size of the gap. Each mutant changes one thing (a `raise` removed, a comparison or a boolean operator swapped, a constant raised by one); a mutant "survives" when the unmodified test suite still passes.

```
$ python3 l6-scratch/scripts/mutation_sweep.py <repo>/bip-XXXX work vectors.json vectors.fixed.json     (output condensed)
mutants: 85
committed vectors:  killed 57 of 85, survived 28
corrected vectors:  killed 61 of 85, survived 24
mutants that survive the committed vectors but are killed with the corrected ones: 4
  epoch.py:12: 2100000000000000 -> 2100000000000001   | MAX_SATS = 2_100_000_000_000_000
  epoch.py:89: raise -> pass                          | raise ValueError("checksum")
  epoch.py:67: 1 -> 2                                 | unsigned(self.recovery, 0, 1)
  epoch.py:64: 1 -> 2                                 | unsigned(v, 1, min(U32, self.last + 1))
survivors at epoch.py:25-30 (the descriptor rules), with either vectors file: 12
  epoch.py:25: raise -> pass   | raise ValueError("same descriptor")
  epoch.py:30: raise -> pass   | raise ValueError("descriptor framing")
  epoch.py:29: ten operator and constant changes in
               `if not 1 <= len(b) <= 65535 or any(c < 33 or c > 126 for c in b):`
```

With the committed vectors the suite does not notice when the check-bytes comparison is deleted, when recovery mode 2 is accepted, or when the debit limit is off by one. With either vectors file it does not notice when any descriptor rule is deleted. Proposed second addition to `test_epoch.py`, class `Wire`:

```
    def test_descriptor_rules(self):
        # The rules of the "Interchange format" section for the two strings.
        r, c = GOOD[0]["receive"], GOOD[0]["change"]
        self.assertNotEqual(descriptors(c, r), descriptors(r, c))  # order matters
        bad = [(r, r),               # receive and change must differ
               ("", c), (r, ""),     # 1 through 65,535 bytes
               ("x" * 65536, c),
               (r + " ", c),         # 0x20 is below the range
               (r + "\x7f", c),      # 0x7f is above the range
               (r, c + "\t")]
        for pair in bad:
            with self.subTest(pair=[p[:12] for p in pair]), self.assertRaises(ValueError):
                descriptors(*pair)
        for pair in [("!", "~"), ("x" * 65535, c)]:  # both ends of each range
            descriptors(*pair)
```

With the corrected vectors and both proposed tests the unmodified reference passes (16 tests, OK) and the sweep kills 73 of 85; the 12 that remain are three acceptances at a boundary that no test exercises (`depth` 1, a reservation at cursor 0, an input sum of 0), three limits that a 112-byte record cannot reach (`depth` 65,536 and a larger `U64`), the two halves of the 32-byte length check on `genesis` and `policy` in the constructor, and four checks that another check repeats (the magic and reserved test at `epoch.py:85-86`, covered by the re-encode comparison at line 88, and the upper bounds at lines 107-108, covered by the ceiling comparison at line 110).

The interoperability lens reports the same defect in the vectors as l5-1. It was found independently here, and it is kept because it bears on readiness: BIP 3 line 265 says "Specification BIPs must come with or refer to a working reference implementation and comprehensive test vectors before they can be moved to Complete", and a reviewer who prints the reason for each rejection sees the defect at once.

### l6-3 (Important) Four accept-or-reject rules hang on words the draft never defines: "supported", "unsupported range", "the height range", "activation"

Each of these is a MUST that cannot be tested, because the implementer has to choose what the word covers. Two implementations that choose differently disagree on what to accept.

Quoted lines.

- Line 43: "Each descriptor MUST be a supported [BIP 380] output descriptor including its valid eight-character checksum."
- Line 74: "Implementations MUST represent exhaustion even when N is 2^64. Arithmetic MUST be exact or checked and saturating at N. An unsupported range MUST be rejected."
- Line 155: "It can store the upper end of the admitted interval in advance, truncated to the height range."
- Line 147: "A signer MUST reject activation unless the underlying scheme explicitly permits skipping unused indices and this recovery method."
- Line 214: "A scheme without compatible recovery semantics cannot activate mode 1."

(a) "An unsupported range MUST be rejected." Range of what?

- Reading 1: tip heights the implementation does not handle. The reference does this: it rejects any height above 2^32 - 1. The prose defines C(H) for every H and states no height range anywhere, although line 155 refers to "the height range".
- Reading 2: values of N the implementation cannot represent. That contradicts the sentence two before it, which requires every implementation to represent N = 2^64.
- Reading 3: N above the one-time space of the key (line 80). That is a signer check at registration, not a decoder rule.

```
$ python3 -I -B l6-scratch/scripts/evidence_terms.py <repo>
   A.ceiling(2**32 - 1) -> 65536
   A.ceiling(2**32) -> ValueError(integer range)
   prose formula (lines 89-93) at H = 2**32 for the same record -> 65536
   occurrences of a height range rule in the draft prose: 0
```

(b) "truncated to the height range." With no stated range, "truncated" has two readings, and they differ in safety. A `period` of 4,294,967,295 is valid under line 74 (only zero is rejected), and then the end of the first credit interval lies above 2^32 - 1.

```
$ python3 -I l6-scratch/scripts/height_range.py
schedule: start=900000 period=4294967295 initial=4 rate=1 N=65536
reservation height H=900010, C(H)=4, indices 0..2 used, cursor=3
end of the admitted credit interval = 4295867294  (above 2**32 - 1 = 4294967295: True)
reading 'saturate': U=4294967295, cut cursor C(U)=4  -> >= old cursor: True
reading 'wrap':     U=899998, cut cursor C(U)=0  -> >= old cursor: False  (U < start: True; the cut would hand out index 0 again)
saturating bound on 200000 random schedules: U >= H and C(U) == C(H) violated 0 times
```

The "wrap" reading (what a cast to a 32-bit integer does) breaks the condition at line 153, so a careful implementer would catch it; the word still invites it. The index-safety lens was assigned this phrase and judges the consequence; it is listed here as an undefined term.

(c) "a supported BIP 380 output descriptor including its valid eight-character checksum." Supported by whom, and who checks?

- Reading 1: every implementation that computes or verifies a policy commitment validates the grammar and the checksum first.
- Reading 2: only a signer validates, "before authorizing the policy" (last sentence of line 43); exporters and decoders treat the two strings as opaque bytes. The reference follows this reading, and line 218 says so ("binding of already validated descriptors").

```
$ python3 -I -B l6-scratch/scripts/evidence_supported.py <repo>
accepted  the vector's own pair: commitment a5456d2834af6c5d...
accepted  receive with its last checksum character changed: commitment b3b0ec83986f831c...
accepted  receive with no checksum at all: commitment b24ac4dd17798b4f...
accepted  two strings that are not descriptors: commitment fac4192f8f088677...
accepted  receive with a BIP 393 style annotation: commitment 8028132f5380dc73...
```

The draft names no descriptor type that a version 1 implementation has to support, and line 214 says it assigns none for a post-quantum key. So "supported" is whatever each importer implements, and no export is guaranteed to be accepted by a second implementation.

(d) "reject activation."

- Reading 1: refuse to enroll a record whose recovery byte is 1 unless the scheme permits skipping.
- Reading 2: enroll it, and refuse the recovery procedure when it is invoked. The reference follows this reading.

```
$ python3 -I -B l6-scratch/scripts/evidence_terms.py <repo>
   valid[0] descriptors: wpkh(0279be667... / wpkh(02c6047f9... (conventional ECDSA wpkh keys, no stateful scheme)
   valid[0] recovery byte: 1 -> Epoch.decode accepted it: True
   A.match(genesis, receive, change, identifier) (the registration binding check) -> accepted
   A.recover(904320, exclusive=True, scheme_permits=False, device_lost=False) -> ValueError(no stateful recovery)
```

The record printed in the draft at line 220 is a mode 1 record over two ECDSA `wpkh` descriptors. Under reading 1 a conforming signer has to refuse to enroll it because of its recovery byte; under reading 2 the recovery byte is no reason to refuse it. Also, a scheme "explicitly permits [...] this recovery method" only if its specification names this document, so as written the condition can only be met by a future scheme text.

Proposed replacement text (the choices marked "author's choice" are product decisions; the wording given is what the reference already does).

Line 74, replacing "An unsupported range MUST be rejected.":

> Tip heights are integers from 0 through 4,294,967,295. An implementation MUST reject a height outside that range.

Line 155, replacing "It can store the upper end of the admitted interval in advance, truncated to the height range.":

> It can store the last height of the admitted credit interval in advance, or 4,294,967,295 if that height is larger.

Line 43, replacing the first quoted sentence (author's choice between the two readings; this is reading 2):

> Each descriptor MUST be a [BIP 380](https://bips.dev/380/) output descriptor with its eight-character checksum. An implementation that enrolls a policy, signs under it or reports on it MUST verify both checksums and MUST refuse a descriptor whose script type it does not implement. An implementation that only stores or forwards an export MAY treat the two strings as opaque bytes.

Line 147, replacing the quoted sentence (author's choice; this is reading 2):

> A signer MAY enroll a record whose recovery byte is 1 for any scheme. It MUST refuse the procedure below unless the specification of the signature scheme states that unused indices may be skipped and permits a cut to a protected upper bound.

### l6-4 (Important) "Pool" is never defined and is not in the record, so the rule that orders epochs cannot be implemented

Quoted lines.

- Line 35: "An **epoch** is one registered receive/change policy and its signing rules. A wallet can have several independent pools, each with its own sequence of epochs. An epoch number is local to its pool. Changing it gives no authority over previous outputs."
- Line 60: "| 68 | 4 | epoch | Local epoch number |"
- Line 82: "A successor within one pool MUST use a greater epoch number without wrapping and a separately authorized registration. Existing keys retain all prior consumption and restrictions."

Defect. "Pool" appears six times (lines 25, 27, 35, 82, 173) and is never defined. The record has no pool field. Nothing says how a signer learns which pool a record belongs to, or which registration a new record succeeds. The MUST at line 82 compares epoch numbers "within one pool", so no implementation can enforce it and no test can check it. The epoch is the concept the title is built on, and it has no specified behaviour: the reference range-checks the number and packs it, and no test compares two epoch numbers.

```
$ python3 -I -B l6-scratch/scripts/evidence_terms.py <repo>
   valid[0]: genesis 0f9188f1.. policy a5456d28.. epoch 7 start 900000 period 144 initial 4 rate 1 last 65535 max_debit 250000 recovery 1
   valid[1]: genesis 0f9188f1.. policy a5456d28.. epoch 0 start 900000 period 10 initial 2 rate 3 last 7 max_debit 0 recovery 0
   valid[2]: genesis 0f9188f1.. policy a5456d28.. epoch 7 start 0 period 1 initial 4294967295 rate 4294967295 last 18446744073709551615 max_debit 250000 recovery 0
   every line of epoch.py that mentions the field `epoch`:
      46: epoch: int
      59: unsigned(self.epoch, 0, U32)
      70: return FORMAT.pack(MAGIC, self.genesis, self.policy, self.epoch, self.start,
   test_epoch.py: occurrences of 'successor' or 'pool': 0 ; comparisons of epoch numbers: 0
   draft: occurrences of 'pool': 6 ; fields in the record layout whose name or meaning mentions a pool: 0
```

Two readings.

- Reading A: a pool is the set of records with the same network and descriptor pair (same `genesis` and `policy`). Then a successor that changes keys, which is what "Loss and migration" requires, is never in the same pool, so the rule is empty in the one case the draft cares about. And the draft's own three valid vectors would be one pool holding two different records numbered 7 and one numbered 0.
- Reading B: a pool is a grouping the signer keeps and the owner names at enrollment (the word "Local" points this way). Then the signer has to store a pool name with each registration, which no rule requires, and a host that wants a lower-numbered record enrolled can present it as a new pool.

Different outcome: a signer holds epoch 7 and is offered a record with new descriptors and epoch 3. Under reading A it accepts (different pool). Under reading B, if the owner names the same pool, it refuses.

Proposed replacement text for the last three sentences of line 35 (author's choice; this is reading B):

> A **pool** is a named set of registrations that one signer holds for funds with one purpose. The owner names the pool when enrolling a record, and the signer MUST store that name with the registration. A signer MUST refuse to enroll a record into a pool that already holds a record with an equal or greater epoch number. Epoch numbers are not compared across pools or across signers. Changing the epoch number gives no authority over previous outputs.

If pools are not meant to exist inside the signer, the alternative is to drop the ordering rule from line 82 and say: "The epoch number is a label chosen by the exporter. It makes otherwise identical records distinct and has no other meaning in version 1."

### l6-5 (Important) The "Interchange format" section calls an export ordered and separable at once, and defines no encoding for it

Quoted lines.

- Line 43: "An export consists of the record and the exact public receive and change descriptors, in that order. The three items may travel separately."
- Line 45: "The ordered pair must be supplied at registration."
- Line 72: "Byte strings are shown in lowercase hexadecimal in the vectors. The binary record is the interchange object. No string prefix or PSBT field is allocated."
- Line 27 (Motivation): "Wallets should be able to exchange the rules for these pools".

Defect. The first sentence describes one ordered object. The second says its parts need not travel together. The section then defines only the 112-byte record. An implementer of "export" has to choose how the three items are written down, and even whether the record is binary or hexadecimal (the vectors use hexadecimal "in the vectors"; the text says "binary record").

Two readings.

- Reading A: an export is one sequence, record then receive then change, with delimiters the draft does not give.
- Reading B: an export is three independent items, and "order" only says which string is `receive` in the commitment.

Different outcome: one exporter writes 112 raw bytes followed by the two length-framed descriptors; another writes 224 hexadecimal characters and two lines of text; a third shows three QR codes. An importer written from the draft reads only the form its own author picked. The stated aim at line 27 is not met without a private agreement.

```
$ python3 -I -B l6-scratch/scripts/evidence_terms.py <repo>
   functions and methods defined in epoch.py: tagged, descriptors, unsigned, __post_init__, body, identifier, encode, decode, match, ceiling, reserve, recover, debit
   members of one valid vector: genesis, receive, change, fields, policy, id, wire
   wire length (bytes): 112 ; does `wire` contain the receive descriptor bytes: False
$ python3 -I -B l6-scratch/scripts/evidence_supported.py <repo>
commitment(receive, change) equals the record's policy field: True
commitment(change, receive) equals the record's policy field: False
```

The reference has no function that writes or reads an export, and the vector file carries the three items as separate JSON members. The last two lines show that a receiver given the two strings without labels can still tell which is which from the record.

Proposed replacement for the first two sentences of line 43 (author's choice of text form; hexadecimal is what the vectors use):

> An export is three items: the 112-byte record and the exact public receive and change descriptors. This document defines no container and no transmission order for them. Each descriptor MUST be labeled with its role. When the record is exchanged as text it MUST be written as 224 lowercase hexadecimal characters with no prefix or separator.

The interoperability lens reports codec-level guesses; this finding is only about the section contradicting itself and leaving the form of an export to the implementer.

### l6-6 (Minor) Requirements addressed to people, or to properties no test can observe; one MUST that rests on a SHOULD

RFC 2119 section 6 (rfc2119.txt lines 77-80) says the keywords "MUST only be used where it is actually required for interoperation or to limit behavior which has potential for causing harm". The draft's keywords limit harm, so they belong; the problem is that several cannot be checked as written. Each row has one reasonable reading, hence Minor: the intent is clear, and what is missing is a subject that can be tested or a check that is named. The row for line 126 is the one where the gap has a direct effect: a device that skips the SHOULD accepts whatever height its host reports. What a host can do with that belongs to the adversarial lens. Proposed wordings marked (choice) depend on what the author means.

| Line | As written | Why it cannot be tested | Proposed wording |
|---|---|---|---|
| 78 | "At enrollment the owner MUST verify the spending paths, change policy, amounts, schedule and recovery mode through a trusted channel." | Binds a person. No definition of "trusted channel". Unclear what "amounts" covers (the debit cap?). | "At enrollment the signer MUST show the spending paths, the change policy, the debit cap, the schedule and the recovery mode on a display the host cannot alter. It MUST NOT complete the registration until the owner confirms them on the signer." |
| 114 | "The user MUST see which conditions are deferred and approve that exception for the specific transaction." | Binds a person. | "The signer MUST show which conditions are deferred. It MUST NOT sign until the user approves that exception for the specific transaction." |
| 126 | "The signer MUST use a current view from a trusted validating node [...] A hardware device relying on a node SHOULD authenticate a response bound to a fresh challenge" | "Current" has no bound. The MUST rests on a SHOULD: a device that skips the SHOULD takes the host's word, and the MUST is then met by assertion. | (choice) Either "A hardware device relying on a node MUST authenticate a response [...]", or say that without authentication the host is inside the signer's trust boundary. |
| 128 | "A device MAY additionally verify linked block headers [...] It MUST verify the required targets and proof of work" | A MUST inside a MAY, with no "if". | "A device that does so MUST verify [...]" |
| 108, 78 | "The signing mechanism MUST ensure that no restored process, stale lock holder or competing device can continue consuming the old session." "The device MUST protect the resulting binding against rollback and substitution." | Properties of the platform. No attacker is named, so "ensure" and "protect" have no pass or fail. | Keep both, under a heading such as "Requirements on the signer platform", and name the attacker once: "a party that can read, copy, replace or roll back every store outside the signer's protected memory". |
| 37 | "A signer MUST reject conflicting registrations or aliases that could allocate independently from the same space." | A signer sees only its own registrations. "Aliases" is undefined. | "A signer MUST keep one cursor per actual secret key. It MUST refuse a registration that would give a key it already holds a second cursor." |
| 43 | "Signers MUST validate descriptor semantics and ensure unambiguous change classification before authorizing the policy." | Neither phrase names a check. | (choice) "A signer MUST refuse a pair unless it can show that no script is derivable from both descriptors." |
| 143 | "A wallet SHOULD demonstrate the availability and fee requirements of its recovery path before accepting deposits." | Demonstrate to whom, by what act? | "Before it issues a receive address, a wallet SHOULD build a transaction that spends through its recovery path and show the owner its size and fee." |
| 157 | "An implementation MUST refuse this operation if any trusted evidence contradicts the proposed bound." | No definition of "trusted evidence". | "An implementation MUST refuse this operation if it holds any record of a reservation or a cut at a height above U." |
| 163, 165, 167 | "verify its backup"; "a reviewed transaction"; "its verified inventory" | No actor and no act. | (choice) "have the owner confirm a restore test of the new backup"; "a transaction the owner approved on the signer"; "the outpoints the wallet has found for the registered descriptors up to its scan height". |

### l6-7 (Minor) Three terms are defined; the rest of the vocabulary, and every role name, is not

The draft marks three terms in bold and defines them: epoch, slot, cursor. A script counted the other recurring terms and the names of the parties that requirements are addressed to.

```
$ python3 -I l6-scratch/scripts/terms.py bip-XXXX.md
bold-marked terms in the draft: ['epoch', 'slot', 'cursor', ...]
 22  signers?            lines [15, 17, 37, 43, 80, 96, 98, 112, 114, 122, 126, 147, 157, 163, 185, 193, 207, 212]
 21  devices?            lines [17, 37, 45, 78, 108, 126, 128, 139, 141, 149, 163, 169, 185, 191, 199, 203, 204, 218, 224]
 19  wallets?            lines [4, 15, 19, 23, 25, 27, 35, 130, 143, 163, 165, 167, 191, 193, 208]
  6  implementations?    lines [74, 80, 157, 203, 216]
  3  host   3  user   2  owner   2  callers?   1  decoder   1  exporters?   1  operator   1  signing controller
  7  sessions?           lines [105, 108, 152, 157, 203, 224]
  4  admitted            lines [153, 155, 159]
  7  protected (recovery |upper |maximum admitted )?(bound|height)   lines [104, 153, 155, 157, 181, 195, 224]
  7  trusted             lines [78, 82, 104, 126, 128, 138, 157]
 14  independent(ly)?    lines [35, 37, 78, 82, 119, 122, 141, 143, 153, 163, 218, 222]
  1  signing mode [102]   1  payment profile [122]   1  origin [96]   1  exclusion boundary [103]   2  trusted state [104, 138]
  1  accepted tip [112]   1  validated tip [86]   2  accepted chain [165, 169]
```

| Term | What a reader cannot tell |
|---|---|
| signer, device, wallet, implementation (22, 21, 19 and 6 uses) | Which party each MUST binds. Lines 163-167 bind "the wallet" after the device is lost; line 78 binds "the device"; line 126 binds "The signer" and then "A hardware device". Whether the host software is inside or outside "the signer" changes what lines 112 and 126 require. |
| session (7) | When a session starts and ends. Lines 152 and 157 say "Every earlier signing session has been terminated irreversibly" and speak of "opening the new session". |
| admitted (4) | Whether a height is admitted when the signer accepts it as its tip, or only when a reservation is made under it. Line 159 applies the word to an index. |
| the protected bound (7 uses, five names) | Whether "protected recovery bound" (104), "independently protected upper bound U" (153), "protected maximum admitted height" (155), "protected bound" (157, 195), "protected height" (181) and "protected upper bound" (224) are one stored value. No sentence says when a signer has to raise it during normal signing; step 3 only refers to "any protected recovery bound required below". |
| signing mode (1) | Recovery mode 0 or 1, ordinary or deferred payment, or stateful or stateless signing. |
| payment profile (1) | What the profile is, and whether a transaction "outside this payment profile" (line 122) is refused or simply not covered. |
| trusted state (2) | What makes state trusted, and how a signer in mode 0 follows "Re-establish trusted state before further stateful use" (line 104). |
| accepted tip, validated tip, accepted chain (1, 1, 2) | One notion or three. |
| origin (1), exclusion boundary (1) | Presumably `start` and the lock of step 2. |
| trusted (7), independent (14) | Trusted by whom and against whom; independent of what (seed, device, storage). |
| renewal (line 199), fixed fiat threshold (206), mnemonic counter (197) | Each appears once, in the Rationale or the security list, and is never introduced. |

"Pool" is reported in l6-4, "supported", "height range" and "activation" in l6-3.

Proposed text, a "Terms" subsection after "Scope and units" (wording is the author's to settle; this is a starting point that matches how the words are used):

> **Signer**: the hardware or software that holds the secret keys, the cursors and the registrations, and that enforces the rules of this document. **Host**: software that prepares transactions and talks to the signer. The signer does not trust it. **Wallet**: the host and its signers together, as the owner sees them. **Owner**: the person who controls the signer.
>
> **Session**: the time during which one signer process holds the only right to reserve slots for a key. It ends at power loss, reset or explicit close.
>
> **Admitted height**: a tip height H that a signer has used in a reservation check `n + k <= C(H)` or as the bound of a recovery cut. **Protected bound**: a value U kept by the signer that never decreases and is at least every admitted height.

### l6-8 (Minor) The same word means two things in different sections

- "Eligible". Line 39: "The **cursor** is the smallest index still eligible for reservation." In the worked example the cursor is 34 at heights 904,319 and 904,463 and index 34 is not eligible there: line 182 says "No further credit yet." and line 183 says "Index 34 becomes eligible." at 904,464. The definition and the example cannot both hold. The replacement for line 39 in l6-1 removes the conflict. The word is also applied to a tip height (line 61), a transaction (lines 112 and 114), a signer (line 185, "an eligible mode 1 signer") and an heir (line 199).
- "Check" and "checksum". The field is `check` (line 70) and line 74 says "a bad check". Line 205 calls the same four bytes a "checksum" ("Four checksum bytes"), and the vector label is "stale checksum". At lines 43 and 45 "checksum" is the BIP 380 descriptor checksum. Line 78 ("A bare checksum or identifier supplied by the same untrusted host") can be read either way. Proposed: use "check bytes" for the record everywhere and "descriptor checksum" for BIP 380.
- "Successor". A successor epoch (line 82), the successor cursor (lines 104, 105), successor paths (163) and successor destinations (165).
- "Exclusive". "the exclusive ceiling C(H)" (line 86, a bound that is not included) and "exclusive control" (lines 138, 149).
- Three time words. "Epoch" is a policy generation, not a span of time; "period" is the field that counts blocks; "credit interval" (lines 62, 155, 207) is the span of time. A reader meeting the title first will take an epoch for a time window.
- `DISCUSSION.md` line 13 uses "pool" for the set of unused slots ("return that slot to the available pool"); the draft uses "pool" for funds.

### l6-9 (Minor) The Motivation does not say what the schedule is for, promises two things the Specification never names, and its opening scenario is not classified by the Recovery table

Quoted lines.

- Line 23: "A wallet signs a payment, loses power before returning the partially signed transaction, and reopens from yesterday's backup. [...] For a scheme with one-time signing keys, the two histories require different treatment."
- Line 27: "Wallets should be able to exchange the rules for these pools, recognize an incompatible restore, and explain what remains spendable."
- Line 193: "**Why count slots?** [...] The schedule makes the bound enforceable by a cooperating signer."
- Line 86: "the exclusive ceiling C(H) for each key"; line 204: "The debit cap is per transaction, with no aggregate value or velocity guarantee."

(a) Purpose of the schedule. The block-height schedule takes five of the record's fields and a section of its own, and the Motivation never mentions it. The Rationale answer at line 193 does not say which bound, or why bounding the number of signatures by block height helps the owner. The Motivation speaks of pools with "very different demands for signatures" (line 25), but the schedule is per key (lines 86 and 173), and line 204 disclaims any velocity guarantee. The first question from a reader will be "why should my signer refuse to sign because too few blocks have been mined?", and the draft has no direct answer.

(b) Two promises with no rule behind them by name. The words "incompatible" and "spendable" each occur once in the draft, at line 27.

```
$ grep -c -i incompatible bip-XXXX.md   -> 1  (line 27)
$ grep -c -i spendable bip-XXXX.md      -> 1  (line 27)
```

(c) The opening scenario. The case "reopens from yesterday's backup" is never mapped to a row of the table at lines 136-141. It could be the second row ("Lost or untrusted cursor, device still controlled") or the fourth ("Lost or potentially copied signing device"), since a restorable backup is a copy of the signing material. The rows require different actions: disable stateful use, or a new seed and migration. The word "backup" occurs three times in the draft (lines 23, 153, 163), and no rule says what a backup may contain or what a restore triggers.

(d) Line 23 ends "the two histories require different treatment." That states the problem, and a reader can take it for the answer: that a signer will tell the two apart and act differently. It cannot. The Specification treats the index as used in both. `DISCUSSION.md` line 11 says it more exactly ("cannot distinguish these histories").

Proposed text. Replace the last sentence of line 23 with:

> For a scheme with one-time signing keys the two histories differ in what may be signed next, and chain data cannot tell them apart. A signer therefore has to treat the index as used in both.

New paragraph after line 25 (this states the purpose as the reviewer infers it from the Abstract and from mode 1; the author should confirm it):

> A schedule tied to block height serves two purposes. It rations the one-time capacity of a key, so that a faulty or hostile host cannot use it up at once. And every index used so far lies below the ceiling of some past height, so a signer that still holds an upper bound on those heights can skip every used index after losing its exact cursor.

For (b), either name the rule that delivers each promise or drop the two phrases. For (c), add one sentence to the worked example that says which row the opening scenario falls in; which row is the author's decision.

### l6-10 (Minor) Three code blocks and the record table are cut off on a phone

Reported by the author: on iOS Safari, github.com shows the fenced block at lines 49-53 cut off, while the raw file is complete. The cause is the page style, not the file. GitHub renders a fenced block as a `<pre>` that does not wrap and scrolls sideways, and iOS shows no scroll bar until the block is dragged. A table is laid out as a block that also scrolls sideways once its columns cannot shrink further.

Quoted lines (the ones a phone cuts):

```
 50  T(t, x)  = SHA256(SHA256(t) || SHA256(t) || x)
 52  policy   = T("WalletEpoch/Descriptors", frame(receive) || frame(change))
 92      periods = floor((H - start) / period)
 93      C(H) = min(N, initial + rate * periods)
119  debit = sum(input amounts) - sum(outputs independently verified as change)
```

Method. (1) A character count of every fenced line. (2) The draft rendered by headless Chromium with `github-markdown-css` 5.8.1, a published replica of GitHub's Markdown stylesheet (`pre`: 85% of 16 px, 16 px padding, `overflow: auto`, `word-wrap: normal`; `table`: `display: block; max-width: 100%; overflow: auto`, cells padded 6 px 13 px), in a container stepped through viewport widths 320, 375, 390, 393 and 430 CSS px with a 16 px page gutter. For each `<pre>` and `<table>` the script records `clientWidth` and `scrollWidth`; `scrollWidth > clientWidth` means the element scrolls sideways.

What this does not cover: it is Chromium with this machine's fonts, not iOS Safari with SF Mono and SF Pro; the 16 px gutter is an assumption; github.com itself was not opened. The measured monospace advance is 8.158 px per character (0.6 em). A slightly wider phone font lowers each budget below by about one column, which is why the proposals stay at 34 columns or fewer.

Commands and output (trimmed to the relevant rows):

```
$ python3 -I l6-scratch/scripts/widths.py bip-XXXX.md 38
   4 block@1     46 OVER |  Title: Wallet Epochs for Stateful Signatures
   5 block@1     59 OVER |  Authors: bg002h <no-reply address elided>
  50 block@49    46 OVER |T(t, x)  = SHA256(SHA256(t) || SHA256(t) || x)
  51 block@49    30 ok   |frame(x) = uint16(len(x)) || x
  52 block@49    72 OVER |policy   = T("WalletEpoch/Descriptors", frame(receive) || frame(change))
  92 block@88    41 OVER |    periods = floor((H - start) / period)
  93 block@88    43 OVER |    C(H) = min(N, initial + rate * periods)
 119 block@118   74 OVER |debit = sum(input amounts) - sum(outputs independently verified as change)
lines over budget: 7

$ python3 l6-scratch/scripts/render_measure.py build bip-XXXX.md github-markdown.css draft.html
$ chromium --headless=new --dump-dom file://.../draft.html > draft.dom.html
$ python3 -I l6-scratch/scripts/render_measure.py report draft.dom.html
monospace advance: 8.158 px per character
PRE 2 first line: 'T(t, x)  = SHA256(SHA256(t) || SHA256(t)'
   viewport 375: text area 311 px = 38 columns; SCROLLS (cut off by 276 px)
   viewport 393: text area 329 px = 40 columns; SCROLLS (cut off by 258 px)
   viewport 430: text area 366 px = 44 columns; SCROLLS (cut off by 221 px)
PRE 3 first line: 'if H < start:'
   viewport 375: text area 311 px = 38 columns; SCROLLS (cut off by 40 px)
   viewport 393: text area 329 px = 40 columns; SCROLLS (cut off by 22 px)
   viewport 430: text area 366 px = 44 columns; fits
PRE 4 first line: 'debit = sum(input amounts) - sum(outputs'
   viewport 375: text area 311 px = 38 columns; SCROLLS (cut off by 293 px)
   viewport 430: text area 366 px = 44 columns; SCROLLS (cut off by 238 px)
TABLE 1 header: 'Offset Bytes Field Meaning'
   viewport 375: box 343 px, content 368 px; SCROLLS (cut off by 25 px); height 1540 px, tallest row 205 px; column widths [73, 71, 101, 122]
   viewport 393: box 361 px, content 368 px; SCROLLS (cut off by 7 px); height 1540 px, tallest row 205 px; column widths [73, 71, 101, 122]
   viewport 430: box 398 px, content 398 px; fits; height 1252 px, tallest row 157 px; column widths [73, 71, 101, 152]
TABLE 2 header: 'Event Required action'
   viewport 320: box 288 px, content 288 px; fits; height  666 px, tallest row 205 px; column widths [125, 162]
   viewport 375: box 343 px, content 343 px; fits; height  570 px, tallest row 157 px; column widths [141, 201]
TABLE 3 header: 'Tip height Ceiling Event for one key'
   viewport 320: box 288 px, content 295 px; SCROLLS (cut off by 7 px); height  897 px, tallest row 205 px; column widths [85, 80, 128]
   viewport 375: box 343 px, content 343 px; fits; height  657 px, tallest row 133 px; column widths [87, 80, 175]
```

The complete list. A phone 375 px wide shows 38 monospace columns, a 390 or 393 px phone 39 or 40, a 430 px phone 44.

| Where | Width | On a 375 to 393 px phone | Action |
|---|---|---|---|
| Line 4, `Title` header | 46 columns | cut off | none possible (see below) |
| Line 5, `Authors` header | 59 columns | cut off | a shorter address shortens it (see l6-11) |
| Line 50, `T(t, x)` | 46 columns | cut off | replace, below |
| Line 52, `policy` | 72 columns | cut off | replace, below |
| Line 92, `periods` | 41 columns | cut off | replace, below |
| Line 93, `C(H)` | 43 columns | cut off | replace, below |
| Line 119, `debit` | 74 columns | cut off | replace, below |
| Table at lines 55-70 (record layout) | needs 368 px, has 343 to 361 | cut off by 7 to 25 px; the Meaning column is squeezed to 122 px, so the table is 1540 px tall | replace, below |
| Table at lines 136-141 (events) | wraps | fits at every width tested | none |
| Table at lines 175-183 (worked example) | wraps | fits from 375 px up (7 px over at 320 px only) | none |

Lines 4 and 5 cannot be wrapped. Both were tried on a copy with the BIPs repository's own `scripts/buildtable.pl`: a `Title` continued on a second line fails with "Not allowed for multi-value", and an `Authors` line with the address on a second line fails with "Malformed Authors line" (a continuation there is read as a second author). Wide preamble lines are the norm for BIPs: in all 20 Markdown BIPs of the BIPs repository the widest preamble line is 46 columns or more (median 78, maximum 122).

Proposed replacement for lines 49-53 (breaking line 52 only after the first comma leaves a 39-column line, one more than a 375 px phone shows, so the tag goes on its own line):

```
T(t, x)  = SHA256(SHA256(t) ||
                  SHA256(t) || x)
frame(x) = uint16(len(x)) || x
policy   = T(
  "WalletEpoch/Descriptors",
  frame(receive) || frame(change))
```

Proposed replacement for lines 88-94 (identifiers unchanged, so `epoch.py` and the Lean model still read the same):

```
if H < start:
  C(H) = 0
else:
  periods = floor((H - start)
                  / period)
  C(H) = min(N, initial
                + rate * periods)
```

Proposed replacement for lines 118-120:

```
debit = sum(input amounts)
      - sum(outputs independently
            verified as change)
```

Proposed replacement for the table at lines 55-70: merge the Offset and Bytes columns into one half-open byte range, the notation line 72 already uses (`record[0:108]`). Add the sentence "Byte ranges are half-open." before the table.

```
| Bytes | Field | Meaning |
|---|---|---|
| 0:4 | magic | Hex `57534501`, ASCII WSE followed by version byte 1 |
| 4:36 | genesis | Genesis block hash in the byte order of the displayed block hash, leftmost byte first |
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
```

The proposals were applied to a copy of the draft and measured the same way. A script first checked the new table against the old one (14 fields, each range equal to offset and size, names and meanings identical).

```
$ python3 -I l6-scratch/scripts/make_narrow.py bip-XXXX.md l6-scratch/proposed narrow.md
record table: 14 fields, ranges equal offset/size, names and meanings identical
$ python3 -I l6-scratch/scripts/widths.py narrow.md 36      (widest proposed line: 34 columns)
$ python3 -I l6-scratch/scripts/render_measure.py report narrow.dom.html
PRE 2 first line: 'T(t, x)  = SHA256(SHA256(t) ||'
   viewport 320: text area 256 px = 31 columns; SCROLLS (cut off by 21 px)
   viewport 375: text area 311 px = 38 columns; fits
PRE 3 first line: 'if H < start:'
   viewport 375: text area 311 px = 38 columns; fits
PRE 4 first line: 'debit = sum(input amounts)'
   viewport 375: text area 311 px = 38 columns; fits
TABLE 1 header: 'Bytes Field Meaning'
   viewport 320: box 288 px, content 309 px; SCROLLS (cut off by 21 px); height 1540 px, tallest row 205 px; column widths [85, 101, 122]
   viewport 375: box 343 px, content 343 px; fits; height 1204 px, tallest row 157 px; column widths [85, 101, 156]
   viewport 393: box 361 px, content 361 px; fits; height 1036 px, tallest row 133 px; column widths [85, 101, 174]
```

All three proposed blocks and the proposed table fit at 375 px and wider. At 320 px, the narrowest width tested, they are still 13 to 21 px over.

### l6-11 (Minor) The Authors header gives an address that cannot receive mail

Quoted line 5, with the address elided in this report: `Authors: bg002h <address>`. The address is at the domain `users.noreply.github.com`.

BIP 3 requires "The names (or pseudonyms) and email addresses of all authors" in the form of a name followed by an address in angle brackets (bip-0003.md lines 140-143). The form is met and a pseudonym is allowed. The address is a GitHub no-reply alias, and its domain does not exist in the DNS, so mail to it cannot be delivered. BIP 3 relies on reaching authors by mail: a stalled Draft is closed "unless the authors assert that they intend to continue work within four weeks of being contacted" (lines 311-313), and a takeover request is sent as "an email [...] addressed to the original authors" (lines 386-389). No BIP in the repository uses such an address.

```
$ dig users.noreply.github.com MX | grep status
;; ->>HEADER<<- opcode: QUERY, status: NXDOMAIN
$ dig users.noreply.github.com A | grep status
;; ->>HEADER<<- opcode: QUERY, status: NXDOMAIN
$ grep -l -i noreply bip-*.md bip-*.mediawiki | wc -l        (BIPs repository, 220 BIP files)
0
$ python3 -I l6-scratch/scripts/bip3_check.py bip-0003.md bip-XXXX.md bip-0123.mediawiki
ok   Authors has the form Name <address>: name 'bg002h', address domain 'users.noreply.github.com'
```

Proposed replacement: keep the pseudonym and give an address that accepts mail (a dedicated alias is enough). A short address also narrows line 5, the widest preamble line on a phone (l6-10).

### l6-12 (Minor) The companion documents ask as open questions what the draft fixes with MUST, and call the premise of mode 1 a research question

Quoted lines.

- `DISCUSSION.md` line 45: "Should a hardware signer insist on next-block eligibility by default, and how should it authenticate current input data when air-gapped?" Draft line 112: "Ordinary payments MUST be checked for eligibility for the next block at the signer's accepted tip". Draft line 126: "If the signer cannot establish its required view it MUST refuse ordinary signing."
- `DISCUSSION.md` line 42: "Should version 1 include bounded recovery at all, or should every loss of trusted state require an independent fallback?" Draft lines 68 and 145-159 put bounded recovery in version 1.
- `DISCUSSION.md` line 46: "Can two independent implementations exchange this policy without either silently relaxing a restriction?" Draft line 27 gives exchange between wallets as a motive.
- `README.md` line 20: "The central research question is whether a signer can preserve a coarse upper bound more reliably than its exact cursor."

Nothing in `README.md` or `DISCUSSION.md` contradicts the draft on a fact; the claims and numbers in both were checked (see "What holds"). The mismatch is one of strength. The draft states three points as settled requirements that its own cover note asks reviewers to decide, and its distinguishing mode rests on what the README calls a research question. BIP 3 describes the BIPs repository as "a publication medium and archive for mature proposals" (line 73) and sends ideas and first sketches to the mailing list first (lines 204-208 and 218-221). A reader who sees both files will treat the draft as an idea, which is the right stage for it, and will discount the MUSTs.

Proposed change: mark the open points where they stand in the draft, so the two documents agree. For example, after line 112:

> Open question: whether next-block eligibility should be a requirement or a default that the owner can change is not settled. See question 4 in DISCUSSION.md.

and at line 147, after "This mode is experimental.":

> Open question: whether version 1 should include this mode at all. See question 1 in DISCUSSION.md.

### l6-13 (Minor) Scope and type: one document covers eight topics, and only the codec can be implemented today

Quoted lines.

- Draft line 19: "It changes no consensus rule, adds no signature algorithm and requires no on-chain metadata."
- Draft line 80: "Where no such binding exists, implementations MAY exchange the record for analysis or watch-only use. They MUST NOT infer the availability of a stateful signing algorithm from this record."
- Draft line 214: "This draft assigns no descriptor for a post-quantum key. It does not imply support for any candidate scheme."
- Draft line 147: "This mode is experimental."
- BIP 3 lines 179-181: "The distinguishing characteristic of a Specification BIP is that it can be implemented, and implementations can be compliant with it."
- BIP 3 lines 223-224: "It is recommended that complicated proposals be split into separate BIPs that each focus on a specific component of the overall proposal."
- BIP 3 lines 248-250: "Proposals are also not ready for number assignment if they [...] are too unfocused or too broad, fail to provide proper motivation, [...] or fail to specify the feature clearly and comprehensively."

The Specification (lines 29-170) covers eight topics in 2,352 words: the record and commitment, registration, the block-height allowance, signing and interruption, transaction policy (next-block eligibility and a debit cap), chain evidence, recovery modes, and loss and migration reporting. Two record fields have no link to one-time indices: `max_debit` is a spending limit per transaction (its only rule is at line 122) and `depth` is a confirmation threshold for a status report (its only use is at line 165). By the draft's own statements, no implementation can sign under this document today. The merged BIPs repository agrees: no BIP there defines a stateful signature scheme or a descriptor for one, and the preamble of BIP 361 still reads "Requires: TBD Post Quantum Signature BIP" (open pull requests were not searched). What can be implemented and tested now is the 112-byte codec and the ceiling function.

This is not a defect in any sentence, so it is graded Minor. It is the ground a BIP editor would use to say "not yet": the type says an implementation can comply, and the scope is wide for one BIP. Proposed change, for the author to decide: either add a Rationale entry that says why the debit cap and the migration depth share a record with the slot schedule, or split the text into (1) the record, the schedule and the recovery byte as a Specification, and (2) the signer discipline, chain evidence and migration reporting as an Informational companion.

### l6-14 (Nit) Conventions of the BIPs repository

- Links. The draft links nine times to `bips.dev` (BIPs 65, 68, 112, 113, 174 twice, 380, 382, 388) and once to a GitHub `blob/master` URL (BIP 393). In the BIPs repository the Markdown BIPs link to other BIPs by relative file name (28 links) or by GitHub URL (27 links); none links to `bips.dev`. Use `bip-0380.mediawiki` style links, as BIP 3 does.
- File name. BIP 3 lines 234-237: a draft "should be provided as a file named with a working title of the form 'bip-title.[md|mediawiki]'" and "authors should refer to their BIP by name only" until a number is assigned. The file is `bip-XXXX.md` and the directory `bip-XXXX/`.
- Licence link. Line 235 links to `LICENSE` at the repository root. The BIPs repository has no such file, and BIP 3 lines 173-175 allow auxiliary files only in the BIP's own subdirectory. Link to the licence text by URL, as BIP 3's own Copyright section does, or move the file to `bip-XXXX/LICENSE`.
- Vector licence. BIP 3 lines 414-416: "It is recommended to make any test vectors available under CC0-1.0 or FSFAP in addition to any other licenses". The vectors are under BSD-2-Clause only.
- The tagged hash at line 50 is the construction of BIP 340; cite it. "WSE" (line 57) is never expanded.

### l6-15 (Nit) Two small overstatements in DISCUSSION.md

- Line 19: "This requires a compatible signature scheme, a hard ceiling on every allocation, and proof that no other session can use the key. The [Lean model] makes those assumptions explicit." The model states the second and third (`commit` requires `n < bound s h`; one `History` per key). It has no notion of a signature scheme, so it does not state the first. The draft's own sentence at line 224 is accurate. Proposed: "The Lean model makes the last two explicit."
- Line 27: "Sweep through an available independent recovery path". Draft line 143 also allows "an independently safe stateless operation permitted by the signature scheme". Proposed: "Sweep through the scheme's stateless operation or an independent recovery path".

### l6-16 (Nit) Worked example wording

- Line 185: "Using the reorganized tip 904,319 instead would repeat index 33." More exactly, the cut would set the cursor to 33, and index 33 would be reserved a second time as soon as the tip is back at 904,320; at 904,319 itself C is 33 and nothing can be reserved. Proposed: "Using the reorganized tip 904,319 instead would set the cursor to 33, and the next reservation would repeat index 33."
- Line 134 says "Exporters SHOULD select mode 0 by default." The record the draft prints at line 220, and the worked example, use mode 1. Say in line 220 that the example record uses mode 1 because the example shows a mode 1 cut.

### l6-17 (Nit) The note on AI assistance is in README.md only

`README.md` line 44 says the work was "Prepared by bg002h with AI assistance". The draft file carries no such note, and a draft travels as one file. BIP 3 has no rule on this today: its changelog records that version 1.3.0 (2025-10-22) added "Restrict use of AI/LLM tools, require original work" and that version 1.4.0 (2025-12-09) reverted it; the sentence that was added and removed read "No content may be generated by AI/LLMs and authors must proactively disclose up-front any use of AI/LLMs" (BIPs repository commits d083ce5 and 3d07d12). What remains is "provided the content is of high quality, e.g., does not waste the community's time" (lines 40-41). Given that history, say it in the mailing-list post itself.

### l6-18 (Minor) No related-work entry, and the schemes the draft is for are never named

Quoted lines.

- BIP 3 lines 99-101: "Rationale [...] It should describe related work and alternate designs that were considered."
- Draft line 231: "[RFC 8554, section 9.2] discusses reliable storage for a related stateful signature scheme."
- Draft line 214: "the [SHRINCS 0.2.0 state rules] prohibit restoring counters and require stateless use when correct state is unavailable."

Those two sentences are the draft's whole account of prior work, and one of them is a scheme that rules out the draft's new mode. The draft never names a signature scheme it is meant for.

```
occurrences in bip-XXXX.md / README.md / DISCUSSION.md
XMSS 0/0/0   LMS 0/0/0   NIST 0/0/0   800-208 0/0/0   8391 0/0/0   SPHINCS 0/0/0   SLH-DSA 0/0/0
SHRINCS 1/0/0   8554 1/0/0   "related work" 0/0/0
```

The standard texts on stateful hash-based signatures exist and a reviewer will expect them: RFC 8391 ("XMSS: eXtended Merkle Signature Scheme"), RFC 8554 ("Leighton-Micali Hash-Based Signatures", whose section 9.2 "Stateful Signature Algorithm" points to a state-management paper as [STMGMT]) and NIST SP 800-208 ("Recommendation for Stateful Hash-Based Signature Schemes"). Titles were checked at the sources; what each says about skipping indices and reserving state is for the post-quantum lens.

Proposed change: add a Rationale entry "**What is this built on, and which schemes is it for?**" that names each scheme in scope, cites its own state rule, and says for each whether mode 1 may be used. One table with three or four rows answers the first question a cryptographer will ask.

### l6-19 (Nit) Ten one-line sentences give a conclusion without the case it answers

Each of these reads as the last line of an argument the reader was not shown. An outside expert cannot tell which situation the sentence rules on.

- Line 112: "A nonzero locktime alone does not imply a future payment."
- Line 114: "The policy cannot tell when a user will broadcast a transaction that is already eligible."
- Line 122: "A recipient label is insufficient."
- Line 159: "Advancing the clock faster cannot resolve that conflict."
- Line 165: "An unexplained spend is a separate condition." and "Broadcast alone is pending."
- Line 169: "The guarantee is limited to spending the migrated funds on the accepted chain." (No guarantee has been named.)
- Line 197: "Even a perfectly authenticated short phrase can be old."
- Line 204: "A time lock does not expire another spending path."
- Line 206: "A fixed fiat threshold cannot replace validation or freshness checks."

Proposed: for each, state the case first, then the rule. Example for line 122: "A label or address-book entry that names an output as the owner's does not make it change. Only an output whose script the signer derives from the registered change descriptor counts as change."

### l6-20 (Nit) One word fails the BIPs repository's typo check

Quoted line 155: "For example, a non-clonable signing controller can record a protected maximum admitted height before issuing any slots for a new credit interval."

The BIPs repository runs four CI jobs on every push and pull request (`.github/workflows/github-action-checks.yml`): link format, table build, a diff check whose own name says it "fails until number assignment", and "Typo Checks" (`crate-ci/typos` with the repository's `.typos.toml`). The first two pass (see "What holds"). The typo check fails on one word. This check is the only subject of the repository's `CONTRIBUTING.md`: "Among other tasks, the CI verifies that changes do not contain common typos." It was run on a copy of the draft and its `bip-XXXX/` directory placed next to the repository's `.typos.toml`:

```
$ cd typos-run && typos ; echo "exit $?"          (typos-cli 1.53.0; output condensed)
error: `clonable` should be `cloneable`
    ./bip-XXXX.md:155:20
exit 2
```

A general spelling pass (hunspell, en_US) over the draft, `README.md` and `DISCUSSION.md` finds no other misspelling; every other unknown word is a technical term or a name.

Proposed replacement for the first sentence of line 155:

> For example, a signing controller that cannot be cloned can record a protected maximum admitted height before issuing any slots for a new credit interval.

With that change the same command exits 0. `README.md` and `DISCUSSION.md` pass as they are.

## The proposed texts taken together

Every definite replacement text above was applied to one copy of the draft by a script: 33 changes, from l6-1, l6-3, l6-4, l6-5, l6-7, l6-9, l6-10, l6-12, l6-16, l6-20 and the six rows of l6-6 that have a single wording. The script stops unless each old sentence occurs exactly once at its line and each new text appears in this report as printed. Not applied: the rows of l6-6 marked (choice), the alternative wording of l6-4, l6-11 (needs a real address), and l6-13, l6-14, l6-17, l6-18 and l6-19, which give advice and not replacement text. The vectors and the two tests of l6-2 were run separately (see there).

```
$ python3 -I l6-scratch/scripts/make_all.py bip-XXXX.md l6-scratch/proposed <this report> all/bip-XXXX.md
applied 33 changes; wrote all/bip-XXXX.md (256 lines)

typo check (typos-cli 1.53.0, BIPs repository .typos.toml):          exit 0
scripts/buildtable.pl with a number and a date filled in:            exit 0
scripts/link-format-chk.sh:                                          exit 0
code lines wider than 34 columns:                                    lines 4 and 5 only (the preamble)
blocks and tables at 375, 390, 393 and 430 px, preamble aside:       all fit
keyword totals: 6 MAY, 36 MUST, 8 MUST NOT, 5 SHOULD  ->  10 MAY, 58 MUST, 20 MUST NOT, 5 SHOULD
spelling (hunspell en_US): no unknown word that is not a technical term or a name
worked example recomputed with the line 185 wording of l6-16:        FAILURES: none
```

The copy is 256 lines and 4,339 words against 235 and 3,718. Most of the growth is the "Terms" subsection of l6-7 and the sentences that l6-1 splits so that each carries its own keyword.

## What holds

Tried to break, could not. One line each.

- Preamble against BIP 3 (template parsed from `bip-0003.md` itself): header set, order, required headers, `Layer`, `Status` and `Type` values, title length 37 of 50, licence in the acceptable list, `BIP: ?` and `Assigned: ?`.
- Two of the BIPs repository's four CI jobs, on a copy with a number and a date filled in: `scripts/buildtable.pl` prints a table row and exits 0; `scripts/link-format-chk.sh` exits 0. (The diff check cannot pass before a number is assigned. The typo check fails on one word: l6-20.)
- Sections: Abstract, Motivation and Copyright (mandatory), Specification (required for the type), Rationale, Backward compatibility and Reference implementation are present; the Copyright text matches the `License` header.
- Worked example, lines 173-187: 61 recomputed values, 0 mismatches. Every ceiling in the table, the cursor replay (31, 33, 34), U = 904,320 giving 34, the tip 904,319 giving 33, the debit of 250,000 and the one-satoshi overrun, the 112-byte layout and all 14 offsets, the 2,100,000,000,000,000 limit, and "nine bits" at line 197.
- Line 220: the identifier and the last four bytes recompute; the first vector encodes the worked example's schedule and its 250,000 cap.
- All 12 ceiling vectors recompute independently of `epoch.py`; line 222's statements about the JSON form hold (decimal strings, `[index, height, result]`, two descriptors). The one genesis value in the file is the regtest genesis hash, in display order (Bitcoin Core v30.0, `src/kernel/chainparams.cpp` line 593).
- `DISCUSSION.md` numbers: 34 indices after 30 intervals; 252 intervals until a 256-slot ceiling is full.
- `DISCUSSION.md` line 48 on BIP 360 and BIP 361: both are in the BIPs repository with Status Draft; 360 is an output type ("Pay-to-Merkle-Root (P2MR)"), 361 is "Post Quantum Migration and Legacy Signature Sunset".
- Draft line 191 on BIP 393: `bip-0393.mediawiki` line 90 does require that an unknown annotation key be ignored.
- The tagged hash at line 50 is exactly BIP 340's (`bip-0340.mediawiki` line 120).
- `README.md` table rows 1 to 4 each match a rule of the draft (lines 105 and 138; 139 to 147; 141 and 163 to 165; 163 and 169).
- `README.md`: "uses only the Python standard library" (imports are dataclasses, hashlib, struct, json, pathlib, unittest); every relative link in `README.md` and `DISCUSSION.md` resolves.
- No capitalised keyword other than the four declared at line 31 is used (no SHALL, REQUIRED, RECOMMENDED, SHOULD NOT).
- Pipe tables are acceptable Markdown for a BIP: 10 of the 20 Markdown BIPs in the repository use them.
- BIP 3 has no rule on AI assistance in force (version 1.4.0).

## Outside my lens

- The schedule is per key, and a ranged descriptor derives a new key for every address; what an "actual key" (lines 102 and 224) is for a descriptor wallet decides whether the ceiling ever binds (safety and post-quantum lenses).
- With 32-bit `initial`, `rate` and heights, C(H) cannot reach N when N is 2^64, so "saturating at N" has no reachable test case for the largest record (interoperability lens).
- Lines 112 and 126 require fresh chain state for every ordinary signature, and the draft defines no message that carries it from host to signer (protocol lens).

## Counts

C 0 / I 5 / M 9 / N 6
