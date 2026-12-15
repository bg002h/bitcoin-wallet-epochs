"""Refutation pass: the consolidated replacement texts for bip-XXXX.md at 5af0ff3.

Each entry: (id, grade, sources, op, args...). Line numbers are those of the pinned file.
  ("line", n, new)            replace the whole of line n (one paragraph or list item)
  ("sub", n, old, new)        replace one sentence inside line n (old must occur exactly once in it)
  ("lines", a, b, new)        replace lines a..b (a fenced block or a table)
  ("after", n, new)           insert a new paragraph after line n (blank line before it)
  ("insert", n, new)          insert a table row or list item directly after line n
  ("subnew", n, old, new)     replace one sentence inside the NEW text of a whole-line replacement of line n
grade: I = fix of a surviving Important, M = Minor, N = Nit, F = applies the RECOMMENDED option of a design fork
(the author may choose otherwise; the entry can be dropped without touching the others).
"""

R = []


def add(*entry):
    R.append(entry)


# ---------------------------------------------------------------- Abstract, Motivation
add("R01", "I", "S5 (l2-2, l4-13)", "sub", 17,
    "A block-height schedule can limit how many indices an intact signer may use.",
    "A block-height schedule can limit how many indices an intact signer may use from each key.")
add("R02", "F", "S10 fork F4 (l2-4)", "sub", 17,
    "Loss of the signing device always requires a new seed under this proposal.",
    "A signer that may be in another party's hands always requires a new seed under this proposal. A signer that is erased, destroyed or replaced requires fresh keys for further stateful use.")
add("R03", "M", "l6-9(d)", "sub", 23,
    "For a scheme with one-time signing keys, the two histories require different treatment.",
    "For a scheme with one-time signing keys the two histories differ in what may be signed next, and chain data cannot tell them apart. A signer therefore has to treat the index as used in both.")

# ---------------------------------------------------------------- Scope and units
add("R04a", "N", "l2-12", "sub", 35,
    "An **epoch** is one registered receive/change policy and its signing rules.",
    "An **epoch** is one registered receive/change policy and its signing rules. It is a policy generation, not a span of time.")
add("R04", "F", "S13 fork F2 (l6-4)", "sub", 35,
    "An epoch number is local to its pool. Changing it gives no authority over previous outputs.",
    "A **pool** is a named set of registrations that one signer holds for funds with one purpose. The owner names the pool when enrolling a record. The signer MUST show that name with the record at enrollment and MUST store it with the registration. Two registrations are in the same pool exactly when their stored names are byte-identical. A signer MUST refuse to enroll a record into a pool that already holds a record with an equal or greater epoch number. Epoch numbers are not compared across pools or across signers. Changing the epoch number gives no authority over previous outputs.")
add("R05", "M", "l6-1, l6-8", "line", 39,
    "The **cursor** of a key is the smallest index that has never been reserved or skipped. A signer MUST NOT decrease the cursor and MUST NOT allocate an index below it. The value one past the last index means exhausted.")
add("R06", "I", "S2 (l1-safety-2)", "after", 39,
    "A signer keeps one cursor for each actual key. A descriptor that derives many keys has many cursors. At enrollment the signer creates an initialization record that marks no key as initialized. Before the first reservation under a key the signer MUST durably mark that key as initialized, in storage that does not fail together with the cursor store. The highest initialized child index of each descriptor is enough: a key above it is fresh, and a key at or below it that has no trusted cursor has a lost cursor. A cursor that is missing, unreadable or unauthenticated is a lost cursor. It is never zero. If the initialization record is itself missing or unreadable, every key covered by the registration has a lost cursor.")
add("R07", "I", "S5 (l2-2, l4-13)", "after", 39,
    "The allowance is counted separately for each actual key. With a ranged descriptor every derived key is a separate actual key with its own slot space, cursor and ceiling. A pool with K keys can therefore use K times as many indices as the per-key ceiling allows, and this record sets no limit on K. The signer keeps durable state for every derived key it has signed with. The allowance bounds a pool as a whole only when one stateful key controls every output of the pool.")

# ---------------------------------------------------------------- Interchange format
add("R08b", "F", "S14 fork F8 (l6-5)", "sub", 72,
    "Byte strings are shown in lowercase hexadecimal in the vectors.",
    "Byte strings are shown in lowercase hexadecimal in the vectors. When the record is exchanged as text it MUST be written as 224 lowercase hexadecimal characters with no prefix or separator.")
add("R08", "I", "S14 (l6-5, l5-7); S12 (l5-2, l6-3c, l5-3, l4-20); S8 (l4-3, l5-9)", "line", 43,
    "An export is three byte strings: the 112-byte record, the receive descriptor and the change descriptor. This document defines no container and no transmission order for them. A transport MUST deliver each byte string unmodified and MUST identify which descriptor is receive and which is change.\n\n"
    "Each descriptor MUST be a [BIP 380](https://bips.dev/380/) output descriptor with its eight-character checksum. Version 1 accepts only bytes `0x21` through `0x7e`. Each string, including `#` and its checksum, is at most 65,535 bytes. The two byte strings MUST differ. Before computing or comparing `policy`, every implementation MUST reject a descriptor string whose BIP 380 checksum does not verify, or which contains the byte `0x3f` (`?`, the annotation delimiter of draft BIP 393). An implementation that only stores or forwards an export MAY treat the two strings as opaque bytes.\n\n"
    "A signer MUST additionally parse both descriptors under BIP 380 before it authorizes the policy. It MUST reject a pair in which any key expression is a private key (a WIF key or an extended private key), in which an extended key carries the BIP 32 version bytes of another network (`xpub` on mainnet, `tpub` on every other network), or whose script type it does not implement. Receive and change MUST produce disjoint sets of output scripts. A signer MUST verify this before it authorizes the policy and MUST reject a pair it cannot verify. Byte inequality of the two strings is necessary and not sufficient.\n\n"
    "* If neither descriptor is ranged, the signer derives every script of both descriptors and rejects the pair if a script appears in both.\n"
    "* If either descriptor is ranged, the pair MUST be the two descriptors obtained from one BIP 388 wallet policy by taking, in every key expression, the first alternative of its `/<M;N>/*` step for receive and the second for change (the BIP 389 expansion, in that order), each written with its own checksum. The BIP 388 rules on distinct keys and disjoint `{M, N}` sets apply. A signer rejects every other ranged pair.")
add("R09", "M", "l6-1, l4-19, l5-12", "line", 45,
    "The ordered pair MUST be supplied at registration. A device MAY retrieve either descriptor from an authenticated local copy. Implementations MUST use the exact exported bytes. They MUST NOT trim, sort, re-spell hardened markers, add or drop key origin information, normalize derivation paths or recompute the checksum. Equivalent scripts can have different registration identifiers.")
add("R10", "N", "l4-18, l6-14", "sub", 47,
    "For an ASCII tag `t` define",
    "T is the tagged hash of BIP 340. For an ASCII tag `t` define")
add("R11", "M", "l6-10", "lines", 49, 53,
    "```\nT(t, x)  = SHA256(SHA256(t) ||\n                  SHA256(t) || x)\nframe(x) = uint16(len(x)) || x\npolicy   = T(\n  \"WalletEpoch/Descriptors\",\n  frame(receive) || frame(change))\n```")
add("R12", "M", "l6-10; l4-21", "lines", 55, 70,
    "Byte ranges are half-open.\n\n"
    "| Bytes | Field | Meaning |\n|---|---|---|\n"
    "| 0:4 | magic | Hex `57534501`, ASCII WSE followed by version byte 1 |\n"
    "| 4:36 | genesis | Genesis block hash in the byte order of the displayed block hash, leftmost byte first. Mainnet is `000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f` |\n"
    "| 36:68 | policy | Descriptor commitment above |\n"
    "| 68:72 | epoch | Local epoch number |\n"
    "| 72:76 | start | First eligible tip height |\n"
    "| 76:80 | period | Blocks per credit interval |\n"
    "| 80:84 | initial | Number of slots available at start |\n"
    "| 84:88 | rate | Additional slots per complete interval |\n"
    "| 88:96 | last | Largest permitted index, inclusive |\n"
    "| 96:104 | max_debit | Per-transaction debit cap in satoshis, zero for no cap |\n"
    "| 104:106 | depth | Minimum confirmations for reporting migration |\n"
    "| 106:107 | recovery | 0 for conservative recovery, 1 for bounded recovery |\n"
    "| 107:108 | reserved | Zero |\n"
    "| 108:112 | check | First four bytes of the record identifier |")
add("R13", "M", "l5-8, l5-5, l6-3(a), l5-4, l1-safety-13, l2-13", "line", 74,
    "Let `N = last + 1`. A decoder MUST reject any other length, magic, version, reserved value or recovery mode, a bad check, a zero period or depth, a debit limit above 2,100,000,000,000,000 satoshis, and an initial or rate outside `[1, N]`. An encoder MUST NOT emit a record that a decoder is required to reject. A decoder MUST accept every record that passes these rules; the limits of a particular signature scheme are applied at registration, not by the decoder. Tip heights are integers from 0 through 4,294,967,295, and an implementation MUST reject a height outside that range. Arithmetic MUST be exact or checked and saturating at N. Within the height range `initial + rate * periods` is at most 2^64 - 2^32, so unsigned 64-bit arithmetic is exact. Only `N = last + 1` can need a 65th bit, and comparing against `last` avoids it.")

# ---------------------------------------------------------------- Registration
add("R14", "M", "l3-4 (downgraded), l6-6 row 78, l4-12, l4-5", "line", 78,
    "For signing, the device MUST independently check the network, both descriptors, the policy commitment and the full record identifier against the authenticated registration. At enrollment the signer MUST show the network, the spending paths, the change policy and every field of the record (epoch number, schedule, last index, debit cap, depth and recovery mode) through a channel the host cannot alter, and MUST NOT complete the registration until the owner confirms them. The approval binds the full 32-byte identifier. The four check bytes, a prefix of the identifier, or an identifier supplied by the same untrusted host do not authenticate a policy. The device MUST keep the resulting binding in its own storage and protect it against rollback and substitution. A proof of registration that is returned to the host and presented again later (the stateless model of BIP 388) does not satisfy this requirement: the signer could not tell which of two validly registered records a key is bound to. Unrecognized metadata MUST NOT enable a fallback to unregistered signing.\n\n"
    "The genesis hash does not identify a signet: all signets share one genesis block (BIP 325). For a signet, the enrollment MUST also fix the challenge script, and the signer MUST refuse a chain context for a different challenge.")
add("R15", "I", "S1 (l3-1, l1-safety-1); S3 (l3-5, l1-safety-1 part 1)", "line", 82,
    "A successor within one pool MUST use a greater epoch number without wrapping and a separately authorized registration. Version 1 binds each one-time signing space, that is each actual stateful key, to one record identifier for the life of the key. Its schedule and recovery mode are those of that record. A signer MUST reject a registration that covers a key already bound to a different identifier, even if the epoch number is greater. A successor therefore uses new stateful keys. An earlier registration stays in force for its own outputs, under its own limits. A later registration can neither loosen nor tighten it. A request is governed by the registration whose descriptor pair derives every one of its inputs, and the signer resolves that registration from its own protected state, never from the host's choice. If no registration, or more than one, could govern a request, the signer MUST refuse it. A restored or imported record MUST NOT be taken as evidence of a never-used key. Only trusted creation of a genuinely fresh key permits initializing its cursor to zero.")

# ---------------------------------------------------------------- Block-height allowance
add("R16", "M", "l5-4, l4-2", "sub", 86,
    "For a validated tip height H, the exclusive ceiling C(H) for each key is",
    "For a validated tip height H (see Chain evidence), the exclusive ceiling C(H) for each key is")
add("R17", "M", "l6-10", "lines", 88, 94,
    "```\nif H < start:\n  C(H) = 0\nelse:\n  periods = floor((H - start)\n                  / period)\n  C(H) = min(N, initial\n                + rate * periods)\n```")
add("R18", "M", "l6-1, l6-7", "line", 96,
    "Credit accumulates without a write at each block. A signer MUST NOT change the cursor except by an irreversible reservation or by the recovery operation below. Unused credit permits bursts. The ceiling limits total allocations since `start`. It does not enforce a rolling spending rate or a minimum delay between two signatures.")
add("R19", "M", "l6-1, l4-8", "line", 98,
    "A signer MUST NOT reserve k consecutive slots (k > 0) at cursor n unless `n + k <= C(H)`, where H is its validated tip height. A reservation consumes exactly `[n, n+k)` and MUST set the cursor to `n + k`. If the accepted tip height falls so that the ceiling is below the current cursor (a lagging or different node, an invalidated block, or a reorganization onto a branch with more work and fewer blocks), the signer MUST keep the cursor and suspend further stateful reservations until credit is available. It MUST NOT reinterpret the new chain as evidence that an old signature disappeared.")
add("R20", "F", "S6 fork F3 (l2-3)", "after", 98,
    "The ceiling counts one-time indices. If the scheme gives a key a signing path that uses no index, such as a stateless component, signatures through that path consume no slot and are not counted by this record. While stateful use of a key is neither disabled nor retired, a signer MUST NOT sign with that key through such a path, whether or not credit is available, unless the owner separately approves that exception for the specific transaction. The fallback under Recovery applies once stateful use of the key is disabled or retired (lost cursor, exhaustion). From then on this record places no limit on the number of signatures made with that key. The transaction policy still applies.")

# ---------------------------------------------------------------- Signing and interruption
add("R21", "M", "l6-1, l4-10", "line", 102,
    "1. The signer MUST validate the registration, the transaction and the signing mode. It MUST group the required signatures by actual key. It MUST reject an incomplete view of the inputs, outputs or spending paths. Each signature uses its own slot, including signatures by one key for several inputs or for several spending paths of one input. A signer SHOULD refuse a request that does not select one spending path for each input.")
add("R22", "M", "l6-1, l3-6 (downgraded)", "line", 103,
    "2. The signer MUST serialize the full signing operation for each key across all callers. It MUST check the current cursor and the available credit inside that exclusion boundary. A batch reserves one slot for each signature that the validated request requires under that key. The signer MUST derive that count from the validated request and MUST NOT take it from a separate number supplied by the host.")
add("R23", "M", "l6-1, l1-safety-4, l1-safety-5", "line", 104,
    "3. Before any one-time secret is used, the signer MUST durably and irreversibly commit, in this order, first the protected recovery bound of a mode 1 record raised to cover H (see Mode 1), then the successor cursor or exhaustion. One atomic write of both is equivalent. If the commit result is ambiguous, the signer MUST NOT use a one-time secret or release a signature. It MAY commit the same successor or a larger one again and continue once that commit is confirmed durable. It MUST NOT continue from a smaller value. A cursor whose commit cannot be confirmed is a lost cursor.")
add("R24", "M", "l6-1", "line", 105,
    "4. The signer MUST NOT use a reserved index for more than one signature. On interruption it MUST discard all unreturned reservations, including unused ones. The next operation MUST start at the committed successor. The signer MUST NOT resume a snapshot of an in-progress signing session.")
add("R25", "M", "l6-1", "line", 106,
    "5. A fresh signing invocation, including a retry or a replacement, MUST use a fresh slot. Re-transmitting previously produced signature bytes unchanged uses no slot. The signer MUST NOT return a slot to the available range after a mempool rejection, a failure to finalize a [PSBT](https://bips.dev/174/) or a dropped transaction.")
add("R26", "M", "l4-15", "after", 108,
    "A signer SHOULD offer a check that evaluates a request completely, including the credit available for every key it would use, and reports the result without reserving a slot. A coordinator SHOULD obtain a positive check from every intended signer before any of them signs. If a request already carries a valid signature by a covered key over the same signature hash, the signer SHOULD keep that signature and reserve no slot for it.")

# ---------------------------------------------------------------- Transaction policy
add("R27", "F", "S11 fork F6 (l4-1); l4-4", "line", 112,
    "Ordinary payments MUST be next-block eligible at the signer's accepted tip. The signer MUST check input availability and amounts, absolute and relative locks, the selected script paths, output scripts, signature commitments and fees. Let H be the height of the accepted tip and M its median-time-past, the median of the header timestamps of the eleven blocks ending at H (BIP 113). A transaction is next-block eligible when, with the intended signatures added, it would be valid under consensus rules in a block of height H+1 built on that tip. In version 1 every input MUST spend an output that is confirmed and unspent at the accepted tip. An output of an unconfirmed transaction is not available, even when that transaction is itself eligible. Eligibility is a consensus test. It does not require that the transaction satisfy any node's relay policy. The signer MUST compute the fee as the sum of the input amounts minus the sum of the output amounts and MUST reject a negative fee. It SHOULD warn when the fee rate, an output or the transaction weight would fail its configured relay policy.\n\n"
    "* Absolute lock. The transaction is final if nLockTime is 0, or every input has nSequence 0xffffffff, or nLockTime is below 500,000,000 and nLockTime <= H, or nLockTime is 500,000,000 or more and nLockTime < M.\n"
    "* Relative lock (BIP 68). For a transaction of version 2 or higher and each input whose nSequence has bit 31 clear, let n be the low 16 bits of nSequence and h the height of the block that confirmed the spent output. If bit 22 is clear the input requires h + n <= H + 1. If bit 22 is set it requires MTP(h - 1) + 512 * n <= M, where MTP(h - 1) is the median-time-past of block h - 1.\n"
    "* Coinbase maturity. An input that spends a coinbase output confirmed at height h requires H + 1 - h >= 100.\n"
    "* Script locks. The arguments of OP_CHECKLOCKTIMEVERIFY (BIP 65) and OP_CHECKSEQUENCEVERIFY (BIP 112) on the selected script path MUST be satisfied by the transaction's nLockTime and by that input's nSequence.\n\n"
    "A nonzero locktime alone does not imply a future payment.")
add("R28", "M", "l6-6 row 114, l6-1", "line", 114,
    "A signer MAY support a separately authorized deferred-payment operation. The signer MUST show which conditions are deferred. It MUST NOT sign until the user approves that exception for the specific transaction. A deferred payment MUST NOT waive registration, debit limits, signature accounting or key exclusivity. The policy cannot tell when a user will broadcast a transaction that is already eligible.")
add("R28b", "F", "S11 fork F6 (l4-1)", "subnew", 114,
    "It MUST NOT sign until the user approves that exception for the specific transaction.",
    "It MUST NOT sign until the user approves that exception for the specific transaction. Only lock conditions may be deferred: an absolute lock, a relative lock or coinbase maturity that is not yet satisfied. The existence, amount and epoch membership of every input may not be deferred.")
add("R29", "I", "S7 (l3-3); l4-11; l4-6", "line", 116,
    "For ordinary and deferred payments, a version 1 signer MUST refuse a transaction unless every input is derived from the descriptor pair of the governing registration and the signatures commit to all inputs and outputs. It MUST decide this for the whole transaction before it reserves any slot, whichever inputs the host asks it to sign. A signer MUST NOT sign with a covered key except as an ordinary payment, a deferred payment or another operation that the owner separately authorizes (a signed message, a BIP 322 proof, a proof of reserves), and every such signature that uses a one-time index reserves its slot through the procedure above. The signer MUST take the amount and output script of every input from data it can authenticate: the chain context, the full previous transaction whose hash equals the input's outpoint txid, or a signature hash that commits to the amounts and scripts of all inputs, as BIP 341 does. An amount supplied only in `PSBT_IN_WITNESS_UTXO` for a version 0 witness input is not authenticated. Compute")
add("R30", "M", "l6-10", "lines", 118, 120,
    "```\ndebit = sum(input amounts)\n      - sum(outputs independently\n            verified as change)\n```")
add("R31", "I", "S7 (l3-3); l5-6", "line", 122,
    "Only change derived from the registered change policy qualifies. A recipient label is insufficient. Debit includes the fee. Amounts are integers in satoshis. A signer MUST refuse if the input total exceeds 2,100,000,000,000,000 or if verified change exceeds the input total. If max_debit is nonzero, the signer MUST refuse when debit is greater than max_debit. A debit equal to max_debit is permitted. A self-payment to a receive address counts as a debit. A transaction that spends any input not derived from the governing registration is not a version 1 payment. A signer MUST NOT produce any signature for it with a covered key, and it does not sign part of a mixed-policy transaction under this record and the rest under another. A migration to another policy is an external debit. Where an independent recovery path is needed to move a larger balance, it must have been provided for in the original spending policy. Registering a new epoch cannot bypass a limit on the old signer.")

# ---------------------------------------------------------------- Chain evidence
add("R32", "I", "S4 (l3-2, l4-2, l6-6 row 126)", "line", 126,
    "The signer MUST take a current chain context from its own validation of the chain or from a validating node it trusts. For every reservation, including one for a deferred payment, the context is the network and the hash and height H of the accepted tip. For a payment, ordinary or deferred, it also includes, for each input, the outpoint, amount, output script, confirmation height and coinbase flag, with a statement that the output is unspent at that tip. For an ordinary payment it also includes the median-time-past of that tip. A signer that validates the chain itself, or that runs inside the same trust boundary as a validating node, takes the context from that validation. Any other signer MUST verify that the context was produced by a party enrolled with the registration, through a key or channel fixed at enrollment and protected like the binding itself, and that it covers a fresh challenge issued by the signer and the complete signing request. A context relayed by the host without that verification is untrusted input. A challenge prevents replay of an old response. It cannot make a stale node current. If the signer cannot establish the context that a request needs it MUST refuse the request.\n\n"
    "This version does not define the encoding of the context or of the challenge. BIP 174 and BIP 370 have no field for them or for the record. Until a format is specified, two implementations interoperate at this step only by private agreement.")
add("R33", "M", "l4-9, l6-6 row 128, l3-8", "line", 128,
    "A device MAY additionally verify linked block headers from a trusted checkpoint, a block hash together with its height, with the necessary difficulty and time context. A device that does so MUST verify, for every header, the link to its predecessor, the required target, the proof of work and that the timestamp is later than the median of the previous eleven, and it MUST compare accumulated work when selecting between branches. A header carries no height: the height is the checkpoint height plus the number of verified links. A device without a trusted time reference cannot apply the rule that rejects timestamps more than two hours ahead, so a forger can lower the difficulty at every adjustment by dating blocks in the future. Such a device MUST NOT rely on headers for a height. On testnet3, testnet4, signet and regtest, headers MUST NOT be relied on. A height supplied by a PSBT alone is insufficient.")
add("R34", "M", "l4-9", "sub", 130,
    "A transaction inclusion proof can demonstrate that a specific sweep appears under a header.",
    "A transaction inclusion proof can demonstrate that a specific sweep appears under a header, provided the verifier also fixes the depth of the Merkle tree, for example with a second proof for the coinbase transaction of the same block.")

# ---------------------------------------------------------------- Recovery
add("R35", "F", "S10 fork F4 (l2-4)", "sub", 134,
    "Both modes distinguish four events.",
    "Both modes distinguish five events.")
add("R36", "I", "S2 (l1-safety-2)", "sub", 139,
    "Mode 0 disables stateful use of the affected key.",
    "Mode 0 disables stateful use of every key whose cursor is lost.")
add("R36b", "F", "S10 fork F4 (l2-4)", "sub", 139,
    "| Lost or untrusted cursor, device still controlled |",
    "| Cursor lost or untrusted on a signer that still holds the keys and was not erased or re-initialized |")
add("R36c", "F", "S10 fork F4 (l2-4)", "insert", 139,
    "| Keys restored or imported into a signer that holds no state for them, key material not exposed (an erased signer is re-initialized, a destroyed or retired signer is replaced, or a further signer is added) | That signer treats every such key as a key with a lost cursor, permanently. Mode 1 is unavailable. The fallback below (a stateless operation of those keys where the scheme provides one, or a separate authorized recovery path) remains permitted. A new seed is not required. New stateful keys must be created as Registration requires. Re-deriving a key that an earlier signer could have derived is not creation of a fresh key. |")
add("R37", "F", "S10 fork F4 (l2-4)", "line", 141,
    "| Key material possibly exposed (the signer is missing, stolen, or copied outside the owner's control) | Require a new independent seed and migration. Neither mode authorizes restoration of the old stateful signing space. |")
add("R38", "N", "l2-14", "sub", 143,
    "a wallet MAY use an independently safe stateless operation permitted by the signature scheme,",
    "a wallet MAY use an independently safe stateless operation permitted by the signature scheme, within that operation's own signature limit,")
add("R39", "F", "S9 fork F1 (l2-1, l6-3(d), l1-safety-15); l2-7", "line", 147,
    "This mode is experimental. A signer never infers from the text of a signature scheme that the scheme permits it. A key type may use mode 1 only if the specification that defines the descriptor for that key type (the binding described under Registration) states that bounded recovery under this BIP is permitted for it, and gives the cursor to use after a cut, including any alignment the scheme needs. No such specification exists at the time of writing, so no key type can use mode 1 yet. A signer MUST refuse to register a record whose recovery byte is 1 unless the descriptor specification of every stateful key type the record covers carries that statement. Mode 0 is available for every scheme.")
add("R40", "M", "l6-1", "line", 149,
    "A device that still has exclusive control but has lost its cursor MUST NOT perform this recovery unless it can establish all of the following.")
add("R41", "I", "S1 (l3-1, l1-safety-1)", "line", 151,
    "* The protected store that holds U also names the one record identifier this key is bound to, written before the first slot of the key was used, and the record registered for the key has that identifier. Every prior allocation under the key therefore used that record's schedule, and no use outside that schedule was possible. The signer MUST refuse recovery if that store names no identifier for the key or names a different one, or if the signer cannot establish that the entry was written before the first slot of the key was used.")
add("R42", "I", "S1 (l1-safety-1 part 2); l6-1", "line", 153,
    "* An independently protected upper bound U covers **every height ever admitted** for a reservation under the key and every earlier recovery cut, including heights on abandoned branches. U is kept per actual key. One U may serve several keys bound to the same record, provided every reservation under any of them raises it. U MUST be stored so that it survives the loss of the cursor and cannot be rolled back together with it. Neither a static backup nor today's height suffices.")
add("R43", "I", "S1 (l3-1); l1-safety-3, l1-safety-7, l6-3(b), l5-4, l6-20", "line", 155,
    "For example, a signing controller that cannot be cloned can keep, for each record, the record identifier and a protected maximum admitted height. Before issuing any slots for a credit interval above the highest recorded so far, it records the last height of that interval, or 4,294,967,295 if that height is larger. It never reduces the value modulo 2^32. A height alone is not a bound on indices: the same height gives a lower ceiling under a record with a later start, a longer period, a smaller initial value or a smaller rate. If the cursor store and the protected store can be rolled back together, this construction is insufficient.")
add("R44", "I", "S1 (l3-1, l1-safety-1); S2 (l1-safety-2); l2-7; l6-6 row 157", "line", 157,
    "The signer MUST compute C(U) from the record whose identifier the protected store names. It MUST durably set the cursor to C(U), or to the larger value, not above N, that the key type's descriptor specification requires for alignment, preserving or advancing the protected bound to U, before opening the new session. An implementation MUST refuse this operation if any evidence it trusts contradicts the proposed bound, for example a record of a reservation or a cut at a height above U. When the new cursor equals N the key is exhausted. Otherwise a subsequent stateful signature requires a height H for which C(H) exceeds the new cursor. The recovery procedure discards unused credit.\n\n"
    "When the lost store held several cursors, the cut covers every key that had been initialized under the record, including keys the signer can no longer list. The cut value of a key is C(U) for the bound U that covers that key. Where one U serves several keys, the signer MUST write C(U) once as a protected floor for the record and start each of those keys from the floor. A key starts at zero after a cut only if the protected initialization record shows that it was never initialized. If that record is also lost, every key covered by the registration starts from the floor.")
add("R45", "I", "S1 (l3-1, l1-safety-11); l2-7", "sub", 159,
    "This argument requires the stated upper bound and serialized ownership.",
    "This argument requires the stated upper bound, one schedule for every old index and for the cut, and serialized ownership. A cut restores no other one-time state the scheme keeps, such as signatures already made by upper-layer keys of a multi-tree scheme.")
add("R46", "F", "S10 fork F4 (l2-4)", "sub", 163,
    "A wallet MUST treat the lost device's signing material and synchronized copies as exposed.",
    "Where key material may be exposed, a wallet MUST treat that signing material and its synchronized copies as exposed.")

# ---------------------------------------------------------------- Worked example
add("R47", "I", "S5 (l2-2)", "sub", 173,
    "A savings pool starts at height 900,000 with four credits, adds one every 144 blocks and permits 65,536 indices per key.",
    "A savings pool whose outputs all use one stateful key starts at height 900,000 with four credits for that key, adds one every 144 blocks and permits 65,536 indices.")
add("R48", "M", "l4-8", "line", 181,
    "| 904,319 | 33 | The accepted tip drops one block: the signer now asks a node that is one block behind. Keep cursor 34 and protected height at least 904,320. |")
add("R49", "I", "S1 (l3-1); l4-8, l6-16", "line", 185,
    "If the cursor alone was lost after the fourth row, an eligible mode 1 signer whose protected store names this record and holds U = 904,320 would also restart at 34. Using the lower tip 904,319 instead would set the cursor to 33, and the next reservation would repeat index 33. The same U under a record with period 1,440 would give 7, which is why the cut is refused unless the identifier matches. Losing the device requires a new seed in either mode.")
add("R49b", "F", "S10 fork F4 (l2-4)", "subnew", 185,
    "Losing the device requires a new seed in either mode.",
    "A signer that may be in another party's hands requires a new seed in either mode.")

# ---------------------------------------------------------------- Rationale, Security, Compatibility, Reference
add("R50", "I", "S5 (l2-2); S6 (l2-3)", "sub", 193,
    "The schedule makes the bound enforceable by a cooperating signer.",
    "The schedule makes a bound on the one-time indices of each key enforceable by a cooperating signer. It bounds a pool only when the pool has a single stateful key. It counts no signature made through a path that uses no index.")
add("R51", "M", "l2-10, l2-5", "line", 195,
    "**Why retain a protected bound?** An operator can keep the exact counter or reserve blocks of slots in advance. Reserving in advance is the state reservation strategy of McGrew et al.: the value in protected storage is an upper bound, and the unused remainder is discarded after a crash. Mode 1 is that strategy with the reserved block defined by a block-height interval, as in the time-based state management of the IETF state and backup management draft, restricted here to the same signer. The trade is lost capacity, possibly a wait for the next interval, and, where signature size grows with the index, larger signatures from that key from then on. The scheme's own state rules take precedence.")
add("R52", "I", "S4 (l3-2)", "sub", 204,
    "A time lock does not expire another spending path.",
    "A time lock does not expire another spending path. The schedule limits a signer only as far as its tip height is authentic. One accepted false height releases every slot up to its ceiling and, in mode 1, raises the protected bound for good.")
add("R53", "M", "l3-7, l2-6, l6-8", "line", 205,
    "* The record, descriptors and identifiers can correlate addresses, reveal holdings and disclose recovery plans. The schedule, debit cap and depth are plaintext and reveal the policy directly. Exchange them privately. Do not publish them on chain. The four check bytes detect accidental corruption. They do not prevent an attacker from replacing the record. Signatures of index-based schemes disclose the index used. Gaps disclose abandoned attempts. After a recovery cut the first signature of each affected key carries the same index, which can link those keys to one signer.")
add("R54", "M", "l4-9", "sub", 206,
    "Manufactured headers have an expected cost in work.",
    "Manufactured headers have an expected cost in work on mainnet, for a verifier with a trusted time reference.")
add("R55", "M", "l2-5", "insert", 208,
    "* Where signature size depends on the index, as in an unbalanced tree, every slot that is reserved and not used enlarges every later signature of that key. This includes slots discarded after an interruption and all slots skipped by a recovery cut. One cut applies to every key that shares the protected bound.")
add("R56", "I", "S4 (l4-2)", "sub", 212,
    "No change to existing outputs, consensus, peer messages or PSBT encodings is required.",
    "No change to existing outputs, consensus rules or peer messages is required, and no PSBT field is defined. A signer that follows this proposal needs data that a PSBT does not carry (the record, both descriptors and a chain context), so it cannot act as a BIP 174 Signer that works from the PSBT alone.")
add("R57", "F", "S9 fork F1 (l2-1)", "sub", 214,
    "A scheme without compatible recovery semantics cannot activate mode 1.",
    "A record with recovery byte 1 therefore cannot be registered for a SHRINCS key.")
add("R58", "I", "S1 (l1-safety-1); S12 (l5-3)", "line", 218,
    "The [Python reference](bip-XXXX/epoch.py) implements binary encoding, the byte rules and the commitment for a descriptor pair, ceilings, debit calculations and pure reservation and recovery transitions. It does not parse descriptors and does not implement a signing device. Callers must establish exclusive ownership, the binding of the key to this record and the upper bound independently.")
add("R59", "M", "l3-4 (downgraded), l5-10, l6-16", "line", 220,
    "For a quick interoperability check, the first record in vectors.json (regtest, epoch 7, debit limit 250,000, depth 6, recovery mode 1, with the two descriptors given there) has identifier `5b9e5ddb639dc831511997f677961a57a1c55965f2d7eda1773b58dec744b0ba`. Its check bytes `5b9e5ddb` are the first four bytes of that identifier and detect only accidental corruption. It encodes the schedule in the worked example and uses mode 1 because the example shows a mode 1 cut.")
add("R60", "I", "S15 (l5-1, l6-2); S12 (l5-3); l5-11", "line", 222,
    "The [vectors](bip-XXXX/vectors.json) include independent regtest records, malformed encodings, descriptor pairs and ceiling boundaries. Every invalid record except the two length cases is exactly 112 bytes, differs from the first valid record in one field, and carries recomputed check bytes unless the check is the field under test. Each names the single rule it violates. The conventional descriptors exercise the byte format only. They provide no stateful cryptography. Never send funds to these example keys. Numeric fields named `last` and expected ceilings are decimal strings in JSON for exact representation. Each ceiling vector is `[zero-based record index, height, result]`. Each entry of `invalid` has the record in `wire`, the violated `rule` and a free-text `reason`. Each entry of `descriptor_pairs` has `receive` (or `receive_repeat`, a string and the number of times it is repeated), `change`, the `rule` it violates, the decision of the byte rules in `codec` and, where given, the expected `policy`.")
add("R61", "I", "S1 (l1-safety-11); l1-safety-4, l1-safety-6", "line", 224,
    "The [tests](bip-XXXX/test_epoch.py) include a stale cursor restore, a record other than the one the key is bound to, duplicate sessions, transient interruptions, saturation and fork changes. A [Lean model](bip-XXXX/Epoch.lean) proves monotonicity, strict ordering of committed indices in a serialized history, and the necessary wait after a recovery cut. A batch is modeled as consecutive single-index commits. The proof assumes one history per actual key, one schedule and an unused start for that key, and a protected upper bound that never decreases and is advanced no later than each commit. It does not establish that a particular device enforces these assumptions.")
add("R62", "N", "l4-22", "sub", 229,
    "describes the stages of a partially signed Bitcoin transaction",
    "describes the roles that handle a partially signed Bitcoin transaction")
add("R63", "M", "l4-14", "sub", 230,
    "[Bitcoin Core's finality check](https://github.com/bitcoin/bitcoin/blob/v30.0/src/validation.cpp#L139-L156) shows the candidate height and median-time calculation.",
    "[Bitcoin Core's finality check](https://github.com/bitcoin/bitcoin/blob/v30.0/src/validation.cpp#L148-L168) shows the candidate height and median-time calculation, and [its lock functions](https://github.com/bitcoin/bitcoin/blob/v30.0/src/consensus/tx_verify.cpp#L17-L104) the absolute and relative lock rules.")
add("R64", "M", "l2-10, l4-18, l4-3, l4-5", "insert", 231,
    "* McGrew, Kampanakis, Fluhrer, Gazdag, Butin and Buchmann, [State Management for Hash-Based Signatures](https://eprint.iacr.org/2016/357) (section 5, a state reservation strategy), and the IETF draft [Hash-based Signatures: State and Backup Management](https://www.ietf.org/archive/id/draft-ietf-pquip-hbs-state-04.txt) (section 5.8, time-based state management, and section 5.9, interval-based approaches) describe the reservation of state ahead of use.\n"
    "* [BIP 340](https://bips.dev/340/) defines the tagged hash. [BIP 388](https://bips.dev/388/) and [BIP 389](https://bips.dev/389/) define the receive and change pair of a wallet policy. [BIP 325](https://bips.dev/325/) defines the shared signet genesis block. [BIP 341](https://bips.dev/341/) defines a signature hash that commits to all input amounts.")
