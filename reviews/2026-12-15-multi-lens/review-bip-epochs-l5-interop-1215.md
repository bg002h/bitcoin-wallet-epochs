**⚠ 2 Important, 0 Critical. l5-1: all 12 `invalid` vectors have the wrong length, so only the length rule is tested and a decoder with every other check removed passes the whole suite. l5-2: "no annotations or private keys" (L43) is not testable from the prose and neither implementation enforces it.**

# review-bip-epochs-1215, lens l5: clean-room interoperability of the draft BIP "Wallet Epochs for Stateful Signatures"
Fable 5.2 (claude-fable-5-2), max effort. Reviewer only; the draft was written by bg002h with Codex (Astra).

Target: github.com/bg002h/bitcoin-wallet-epochs at 5af0ff3d1d4fb6b00b9a3cfcbd5ed3d479da5bf0, read-only.
Copy: `<local>/l5`. Work files: `l5-evidence/cleanroom/` (manifest with
hashes at the end). Line numbers (`L43` and so on) are `bip-XXXX.md` at 5af0ff3 unless a file is named.

Lens question: can a second implementer build an interoperable codec and ceiling function from the prose alone?

## Answer

Yes for the 112-byte record, the identifier, the policy hash and C(H). A codec written from the prose alone, frozen
before the reference or the vectors were opened, matched all 3 valid vectors and all 12 ceilings on its first run and
then agreed with the reference on 24,000,000 generated records (accept/reject, decoded fields, identifier, re-encoding)
and 190,592,445 ceiling evaluations with zero disagreements.

No for two things around it:

1. The negative vectors cannot confirm any decoder rule except length (l5-1): all 12 `invalid` wires have the wrong
   length, so a decoder that enforces nothing but the length still passes every vector and the reference's
   own 14 tests. This is the direct answer to DISCUSSION.md question 5 ("Can two independent implementations exchange
   this policy without either silently relaxing a restriction?"): today, nothing would notice.
2. Descriptor acceptance (l5-2, l5-3): "no annotations or private keys" is not defined in a testable way, the
   reference applies neither that nor the checksum rule, and no vector exercises any descriptor rule.

Four smaller gaps also forced a guess (heights above 2^32-1, "unsupported range", the debit domain, the export
container: l5-4 to l5-7), and five nits are wording.

Grading note. Grades follow the severity scale of this review's brief. l5-4 to l5-7 are places where an implementer
must choose; each either fails closed or needs an input that no valid chain can produce, so they are Minor on that
scale. A reader who treats every implementer-must-choose gap as blocking would raise those four.

## Method and clean-room order

1. Read `bip-XXXX.md` only. Fetched the BIP 380 text it requires
   (`https://raw.githubusercontent.com/bitcoin/bips/master/bip-0380.mediawiki`, sha256 d26c2e98..., sections
   "Character Set" and "Checksum") because L43 makes a valid BIP 380 checksum a MUST.
2. Wrote `cleanroom/wse.py` (encode, decode with every L74 rejection, identifier, policy commitment, C(H), debit;
   Python 3 standard library) and `cleanroom/GUESSES.md` (17 forced guesses, each with the choice frozen into the code).
3. Ran `cleanroom/selftest_prose.py` (prose facts only: worked example L173-187, BIP 380 checksum vectors): 40 checks, FAILS 0.
4. Froze the three files (`cleanroom/FREEZE.sha256`, 2026-12-15T17:32:40Z) BEFORE opening `vectors.json`, `epoch.py`
   or `test_epoch.py`. `wse.py` was not edited afterwards (`sha256sum -c` still passes); later experiments that needed
   a changed codec patched a copy in memory.
5. Ran the frozen codec against `vectors.json` (`cleanroom/run_vectors.py`): FAILS 0. All 3 valid records decode,
   re-encode byte-identically, and give the vector's policy, identifier and fields; all 12 ceilings match; all 12
   invalid wires are rejected (but see l5-1: every one of them for its length).
6. Only then read `epoch.py` and `test_epoch.py` and ran the differential (`cleanroom/differential.py`), the
   exhaustive small-domain check, and the mutation experiments reported under the findings.

External sources fetched and used (raw text saved, then searched; nothing quoted from memory):
- BIP 380, `https://raw.githubusercontent.com/bitcoin/bips/master/bip-0380.mediawiki`, sections "Specification",
  "Character Set", "Checksum", "Test Vectors".
- Draft BIP 393, `https://raw.githubusercontent.com/bitcoin/bips/master/bip-0393.mediawiki`, sections "General Form",
  "Annotation Expressions", "Character Set and Checksum", "Semantics", "Test Vectors".
- BIP 32, `https://raw.githubusercontent.com/bitcoin/bips/master/bip-0032.mediawiki`, "Test vector 1" (public test keys
  used in proposed vectors).
- Bitcoin Core v30.0, `https://raw.githubusercontent.com/bitcoin/bitcoin/v30.0/src/kernel/chainparams.cpp`, lines 485-487
  and 591-593 (signet and regtest genesis); `.../src/script/parsing.cpp` lines 24-31 and `.../src/script/descriptor.cpp`
  lines 2273, 2539 and 2738-2753 (descriptor parsing; read, not run).

## Differential result (clean-room `wse.py` against the repository's `epoch.py`)

`python3 -B cleanroom/differential.py <repo>/bip-XXXX 24 1000000 20261215 cleanroom/diff_full.json` (24 processes, 260 s).
Records were packed by the harness itself, so wires that neither encoder would emit reached both decoders.

| compared | cases | result |
|---|---:|---|
| decode: accept or reject | 24,000,000 (8,294,805 accepted by both; 15,705,195 rejected by both) | 0 disagreements |
| decode: fields, identifier and re-encoding of accepted records | 8,294,805 | identical |
| single-fault records, 17 fault kinds of about 451,000 cases each (three length faults, magic, version, reserved, recovery mode, zero period, zero depth, zero initial, zero rate, initial > N, rate > N, debit limit, three check faults) | 7,675,192 | every case rejected by both, each for the rule under test |
| encode from field values, in range and out of range (-1, 2^32, 2^64, booleans) | 6,000,000 | identical accept/reject and bytes |
| ceiling C(H) | 190,592,445 (136,073,147 values, of which 47,377,750 saturated at N and 2,237,652 had N = 2^64; 54,519,298 heights outside 0..2^32-1 refused by both) | 0 disagreements |
| policy commitment under the byte rules (length, 0x21..0x7e, pair differs) | 1,200,000 pairs (745,723 accepted by both) | identical accept/reject and hash |
| policy commitment with the clean-room also enforcing the L43 checksum MUST | the 745,723 pairs the reference accepts | 696,969 (93.5%) rejected by the clean-room: l5-3 |
| debit | 16,589,610 | identical except 2,348,501 cases whose input total exceeds 2,100,000,000,000,000: l5-6 |

Decode case mix: 7,205,866 valid; 7,675,192 single-fault; 2,399,704 with two or three faults; 4,322,301 with every field
random; 958,993 with one bit flipped; 958,808 with one bit flipped and the check recomputed; 479,136 random bytes.
With N = 2^64 the largest ceiling seen was 18,446,744,069,414,584,320 = 2^64 - 2^32 (see l5-4).

The harness can fail: with the clean-room side deliberately broken (`WSE_MUTATE=...`, 6,000 decode cases each) it
reported 9,476 disagreements for a ceiling without saturation, 2,021 for `start` excluded, 248 for a dropped rate rule,
203 for a little-endian frame length, 3,542 for a changed record tag and 189 for an exclusive debit bound; 0 unmodified.

Exhaustive small domain (`python3 -B cleanroom/exhaustive_small.py <repo>/bip-XXXX`): every record with start 0..5,
period 1..5, last 0..7, initial and rate 0..9, at every height 0..45: "records tried 24000, accepted by both 6120,
ceilings compared 281520 (saturated 242190), disagreements or invariant failures 0" (invariants: C is non-decreasing in
H and never above N).

## Findings

### l5-1 (Important). All 12 `invalid` vectors have a length other than 112 bytes, so 10 of them do not test the rule they name, and the reference suite still passes with every decoder check except length removed

Quoted text:
- L222: "The [vectors](bip-XXXX/vectors.json) include independent regtest records, malformed encodings and ceiling boundaries."
- L74: "A decoder MUST reject any other length, magic, version, reserved value or recovery mode, a bad check, a zero
  period or depth, and a debit limit above 2,100,000,000,000,000 satoshis. Let `N = last + 1`. Both initial and rate
  MUST be in `[1, N]`."
- `bip-XXXX/test_epoch.py:30-33`:

```
    def test_rejections(self):
        for v in VECTORS["invalid"]:
            with self.subTest(v["reason"]), self.assertRaises(ValueError):
                Epoch.decode(bytes.fromhex(v["wire"]))
```

Executed evidence 1, the unmodified reference rejects every invalid vector with the same message
(`python3 -I -B cleanroom/ref_reasons.py <repo>/bip-XXXX`):

```
invalid[ 0] label='truncated'                bytes=111  reference raises: 'record length'
invalid[ 1] label='trailing byte'            bytes=113  reference raises: 'record length'
invalid[ 2] label='wrong version'            bytes=111  reference raises: 'record length'
invalid[ 3] label='reserved byte'            bytes=111  reference raises: 'record length'
invalid[ 4] label='unknown recovery mode'    bytes=111  reference raises: 'record length'
invalid[ 5] label='zero depth'               bytes=110  reference raises: 'record length'
invalid[ 6] label='zero period'              bytes=108  reference raises: 'record length'
invalid[ 7] label='zero initial'             bytes=108  reference raises: 'record length'
invalid[ 8] label='zero rate'                bytes=108  reference raises: 'record length'
invalid[ 9] label='initial exceeds capacity' bytes=104  reference raises: 'record length'
invalid[10] label='amount over limit'        bytes=104  reference raises: 'record length'
invalid[11] label='stale checksum'           bytes=111  reference raises: 'record length'
summary: {'record length': 12}
```

Executed evidence 2, how each wire differs from `valid[0]` (`python3 -I -B cleanroom/explain_invalid.py <repo>/bip-XXXX/vectors.json`;
"splice" = the bytes of valid[0]'s 108-byte body that were replaced; the mutation removed more bytes than it wrote in every
field case, and the 4 check bytes were then computed over the shortened body):

```
invalid[ 2] 'wrong version'            len=111  body=107  splice at byte 3 (magic[0:4]): 010f -> 02   tail==T(body)[:4]: True
invalid[ 3] 'reserved byte'            len=111  body=107  splice at byte 107 (reserved[107:108]): 00 -> ''   tail==T(body)[:4]: True
invalid[ 4] 'unknown recovery mode'    len=111  body=107  splice at byte 106 (recovery[106:107]): 0100 -> 02   tail==T(body)[:4]: True
invalid[ 5] 'zero depth'               len=110  body=106  splice at byte 105 (depth[104:106]): 0601 -> ''   tail==T(body)[:4]: True
invalid[ 6] 'zero period'              len=108  body=104  splice at byte 79 (period[76:80]): 9000000004 -> 00   tail==T(body)[:4]: True
invalid[ 7] 'zero initial'             len=108  body=104  splice at byte 83 (initial[80:84]): 0400000001 -> 00   tail==T(body)[:4]: True
invalid[ 8] 'zero rate'                len=108  body=104  splice at byte 87 (rate[84:88]): 01000000 -> ''   tail==T(body)[:4]: True
invalid[ 9] 'initial exceeds capacity' len=104  body=100  splice at byte 94 (last[88:96]): ffff000000000003d090 -> 0001   tail==T(body)[:4]: True
invalid[10] 'amount over limit'        len=104  body=100  splice at byte 96 (max_debit[96:104]): 000000000003d09000060100 -> ffffffff   tail==T(body)[:4]: True
invalid[11] 'stale checksum'           len=111  body=107  splice at byte 71 (epoch[68:72]): 0700 -> 09   tail==T(body)[:4]: False
invalid vectors whose length is not 112 (rejected by the length rule alone): 12 of 12
```

Executed evidence 3, a mutant of the reference whose `Epoch.decode` checks ONLY the length (no magic, version,
reserved, recovery, period, depth, initial, rate, debit-limit or check-byte test; it accepts 112 zero bytes) passes the
whole reference suite. The mutant is `bip-XXXX/epoch.py` with this change (`python3 -I -B cleanroom/make_mutant.py
<repo>/bip-XXXX cleanroom/mutant`):

```
85,89c85,88
<         if magic != MAGIC or reserved:
<             raise ValueError("unsupported version or reserved byte")
<         obj = cls(*fields)
<         if obj.encode() != raw:
<             raise ValueError("checksum")
---
>         # MUTANT: no magic/version/reserved test, no field validation, no check-byte test.
>         obj = object.__new__(cls)
>         for name, value in zip(cls.__dataclass_fields__, fields):
>             object.__setattr__(obj, name, value)
```

Next to the unmodified `test_epoch.py` and `vectors.json`, `python3 -B test_epoch.py -v` then gives (excerpt; all 14
lines read "ok"):

```
mutant decode(112 zero bytes) -> 0 0 accepted
test_rejections (__main__.Wire.test_rejections) ... ok
Ran 14 tests in 0.005s
OK
```

Why it matters for interoperability: the vectors are the only machine-checkable statement of the L74 rejection rules.
As published, a second implementation can pass all 27 vectors and still accept a record with any version byte, a
nonzero reserved byte, recovery mode 2..255, zero period (a later division by zero), zero depth, zero or over-capacity
initial/rate, a debit limit above 2,100,000,000,000,000, or wrong check bytes. Two implementations that both "pass the vectors" can
therefore disagree on accept/reject for every rule in L74 except length. The labels also misreport what is tested
(a false PASS for 10 of 12 named rules).

Proposed replacement: see "Proposed corrected vectors" at the end of this report (generated by
`cleanroom/make_fixed_vectors.py`; every wire is exactly 112 bytes except the two length cases, each violates exactly one
rule, check bytes are recomputed except in the check cases, and both the reference and the clean-room decoder reject each
one for the named rule). Also change `test_rejections` to assert the reason (each vector carries a neutral `"rule"` key
that the test maps to the reference's error message; the diff is below), and add to L222: "Every invalid record except
the two length cases is exactly 112 bytes, differs from the first valid record in one field, and carries recomputed
check bytes unless the check is the field under test. Each names the single rule it violates."

Executed evidence 4, single-rule mutation kill matrix (`python3 -I -B cleanroom/kill_matrix.py <repo>/bip-XXXX/vectors.json
cleanroom/fixed_vectors.json`). Thirteen copies of a rule-by-rule decoder, each with exactly one L74 rule removed, were fed
the published list and the corrected list:

```
| decoder mutant: rule removed | published invalid list (12 wires) | corrected invalid list (18 wires) |
| length | KILLED by #1 'trailing byte' | KILLED by #1 |
| magic | survives (all 12 still rejected) | KILLED by #2 |
| version | survives (all 12 still rejected) | KILLED by #3, #4 |
| check bytes | survives (all 12 still rejected) | KILLED by #16, #17 |
| reserved | survives (all 12 still rejected) | KILLED by #5 |
| recovery mode | survives (all 12 still rejected) | KILLED by #6, #7 |
| zero period | survives (all 12 still rejected) | KILLED by #9 |
| zero depth | survives (all 12 still rejected) | KILLED by #8 |
| debit limit | survives (all 12 still rejected) | KILLED by #14, #15 |
| initial >= 1 | survives (all 12 still rejected) | KILLED by #10 |
| initial <= N | survives (all 12 still rejected) | KILLED by #12 |
| rate >= 1 | survives (all 12 still rejected) | KILLED by #11 |
| rate <= N | survives (all 12 still rejected) | KILLED by #13 |
published list kills 1 of 13 single-rule mutants; corrected list kills 13 of 13
```

Executed evidence 5, the same experiment on the repository's own files: `test_epoch.py` unmodified, single-rule mutants of
`epoch.py`, once with the published `vectors.json` and once with only its `invalid` list replaced by the corrected list
(`python3 -I -B cleanroom/suite_kill.py <repo>/bip-XXXX cleanroom/fixed_vectors.json cleanroom/suite_mutants`):

```
| rule removed from the reference | unmodified suite + published vectors.json | unmodified suite + corrected invalid list |
| (none: unmodified reference) | survives (14 tests OK) | survives (14 tests OK) |
| length | KILLED by test_rejections (12 failing subtests) | KILLED by test_rejections (2 failing subtests) |
| magic, version and reserved (check verified over the received bytes) | survives (14 tests OK) | KILLED by test_rejections (4 failing subtests) |
| check bytes | survives (14 tests OK) | KILLED by test_rejections (2 failing subtests) |
| recovery mode | survives (14 tests OK) | KILLED by test_rejections (2 failing subtests) |
| zero period | survives (14 tests OK) | KILLED by test_rejections (1 failing subtests) |
| zero depth | survives (14 tests OK) | KILLED by test_rejections (1 failing subtests) |
| debit limit | KILLED by test_reject_unencodable (1 failing subtests) | KILLED by test_reject_unencodable, test_rejections (3 failing subtests) |
| initial >= 1 | survives (14 tests OK) | KILLED by test_rejections (1 failing subtests) |
| initial <= N | survives (14 tests OK) | KILLED by test_rejections (1 failing subtests) |
| rate >= 1 | survives (14 tests OK) | KILLED by test_rejections (1 failing subtests) |
| rate <= N | survives (14 tests OK) | KILLED by test_rejections (1 failing subtests) |
single-rule mutants surviving the reference suite: 9 of 11 with the published vectors, 0 of 11 with the corrected invalid list
```

A decoder that accepts a zero period goes on to divide by zero: the length-only mutant accepts such a record and its
`ceiling()` raises `ZeroDivisionError('division by zero')` (`cleanroom/sanity_checks.py`).

The full proposal (corrected `invalid` list with a `"rule"` key, four boundary records that must be accepted, thirteen
more ceilings, and a three-place change to `test_epoch.py`) was run as a suite: 14 tests OK on the unmodified reference,
16 failing subtests on the length-only mutant (`python3 -B cleanroom/make_proposed_suite.py <repo>/bip-XXXX
cleanroom/fixed_vectors.json cleanroom/mutant cleanroom/proposed`):

```
proposed vectors.json: 7 valid, 25 ceilings, 18 invalid covering 11 rules: check, depth, initial, length, magic, max_debit, period, rate, recovery, reserved, version
reference-unmodified             exit=0  Ran 14 tests in 0.003s | OK
length-only-mutant               exit=1  Ran 14 tests in 0.006s | FAILED (failures=16)
GREEN on the reference: True; RED on the mutant: True
```

The test change (diff of `bip-XXXX/test_epoch.py`):

```
11c11,14
< A, B, LARGE = [Epoch.decode(bytes.fromhex(v["wire"])) for v in GOOD]
---
> RECORDS = [Epoch.decode(bytes.fromhex(v["wire"])) for v in GOOD]
> A, B, LARGE = RECORDS[:3]
> RULE_ERROR = {"length": "record length", "check": "checksum", "magic": "unsupported version or reserved byte",
>               "version": "unsupported version or reserved byte", "reserved": "unsupported version or reserved byte"}
32c35,38
<             with self.subTest(v["reason"]), self.assertRaises(ValueError):
---
>             if v["rule"] != "length":
>                 self.assertEqual(len(bytes.fromhex(v["wire"])), 112, v["reason"])
>             error = RULE_ERROR.get(v["rule"], "integer range")
>             with self.subTest(v["reason"]), self.assertRaisesRegex(ValueError, error):
55c61
<             record = [A, B, LARGE][case]
---
>             record = RECORDS[case]
```

A reader can confirm the defect without any of the review's files, from the repository root:

```
$ python3 -B -c "import json;[print(len(bytes.fromhex(v['wire'])),v['reason']) for v in json.load(open('bip-XXXX/vectors.json'))['invalid']]"
111 truncated
113 trailing byte
111 wrong version
111 reserved byte
111 unknown recovery mode
110 zero depth
108 zero period
108 zero initial
108 zero rate
104 initial exceeds capacity
104 amount over limit
111 stale checksum
```

### l5-2 (Important). L43 "with no annotations or private keys" is not defined testably: annotated and private-key descriptors pass the byte rule, the checksum rule, the reference and the clean-room codec

Quoted text:
- L43: "Each descriptor MUST be a supported [BIP 380](https://bips.dev/380/) output descriptor including its valid
  eight-character checksum. Version 1 accepts printable non-space ASCII bytes `0x21` through `0x7e`, with no annotations
  or private keys."
- L191 (the only other mention, in Rationale): "[Draft BIP 393](...) describes recovery annotations whose unknown keys
  readers must ignore."
- L218: "The [Python reference](bip-XXXX/epoch.py) implements binary encoding, binding of already validated descriptors ..."

The word "annotations" is not defined in the Specification, and the preamble has `Requires: 380` only. Checked against the
source: draft BIP 393 (`https://raw.githubusercontent.com/bitcoin/bips/master/bip-0393.mediawiki`, sha256 b3bf6af5...,
sections "General Form" and "Character Set and Checksum") defines an annotated descriptor as
`SCRIPT?key=value&key=value#CHECKSUM`, states "The delimiter characters `?`, `=`, and `&` are already members of the
INPUT_CHARSET defined in BIP 380" and "The checksum is computed over the full descriptor string including annotations".
So an annotated descriptor consists only of bytes `0x21`..`0x7e` AND carries a valid BIP 380 checksum: it passes both
machine-testable rules of L43. Likewise a descriptor holding an `xprv` is printable ASCII with a valid checksum.
Detecting a private key needs a BIP 380 key-expression parser (xprv/tprv, WIF); no byte rule is given.

Executed (`python3 -B cleanroom/desc_cases.py <repo>/bip-XXXX <bip-0393.mediawiki>`; the first three rows are the three
complete annotated descriptors printed in draft BIP 393's own test vectors; "clean-room, checksum enforced" is a codec that
applies every byte-testable rule of L43 including BIP 380 `descsum_check`):

```
| receive descriptor | BIP 380 checksum valid | reference descriptors() | clean-room, checksum enforced | clean-room, bytes only |
| BIP 393 annotated: wpkh([deadbeef/84h/0h/0h]xpub6ERApfZwU... | yes | accept 72e4909cc6164f30 | accept 72e4909cc6164f30 | accept 72e4909cc6164f30 |
| BIP 393 annotated: wpkh(0260b2003c386519fc9eadf2b5cf124dd... | yes | accept 4e4327d77331aec7 | accept 4e4327d77331aec7 | accept 4e4327d77331aec7 |
| BIP 393 annotated: tr(xpub6BgBgsespWvERF3LHQu6CnqdvfEvtMc... | yes | accept cb98c011a76736c9 | accept cb98c011a76736c9 | accept cb98c011a76736c9 |
| private key (BIP 32 test xprv), valid checksum | yes | accept b1423beb5b7c15ff | accept b1423beb5b7c15ff | accept b1423beb5b7c15ff |
```

Two readings, two outcomes:
- Reading A (the two rules are part of export validity, enforced wherever `policy` is computed or checked): the four
  exports above are invalid. An implementer must then choose how to recognise an annotation (any `?`; a well-formed
  BIP 393 `ANNOT`; something else) and a private key, with no vector to compare against.
- Reading B (they are signer duties under "Signers MUST validate descriptor semantics", and the commitment is a pure hash
  over "already validated" strings, as the reference does): coordinators and watch-only tools accept the four exports
  and issue a record whose `policy` commits to an annotated or private descriptor.

Under A the export is rejected; under B it is accepted and given an identifier. Under B the same wallet also gets a
different identifier depending on whether an annotation such as `?gl=30` was present in the exported string, and a
later change of an annotation value changes the identifier of an otherwise identical policy (the commitment covers the
exact bytes, L45). For a private key the difference is a security one: an exporter that emits an `xprv` descriptor by
mistake is stopped under A and passed along under B. Neither the reference nor any vector tells an implementer which
reading is intended.

Limits of this finding. A signer whose parser implements BIP 380 without BIP 393 refuses an annotated descriptor as
unparseable, so between such signers the outcome fails closed. Executed on a local Bitcoin Core 25.0-based build
(Bitcoin Satellite 0.2.4; regtest, offline, 0 connections; `python3 -B cleanroom/core_descriptor_probe.py <datadir> <rpcport>
<bip-0393.mediawiki>`, which runs `bitcoin-cli getdescriptorinfo` on each case and stops the node):

```
node: /Satoshi:25.0.0/ version 250000 connections 0
| case | getdescriptorinfo |
| plain, valid checksum (vectors.json receive) | accepted: hasprivatekeys=false, checksum=ucxz0gak |
| BIP 393 annotated, valid checksum | REJECTED: error code: -5 error message: 'wpkh(0260b2003c386519fc9eadf2b5cf124dd8eea4c4e68d5e154050a9346ea98ce600)?bh=150000' is not a valid descriptor function |
| no checksum | accepted: hasprivatekeys=false, checksum=ucxz0gak |
| wrong checksum | REJECTED: error code: -5 error message: Provided checksum 'ucxz0gaq' does not match computed checksum 'ucxz0gak' |
| private key (WIF of secret 1), valid checksum | accepted: hasprivatekeys=true, checksum=4wpu93nd |
| space after a comma, no checksum | REJECTED: error code: -5 error message: Multi: key ' 02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5' is not valid |
```

The same logic is in the Bitcoin Core v30.0 source (read, not run: `src/script/parsing.cpp:24-31`, `Func` requires the
expression to end in `)`; `src/script/descriptor.cpp:2539` then reports "is not a valid descriptor function"). The table
also shows that a parser can tell a private key (`hasprivatekeys=true`), which a byte rule cannot, and that a stock
parser accepts a descriptor with no checksum (l5-3). The divergence is therefore between byte-level tools (the
reference, a coordinator, the clean-room codec) and parsing signers, and between parsers with and without BIP 393
support. It is graded Important because the rule sits in the format definition, both existing implementations accept
what it forbids, and no vector or test would reveal it.

Proposed replacement for the L43 sentence "Version 1 accepts ... private keys.":

> Version 1 accepts only bytes `0x21` through `0x7e`. Before computing or comparing `policy`, every implementation MUST
> reject a descriptor string for which BIP 380 `descsum_check` fails, or which contains the byte `0x3f` (`?`, the
> annotation delimiter of draft BIP 393). A signer MUST additionally parse both descriptors under BIP 380 and reject a
> pair in which any key expression is a private key (a WIF key or an extended private key).

The first sentence pair is a byte test; run over twelve descriptor cases it rejects exactly the ones L43 forbids, except
the private-key case, which needs the signer's parser (`python3 -I -B cleanroom/rule_ab_check.py cleanroom/descriptor_vectors.json`):

```
 0 valid pair longer than 255 bytes each (376 and 376)  L43 rule: none                       proposed byte rules: accept
 1 empty receive                                        L43 rule: length 1..65535            proposed byte rules: reject (length 1..65535)
 2 receive of 65536 bytes                               L43 rule: length 1..65535            proposed byte rules: reject (length 1..65535)
 3 receive of 65535 bytes, no checksum                  L43 rule: valid checksum             proposed byte rules: reject (descsum_check)
 4 space in receive                                     L43 rule: bytes 0x21..0x7e           proposed byte rules: reject (bytes 0x21..0x7e)
 5 byte 0x7f in receive                                 L43 rule: bytes 0x21..0x7e           proposed byte rules: reject (bytes 0x21..0x7e)
 6 non-ASCII in receive                                 L43 rule: bytes 0x21..0x7e           proposed byte rules: reject (bytes 0x21..0x7e)
 7 identical pair                                       L43 rule: receive and change differ  proposed byte rules: reject (identical pair)
 8 receive without checksum                             L43 rule: valid checksum             proposed byte rules: reject (descsum_check)
 9 receive with a wrong checksum                        L43 rule: valid checksum             proposed byte rules: reject (descsum_check)
10 receive with a BIP 393 annotation, checksum valid    L43 rule: no annotations             proposed byte rules: reject (contains 0x3f)
11 receive with an extended private key, checksum valid L43 rule: no private keys            proposed byte rules: accept   <- needs the signer's key-expression parser
unexpected results: 0
```

Also add descriptor-pair vectors to `vectors.json` (the twelve cases above are given in "Proposed corrected vectors"),
since today no vector exercises any descriptor rule. If Reading B is intended instead, say so in L43 ("The commitment
is computed over the bytes as given; the following are registration checks, not codec checks") and move the conditions
to the Registration section.

A reader can confirm the acceptance without any of the review's files, from the repository root (the first argument is
the second annotated test vector of draft BIP 393, line 104 of its source):

```
$ python3 -B -c "import sys; sys.path.insert(0,'bip-XXXX'); from epoch import descriptors; print(descriptors('wpkh(0260b2003c386519fc9eadf2b5cf124dd8eea4c4e68d5e154050a9346ea98ce600)?bh=150000#8kehtsrj','wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99').hex())"
4e4327d77331aec73b03b077a3c858e52fd20b8816e4ce44609b17aa5457f177
```

### l5-3 (Minor). The L43 checksum MUST is not applied by the reference, no vector or test exercises any descriptor rule, and the lower length bound cannot be reached

Quoted text:
- L43: "Each descriptor MUST be a supported BIP 380 output descriptor including its valid eight-character checksum. ...
  Each string is 1 through 65,535 bytes. Receive and change MUST differ."
- L218: "... binding of already validated descriptors ..."
- `bip-XXXX/epoch.py:22-33`, `descriptors()`: docstring "Commit to two already validated, public, checksummed descriptor
  strings."; the body tests only inequality, length and the byte range.

Source check: BIP 380, "Specification": "Although the checksum is optional for parsing, applications may choose to
reject descriptors that do not contain a checksum." The draft's MUST is therefore compatible with BIP 380; the gap is
between the draft and its reference.

Executed:
- From the repository root, `python3 -B -c "import sys; sys.path.insert(0,'bip-XXXX'); from epoch import descriptors; print(descriptors('a','b').hex())"`
  prints `0c2d476d0e728d60102884082223f4418652018549dd612084de639454b9b5db`: two one-byte strings are committed.
- Differential: of 745,723 random pairs the reference accepts, 696,969 (93.5%) contain a string for which BIP 380
  `descsum_check` fails; a codec that applies the L43 MUST rejects them (the rest were generated with a valid checksum).
- No test notices any descriptor rule (`python3 -I -B cleanroom/suite_kill_desc.py <repo>/bip-XXXX cleanroom/suite_mutants_desc`):

```
| rule removed from `descriptors()` | unmodified suite + published vectors.json |
| receive and change may be identical | survives (14 tests OK) |
| no length rule (empty and >65535 accepted until to_bytes fails) | survives (14 tests OK) |
| empty descriptor accepted | survives (14 tests OK) |
| no character rule (space, control and DEL accepted) | survives (14 tests OK) |
| space accepted (0x20..0x7e) | survives (14 tests OK) |
| DEL accepted (0x21..0x7f) | survives (14 tests OK) |
descriptor-rule mutants surviving: 6 of 6
```

  (`test_full_binding` passes `(A.genesis, r, r)` and expects `ValueError`; with the identical-pair rule removed it still
  gets one, "registration mismatch", so the rule itself is never the thing tested.)
- The lower bound: the shortest string that passes BIP 380's `descsum_check` snippet is 9 bytes (`#7h0w2xvg`, the
  checksum of an empty expression), so lengths 1 to 8 can never be valid if the checksum is mandatory. (The clean-room
  codec also refuses that 9-byte string, requiring a non-empty expression; that is the reviewer's addition, not BIP 380's.)

Why Minor: it fails closed. A signer that follows the prose refuses a pair that a tool built on the reference exported;
no wrong policy is registered. Two implementations can nevertheless disagree on accept/reject (reference-derived versus
prose-derived), and nothing in the vectors says which is right. Descriptors without a checksum are an everyday input:
BIP 380 makes the checksum optional for parsing, and the Bitcoin Core 25.0-based node in l5-2 accepts one.

Proposed changes: (a) add `descsum_check` to `descriptors()` (BIP 380 gives the Python; standard library only), or state
at L218 exactly what the reference omits: "The reference applies only the length, byte-range and inequality rules to
descriptors. It does not verify the checksum, annotations or key material."; (b) add the descriptor-pair vectors given
at the end; (c) replace "Each string is 1 through 65,535 bytes." with "Each string, including `#` and its checksum, is
at most 65,535 bytes."

### l5-4 (Minor). The domain of H is not stated; the reference refuses heights above 2^32-1, and inside that domain a key with N = 2^64 can never be exhausted, so the L74 MUST about it cannot be exercised

Quoted text:
- L86: "For a validated tip height H, the exclusive ceiling C(H) for each key is" (no range for H).
- L74: "Implementations MUST represent exhaustion even when N is 2^64. Arithmetic MUST be exact or checked and
  saturating at N."
- L155: "It can store the upper end of the admitted interval in advance, truncated to the height range." ("the height
  range" is not defined anywhere.)
- `bip-XXXX/epoch.py:99`: `unsigned(height, 0, U32)`.

Executed, from the repository root (third valid vector: start 0, period 1, initial = rate = 2^32-1, last = 2^64-1):

```
$ python3 -B -c "
import sys, json
sys.path.insert(0, 'bip-XXXX')
from epoch import Epoch
L = Epoch.decode(bytes.fromhex(json.load(open('bip-XXXX/vectors.json'))['valid'][2]['wire']))
N = L.last + 1
print('N =', N, '= 2^64:', N == 2**64)
print('C(2^32-1) =', L.ceiling(2**32 - 1), '= 2^64 - 2^32:', L.ceiling(2**32 - 1) == 2**64 - 2**32, '; N - C =', N - L.ceiling(2**32 - 1))
for h in (2**32, 2**32 + 1):
    try:
        print('reference C(%d) =' % h, L.ceiling(h))
    except ValueError as e:
        print('reference C(%d) raises ValueError(%r);' % (h, str(e)), 'formula of L89-93 gives', min(N, L.initial + L.rate * ((h - L.start) // L.period)))
"
N = 18446744073709551616 = 2^64: True
C(2^32-1) = 18446744069414584320 = 2^64 - 2^32: True ; N - C = 4294967296
reference C(4294967296) raises ValueError('integer range'); formula of L89-93 gives 18446744073709551615
reference C(4294967297) raises ValueError('integer range'); formula of L89-93 gives 18446744073709551616
```

Every field is a 32-bit quantity except `last`, so for H <= 2^32-1 the unsaturated value is at most
(2^32-1) + (2^32-1)(2^32-1) = 2^64 - 2^32. That is the record above, the largest possible. Consequences:
- Reading A (heights are 32-bit, as the reference has it): a cursor can never reach 2^64, so "represent exhaustion even
  when N is 2^64" describes a state that no reservation or recovery cut in the draft can produce; a C implementer adds
  a 65th bit or a flag that no transition sets, and no vector can test it. Unsigned 64-bit arithmetic is already exact (checked:
  `python3 -B cleanroom/u64_check.py <repo>/bip-XXXX 400000` prints "records 400000, mismatches 0, 64-bit wraps 0,
  largest ceiling seen 18446744069414584320").
- Reading B (H is any non-negative integer, as the formula is written): C(2^32+1) = 2^64 = N for this record, the key
  is exhausted, and the MUST has a purpose.

The two readings give different ceilings (a value against a refusal) only for H >= 2^32. Unusual conditions needed: a
height of 2^32 or more (about 81,660 years of ten-minute blocks), or an implementation that stores U as an interval's
upper end `start + (k+1)*period - 1` without the truncation L155 mentions (needs a period above about 2^31 blocks).

Proposed replacement for L86, first sentence: "For a validated tip height H, an unsigned 32-bit integer, the exclusive
ceiling C(H) for each key is". Add after the formula: "An implementation MUST refuse to evaluate C for a height above
4,294,967,295. Within that range `initial + rate * periods` is at most 2^64 - 2^32, so unsigned 64-bit arithmetic is
exact; only `N = last + 1` can need a 65th bit, and comparing against `last` avoids it." In L155 replace "truncated to
the height range" with "capped at 4,294,967,295". In L74 either delete "Implementations MUST represent exhaustion even
when N is 2^64." or, if Reading B is intended, keep it, delete the 32-bit limit from the reference, and add a ceiling
vector `[2, 4294967297, "18446744073709551616"]`.

### l5-5 (Minor). "An unsupported range MUST be rejected." (L74) has no stated subject

Quoted text, L74: "Implementations MUST represent exhaustion even when N is 2^64. Arithmetic MUST be exact or checked
and saturating at N. An unsupported range MUST be rejected."

Range of what, unsupported by whom, rejected by which component? Three readings:
- A: a decoder may reject a record whose field values it does not support. The set of valid records then depends on
  the implementation, and the sentence sits oddly after one that requires N = 2^64 to be handled.
- B: an encoder must reject a value that does not fit its field (what `test_reject_unencodable` tests).
- C: a signer must reject N above the scheme's one-time space (already said at L80).

Under A two conforming decoders can disagree on a valid record. The vectors pin only part of it: valid[2] forces
`last` = 2^64-1 and initial = rate = 2^32-1, but the largest start in any vector is 900,000, the largest period 144,
epoch 7, depth 6, debit limit 250,000, so a decoder that refuses, say, period > 2^31-1 as "unsupported" passes every
vector. It fails closed (a refusal), hence Minor. The clean-room codec rejected nothing under this sentence, and neither
does the reference.

Proposed replacement (if B and C are meant): "An encoder MUST reject a value that does not fit its field. A decoder
MUST accept every record that passes the rules above; the limits of a particular signature scheme are applied at
registration, not by the decoder." The proposed vectors include a record with every field at its maximum, which settles
the point either way.

### l5-6 (Minor). The domain of the debit computation and the direction of the bound are not specified

Quoted text:
- L119: "`debit = sum(input amounts) - sum(outputs independently verified as change)`"
- L122: "A positive max_debit MUST bound this value."
- L187 (worked example, the only place that shows the bound is inclusive): "A cap of 250,000 permits that payment."
- `bip-XXXX/epoch.py:128-129`: `unsigned(inputs, 0, MAX_SATS)` and `unsigned(verified_change, 0, inputs)`.

The prose gives no amount range and does not say what happens when verified change exceeds the inputs. The clean-room
guesses were: amounts are non-negative integers with no upper bound, a negative debit is an error, the bound is
inclusive. Differential over 16,589,610 cases: identical results except 2,348,501 cases with an input total above
2,100,000,000,000,000, which the reference refuses ("integer range") and the clean-room evaluates (for example inputs
3,000,000,000,000,000 with change 2,999,999,999,999,000 gives debit 1,000, permitted under any cap of 1,000 or more).
Unusual condition needed: amounts summing above 21 million BTC, which no valid chain can supply (only a host giving
false amounts), and the reference side fails closed.

Proposed replacement for L122's sentence: "Amounts are integers in satoshis. A signer MUST refuse if the input total
exceeds 2,100,000,000,000,000 or if verified change exceeds the input total. If max_debit is nonzero, the signer MUST
refuse when debit is greater than max_debit; a debit equal to max_debit is permitted."

### l5-7 (Minor). "An export ... in that order" defines no serialization, and the record has no text form

Quoted text:
- L43: "An export consists of the record and the exact public receive and change descriptors, in that order. The three
  items may travel separately."
- L72: "The binary record is the interchange object. No string prefix or PSBT field is allocated."
- L27 (the stated goal): "Wallets should be able to exchange the rules for these pools ..."

There is one reasonable reading (three items carried by whatever transport), under which "in that order" has no wire
meaning. Every implementer must still invent how 112 binary bytes travel next to two ASCII strings: a file layout,
hex or base64 for clipboard and QR, and how the receiver knows which string is receive. Two wallets that each follow
the draft cannot read each other's export file without a private convention. It fails closed (an import error), and it
cannot change accept/reject of a record, an identifier or a ceiling, hence Minor. Nothing to execute: the finding is an
absence.

Proposed replacement for the two L43 sentences: "An export consists of three byte strings: the 112-byte record, the
receive descriptor and the change descriptor. This document defines no container for them. A transport MUST deliver
each byte string unmodified and MUST identify which descriptor is receive and which is change." Whether to also define
a single-string form (for example `record || frame(receive) || frame(change)`, shown in hexadecimal where text is
needed) is a design decision for the author; it is not prescribed here.

### Nits

- l5-8 (Nit). L74: "Both initial and rate MUST be in `[1, N]`" stands outside the "A decoder MUST reject" sentence, and
  nothing is said about encoders. Reference and clean-room both treat it as a decoder and an encoder rule. Replacement:
  end the decoder sentence with "... a debit limit above 2,100,000,000,000,000 satoshis, and an initial or rate outside
  `[1, N]`, where `N = last + 1`. An encoder MUST NOT emit a record that a decoder is required to reject."
- l5-9 (Nit). L43 "Receive and change MUST differ." Byte inequality is the only codec-testable reading and is what the
  reference does; say "The two descriptor byte strings MUST differ." (semantic distinctness is the next sentence's duty).
- l5-10 (Nit). L220: the "quick interoperability check" cannot be run from the prose. The record's genesis, its two
  descriptors, epoch 7, debit limit 250,000, depth 6 and recovery mode 1 appear only in `vectors.json`. Replacement:
  "the first record in vectors.json (regtest, epoch 7, debit limit 250,000, depth 6, recovery mode 1, with the two
  descriptors given there) has identifier ...".
- l5-11 (Nit). L222 describes the JSON only for `last`, ceiling results and the ceiling triple; the top-level keys and
  the free-text `reason` are undocumented, and all three valid records share one descriptor pair of 81 bytes each (a
  pair longer than 255 bytes, which exercises the high byte of the frame length, is in the proposed vectors).
- l5-12 (Nit). L45 "Do not trim, sort, normalize derivation paths or change checksum spelling." A BIP 380 checksum has
  one spelling: `descsum_check('raw(deadbeef)#89F8SPXM')` is False, the lowercase form True (BIP 380 "Checksum",
  CHECKSUM_CHARSET). Replacement: "Do not trim, sort, re-spell hardened markers, normalize derivation paths or recompute
  the checksum."

## Forced guesses (the complete log, frozen before the vectors or the reference were opened)

| id | prose | clean-room choice | against the reference | finding |
|---|---|---|---|---|
| G1 | L43 "An export consists of ... in that order" | no container; three separate items | reference has none either | l5-7 |
| G2 | L43 "including its valid eight-character checksum" | commitment refuses a missing or wrong checksum | DIFFERS: reference does not check | l5-3 |
| G3 | L43 "1 through 65,535 bytes" | length rule first, then checksum | lower bound unreachable with a mandatory checksum | l5-3 |
| G4 | L43 "no annotations or private keys" | not checked (undefined; needs a parser) | same: both accept annotated and private descriptors | l5-2 |
| G5 | L43 "supported" | not checked (implementation-defined) | same | l5-2 (reading B) |
| G6 | L43 "Receive and change MUST differ" | byte inequality | same | l5-9 |
| G7 | L74 "[1, N]" outside the decoder sentence | decoder and encoder reject | same | l5-8 |
| G8 | L74 "An unsupported range MUST be rejected" | nothing rejected | same | l5-5 |
| G9 | L86 domain of H | integers 0..2^32-1, otherwise refuse | same | l5-4 |
| G10 | L58 genesis | any 32 bytes accepted | same | none: L74's list of rejections is closed and omits genesis |
| G11 | L74 says nothing about encoders | encoder applies every decoder rule | same | l5-8 |
| G12 | L119 debit domain | amounts >= 0, no upper bound, negative debit refused | DIFFERS above 21e14 | l5-6 |
| G13 | L122 "MUST bound" | inclusive | same | l5-6 |
| G14 | L74 order of checks | length, magic, version, check, reserved, fields | order differs (reference tests the check last); accept/reject identical on 24,000,000 cases | none |
| G15 | L72 identifier of a record that fails validation | computed for any 112 bytes | not comparable (reference computes it from fields) | none |
| G16 | L59/L78 does decode verify `policy`? | no; a separate binding function does | same (`Epoch.match`) | none |
| G17 | L222 layout of vectors.json | read from the file | n/a | l5-11 |

## What holds (tried to break, could not)

- The record codec is reproducible from the prose: the frozen clean-room codec passed all 27 vectors on its first run.
- 24,000,000 generated records: no accept/reject disagreement; fields, identifier and re-encoding identical on all 8,294,805 accepted.
- The encoding is canonical: one wire per accepted field tuple; decode-then-encode and encode-then-decode are identities in both implementations.
- Every L74 rule is enforced by the reference: 7,675,192 single-fault records, each rejected by both for the rule under test.
- C(H): 190,592,445 comparisons including 47,377,750 saturated and 2,237,652 with N = 2^64, no disagreement; exhaustive small domain clean, monotone and never above N.
- Unsigned 64-bit arithmetic is exact for C(H) at every 32-bit height (largest value 2^64 - 2^32); no 128-bit type is needed.
- The policy hash agrees on 1,200,000 descriptor pairs under the byte rules, including lengths 0, 1, 65,535 and 65,536 and non-ASCII input.
- The published valid and ceiling vectors are well chosen: they catch 20 of 20 plausible mistakes (start excluded, interval boundary off by one, candidate height used, no saturation, saturation at `last`, 32-bit truncation, N wrapping to 0, signed sum, little-endian or one-byte frame length, tag hashed once, descriptors swapped, identifier over 112 bytes, a field decoded little-endian): `cleanroom/ceiling_kill.py`.
- Both vector descriptors carry valid BIP 380 checksums (checked with BIP 380's `descsum_check`, which passes BIP 380's own checksum vectors; a Bitcoin Core 25.0-based node computes the same `ucxz0gak` for the receive descriptor).
- The vectors pin the genesis byte order of L58: their genesis is the regtest hash as displayed (Bitcoin Core v30.0, `src/kernel/chainparams.cpp:593`).
- The differential harness can fail: six deliberate breakages of the clean-room side were each reported.

## Outside my lens

- The `genesis` field cannot tell apart chains that share a genesis block: Bitcoin Core v30.0 `src/kernel/chainparams.cpp` builds every signet's genesis from fixed parameters and asserts one hash for all of them (lines 485-487; a custom challenge sets only `consensus.signet_challenge` and the message start, lines 446 and 477-480), and does the same for every regtest (lines 591-593).
- The record printed at L220 as the quick check (`valid[0]`) has `recovery = 1`, the mode L147 calls experimental and L134 says exporters should not choose by default.
- Draft BIP 393 (line 90 of its source) requires readers to ignore unknown annotation keys and not reject the descriptor, while this draft rejects every annotation, so a BIP 393 exporter's default output must be stripped and re-checksummed before it can be committed here.

## Proposed corrected vectors

Generated by `cleanroom/make_fixed_vectors.py` and `cleanroom/make_descriptor_vectors.py`; every entry was checked against
both the reference and the clean-room codec, and the record vectors were run as a suite (see l5-1). The xpubs and the
xprv are BIP 32 "Test vector 1" public test data; the annotated descriptor is from draft BIP 393's test vectors.

```
"invalid": [
  {"reason": "truncated to 111 bytes", "rule": "length", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d090000601005b9e5d"},
  {"reason": "one trailing byte, 113 bytes", "rule": "length", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d090000601005b9e5ddb00"},
  {"reason": "wrong magic XSE", "rule": "magic", "wire": "585345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d090000601003bf218ed"},
  {"reason": "version 0", "rule": "version", "wire": "575345000f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d09000060100e5ce1d3b"},
  {"reason": "version 2", "rule": "version", "wire": "575345020f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d090000601000d12c09b"},
  {"reason": "reserved byte 1", "rule": "reserved", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d090000601017dfae642"},
  {"reason": "recovery mode 2", "rule": "recovery", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d09000060200f41674ab"},
  {"reason": "recovery mode 255", "rule": "recovery", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d0900006ff00f573cd2d"},
  {"reason": "zero depth", "rule": "depth", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d09000000100199f718c"},
  {"reason": "zero period", "rule": "period", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000000000000400000001000000000000ffff000000000003d0900006010061ba22c1"},
  {"reason": "zero initial", "rule": "initial", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000000000001000000000000ffff000000000003d09000060100c996f6d4"},
  {"reason": "zero rate", "rule": "rate", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000000000000000000ffff000000000003d09000060100d9327d71"},
  {"reason": "initial 4 exceeds N = 3 (last = 2)", "rule": "initial", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba00000009000000004000000010000000000000002000000000003d0900006010036b04e37"},
  {"reason": "rate 65537 exceeds N = 65536", "rule": "rate", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400010001000000000000ffff000000000003d090000601002a3fe3f8"},
  {"reason": "debit limit 2100000000000001", "rule": "max_debit", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000775f05a074001000601004360c240"},
  {"reason": "debit limit 2^64-1", "rule": "max_debit", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffffffffffffffffffff00060100842b5510"},
  {"reason": "stale check: epoch 7 -> 9, check bytes not recomputed", "rule": "check", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000009000dbba0000000900000000400000001000000000000ffff000000000003d090000601005b9e5ddb"},
  {"reason": "check bytes with the lowest bit flipped", "rule": "check", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000000000003d090000601005b9e5dda"}
],
"valid" additions (records 3..6; genesis, receive, change and policy as in valid[0]): [
  {"comment": "debit limit exactly 2100000000000000", "fields": {"epoch": 7, "start": 900000, "period": 144, "initial": 4, "rate": 1, "last": "65535", "max_debit": 2100000000000000, "depth": 6, "recovery": 1}, "id": "f0dfd3365392d48aadff84241783a40bd19c7378865b544130691520d98b6d39", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba0000000900000000400000001000000000000ffff000775f05a07400000060100f0dfd336"},
  {"comment": "initial = rate = N = 4", "fields": {"epoch": 7, "start": 900000, "period": 144, "initial": 4, "rate": 4, "last": "3", "max_debit": 250000, "depth": 6, "recovery": 1}, "id": "c05523daca7f0cfd00acd6f00f507106d0a1c53ef225dbd51296d21479a1ba6d", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000007000dbba00000009000000004000000040000000000000003000000000003d09000060100c05523da"},
  {"comment": "N = 1", "fields": {"epoch": 0, "start": 900000, "period": 1, "initial": 1, "rate": 1, "last": "0", "max_debit": 0, "depth": 1, "recovery": 0}, "id": "d94be4e2d4491ea022509db17a2929ee6eca16565400909cd952ff2a2cedb102", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d6617000000000000dbba00000000100000001000000010000000000000000000000000000000000010000d94be4e2"},
  {"comment": "every field at its maximum", "fields": {"epoch": 4294967295, "start": 4294967295, "period": 4294967295, "initial": 4294967295, "rate": 4294967295, "last": "18446744073709551615", "max_debit": 2100000000000000, "depth": 65535, "recovery": 1}, "id": "ffdb18b48c083c5fb10a3f47c1c39221c26ac7ad6909d16359a056534239e093", "wire": "575345010f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d66170ffffffffffffffffffffffffffffffffffffffffffffffffffffffff000775f05a074000ffff0100ffdb18b4"}
],
"ceilings" additions: [[0, 0, "0"], [0, 4294967295, "65536"], [2, 0, "4294967295"], [2, 1, "8589934590"], [3, 900720, "9"], [4, 899999, "0"], [4, 900000, "4"], [4, 900144, "4"], [5, 899999, "0"], [5, 900000, "1"], [5, 4294967295, "1"], [6, 4294967294, "0"], [6, 4294967295, "4294967295"]]
"descriptor_pairs" (new list; "receive_repeat": [c, n] means the character c repeated n times): [
  {"comment": "valid pair longer than 255 bytes each (376 and 376)", "rule": "none", "receive": "wsh(sortedmulti(2,xpub661MyMwAqRbcFtXgS5sYJABqqG9YLmC4Q1Rdap9gSE8NqtwybGhePY2gZ29ESFjqJoCu1Rupje8YtGqsefD265TMg7usUDFdp6W1EGMcet8/0/*,xpub68Gmy5EdvgibQVfPdqkBBCHxA5htiqg55crXYuXoQRKfDBFA1WEjWgP6LHhwBZeNK1VTsfTFUHCdrfp1bgwQ9xv5ski8PX9rL2dZXvgGDnw/0/*,xpub6ASuArnXKPbfEwhqN6e3mwBcDTgzisQN1wXN9BJcM47sSikHjJf3UFHKkNAWbWMiGj7Wf5uMash7SyYq527Hqck2AxYysAA7xmALppuCkwQ/0/*))#mwez7kx8", "change": "wsh(sortedmulti(2,xpub661MyMwAqRbcFtXgS5sYJABqqG9YLmC4Q1Rdap9gSE8NqtwybGhePY2gZ29ESFjqJoCu1Rupje8YtGqsefD265TMg7usUDFdp6W1EGMcet8/1/*,xpub68Gmy5EdvgibQVfPdqkBBCHxA5htiqg55crXYuXoQRKfDBFA1WEjWgP6LHhwBZeNK1VTsfTFUHCdrfp1bgwQ9xv5ski8PX9rL2dZXvgGDnw/1/*,xpub6ASuArnXKPbfEwhqN6e3mwBcDTgzisQN1wXN9BJcM47sSikHjJf3UFHKkNAWbWMiGj7Wf5uMash7SyYq527Hqck2AxYysAA7xmALppuCkwQ/1/*))#rwk692sc", "policy": "5d4276dd4841c727f64d86b7787e66c81356edab0a61597d2981fde8fecb7fd4"},
  {"comment": "empty receive", "rule": "length 1..65535", "receive": "", "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99"},
  {"comment": "receive of 65536 bytes", "rule": "length 1..65535", "receive_repeat": ["a", 65536], "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99"},
  {"comment": "receive of 65535 bytes, no checksum", "rule": "valid checksum", "receive_repeat": ["a", 65535], "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99"},
  {"comment": "space in receive", "rule": "bytes 0x21..0x7e", "receive": "wsh(multi(1,0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798, 02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5))", "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99"},
  {"comment": "byte 0x7f in receive", "rule": "bytes 0x21..0x7e", "receive": "wpkh(\u007f279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak", "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99"},
  {"comment": "non-ASCII in receive", "rule": "bytes 0x21..0x7e", "receive": "wpkh(\u00e9279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak", "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99"},
  {"comment": "identical pair", "rule": "receive and change differ", "receive": "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak", "change": "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak"},
  {"comment": "receive without checksum", "rule": "valid checksum", "receive": "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)", "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99"},
  {"comment": "receive with a wrong checksum", "rule": "valid checksum", "receive": "wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gaq", "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99"},
  {"comment": "receive with a BIP 393 annotation, checksum valid", "rule": "no annotations", "receive": "wpkh(0260b2003c386519fc9eadf2b5cf124dd8eea4c4e68d5e154050a9346ea98ce600)?bh=150000#8kehtsrj", "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99"},
  {"comment": "receive with an extended private key, checksum valid", "rule": "no private keys", "receive": "wpkh(xprv9s21ZrQH143K3QTDL4LXw2F7HEK3wJUD2nW2nRk4stbPy6cq3jPPqjiChkVvvNKmPGJxWUtg6LnF5kejMRNNU3TGtRBeJgk33yuGBxrMPHi/0/*)#9amsg4f8", "change": "wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99"}
]
```

For `descriptor_pairs`, the expected result is: entry 0 accepted with the given `policy`; entries 1 to 10 rejected by
the byte rules proposed in l5-2; entry 11 rejected by a signer's key-expression parser. Today the reference accepts
entries 3, 8, 9, 10 and 11.

## Work files (in `cleanroom/`, sha256 below)

```
f06fa0ff42d05d5cd155f051f257ec77a165894c41dbb6c35ef58ebc42707b95  wse.py
b5e6e6b4760a6fd0b70281cbc14f0537e02bb03b846efc14a8cb7da8d48bfc47  GUESSES.md
bb1146a48afc26fe618e00610472189302ca2cfb4a1ff6889edfa113130bbe83  selftest_prose.py
d06c190e5d925783d28c0994ff64e0ae764c7e0f92299604f95c2a0082c1ac26  FREEZE.sha256
dbbee6d76a599ceba0e50581cb094969b68f2dac4d302790b8b5f1b9402819c6  run_vectors.py
880d90469e430d127e39b00009fff12bb0bfa18dd105143079fe42ef9c3114e4  inspect_invalid.py
924651fc93638369825b8bf675a408212ad33d28ec940962a9388a30474e7e13  explain_invalid.py
a9d611bedd0d8bb5dd54c8bca224157503e72188903d1144c0969a2e963808aa  ref_reasons.py
a1671b60bb355cb4dcfb1f2e16d2fe4c3cecc31e5e9f3cea7e70e7665ab753d1  make_mutant.py
5f854f0d4f54b1b2c5580f1a0970789f063446109f224fb6b39cc38895f40249  differential.py
9a66ab166ece0a61a121f40fb98621c1d7cb3eb5ac8597704632ee046c2118a7  diff_full.out
3a9c7982f8fe5856d3e00902051954de924b4d1f3df21077afeaa130b9b02197  diff_full.json
97031504478ba7dd307dab81c81bf718f0ebb9eb584649c7adca84d81813a9fd  exhaustive_small.py
3c472facd3121052aa583c6f8aa357d7f5befb583a37f85ca26553475485a2db  make_fixed_vectors.py
f5d829a7a6e08bb283d15818a07907e7d1bffdeca3e008b7c728fbec6da4cf28  fixed_vectors.json
a9f2cf7c48c193c4bf3727c85dc2197e7ce6c813eff9f0f09c42f8cbb74d8d4d  kill_matrix.py
59b02b2b48a8802311ed827f59baca9407d46448ac8f118bc71ed33e6735eebc  suite_kill.py
e5b3bac9f38af4db87ab882659e9ae73986309e2f1bf2ff5df96487eaa8c0d04  suite_kill_desc.py
505c28f9a9b580397df718bfecf9174fde032cfa095c63eb2940406ee416cad9  ceiling_kill.py
9552e5819cd58ee3380aaa54ca6312341b6105c6d9f238b51e461b1d635580bb  desc_cases.py
611ae0fb578397f548a2ac47b978901134821b37c8773dd1ba808816dc93c0eb  make_descriptor_vectors.py
60cfbfcd69d634977de92b3eb259db11c038395bfb15145e7ef0bd0b7e3a0a47  descriptor_vectors.json
bd0f48aeb1bfbdee6c29e4be1ef49440f457821fba47b6b1bb24481ffe2bf8cb  rule_ab_check.py
81baa82d4dd9e8db1eebed3c23c4cfdfae170ab368ba71ad69a1bd2fb64d042e  make_proposed_suite.py
0d233fc93603da32065449a8bfa83c27b0ff6fcf59c4d7b23a08bcf3dc3c3508  print_proposed.py
02d18d3b7eaff49f5015bc8311f22ab6effbcf1075fd5f9837cc1fed1d9dc200  sanity_checks.py
3769adbacb95be9217d5678c57fa922e5c65fa4a6b9e13cadb50849010c5b438  u64_check.py
a1c2c97748199c9f8090ae9581c97cc5f2b9eb68e83e606df557e197ce61f09c  fill_report.py
08a1a0b75b121938373b2f642f62d964d0de1a4dfa6e052eab00dd2fba1c7577  core_descriptor_probe.py
f6c9b6f186b873df3cef855709350aca60e49ec377a07c994bbd254458e311b3  core_descriptor_probe.out
5c5e463e448fffd33b1146937f296d0e326d5d2168f84ba16db20c392ac10090  check_report_vectors.py
```

Fetched sources are under `fetched/` next to `cleanroom/` (sha256: BIP 380 d26c2e98d2abf2a6..., draft BIP 393
b3bf6af51c9c9e43..., BIP 32 e5e00a8289db2f68..., Core v30.0 chainparams.cpp e646ed7e7e8d8298..., parsing.cpp
a240fd16b0e0e833..., descriptor.cpp c0231efe2fefde11...). The reviewed files:
`epoch.py` de8735a77f9153e3..., `test_epoch.py` c4ddae764f6f53d6..., `vectors.json` 72a343cd2138d111....

SECRET none

C 0 / I 2 / M 5 / N 5
