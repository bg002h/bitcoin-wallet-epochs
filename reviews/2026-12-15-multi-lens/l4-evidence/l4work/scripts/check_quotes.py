#!/usr/bin/env python3
"""Check that every sentence the l4 report quotes from the draft is on the cited line of bip-XXXX.md."""
import sys

lines = open("<local>/l4/bip-XXXX.md", encoding="utf-8").read().split("\n")
disc = open("<local>/l4/DISCUSSION.md", encoding="utf-8").read().split("\n")

Q = [
    (112, "Ordinary payments MUST be checked for eligibility for the next block at the signer's accepted tip, assuming completion with the intended signatures. Check input availability and amounts, absolute and relative locks, the selected script paths, output scripts, signature commitments and fees."),
    (112, "Height-based finality uses the candidate block height. Time-based finality uses the consensus time reference. A nonzero locktime alone does not imply a future payment."),
    (126, "The signer MUST use a current view from a trusted validating node or equivalent local validation for the ordinary-payment checks. A hardware device relying on a node SHOULD authenticate a response bound to a fresh challenge, the complete signing request, the network, the tip hash and the relevant input state."),
    (126, "If the signer cannot establish its required view it MUST refuse ordinary signing."),
    (126, "the relevant input state"),
    (72, "The binary record is the interchange object. No string prefix or PSBT field is allocated."),
    (212, "No change to existing outputs, consensus, peer messages or PSBT encodings is required."),
    (212, "A signer already bound to a record MUST NOT permit omission of the record to bypass its registration."),
    (86, "For a validated tip height H, the exclusive ceiling C(H) for each key is"),
    (19, "a wallet interoperability proposal"),
    (43, "An export consists of the record and the exact public receive and change descriptors, in that order."),
    (43, "Receive and change MUST differ. Signers MUST validate descriptor semantics and ensure unambiguous change classification before authorizing the policy."),
    (43, "with no annotations"),
    (122, "Only change derived from the registered change policy qualifies."),
    (122, "A self-payment to a receive address counts as a debit."),
    (191, "**Why a separate record?**"),
    (191, "addresses wallet policy registration."),
    (191, "describes recovery annotations whose unknown keys readers must ignore."),
    (45, "Equivalent scripts can have different registration identifiers"),
    (45, "change checksum spelling"),
    (197, "help find the correct policy"),
    (58, "genesis | Genesis block hash in the byte order of the displayed block hash, leftmost byte first"),
    (78, "the device MUST independently check the network"),
    (78, "The device MUST protect the resulting binding against rollback and substitution."),
    (116, "signatures to commit to all inputs and outputs"),
    (116, "For ordinary and deferred payments, version 1 requires all inputs to belong to the registered epoch"),
    (128, "A height supplied by a PSBT alone is insufficient."),
    (128, "A device MAY additionally verify linked block headers from a trusted checkpoint with the necessary difficulty and time context. It MUST verify the required targets and proof of work and compare accumulated work when selecting between branches."),
    (181, "| 904,319 | 33 | A reorganization reduces credit. Keep cursor 34 and protected height at least 904,320. |"),
    (185, "Using the reorganized tip 904,319 instead would repeat index 33."),
    (98, "If a reorganization reduces the ceiling below the current cursor"),
    (130, "A transaction inclusion proof can demonstrate that a specific sweep appears under a header."),
    (130, "After finalization a wallet MAY test local mempool acceptance without broadcasting"),
    (206, "Manufactured headers have an expected cost in work."),
    (102, "Group required signatures by actual key."),
    (102, "Validate the registration, transaction and signing mode."),
    (112, "the selected script paths"),
    (37, "A **slot** is one index in the one-time signing space of one actual secret key."),
    (86, "the exclusive ceiling C(H) for each key"),
    (173, "permits 65,536 indices per key"),
    (193, "The schedule makes the bound enforceable by a cooperating signer."),
    (193, "Timelocks govern the earliest time a spending path can be used"),
    (230, "[Bitcoin Core's finality check](https://github.com/bitcoin/bitcoin/blob/v30.0/src/validation.cpp#L139-L156) shows the candidate height and median-time calculation."),
    (106, "A fresh signing invocation, including a retry or a replacement, needs a fresh slot. Re-transmitting previously produced signature bytes unchanged needs none."),
    (17, "The record contains no live signing counter."),
    (114, "The user MUST see which conditions are deferred"),
    (203, "The wire format provides no durable storage or mutual exclusion."),
    (204, "A time lock does not expire another spending path"),
    (214, "This draft assigns no descriptor for a post-quantum key."),
    (229, "describes the stages of a partially signed Bitcoin transaction"),
    (82, "Only trusted creation of a genuinely fresh key permits initializing its cursor to zero."),
    (141, "| Lost or potentially copied signing device | Require a new independent seed and migration."),
    (185, "instead would repeat index 33"),
]
bad = 0
for n, s in Q:
    if s not in lines[n - 1]:
        bad += 1
        print(f"MISMATCH line {n}: {s[:70]!r}")
d = (23, "A chain reorganization can lower today's height below a height the signer used yesterday.")
if d[1] not in disc[d[0] - 1]:
    bad += 1
    print("MISMATCH DISCUSSION line 23")
print(f"checked {len(Q) + 1} quotes, mismatches: {bad}")
sys.exit(1 if bad else 0)
