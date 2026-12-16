```
  BIP: ?
  Layer: Applications
  Title: Wallet Epochs for Stateful Signatures
  Authors: bg002h <3718063+bg002h@users.noreply.github.com>
  Status: Draft
  Type: Specification
  Assigned: ?
  License: BSD-2-Clause
  Requires: 380
```

## Abstract

This proposal defines a 112-byte record that binds a pair of public Bitcoin output descriptors to a signing policy for one wallet epoch. It specifies how a signer reserves one-time signature indices, how it behaves after an interruption, and when a replacement wallet may report funds as migrated.

The record contains no live signing counter. A block-height schedule can limit how many indices an intact signer may use from each key. Under additional assumptions, that limit also bounds how far a signer must advance after losing its local cursor. A signer that may be in another party's hands always requires a new seed under this proposal. A signer that is erased, destroyed or replaced requires fresh keys for further stateful use.

This is a wallet interoperability proposal. It changes no consensus rule, adds no signature algorithm and requires no on-chain metadata.

## Motivation

A wallet signs a payment, loses power before returning the partially signed transaction, and reopens from yesterday's backup. The blockchain looks exactly as it would if the user had never signed. For a scheme with one-time signing keys the two histories differ in what may be signed next, and chain data cannot tell them apart. A signer therefore has to treat the index as used in both.

A second problem arises when a wallet has several pools of funds. Everyday spending, scheduled savings and long-term inheritance can have very different demands for signatures. A single transaction may need multiple signatures. Replacements and abandoned attempts consume capacity even when no bitcoin moves.

A schedule tied to block height serves two purposes. It rations the one-time capacity of a key, so that a faulty or hostile host cannot use it up at once. And every index used so far lies below the ceiling of some past height, so a signer that still holds an upper bound on those heights can skip every used index after losing its exact cursor.

Wallets should be able to exchange the rules for these pools, recognize a restore that does not match the registered record (see Registration), and report what remains spendable and by which path (see Recovery, and Loss and migration). Reviewers comparing post-quantum proposals also need to know how each proposal behaves when the state normally used for smaller signatures disappears.

## Specification

The words MUST, MUST NOT, SHOULD and MAY have their meanings in [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119) and [RFC 8174](https://www.rfc-editor.org/rfc/rfc8174) when written in capitals.

### Scope and units

An **epoch** is one registered receive/change policy and its signing rules. It is a policy generation, not a span of time. A wallet can have several independent pools, each with its own sequence of epochs. A **pool** is a named set of registrations that one signer holds for funds with one purpose. The owner names the pool when enrolling a record. Epoch numbers are not compared across pools or across signers. Changing the epoch number gives no authority over previous outputs.

A **slot** is one index in the one-time signing space of one actual secret key. A key used in several inputs, descriptors, devices, processes or networks still has only one such space. A signer MUST reject conflicting registrations or aliases that could allocate independently from the same space. It MUST refuse a registration that would give a key it already holds a second cursor. If the scheme cannot establish the required key identity, the signer MUST decline stateful use.

This document covers key types in which each signature uses one index of a one-time space and a repeated index is fatal. It defines no accounting for few-time or budgeted components, whose state is a count of signatures and which may be designed for use from several devices.

The **cursor** of a key is the smallest index that has never been reserved or skipped. A signer MUST NOT decrease the cursor and MUST NOT allocate an index below it. The value one past the last index means exhausted.

A signer MUST keep one cursor for each actual key. A descriptor that derives many keys has many cursors. The binding of a key (see Registration) is also the record that the key has been initialized. The signer MUST durably create it before the first reservation under the key, in storage that does not fail together with the cursor store. For a descriptor that derives many keys, the binding data of the registration and the highest initialized child index are enough: a key above that index has not been used by this signer, and a key at or below it that has no trusted cursor has a lost cursor. A cursor that is missing, unreadable or unauthenticated is a lost cursor. It is never zero. If the record of initialized keys is itself missing or unreadable, every key covered by the registration has a lost cursor.

The allowance is counted separately for each actual key. With a ranged descriptor every derived key is a separate actual key with its own slot space, cursor and ceiling. A pool with K keys can therefore use K times as many indices as the per-key ceiling allows, and this record sets no limit on K. The signer keeps durable state for every derived key it has signed with. The allowance bounds a pool as a whole only when one stateful key controls every output of the pool.

**Signer**: the hardware or software that holds the secret keys, the cursors and the registrations, and that enforces the rules of this document. A **device** is a signer in its own hardware. **Host**: software that prepares transactions and talks to the signer. The signer does not trust it. **Wallet**: the host and its signers together, as the owner sees them. **Owner**: the person who controls the signer.

**Session**: the time during which one signer process holds the only right to reserve slots for a key. It ends at power loss, reset or explicit close.

**Admitted height**: a tip height H that a signer has used in a reservation check `n + k <= C(H)` or as the bound of a recovery cut. **Protected bound**: a value U kept by the signer that never decreases and is at least every admitted height.

**Protected** state is state that stays correct against a party that can read, copy, replace or roll back every store outside the signer's protected memory.

### Interchange format

An export is three byte strings: the 112-byte record, the receive descriptor and the change descriptor. This document defines no container and no transmission order for them. A transport MUST deliver each byte string unmodified and MUST identify which descriptor is receive and which is change.

Each descriptor MUST be a [BIP 380](https://bips.dev/380/) output descriptor with its eight-character checksum. Version 1 accepts only bytes `0x21` through `0x7e`. Each string, including `#` and its checksum, is at most 65,535 bytes. The two byte strings MUST differ. Before computing or comparing `policy`, every implementation MUST reject a descriptor string whose BIP 380 checksum does not verify, or which contains the byte `0x3f` (`?`, the annotation delimiter of draft BIP 393). An implementation that only stores or forwards an export MAY treat the two strings as opaque bytes.

A signer MUST additionally parse both descriptors under BIP 380 before it authorizes the policy. It MUST reject a pair in which any key expression is a private key (a WIF key or an extended private key), in which an extended key carries the BIP 32 version bytes of another network (`xpub` on mainnet, `tpub` on every other network), or whose script type it does not implement. Receive and change MUST produce disjoint sets of output scripts. A signer MUST verify this before it authorizes the policy and MUST reject a pair it cannot verify. Byte inequality of the two strings is necessary and not sufficient.

* If neither descriptor is ranged, the signer derives every script of both descriptors and rejects the pair if a script appears in both.
* If either descriptor is ranged, the pair MUST be the two descriptors obtained from one [BIP 388](https://bips.dev/388/) wallet policy by taking, in every key expression, the first alternative of its `/<M;N>/*` step for receive and the second for change (the [BIP 389](https://bips.dev/389/) expansion, in that order), each written with its own checksum. The BIP 388 rules on distinct keys and disjoint `{M, N}` sets apply. A signer rejects every other ranged pair.

The ordered pair MUST be supplied at registration. A device MAY retrieve either descriptor from an authenticated local copy. Implementations MUST use the exact exported bytes. They MUST NOT trim, sort, re-spell hardened markers, add or drop key origin information, normalize derivation paths or recompute the checksum. Equivalent scripts can have different registration identifiers.

All integers are unsigned, big-endian. Offsets start at zero. Concatenation is denoted by `||`. T is the tagged hash of [BIP 340](https://bips.dev/340/). For an ASCII tag `t` define

```
T(t, x)  = SHA256(SHA256(t) ||
                  SHA256(t) || x)
frame(x) = uint16(len(x)) || x
policy   = T(
  "WalletEpoch/Descriptors",
  frame(receive) || frame(change))
```

Byte ranges are half-open.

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

On mainnet the genesis field is `000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f`.

The identifier is `T("WalletEpoch/Record", record[0:108])` using a half-open byte range. Byte strings are shown in lowercase hexadecimal in the vectors. When the record is exchanged as text it MUST be written as 224 lowercase hexadecimal characters with no prefix or separator. The binary record is the interchange object. No string prefix or PSBT field is allocated.

Let `N = last + 1`. A decoder MUST reject any other length, magic, version, reserved value or recovery mode, a bad check, a zero period or depth, a debit limit above 2,100,000,000,000,000 satoshis, and an initial or rate outside `[1, N]`. An encoder MUST NOT emit a record that a decoder is required to reject. A decoder MUST accept every record that passes these rules; the limits of a particular signature scheme are applied at registration, not by the decoder. Tip heights are integers from 0 through 4,294,967,295, and an implementation MUST reject a height outside that range. Arithmetic MUST be exact or checked and saturating at N. Within the height range `initial + rate * periods` is at most 2^64 - 2^32, so unsigned 64-bit arithmetic is exact. Only `N = last + 1` can need a 65th bit, and comparing against `last` avoids it.

### Registration

At enrollment the signer MUST show the network, spending paths, change policy, epoch number, schedule, last index, debit cap, confirmation depth and recovery mode through a channel the host cannot alter, and MUST NOT complete the registration until the owner confirms them. The signer MUST compute and authenticate the full 32-byte record identifier as part of that approval. A trusted device can display the decoded policy and bind approval to the exact bytes it checked. A prefix, the four check bytes or an identifier supplied solely by the host MUST NOT serve as authorization.

The signer MUST protect the binding of each actual key that owns a one-time space to its network context, governing identifier and active or retired status against rollback and substitution. It MUST keep that binding in its own storage. A proof of registration that is returned to the host and presented again later (the stateless model of [BIP 388](https://bips.dev/388/)) does not satisfy this requirement: the signer could not tell which of two validly registered records a key is bound to.

The network context MUST distinguish networks that share a genesis block. It is the genesis block hash and, for such a network, a second value that tells them apart: the challenge script for a signet, and otherwise the hash of a block that only one of them contains. A signer that has no such value for such a network MUST refuse to enroll a record for it. If the context of a request is ambiguous, the signer MUST refuse signing. The context is part of local enrollment and does not change the wire record.

Before signing, the signer MUST resolve the governing registration from protected state, independently of the host's choice. A request is governed by the registration whose descriptor pair derives every one of its inputs. The signer MUST verify that it uniquely applies, then check the network, both descriptors, policy commitment and full record identifier against it. Missing, ambiguous or conflicting authority MUST cause refusal. A retired binding MUST cause refusal of every reservation and every recovery cut. It still governs a signature that uses no one-time index (see Recovery). Omission of metadata or use of another signing interface MUST NOT bypass these checks.

A signer MUST enforce the actual scheme's limits, including `N` no larger than the supported one-time space of each covered key. The signature scheme and key parameters come from the supported descriptor and signer implementation. Where no supported descriptor defines them, implementations MAY exchange the record for analysis or watch-only use. They MUST NOT infer the availability of a stateful signing algorithm from this record.

A successor within one pool MUST use a greater epoch number without wrapping and a separately authorized registration. The signer MUST show the pool name with the record at enrollment and MUST store it with the registration. Two registrations are in the same pool exactly when their stored names are byte-identical. A signer MUST refuse to enroll a record into a pool that already holds a different record with an equal or greater epoch number. Records of one pool are therefore enrolled in increasing order of their epoch numbers. Version 1 binds each one-time space to one identifier for its lifetime. The signer MUST reject enrollment under a different identifier even if the epoch number increases. A successor therefore needs distinct stateful keys. Repeating an identical enrollment MUST NOT reset state or reactivate a retired key. When a signer holds no binding for a key and cannot establish that the key is genuinely fresh (see below), enrollment MUST create the binding as retired: it holds no cursor and no bound, and it MUST NOT be accepted for a reservation or a recovery cut.

Registering a successor does not change the rules for old outputs. An intact signer may retain the old registration to spend them under its original limits. Retirement MUST be irreversible for that signing space. A signing space is retired by exhaustion, by a cursor loss that is not recovered under mode 1, or by the owner's instruction through the channel used for enrollment. A key that is not genuinely fresh is retired from its enrollment. A request from the host MUST NOT retire a space. The signer MUST durably record a retirement before it deletes the cursor or the bound of that space and before it reports the retirement to anyone. The record survives a restart, so the report can be repeated. Retired records can be kept for observation. Possible exposure of key material always invokes the loss procedure below.

A wallet MAY use a calendar date or a block height to prompt enrollment of a successor. A signer MUST NOT treat a date, a block height, an epoch number, the position of an input, or any other value that a host, a calendar or the chain can present, as evidence that a key has never signed. A change in any such value MUST NOT reset an existing cursor.

A restored or imported record MUST NOT be taken as evidence of a never-used key. Only trusted creation of a genuinely fresh key permits initializing its cursor to zero. A key is genuinely fresh only if this signer created its key material and nothing else could have signed with it before. The value that makes key material new, whether a seed or an identifier, salt or path element that selects it under an existing seed, MUST be chosen by the signer itself, with enough randomness that a repeat is negligible. The signer MUST NOT accept that value from a host or any other party: a chosen value can select a key that already has a history and so force an index to be used twice. A value read back from a backup selects key material that may already have a history, so its keys are not fresh. A descriptor supplied by the host can name a fresh key. It cannot make a key fresh. Keys derived from fresh key material at child indices that a host proposes are covered by the record of initialized keys (see Scope and units), not by this rule.

Where the signer chooses an identifier, salt or path element that selects key material under a seed, the keys it selects are a **signer-selected branch** and that value is the **label** of the branch. To recover the outputs and keys of a signer-selected branch the wallet needs the label as well as the seed. A wallet MUST NOT issue a receive address under such a branch, or pay change to it, before its label, with anything else needed to find its outputs and to derive its keys from the seed, is stored outside the signer, where it survives the loss of the signer. This document does not define that store. A descriptor backup that carries the label and is kept with the seed is one example.

A transaction that itself stores the label may pay change to the branch. This exception applies only to that transaction's own change. Whenever the output exists on the accepted chain, the owner MUST be able to find and recover the label from that same transaction without the lost signer. The wallet MUST first preserve any other data needed for recovery outside the signer. A label kept only in a PSBT does not qualify. If the transaction disappears in a reorganization, its change disappears with it. Before issuing a receive address or relying on the label for a different payment, the wallet MUST ensure the label will survive loss of that transaction. An output outside the registered change descriptor still counts toward the debit.

Finding the outputs of an earlier signer-selected branch gives no authority to initialize a cursor or to reserve under its keys. A signer that holds no state for such a key enrolls it as retired, as this section requires. An intact signer continues to apply each existing key's original registration.

This version defines no transfer of a signing space between signers. A signer MUST NOT accept a cursor, a bound or an active binding from another signer or from a host. A second signer that holds the same keys enrolls them retired, as this section requires.

A wallet MUST give a signer every label it holds of an earlier signer-selected branch of the seed, before it asks that signer to enroll a key under a new label. Before a signer initializes a cursor under a newly chosen label, it MUST compare that label with every such label it holds or has been given. If the new label equals one of them, the signer MUST NOT use it and MUST NOT choose another until it has told the owner. The owner should check the source of randomness and the reported history before trying again. A signer cannot detect the repeat of a label that it was never given.

If a label reported after setup as belonging to an earlier branch of the same seed matches the current label, the signer MUST alert the owner. A copy of the current backup alone does not establish an earlier use. A host report cannot authorize a retirement or a reset. If exclusive control of the signing history is in doubt, the signer MUST refuse further stateful signing under the affected keys. If a second independent history is confirmed, the signer MUST treat the cursor as untrusted. A cut cannot repair two independent histories.

### Block-height allowance

For the validated tip height H established under [Chain evidence](#chain-evidence), the exclusive ceiling C(H) for each key is

```
if H < start:
  C(H) = 0
else:
  periods = floor((H - start)
                  / period)
  C(H) = min(N, initial
                + rate * periods)
```

At and after `start`, credit increases only at period boundaries until the ceiling reaches N. No per-block write is needed. A signer MUST NOT change the cursor except by an irreversible reservation or by the recovery operation below. Unused credit permits bursts. The ceiling limits total allocations since `start`. It does not enforce a rolling spending rate or a minimum delay between two signatures. The height only schedules credit for keys that are already enrolled. It selects no key and starts no new one-time space. A later height, a new period or a new year changes no cursor (see Registration).

A signer MUST NOT reserve k consecutive slots (k > 0) at cursor n unless `n + k <= C(H)`, where H is its validated tip height. A reservation consumes exactly `[n, n+k)` and MUST set the cursor to `n + k`. If the accepted tip height falls so that the ceiling is below the current cursor (a lagging or different node, an invalidated block, or a reorganization onto a branch with more work and fewer blocks), the signer MUST keep the cursor and suspend further stateful reservations until credit is available. It MUST NOT reinterpret the new chain as evidence that an old signature disappeared.

The ceiling counts one-time indices. If the scheme gives a key a signing path that uses no index, such as a stateless component, signatures through that path consume no slot and are not counted by this record. While stateful use of a key is neither disabled nor retired, a signer MUST NOT sign with that key through such a path, whether or not credit is available, unless the owner separately approves that exception for the specific transaction. Insufficient credit is a reason to wait or to refuse. It is never by itself a reason to sign through another path. The fallback under Recovery applies once stateful use of the key is disabled or retired. From then on this record places no limit on the number of signatures made with that key. The transaction policy still applies.

### Signing and interruption

1. The signer MUST validate the governing registration, the complete transaction, the chain evidence and the signing mode. It MUST reject an incomplete view of the inputs, outputs or spending paths. It MUST obtain authorization for the specific operation before any reservation. A signer SHOULD refuse a request that does not select one spending path for each input.
2. The signer MUST serialize the full signing operation for each key across all callers. It MUST recheck active authority, the current cursor and the available credit inside that exclusion boundary. For each actual key the signer MUST derive k from its approved plan for this transaction: the set of signatures that the signer itself determines the approved transaction needs from that key. It MUST reserve exactly one slot per fresh one-time signing operation under that key, and it counts separate operations even on the same input. A request repeated inside one signing operation, a retransmission and speculative future work add no slots. A new invocation needs fresh slots (step 5). The host MUST NOT determine k. If no new signature is required, the signer reserves nothing.
3. Before any one-time secret is used, the signer MUST durably and irreversibly commit the successor cursor, or exhaustion, and any protected recovery bound required below. A mode 1 commit MUST preserve the binding and raise U to at least the greater of its prior value and H. U MUST be durable before the successor cursor is, or in the same atomic commit. A mode 1 signer that finds its cursor above C(U) holds a bound that does not cover its history: it MUST NOT reserve under that key and MUST refuse the cut. If a commit fails or the result is ambiguous, the signer MUST NOT use a one-time secret or release a signature. It MUST keep any committed reservations consumed, including those for other keys in the request. It MAY commit the same successor or a larger one again and continue once that commit is confirmed durable. It MUST NOT continue from a smaller value. A cursor whose commit cannot be confirmed is a lost cursor.
4. The signer MUST NOT use a reserved index for more than one signature. On interruption it MUST discard all unreturned reservations, including unused ones. The next operation MUST start at the committed successor. The signer MUST NOT resume a snapshot of an in-progress signing session.
5. A fresh signing invocation, including a retry or a replacement, MUST use a fresh slot. Re-transmitting previously produced signature bytes unchanged uses no slot. The signer MUST NOT return a slot to the available range after a mempool rejection, a failure to finalize a [PSBT](https://bips.dev/174/) or a dropped transaction.

The signing mechanism MUST ensure that no restored process, stale lock holder or competing device can continue consuming the old session. A host file lock alone makes no claim about a second machine or a rolled-back image.

A signer SHOULD offer a check that evaluates a request completely, including the credit available for every key it would use, and reports the result without reserving a slot. A coordinator SHOULD obtain a positive check from every intended signer before any of them signs. If a request already carries a valid signature by a covered key over the same signature hash, the signer SHOULD keep that signature and reserve no slot for it.

### Transaction policy

Ordinary payments MUST be next-block eligible at the signer's accepted tip. The signer MUST check input availability and amounts, absolute and relative locks, the selected script paths, output scripts, signature commitments and fees. Let H be the height of the accepted tip and M its median-time-past, the median of the header timestamps of the eleven blocks ending at H (BIP 113). A transaction is next-block eligible when, with the intended signatures added, it would be valid under consensus rules in a block of height H+1 built on that tip. In version 1 every input MUST spend an output that is confirmed and unspent at the accepted tip. An output of an unconfirmed transaction is not available, even when that transaction is itself eligible. Eligibility is a consensus test. It does not require that the transaction satisfy any node's relay policy. The signer MUST compute the fee as the sum of the input amounts minus the sum of the output amounts and MUST reject a negative fee. It SHOULD warn when the fee rate, an output or the transaction weight would fail its configured relay policy.

* Absolute lock. The transaction is final if nLockTime is 0, or every input has nSequence 0xffffffff, or nLockTime is below 500,000,000 and nLockTime <= H, or nLockTime is 500,000,000 or more and nLockTime < M.
* Relative lock (BIP 68). For a transaction of version 2 or higher and each input whose nSequence has bit 31 clear, let n be the low 16 bits of nSequence and h the height of the block that confirmed the spent output. If bit 22 is clear the input requires h + n <= H + 1. If bit 22 is set it requires MTP(h - 1) + 512 * n <= M, where MTP(h - 1) is the median-time-past of block h - 1.
* Coinbase maturity. An input that spends a coinbase output confirmed at height h requires H + 1 - h >= 100.
* Script locks. The arguments of OP_CHECKLOCKTIMEVERIFY (BIP 65) and OP_CHECKSEQUENCEVERIFY (BIP 112) on the selected script path MUST be satisfied by the transaction's nLockTime and by that input's nSequence.

A nonzero locktime alone does not imply a future payment.

Open question: whether next-block eligibility should be a requirement or a default that the owner can change is not settled. See question 4 in [DISCUSSION.md](DISCUSSION.md).

A signer MAY support a separately authorized deferred-payment operation. The signer MUST show which conditions are deferred. It MUST NOT sign until the user approves that exception for the specific transaction. Only lock conditions may be deferred: an absolute lock, a relative lock or coinbase maturity that is not yet satisfied. The existence, amount and epoch membership of every input may not be deferred. A deferred payment MUST NOT waive registration, debit limits, signature accounting or key exclusivity. The policy cannot tell when a user will broadcast a transaction that is already eligible.

For ordinary and deferred payments the signer MUST independently establish that every input belongs to the same registered epoch and that signatures commit to all inputs and outputs. If any input is foreign, unknown or ambiguous, the signer MUST refuse the entire request before reserving any slots. This includes a request to sign only a subset of inputs. A different interface MUST NOT allow the same enrolled key to sign the mixed transaction. A signer MUST NOT sign with a covered key except as an ordinary payment, a deferred payment or another operation that the owner separately authorizes (a signed message, a [BIP 322](https://bips.dev/322/) proof, a proof of reserves). Every such signature that uses a one-time index reserves its slot through the procedure above. The signer MUST take the amount and output script of every input from data it can authenticate: the chain view, the full previous transaction whose hash equals the input's outpoint txid, or a signature hash that commits to the amounts and scripts of all inputs, as [BIP 341](https://bips.dev/341/) does. An amount supplied only in `PSBT_IN_WITNESS_UTXO` for a version 0 witness input is not authenticated. Compute

```
debit = sum(input amounts)
      - sum(outputs independently
            verified as change)
```

Only change independently verified as wallet-controlled under the registered change policy qualifies: an output whose script the signer derives from the registered change descriptor. A label or address-book entry that names an output as the owner's does not make it change. Debit includes the fee. Amounts are integers in satoshis. A signer MUST refuse if the input total exceeds 2,100,000,000,000,000 or if verified change exceeds the input total. If max_debit is nonzero, the signer MUST refuse when debit is greater than max_debit. A debit equal to max_debit is permitted. A self-payment to a receive address counts as a debit. A migration to another policy is an external debit. Where an independent recovery path is needed to move a larger balance, it must have been provided for in the original spending policy. Registering a new epoch cannot bypass a limit on the old signer.

### Chain evidence

For every reservation, and for every payment whether or not it reserves a slot, the signer MUST establish a current view by local validation or through an authenticated, trusted validating node. This includes a deferred payment. The view MUST cover the enrolled network context, the tip hash and the numeric tip height H. For a payment, ordinary or deferred, it MUST also cover, for each input, the outpoint, amount, output script, confirmation height and coinbase flag, with a statement that the output is unspent at that tip. For every payment, ordinary or deferred, the view MUST also cover the median-time-past of that tip and, for each input with an enabled time-based relative lock under BIP 68, the median-time-past of the block immediately preceding the block that confirmed that input. The signer MAY derive either value from its own validated chain ending at that same tip. The signer MUST use that same view for the allowance and transaction checks. A deferred-payment approval can relax only the named eligibility conditions.

When relying on a node, the signer MUST authenticate a response binding those values, the complete signing request and a fresh single-use challenge to an identity enrolled through a trusted channel. A view relayed by the host without that authentication is untrusted input. The signer MUST refuse before any reservation and before any signature if the required evidence is missing, inconsistent or not bound to the challenge issued for this request. A fresh challenge prevents replay. It cannot make a stale or dishonest node reliable. A tip hash alone does not encode a height.

This version does not define the encoding of the view, of the challenge or of the response. [BIP 174](https://bips.dev/174/) and [BIP 370](https://bips.dev/370/) have no field for them or for the record. Until a format is specified, two implementations interoperate at this step only by private agreement.

A device MAY additionally verify linked block headers from a trusted checkpoint of known height that carries the difficulty and time context needed to check the headers after it. To rely on those headers as height evidence it MUST derive height from the validated links, check required targets and proof of work, check every timestamp against the median of the eleven before it and against a trusted time reference plus the network's future-time limit, and compare accumulated work when selecting between branches. A header carries no height: the height is the checkpoint height plus the number of verified links. On a network without a consensus rule against lowering difficulty through timestamps (mainnet at the time of writing) these checks do not bound height. There the device MUST also reject a chain in which the first header of a difficulty period is more than 7,200 seconds earlier than the header before it, or the last header of a period is earlier than the first header of that period (the two timestamp rules of [BIP 54](https://bips.dev/54/)). Without all of this the device MUST NOT rely on the headers for height. On testnet3, testnet4, signet and regtest, headers MUST NOT be relied on. A PSBT field alone is insufficient.

A verified chain prefix can establish that a minimum height was reached on that branch. A transaction inclusion proof can demonstrate that a specific sweep appears under a header, provided the verifier also fixes the depth of the Merkle tree, for example with a second proof for the coinbase transaction of the same block. Neither establishes that the supplied tip is the latest, that all blocks are valid or that an input remains unspent. After finalization a wallet MAY test local mempool acceptance without broadcasting. Fees, policy and conflicting spends can change after any check.

Only one rule in this document assumes a reorganization depth. A migration is reported after the `depth` setting, and its status is reopened if a deeper reorganization undoes it (see Loss and migration). The rules for one-time indices assume no depth: the cursor never decreases and U covers heights on abandoned branches, so they hold after a reorganization of any depth. Next-block eligibility asks for one confirmation of each input and no further depth. If a reorganization later removes an input from the chain, the slot stays consumed. The export is never announced on chain. No reorganization can remove it, and no chain scan can find it: a wallet restored from its seed alone holds no record, no binding and no cursor.

### Recovery

Exporters SHOULD select mode 0 by default. The mode byte is always present. Both modes distinguish five events.

| Event | Required action |
|---|---|
| Restart with intact, trusted state and exclusive control | Discard interrupted work and continue at the committed cursor. |
| Cursor lost or untrusted on a signer that still holds the keys and was not erased or re-initialized | Mode 0 disables stateful use of every key whose cursor is lost. Mode 1 permits the procedure below only if all conditions hold. |
| Keys restored or imported into a signer that holds no state for them, key material not exposed (an erased signer is re-initialized, a destroyed or discarded signer is replaced, or a further signer is added) | That signer enrolls every such key as retired (see Registration). Mode 1 is unavailable. The fallback below (a stateless operation of those keys where the scheme provides one, or a separate authorized recovery path) remains permitted. A new seed is not required. Further stateful use needs fresh keys, created as Registration requires. Deriving again a key that an earlier signer could have used is not creation of a fresh key. A date, a height or an epoch number does not change that. |
| Exhaustion | Retire stateful use of that key. Never wrap, decrease or reset the cursor. |
| Key material possibly exposed (the signer is missing, stolen, or copied outside the owner's control) | Require a new independent seed and migration. Neither mode authorizes restoration of the old stateful signing space. |

Stateful use of a key is **disabled** when the signer reserves nothing under it because its cursor is lost. It is **retired** when that is permanent and durably recorded as Registration requires. Under mode 0 a key with a lost cursor is retired. Under mode 1 it stays disabled until a cut succeeds, and is retired if none can. A cursor read from a backup is untrusted, however recent the backup: it cannot show that nothing was reserved after it was made.

When stateful use of a key is disabled or retired, a wallet MAY use an independently safe stateless operation of that key permitted by the signature scheme, within that operation's own signature limit, or a separate authorized recovery path. Switching algorithms MUST NOT bypass the registration or payment policy: a stateless signature is made under the key's binding, active or retired, with the same registration checks, chain evidence and transaction policy, and it MUST NOT reserve or use a one-time index. If the binding itself is lost, those checks apply after the record has been enrolled again as Registration requires. If no authorized path remains, the wallet MUST decline signing. Before it issues a receive address, a wallet SHOULD build a transaction that spends through its recovery path and show the owner its size and fee. No independent recovery path is created by this record.

A signer MUST NOT move a request to a stateless path by itself. Insufficient credit or a lost cursor ends the stateful attempt. A stateless signature is made only when the request asks for that path as its signing mode (step 1 under Signing and interruption). While stateful use of the key is neither disabled nor retired, such a request also needs the owner's separate approval of the exception (see Block-height allowance). Once stateful use is disabled or retired, that separate approval is not needed. Every stateless request remains subject to the limits of the scheme, to authorization of the specific operation, and to the registration, chain evidence and transaction policy rules above. If any of these cannot be established, the signer MUST refuse the request.

#### Mode 1, bounded recovery

This mode is experimental. A signer never infers from the text of a signature scheme that the scheme permits it. A key type may use mode 1 only if the specification that defines the descriptor for that key type states that bounded recovery under this document is permitted for it using exactly C(U) as the cursor after a cut. The signer MUST reject enrollment in mode 1 if any possible C(U) below N under the record would violate the key type’s alignment requirements. No such specification exists at the time of writing, so no key type can use mode 1 yet. A signer MUST refuse to register a record whose recovery byte is 1 unless the descriptor specification of every stateful key type the record covers carries that statement. Mode 0 is available for every scheme.

The permission requirement applies even to enrollment as retired. A replacement signer without that permission cannot use the record for stateless signing either. It MUST NOT reinterpret a mode 1 record as mode 0. Any separate recovery path must have its own authorization.

Open question: whether version 1 should include this mode at all. See question 1 in [DISCUSSION.md](DISCUSSION.md).

A device that still has exclusive control but has lost its cursor MUST NOT perform this recovery unless it can establish all of the following.

* The original protected binding for this actual key survived continuously, remains active and matches the network context and full identifier of the presented record. Every allocation used that record's schedule. No other use was possible.
* Every earlier signing session has been terminated irreversibly. At most one replacement session can start.
* An independently protected upper bound U covers **every height ever admitted** for a reservation under the key and for every earlier recovery cut, including heights on abandoned branches. U is kept per actual key. One stored value may serve several keys bound to the same record, provided every reservation under any of them raises it. Neither a static backup nor today's height suffices.

The signer MUST protect the binding and U as one consistent per-key state, independently of the cursor. It MUST refuse recovery if either part is missing, was reconstructed after loss, can be rolled back with the cursor, or may belong to a different history. An imported record may supply bytes matching an intact binding. Neither reapproval nor the current tip can recreate lost evidence.

For example, a controller that cannot be cloned can persist the key identity, network context, full record identifier, active status and maximum admitted height together. Before releasing any slots it can raise U to the last height of the admitted credit interval, or to 4,294,967,295 if that height is larger. It never reduces the value modulo 2^32. This precommitment only bounds a future cut. It grants no additional signing credit and reserves no extra slots. A height alone is not a bound on indices: the same height gives a lower ceiling under a record with a later start, a longer period, a smaller initial value or a smaller rate.

After checking the binding, the signer MUST compute C(U) under that exact record. It MUST refuse the cut if any trusted evidence contradicts the bound, for example a record of a reservation or a cut at a height above U. If C(U) is below N and is not a permitted starting index for the key type, the signer MUST refuse the cut. It MUST NOT round C(U) in either direction. Otherwise it MUST durably set the cursor to exactly C(U), preserving the binding and never decreasing U, before opening the new session. When the new cursor equals N the key is exhausted. Otherwise a subsequent stateful signature requires a height H for which C(H) exceeds the new cursor. The recovery procedure discards unused credit.

When the lost store held several cursors, the cut covers every initialized key whose binding survives and remains active. A retired key stays retired. A key whose binding is missing is not recovered. Where one stored U serves several keys, the signer MUST durably set the cursor of every such key covered by the cut to exactly C(U), for instance by writing C(U) once as a protected floor that each of those keys starts from. A key starts at zero after a cut only if the surviving record shows that it was never initialized.

**Why the cut works.** Every old index i was admitted at some h with `i < C(h)`. Since `h <= U` and C is monotone, `i < C(U)`. Every new index is at least C(U). This argument requires the stated upper bound, one schedule for every old index and for the cut, and serialized ownership. A cut restores no other one-time state the scheme keeps, such as signatures already made by upper-layer keys of a multi-tree scheme. Two copies given the same U can both select C(U). Advancing the clock faster cannot resolve that conflict.

#### Loss and migration

Where key material may be exposed, a wallet MUST treat that signing material and its synchronized copies as exposed. It MUST provision a fresh independent seed for the replacement, have the owner confirm a restore test of the new backup, and exclude exposed keys and their descendants from all successor paths, including delayed and change paths. Other independently held co-signers may remain. The wallet MUST verify an owner-controlled spending path on the destination. An epoch change derived solely from an exposed ancestor is insufficient.

The wallet MUST stop issuing old addresses and track affected receive and change outputs. It MUST report migration per outpoint. A migrated outpoint requires a transaction the owner approved on the signer and that consumes that exact outpoint, verified successor destinations for the funds being moved, accounted fees, and at least the greater of the source and destination depth settings in the accepted chain. An unexplained spend is a separate condition. Broadcast alone is pending.

The wallet MUST reopen affected status after a reorganization that invalidates those conditions and flag later deposits to retired addresses. It MUST scope any completion statement to the outpoints the wallet has found for the registered descriptors up to its scan height. Until the sweep succeeds a competing spend may win. If no usable path remains, the wallet MUST report that fact.

The guarantee is limited to spending the migrated funds on the accepted chain. A lost device can continue creating signatures with its old keys. A successful migration does not remotely erase it.

## Worked example

A savings pool whose outputs all use one stateful key starts at height 900,000 with four credits for that key, adds one every 144 blocks and permits 65,536 indices. The heights below count blocks. Their calendar dates are uncertain.

| Tip height | Ceiling | Event for one key |
|---:|---:|---|
| 900,000 | 4 | Indices 0 through 3 are eligible. |
| 904,320 | 34 | At cursor 31, reserve 31 and 32 for two inputs. Persist 33. |
| 904,320 | 34 | Power fails before the PSBT returns. Only 33 remains available now. |
| 904,320 | 34 | A new signing attempt consumes 33. Persist 34. |
| 904,319 | 33 | The accepted tip drops one block: the signer now asks a node that is one block behind. Keep cursor 34 and protected height at least 904,320. |
| 904,463 | 34 | No further credit yet. |
| 904,464 | 35 | Index 34 becomes eligible. |

If the cursor alone was lost after the fourth row, an eligible mode 1 signer retaining the original protected binding and U = 904,320 would also restart at 34. Using the lower tip 904,319 instead would set the cursor to 33, and the next reservation would repeat index 33. Keeping U but changing the period to 1,440 would give a cut of 7. The identifier mismatch requires refusal before computing that cut. A signer that may be in another party's hands requires a new seed in either mode.

With 500,000 satoshis of inputs, 250,000 of verified change, a payment of 249,000 and a fee of 1,000, debit is 250,000. A cap of 250,000 permits that payment. Increasing the fee by one satoshi at the expense of change exceeds the cap.

## Rationale and alternatives

**Why a separate record?** [BIP 388](https://bips.dev/388/) addresses wallet policy registration. [Draft BIP 393](https://github.com/bitcoin/bips/blob/c1adae92e056679a24d0849d46a9909e5f3cbf93/bip-0393.mediawiki) describes recovery annotations whose unknown keys readers must ignore. Silently ignoring a signing restriction would be unsafe. A separate identifier lets the signing device make support mandatory for an enrolled policy. A conventional descriptor still describes the outputs.

**Why count slots?** A transaction cap limits individual debits. Timelocks govern the earliest time a spending path can be used. Neither counts signatures made offline. Even a wallet spending once a year can exceed an annual average in one afternoon. The schedule makes a bound on the one-time indices of each key enforceable by a cooperating signer. It bounds a pool only when the pool has a single stateful key. It counts no signature made through a path that uses no index.

**Why retain a protected bound?** Mode 1 supplements an exact cursor with a coarser upper bound that may survive its loss. Reserving state ahead of use is the state reservation strategy of McGrew et al.: the stored value is an upper bound, and the unused remainder is discarded after a crash. Mode 1 is that strategy with the reserved block defined by a block-height interval, as in the time-based state management of the IETF state and backup management draft, restricted here to the same signer. The trade is lost capacity, possibly a wait for the next interval and, where signature size grows with the index, larger signatures from that key from then on. The scheme's own state rules take precedence.

**Why is retirement a durable record?** A signer that stops stateful signing for a key gives up an authority that must never return. An old cursor that comes back is how an index gets used twice. So the signer first records durably that it gave the authority up, then deletes its state, then says so. Whoever relies on the retirement waits for that statement. This is the order discussed for handing SHRINCS state from one device to another ([Delving Bitcoin topic 3666, posts 15 and 16](https://delvingbitcoin.org/t/shrincs-subaccounts-for-stateful-signatures-after-a-seed-restore/3666/15)). This version defines no such hand-off. A later one can build on the retired status: the giving signer retires the space and confirms that to one named receiver, and the receiver reserves nothing before it holds the confirmation. A lost confirmation leaves both signers on the stateless path, which is safe.

**Where do fresh keys come from after a restore?** A signer restored from a seed may recover old keys once it has the necessary labels and derivation data. It has no trusted cursor for them. A stateless spend still requires an eligible registration and a scheme that permits it. Stateful signing needs keys that no earlier signer could have used. One way to get such keys from the same seed is a subaccount: the signer draws a new random identifier and derives new keys below it. This is proposed for SHRINCS on Delving Bitcoin ([topic 2158, post 21](https://delvingbitcoin.org/t/shrincs-324-byte-stateful-post-quantum-signatures-with-static-backups/2158/21), and [topic 3666](https://delvingbitcoin.org/t/shrincs-subaccounts-for-stateful-signatures-after-a-seed-restore/3666)). That proposal is still changing, and this document does not depend on it. It asks only that a fresh key be created as Registration requires. The signer has to choose the identifier itself. Only a key the signer generated can be known to be unused, and an identifier supplied by another party can be chosen to select a key that was used before ([topic 2158, post 22](https://delvingbitcoin.org/t/shrincs-324-byte-stateful-post-quantum-signatures-with-static-backups/2158/22), [topic 3666, post 6](https://delvingbitcoin.org/t/shrincs-subaccounts-for-stateful-signatures-after-a-seed-restore/3666/6)). A restore from the seed alone does not find keys under a label that a signer drew, so the label has to be stored where it survives the signer before the branch receives anything (see Registration). At the time of writing, the subaccount proposal stores a masked announcement on chain in a transaction that also pays its change to the new subaccount, and it hands out a receive address of the new subaccount only once an announcement has six confirmations.

**Why can a date prompt a renewal but not start a counter?** Suppose two devices restore the same seed in January. Each sees the correct date and a valid chain. Each may have missed a partial signature that never reached the host. If both derive the same yearly key, both can choose index zero, and waiting for different heights does not separate them. A date or a height can therefore schedule a renewal and release credit. Only key material that the signer itself created can start at zero.

**Why exclude a mnemonic counter?** A 256-slot key has 257 cursor positions including exhaustion, which fit in nine bits. Even a perfectly authenticated short phrase can be old. A printed identifier can help find the correct policy. It cannot authorize the next slot.

**Why separate migration from renewal?** A scheduled change in heir eligibility can leave a signing ancestor unchanged. Recovery after a possible exposure of key material must remove the old authority. The on-chain cost of moving funds and the space required for the recovery witness belong in any cost comparison.

## Security and privacy considerations

* An implementation must account for cloned sessions, rollback of host files, ambiguous storage failures, loss of power after allocation, and signing from multiple devices. The wire format provides no durable storage or mutual exclusion.
* Only devices enforcing the policy are constrained by it. Another holder of the seed may ignore device policy. The debit cap is per transaction, with no aggregate value or velocity guarantee. A time lock does not expire another spending path.
* The record, descriptors and identifiers can correlate addresses, reveal holdings and disclose recovery plans. The schedule, debit cap and migration depth are plaintext, revealing policy choices even before a payment. Exchange them privately. Do not publish them on chain. The four check bytes detect accidental corruption. They cannot authenticate a record. Signatures of index-based schemes disclose the index used. Gaps disclose abandoned attempts. After a recovery cut that covers several keys, the first signature of each carries the same index, which can link those keys to one signer.
* An accepted inflated height can release credit early and raise the protected recovery bound permanently. A later cut may forfeit every remaining index. A lower tip can be honest: a different or lagging node, an invalidated block or, across a difficulty adjustment, a branch with more work and fewer blocks. Keep the historical bound separate from current eligibility.
* Repeated interruptions after approval can consume capacity even with exact batch sizing. A signer SHOULD surface abandoned reservations to the owner before retrying. They cannot be reclaimed.
* Manufactured headers require work on mainnet. Difficulty can change, subject to the network target limit, so header count alone cannot price that work. Timestamps that pass the median and future-time checks still let a forged chain lower its difficulty at every retarget, so those checks alone do not price it either. A verifier without a trusted time reference cannot apply the future-time check at all. An authentic but incomplete prefix can be supplied at negligible cost. A fixed fiat threshold cannot replace validation or freshness checks.
* Choosing a short credit interval can exhaust the usefulness of mode 1 recovery long before the signer consumes its capacity. A saturated ceiling does not by itself exhaust an intact cursor. An exporter SHOULD NOT emit a record with recovery mode 1 whose initial value equals N.
* Where signature size depends on the index, as in an unbalanced tree, every slot that is reserved and not used enlarges every later signature of that key. This includes slots discarded after an interruption and all slots skipped by a recovery cut. One cut applies to every key that shares the protected bound.
* A safe stateless path can be larger or more expensive. A wallet that cannot demonstrate a usable fallback should make that risk clear at setup.
* A fresh key is only as fresh as the randomness that selected it. If a signer's random source repeats after a factory reset, the same keys are selected again and their cursors start at zero again ([Delving Bitcoin topic 3666, post 7](https://delvingbitcoin.org/t/shrincs-subaccounts-for-stateful-signatures-after-a-seed-restore/3666/7)). Registration therefore asks for enough randomness that a repeat is negligible. A signer refuses a new label that repeats one it holds or has been given. It cannot see the repeat of a label that was never stored.

## Backward compatibility

No change to existing outputs, consensus rules or peer messages is required, and no PSBT field is defined. A signer that follows this proposal needs data that a PSBT does not carry (the record, both descriptors and a chain view), so it cannot act as a BIP 174 Signer that works from the PSBT alone. Legacy descriptor software can watch supported scripts but cannot enforce these rules. A signer already bound to a record MUST NOT permit omission of the record to bypass its registration. Unsupported records may be retained for watch-only recovery with a warning. They MUST NOT authorize signing.

This draft assigns no descriptor for a post-quantum key. It does not imply support for any candidate scheme. In particular, the [SHRINCS (draft BIP 363) state rules](https://github.com/SHRINCS/bips/blob/8a7141a37562aecf460ffef9d3bd8fdcc7371a3b/bip-0363.md#on-managing-state) prohibit restoring counters and require stateless use when correct state is unavailable. This draft grants no exception. A record with recovery byte 1 therefore cannot be registered for a SHRINCS key.

## Reference implementation and test vectors

The [Python reference](bip-XXXX/epoch.py) implements the codec, the byte rules and the commitment for a descriptor pair, and pure transitions. It does not parse descriptors and does not implement a signing device. A caller independently authenticates the registration and chain view, resolves every input and actual key, validates the payment, and serializes access. `Binding` represents the resulting protected state for one key. It is never an export field. The example uses an absent upper height in mode 0 and can initialize U to zero at trusted creation in mode 1.

Call `debit` with all locally classified inputs. For each key with fresh work, pass `reserve` the verified height and the distinct operation numbers from the approved plan. Persist the returned successor and binding before signing. `recover` requires the surviving binding. It raises `Exhausted`, a subclass of `ValueError`, when the cut lands on N. The caller must then persist retirement of stateful use. A retired binding refuses `reserve` and `recover`. The example does not model a stateless operation. The example supplies no validation service, persistent storage or authentication mechanism.

A second example, [signer.py](bip-XXXX/signer.py), keeps the per-key state in memory to show authority across a restart and a seed restore. Each setup draws a label and refuses one it was given as the label of an earlier signer-selected branch. Keys under the signer's own label start at zero. Keys enrolled from an earlier signer-selected branch are retired from their enrollment: `reserve` and `cut` refuse them, and `check_stateless` still accepts a request for them. A repeated enrollment changes nothing, and a second origin for one actual key retires it. `check_stateless` checks a request for a signature that uses no index. It makes no signature. The example draws a label at every setup, the first included. It issues no address, so the rule on storing the label is not modelled. It supplies no persistence, no exclusion between devices and no derivation, and it leaves pools, the order of epoch numbers and the owner's approval to its caller. It cannot detect the repeat of a label it was never given.

For a quick interoperability check, the first record in vectors.json (regtest, epoch 7, debit limit 250,000, depth 6, recovery mode 1, with the two descriptors given there) has identifier `5b9e5ddb639dc831511997f677961a57a1c55965f2d7eda1773b58dec744b0ba`. Its check bytes `5b9e5ddb` are the first four bytes of that identifier and detect only accidental corruption. It encodes the schedule in the worked example and uses mode 1 because the example shows a mode 1 cut.

The [vectors](bip-XXXX/vectors.json) include independent regtest records, malformed encodings, descriptor pairs and ceiling boundaries. Every invalid record except the two length cases is exactly 112 bytes, differs from the first valid record in one field, and carries recomputed check bytes unless the check is the field under test. Each names the single rule it violates. The conventional descriptors exercise the byte format only. They provide no stateful cryptography. Never send funds to these example keys. Numeric fields named `last` and expected ceilings are decimal strings in JSON for exact representation. Each ceiling vector is `[zero-based record index, height, result]`. Each entry of `invalid` has the record in `wire`, the violated `rule` and a free-text `reason`. Each entry of `descriptor_pairs` has a `comment`, `receive` (or `receive_repeat`, a string and the number of times it is repeated, between the optional `receive_prefix` and `receive_suffix`), `change`, the `rule` it violates, the decision of the byte rules in `codec` and, where given, the expected `policy`.

The [tests](bip-XXXX/test_epoch.py) include single-rule rejections, descriptor rules, changed records, missing or retired bindings, mixed inputs, a stale cursor restore, duplicate sessions, interruptions, saturation and fork changes. For the signer example they include two restores of one seed, a known and an unseen repeated label, an alias between two origins of one key, a lost reply, overlapping requests, enrollment after exhaustion, the stateless request and a cut on the same signer. The [Lean model](bip-XXXX/Epoch.lean) proves monotonicity, strict index ordering and the necessary wait after a cut: no commit is possible at or below the height of the cut. A batch is modeled as consecutive single-index commits. `checkedCutSafe` shows that a successful check preserves the enrolled history and skips every earlier reservation. `distinctKeys`, `firstReservations` and `safeTogether` relate two histories: with different actual keys no pair of key and index repeats, two fresh histories both take index zero whatever their heights, and two histories are safe together exactly when their keys differ or they share no index. With more histories the same test applies to every pair. The model assumes a unique schedule per authenticated identifier, one serialized history per key that starts unused, and a protected bound that never decreases, covers that history and is advanced no later than each commit. Whether two signers hold different keys is outside the model. The model does not establish any of these facts for a device.

## References

* [BIP 65](https://bips.dev/65/), [BIP 68](https://bips.dev/68/), [BIP 112](https://bips.dev/112/) and [BIP 113](https://bips.dev/113/) define the relevant lock semantics.
* [BIP 174](https://bips.dev/174/) describes the roles that handle a partially signed Bitcoin transaction. [BIP 382](https://bips.dev/382/) defines the sample descriptor type.
* The [Bitcoin developer guide](https://developer.bitcoin.org/devguide/operating_modes.html#simplified-payment-verification-spv) describes the limits of header and inclusion evidence. [Bitcoin Core's finality check](https://github.com/bitcoin/bitcoin/blob/v30.0/src/validation.cpp#L148-L168) shows the candidate height and median-time calculation, and [its lock functions](https://github.com/bitcoin/bitcoin/blob/v30.0/src/consensus/tx_verify.cpp#L17-L110) the absolute and relative lock rules.
* [RFC 8554, section 9.2](https://www.rfc-editor.org/rfc/rfc8554.html#section-9.2) discusses reliable storage for a related stateful signature scheme.
* McGrew, Kampanakis, Fluhrer, Gazdag, Butin and Buchmann, [State Management for Hash-Based Signatures](https://eprint.iacr.org/2016/357) (section 5, a state reservation strategy), and the IETF draft [Hash-based Signatures: State and Backup Management](https://www.ietf.org/archive/id/draft-ietf-pquip-hbs-state-04.txt) (section 5.8, time-based state management, and section 5.9, interval-based approaches) describe the reservation of state ahead of use.
* Bitcoin Core v30.0 defines the [block header fields](https://github.com/bitcoin/bitcoin/blob/v30.0/src/primitives/block.h#L21-L38), [target limit](https://github.com/bitcoin/bitcoin/blob/v30.0/src/pow.cpp#L56-L85), [header timestamp checks](https://github.com/bitcoin/bitcoin/blob/v30.0/src/validation.cpp#L4191-L4210) and [signet configuration](https://github.com/bitcoin/bitcoin/blob/v30.0/src/kernel/chainparams.cpp#L442-L487).
* [BIP 54](https://bips.dev/54/) describes how timestamps can lower difficulty and proposes the two timestamp rules used under Chain evidence.
* [BIP 340](https://bips.dev/340/) defines the tagged hash. [BIP 388](https://bips.dev/388/) and [BIP 389](https://bips.dev/389/) define the receive and change pair of a wallet policy. [BIP 325](https://bips.dev/325/) defines the shared signet genesis block. [BIP 341](https://bips.dev/341/) defines a signature hash that commits to all input amounts.

## Copyright

This proposal and its accompanying examples are licensed under the [BSD 2-Clause License](LICENSE).
