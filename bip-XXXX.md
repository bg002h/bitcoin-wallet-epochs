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

The record contains no live signing counter. A block-height schedule can limit how many indices an intact signer may use. Under additional assumptions, that limit also bounds how far a signer must advance after losing its local cursor. Loss of the signing device always requires a new seed under this proposal.

This is a wallet interoperability proposal. It changes no consensus rule, adds no signature algorithm and requires no on-chain metadata.

## Motivation

A wallet signs a payment, loses power before returning the partially signed transaction, and reopens from yesterday's backup. The blockchain looks exactly as it would if the user had never signed. For a scheme with one-time signing keys, the two histories require different treatment.

A second problem arises when a wallet has several pools of funds. Everyday spending, scheduled savings and long-term inheritance can have very different demands for signatures. A single transaction may need multiple signatures. Replacements and abandoned attempts consume capacity even when no bitcoin moves.

Wallets should be able to exchange the rules for these pools, recognize an incompatible restore, and explain what remains spendable. Reviewers comparing post-quantum proposals also need to know how each proposal behaves when the state normally used for smaller signatures disappears.

## Specification

The words MUST, MUST NOT, SHOULD and MAY have their meanings in [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119) and [RFC 8174](https://www.rfc-editor.org/rfc/rfc8174) when written in capitals.

### Scope and units

An **epoch** is one registered receive/change policy and its signing rules. A wallet can have several independent pools, each with its own sequence of epochs. An epoch number is local to its pool. Changing it gives no authority over previous outputs.

A **slot** is one index in the one-time signing space of one actual secret key. A key used in several inputs, descriptors, devices, processes or networks still has only one such space. A signer MUST reject conflicting registrations or aliases that could allocate independently from the same space. If the scheme cannot establish the required key identity, the signer MUST decline stateful use.

The **cursor** is the smallest index still eligible for reservation. Indices below it can never be allocated again. The value one past the last index means exhausted.

### Interchange format

An export consists of the record and the exact public receive and change descriptors, in that order. The three items may travel separately. Each descriptor MUST be a supported [BIP 380](https://bips.dev/380/) output descriptor including its valid eight-character checksum. Version 1 accepts printable non-space ASCII bytes `0x21` through `0x7e`, with no annotations or private keys. Each string is 1 through 65,535 bytes. Receive and change MUST differ. Signers MUST validate descriptor semantics and ensure unambiguous change classification before authorizing the policy.

The ordered pair must be supplied at registration. A device may retrieve either descriptor from an authenticated local copy. Use the exact exported bytes. Do not trim, sort, normalize derivation paths or change checksum spelling. Equivalent scripts can have different registration identifiers.

All integers are unsigned, big-endian. Offsets start at zero. Concatenation is denoted by `||`. For an ASCII tag `t` define

```
T(t, x)  = SHA256(SHA256(t) || SHA256(t) || x)
frame(x) = uint16(len(x)) || x
policy   = T("WalletEpoch/Descriptors", frame(receive) || frame(change))
```

| Offset | Bytes | Field | Meaning |
|---:|---:|---|---|
| 0 | 4 | magic | Hex `57534501`, ASCII WSE followed by version byte 1 |
| 4 | 32 | genesis | Genesis block hash in the byte order of the displayed block hash, leftmost byte first |
| 36 | 32 | policy | Descriptor commitment above |
| 68 | 4 | epoch | Local epoch number |
| 72 | 4 | start | First eligible tip height |
| 76 | 4 | period | Blocks per credit interval |
| 80 | 4 | initial | Number of slots available at start |
| 84 | 4 | rate | Additional slots per complete interval |
| 88 | 8 | last | Largest permitted index, inclusive |
| 96 | 8 | max_debit | Per-transaction debit cap in satoshis, zero for no cap |
| 104 | 2 | depth | Minimum confirmations for reporting migration |
| 106 | 1 | recovery | 0 for conservative recovery, 1 for bounded recovery |
| 107 | 1 | reserved | Zero |
| 108 | 4 | check | First four bytes of the record identifier |

The identifier is `T("WalletEpoch/Record", record[0:108])` using a half-open byte range. Byte strings are shown in lowercase hexadecimal in the vectors. The binary record is the interchange object. No string prefix or PSBT field is allocated.

A decoder MUST reject any other length, magic, version, reserved value or recovery mode, a bad check, a zero period or depth, and a debit limit above 2,100,000,000,000,000 satoshis. Let `N = last + 1`. Both initial and rate MUST be in `[1, N]`. Implementations MUST represent exhaustion even when N is 2^64. Arithmetic MUST be exact or checked and saturating at N. An unsupported range MUST be rejected.

### Registration

For signing, the device MUST independently check the network, both descriptors, the policy commitment and the full record identifier against the authenticated registration. At enrollment the owner MUST verify the spending paths, change policy, amounts, schedule and recovery mode through a trusted channel. The device MUST protect the resulting binding against rollback and substitution. A bare checksum or identifier supplied by the same untrusted host does not authenticate a policy. Unrecognized metadata MUST NOT enable a fallback to unregistered signing.

A signer MUST enforce the actual scheme's limits, including `N` no larger than the supported one-time space of each covered key. The signature scheme and key parameters come from the supported descriptor and signer implementation. Where no such binding exists, implementations MAY exchange the record for analysis or watch-only use. They MUST NOT infer the availability of a stateful signing algorithm from this record.

A successor within one pool MUST use a greater epoch number without wrapping and a separately authorized registration. Existing keys retain all prior consumption and restrictions. New stateful signing spaces SHOULD use independent keys. A restored or imported record MUST NOT be taken as evidence of a never-used key. Only trusted creation of a genuinely fresh key permits initializing its cursor to zero.

### Block-height allowance

For a validated tip height H, the exclusive ceiling C(H) for each key is

```
if H < start:
    C(H) = 0
else:
    periods = floor((H - start) / period)
    C(H) = min(N, initial + rate * periods)
```

Credit accumulates without a write at each block. The signer's next index advances only by irreversible reservation or the recovery operation below. Unused credit permits bursts. The ceiling limits total allocations since the origin. It does not enforce a rolling spending rate or a minimum delay between two signatures.

Reserving k consecutive slots (k > 0) at cursor n requires `n + k <= C(H)`. It consumes exactly `[n, n+k)`. If a reorganization reduces the ceiling below the current cursor, the signer MUST keep the cursor and suspend further stateful reservations until credit is available. It MUST NOT reinterpret the new chain as evidence that an old signature disappeared.

### Signing and interruption

1. Validate the registration, transaction and signing mode. Group required signatures by actual key. Reject an incomplete view of the inputs, outputs or spending paths.
2. Serialize the full signing operation for each key across all callers. Check the current cursor and available credit inside that exclusion boundary. A batch can reserve multiple slots for one key.
3. Before any one-time secret is used, durably and irreversibly commit the successor cursor, or exhaustion, and any protected recovery bound required below. If the commit result is ambiguous, release no signature. Re-establish trusted state before further stateful use.
4. Use each reserved index at most once. On interruption discard all unreturned reservations, including unused ones. A subsequent operation starts at the committed successor. Never resume a snapshot of an in-progress signing session.
5. A fresh signing invocation, including a retry or a replacement, needs a fresh slot. Re-transmitting previously produced signature bytes unchanged needs none. Mempool rejection, failure to finalize a [PSBT](https://bips.dev/174/) and a dropped transaction refund nothing.

The signing mechanism MUST ensure that no restored process, stale lock holder or competing device can continue consuming the old session. A host file lock alone makes no claim about a second machine or a rolled-back image.

### Transaction policy

Ordinary payments MUST be checked for eligibility for the next block at the signer's accepted tip, assuming completion with the intended signatures. Check input availability and amounts, absolute and relative locks, the selected script paths, output scripts, signature commitments and fees. Height-based finality uses the candidate block height. Time-based finality uses the consensus time reference. A nonzero locktime alone does not imply a future payment.

A signer MAY support a separately authorized deferred-payment operation. The user MUST see which conditions are deferred and approve that exception for the specific transaction. It MUST NOT waive registration, debit limits, signature accounting or key exclusivity. The policy cannot tell when a user will broadcast a transaction that is already eligible.

For ordinary and deferred payments, version 1 requires all inputs to belong to the registered epoch and signatures to commit to all inputs and outputs. Compute

```
debit = sum(input amounts) - sum(outputs independently verified as change)
```

Only change derived from the registered change policy qualifies. A recipient label is insufficient. Debit includes the fee. A positive max_debit MUST bound this value. A self-payment to a receive address counts as a debit. Mixed-policy transactions are outside this payment profile. A migration to another policy is an external debit. Where an independent recovery path is needed to move a larger balance, it must have been provided for in the original spending policy. Registering a new epoch cannot bypass a limit on the old signer.

### Chain evidence

The signer MUST use a current view from a trusted validating node or equivalent local validation for the ordinary-payment checks. A hardware device relying on a node SHOULD authenticate a response bound to a fresh challenge, the complete signing request, the network, the tip hash and the relevant input state. A challenge prevents replay of an old response. It cannot make a stale node current. If the signer cannot establish its required view it MUST refuse ordinary signing.

A device MAY additionally verify linked block headers from a trusted checkpoint with the necessary difficulty and time context. It MUST verify the required targets and proof of work and compare accumulated work when selecting between branches. A height supplied by a PSBT alone is insufficient.

A verified chain prefix can establish that a minimum height was reached on that branch. A transaction inclusion proof can demonstrate that a specific sweep appears under a header. Neither establishes that the supplied tip is the latest, that all blocks are valid or that an input remains unspent. After finalization a wallet MAY test local mempool acceptance without broadcasting. Fees, policy and conflicting spends can change after any check.

### Recovery

Exporters SHOULD select mode 0 by default. The mode byte is always present. Both modes distinguish four events.

| Event | Required action |
|---|---|
| Restart with intact, trusted state and exclusive control | Discard interrupted work and continue at the committed cursor. |
| Lost or untrusted cursor, device still controlled | Mode 0 disables stateful use of the affected key. Mode 1 permits the procedure below only if all conditions hold. |
| Exhaustion | Retire stateful use of that key. Never wrap, decrease or reset the cursor. |
| Lost or potentially copied signing device | Require a new independent seed and migration. Neither mode authorizes restoration of the old stateful signing space. |

When stateful use is disabled, a wallet MAY use an independently safe stateless operation permitted by the signature scheme, or a separate authorized recovery path. Otherwise it MUST decline signing. A wallet SHOULD demonstrate the availability and fee requirements of its recovery path before accepting deposits. No independent recovery path is created by this record.

#### Mode 1, bounded recovery

This mode is experimental. A signer MUST reject activation unless the underlying scheme explicitly permits skipping unused indices and this recovery method. Mode 0 remains available for schemes with stricter requirements.

A device that still has exclusive control but has lost its cursor may recover only if it can establish all of the following.

* Every prior allocation under the key used the same authenticated schedule. No use outside that schedule was possible.
* Every earlier signing session has been terminated irreversibly. At most one replacement session can start.
* An independently protected upper bound U covers **every height ever admitted** for reservations and earlier recovery cuts, including heights on abandoned branches. Neither a static backup nor today's height suffices.

For example, a non-clonable signing controller can record a protected maximum admitted height before issuing any slots for a new credit interval. It can store the upper end of the admitted interval in advance, truncated to the height range. That bound must survive loss of the cursor. If both stores can be rolled back together, this construction is insufficient.

The signer MUST durably set the cursor to C(U), preserving or advancing the protected bound to U, before opening the new session. An implementation MUST refuse this operation if any trusted evidence contradicts the proposed bound. When C(U) equals N the key is exhausted. Otherwise a subsequent stateful signature requires a height H for which C(H) exceeds C(U). The recovery procedure discards unused credit.

**Why the cut works.** Every old index i was admitted at some h with `i < C(h)`. Since `h <= U` and C is monotone, `i < C(U)`. Every new index is at least C(U). This argument requires the stated upper bound and serialized ownership. Two copies given the same U can both select C(U). Advancing the clock faster cannot resolve that conflict.

#### Loss and migration

A wallet MUST treat the lost device's signing material and synchronized copies as exposed. It MUST provision a fresh independent seed for the replacement, verify its backup, and exclude exposed keys and their descendants from all successor paths, including delayed and change paths. Other independently held co-signers may remain. The wallet MUST verify an owner-controlled spending path on the destination. An epoch change derived solely from an exposed ancestor is insufficient.

The wallet MUST stop issuing old addresses and track affected receive and change outputs. It MUST report migration per outpoint. A migrated outpoint requires a reviewed transaction consuming that exact outpoint, verified successor destinations for the funds being moved, accounted fees, and at least the greater of the source and destination depth settings in the accepted chain. An unexplained spend is a separate condition. Broadcast alone is pending.

The wallet MUST reopen affected status after a reorganization that invalidates those conditions and flag later deposits to retired addresses. It MUST scope any completion statement to its verified inventory. Until the sweep succeeds a competing spend may win. If no usable path remains, the wallet MUST report that fact.

The guarantee is limited to spending the migrated funds on the accepted chain. A lost device can continue creating signatures with its old keys. A successful migration does not remotely erase it.

## Worked example

A savings pool starts at height 900,000 with four credits, adds one every 144 blocks and permits 65,536 indices per key. The heights below count blocks. Their calendar dates are uncertain.

| Tip height | Ceiling | Event for one key |
|---:|---:|---|
| 900,000 | 4 | Indices 0 through 3 are eligible. |
| 904,320 | 34 | At cursor 31, reserve 31 and 32 for two inputs. Persist 33. |
| 904,320 | 34 | Power fails before the PSBT returns. Only 33 remains available now. |
| 904,320 | 34 | A new signing attempt consumes 33. Persist 34. |
| 904,319 | 33 | A reorganization reduces credit. Keep cursor 34 and protected height at least 904,320. |
| 904,463 | 34 | No further credit yet. |
| 904,464 | 35 | Index 34 becomes eligible. |

If the cursor alone was lost after the fourth row, an eligible mode 1 signer with protected U = 904,320 would also restart at 34. Using the reorganized tip 904,319 instead would repeat index 33. Losing the device requires a new seed in either mode.

With 500,000 satoshis of inputs, 250,000 of verified change, a payment of 249,000 and a fee of 1,000, debit is 250,000. A cap of 250,000 permits that payment. Increasing the fee by one satoshi at the expense of change exceeds the cap.

## Rationale and alternatives

**Why a separate record?** [BIP 388](https://bips.dev/388/) addresses wallet policy registration. [Draft BIP 393](https://github.com/bitcoin/bips/blob/master/bip-0393.mediawiki) describes recovery annotations whose unknown keys readers must ignore. Silently ignoring a signing restriction would be unsafe. A separate identifier lets the signing device make support mandatory for an enrolled policy. A conventional descriptor still describes the outputs.

**Why count slots?** A transaction cap limits individual debits. Timelocks govern the earliest time a spending path can be used. Neither counts signatures made offline. Even a wallet spending once a year can exceed an annual average in one afternoon. The schedule makes the bound enforceable by a cooperating signer.

**Why retain a protected bound?** An operator can keep the exact counter, reserve blocks of slots in advance, or preserve a coarser upper bound and discard the remainder after a crash. Mode 1 addresses the third case. The trade is lost capacity and possibly a wait for the next interval. The scheme's own state rules take precedence.

**Why exclude a mnemonic counter?** A 256-slot key has 257 cursor positions including exhaustion, which fit in nine bits. Even a perfectly authenticated short phrase can be old. A printed identifier can help find the correct policy. It cannot authorize the next slot.

**Why separate migration from renewal?** A scheduled change in heir eligibility can leave a signing ancestor unchanged. Recovery after device loss must remove the old authority. The on-chain cost of moving funds and the space required for the recovery witness belong in any cost comparison.

## Security and privacy considerations

* An implementation must account for cloned sessions, rollback of host files, ambiguous storage failures, loss of power after allocation, and signing from multiple devices. The wire format provides no durable storage or mutual exclusion.
* Only devices enforcing the policy are constrained by it. Another holder of the seed may ignore device policy. The debit cap is per transaction, with no aggregate value or velocity guarantee. A time lock does not expire another spending path.
* The record, descriptors and identifiers can correlate addresses, reveal holdings and disclose recovery plans. Exchange them privately. Do not publish them on chain. Four checksum bytes detect accidental corruption. They do not prevent an attacker from replacing the record.
* Manufactured headers have an expected cost in work. An authentic but incomplete prefix can be supplied at negligible cost. A fixed fiat threshold cannot replace validation or freshness checks.
* Choosing a short credit interval can exhaust the usefulness of mode 1 recovery long before the signer consumes its capacity. A saturated ceiling does not by itself exhaust an intact cursor.
* A safe stateless path can be larger or more expensive. A wallet that cannot demonstrate a usable fallback should make that risk clear at setup.

## Backward compatibility

No change to existing outputs, consensus, peer messages or PSBT encodings is required. Legacy descriptor software can watch supported scripts but cannot enforce these rules. A signer already bound to a record MUST NOT permit omission of the record to bypass its registration. Unsupported records may be retained for watch-only recovery with a warning. They MUST NOT authorize signing.

This draft assigns no descriptor for a post-quantum key. It does not imply support for any candidate scheme. In particular, the [SHRINCS 0.2.0 state rules](https://github.com/SHRINCS/bips/blob/7bfbd444c4dd8b3899413509b4c0fec5a5c3a1de/bip-XXXX.md#on-managing-state) prohibit restoring counters and require stateless use when correct state is unavailable. This draft grants no exception. A scheme without compatible recovery semantics cannot activate mode 1.

## Reference implementation and test vectors

The [Python reference](bip-XXXX/epoch.py) implements binary encoding, binding of already validated descriptors, ceilings, debit calculations and pure reservation and recovery transitions. It does not implement a signing device. Callers must establish exclusive ownership and the upper bound independently.

For a quick interoperability check, the first record has identifier `5b9e5ddb639dc831511997f677961a57a1c55965f2d7eda1773b58dec744b0ba` and ends in the four bytes `5b9e5ddb`. It encodes the schedule in the worked example.

The [vectors](bip-XXXX/vectors.json) include independent regtest records, malformed encodings and ceiling boundaries. The two conventional public-key descriptors exercise the byte format only. They provide no stateful cryptography. Never send funds to these example keys. Numeric fields named `last` and expected ceilings are decimal strings in JSON for exact representation. Each ceiling vector is `[zero-based record index, height, result]`.

The [tests](bip-XXXX/test_epoch.py) include stale restores, duplicate sessions, transient interruptions, saturation and fork changes. A [Lean model](bip-XXXX/Epoch.lean) proves monotonicity, strict ordering of committed indices in a serialized history, and the necessary wait after a recovery cut. A batch is modeled as consecutive single-index commits. The proof assumes one history per actual key and a nondecreasing protected upper bound. It does not establish that a particular device enforces these assumptions.

## References

* [BIP 65](https://bips.dev/65/), [BIP 68](https://bips.dev/68/), [BIP 112](https://bips.dev/112/) and [BIP 113](https://bips.dev/113/) define the relevant lock semantics.
* [BIP 174](https://bips.dev/174/) describes the stages of a partially signed Bitcoin transaction. [BIP 382](https://bips.dev/382/) defines the sample descriptor type.
* The [Bitcoin developer guide](https://developer.bitcoin.org/devguide/operating_modes.html#simplified-payment-verification-spv) describes the limits of header and inclusion evidence. [Bitcoin Core's finality check](https://github.com/bitcoin/bitcoin/blob/v30.0/src/validation.cpp#L139-L156) shows the candidate height and median-time calculation.
* [RFC 8554, section 9.2](https://www.rfc-editor.org/rfc/rfc8554.html#section-9.2) discusses reliable storage for a related stateful signature scheme.

## Copyright

This proposal and its accompanying examples are licensed under the [BSD 2-Clause License](LICENSE).
