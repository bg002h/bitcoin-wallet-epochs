```
  BIP: ?
  Layer: Applications
  Title: Calendar-slotted stateful signing and role-encoded seed phrases for SHRINCS
  Authors: bg002h <3718063+bg002h@users.noreply.github.com>
  Status: Draft
  Type: Specification
  Assigned: ?
  License: BSD-2-Clause
  Requires: 39
```

> **Review copy, version 20.** Prepared by Astra 6.3 daybreak blue on 2026-12-16 from v19 (coordinator `f60fa67e6`), following v18 (coordinator `ba25a725c`), based on v17 (coordinator `2bdf247b7`), following local v16 and v15 (coordinator `37f62f394`), following v14 (`dfb2a3c65`), v13 (`0cff28459`), v12 (`436b455a9`), v11 (`8e3889721`), v10 (`a87ac00a5`), v9 (`c61118132`), v8 (`9819f2d8f`), v7 (`df516625b`) and v6 (`426d3415b`). V denotes lines of [Wallet Epochs at 8d374dfa](https://github.com/bg002h/bitcoin-wallet-epochs/blob/8d374dfab7edd4fb6ce5ad8fb0750325e65b14bb/bip-XXXX.md). D in the historical review record denotes version 5 at `f2a0814a0`. Open items are marked as strawmen.
## Design overview
**Spending conditions.** The [SHRINCS draft (BIP 363)](https://github.com/SHRINCS/bips/blob/8a7141a37562aecf460ffef9d3bd8fdcc7371a3b/bip-0363.md#on-managing-state) offers two ways to sign.
1. **Stateful.** The counter (cursor) position is intact, and signing proceeds normally with small signatures.
2. **Stateless.** If the counter is lost or uncertain, the signer falls back to stateless signatures, roughly 6 to 10 times the size of a stateful signature (5,777 B versus about 580–900 B). The owner can authorize a stateless spend to move funds to a fresh key, where small signatures work again.
3. **Proposed: pseudo-stateful.** We propose a third condition between the two. After losing its counter, a signer abandons every slot that might already have been used, then signs statefully again with slots that Bitcoin's block height "unlocks" over time: the signing device itself validates block headers and their proof of work before releasing a period's slots ("Bitcoin is the clock"). The owner may have to wait for the next "unlock", or for enough "unlocks" to cover a transaction, and keeps small signatures without a new seed. Stateless signing remains the fallback when the number of devices that used the seed is unknown.

**Bitcoin is the clock.** The signing device itself releases each period's slots. It does so only after validating a chain of block headers, from a trusted checkpoint up to the period's starting height, with the expected proof of work. The host wallet cannot unlock slots; it can only supply headers for the device to check. The device durably records the highest height it has validated, and that record only moves forward. Each period unlocks a fixed number of slots (for example, one a day per device on the daily profile). Unused slots accumulate. This builds on the [BLT scheme](#prior-art-on-time-bound-keys), which uses a time-stamping service to bind each key to a specific time slot. Here the signer checks Bitcoin block headers to decide when a slot opens. Each slot permits one signature, and unused slots carry forward.

**Recovery by cutoff.** After losing its counter position, a device sets a safe cutoff above every slot that might have been used, abandons everything below it, and signs only from slots unlocked later. The cutoff comes from the highest block height the owner's wallets saved before each signing request, or, if those records are lost, from the owner's own node plus a one-day margin. Before trusting the node, the device asks the owner for the current date, hour and time zone, and refuses a chain whose latest block time disagrees by more than a few hours. This is a sanity check against a stale or fake chain, not a proof that the chain is current.

**Usage profiles.** A dictionary of profiles (saver, spender, merchant, service) sets the slots unlocked per period, each key's calendar horizon and the number of devices. Every wallet can derive every profile: the profile is identified solely by the key derivation path (for example, the account number). Which profiles are "enabled" is recorded separately, in the wallet descriptor or policy backup, and is fixed at wallet creation.

**Disjoint slots for multiple signing devices.** Slots are reserved for N distinct signing devices, so devices with different numbers have separate slots. Several devices, such as multiple hardware wallets filling the same role in a descriptor, can then serve as backups for one another.

**Storing critical data in the seed phrase.** At creation, choose one of two kinds of 24-word seed phrase for the wallet. The choice is fixed.
- **Ordinary (BIP 39).** All 256 data bits are random. The remaining 8 bits are a checksum. The phrase records no role or birthday, so a wallet restored from it can sign only statelessly.
- **Role-encoded (proposed).** The phrase encodes whether it is a stateless-only backup (role 0) or device n (roles 1 to 15, subject to the registered limits) for pseudo-stateful recovery. It also records the approximate mainnet wallet birthday, or marks it unknown. Word 1 differs between roles and word 24 may differ. The owner can still select the wrong valid phrase.

In both cases, the authenticated policy supplies each profile's device count. Two restores of the same device phrase can still reuse a slot. If it is uncertain that a device number is in use only once, only separately authorized stateless signing remains.

**Two disjoint signature slot pools.** Signature slots are split into disjoint counter and calendar pools. A counter slot is used in order while the counter is intact, and is lost for good if the counter is lost. A calendar slot belongs to one period of block height and one device, and can be used only once Bitcoin has reached that period ("Bitcoin is the clock"). Counter slots are used cheapest first. Every calendar signature for a given key has the same size. Slots in both pools are marked used before signing, so a crash can waste a slot but never reopen one.
### Proposed spending profiles

We propose these four spending profiles because spending habits differ widely, and more slots per key make signatures larger. A saver who spends a few times a year should not pay for the capacity a payment service needs. A wallet can enable any or all of them. Each figure is for one key, using the device count shown.

| Profile | Devices | New slots per device | Key lifetime | Calendar slots per device | Counter slots per device | Signature size |
|---|---:|---|---|---:|---:|---:|
| Saver | 2 | 1 per 28 days | 2.5 yr | 32 | 10 | 644 B |
| Spender | 4 | 1 per day | 11.2 yr | 4,096 | 17 | 773 B |
| Merchant | 4 | 2 per hour | 3.7 yr | 65,536 | 21 | 838 B |
| Service | 4 | 64 per hour | 1.9 yr | 1,048,576 | 25 | 902 B |
| Stateless | — | any time | — | — | — | 5,777 B |

- Key lifetime is how long a key keeps unlocking new slots. The wallet moves new addresses to a fresh key partway through (about every 1.2 years for the saver), so keys overlap and funds never have to move.
- Counter signatures cost less or the same: from 580 B up to the profile's calendar size.
- More devices cost more: each doubling adds about 16 B per signature. Up to 15 devices are possible.
- Generating a key takes about 1 second (saver), 21 seconds (spender), 5 minutes (merchant) or 1.4 hours (service) on a typical hardware-wallet chip.
### Role-encoded seed phrase (24 words, 264 bits)
```
 bit 0    4               20                            256   264
     +----+---------------+------------------------------+-----+
     |role|   birthday    |      random (236 bits)       |check|
     | 4  |    16 bits    |                              |  8  |
     +----+---------------+------------------------------+-----+
       +-- 0 = stateless-only backup     1..15 = device n
```
- Select the role-encoded format explicitly. There is no version field. A random ordinary phrase has role bits 0000 with probability 1 in 16. All roles share the same birthday and random bits.
- The wallet verifies the presented checksum, retains the role for authorization, clears the role to 0 and recomputes the checksum before deriving the seed. With the same passphrase, every copy recovers the same keys. An ordinary BIP 39 importer derives the intended seed directly only from the role-0 phrase. Spending also requires the wallet policy and a compatible signer.

## Summary

**Prerequisite.** The [BIP 363 draft](#requirements-on-the-signature-scheme) requires a counter that never decreases. After losing its counter, a signer can use only stateless signatures. This design needs the signature scheme to let devices choose individual leaves, sign from separate sets of slots and resume stateful signing after a safe cutoff.

- Each eligible device number has two pools of slots in a key. A device that has kept its record since its number was first used spends from its **counter pool** at once, in order, cheapest first, from 580 bytes at D = 2 or 596 bytes at D = 4, with 10 to 25 such slots per key. It loses that pool for good if it ever loses state. The **calendar pool** serves eligible devices with an assigned number under the rules below.
- In the calendar pool a slot is (period, device number, position). A period is P blocks long and gives each eligible device number k slots per key.
- A device uses a calendar slot only once it has seen a valid block header that starts the slot's period, and records the slot as used before it signs. Unused slots stay banked for later.
- Each stateful device has its own number. In the role-encoded format the first word carries a role. Role 0 is the stateless backup. A role from 1 through the largest enabled D names one device. A role above a profile’s D has no slots in that profile. Using one role twice can repeat a slot.
- Each wallet saves the height it puts in every request to a signer with an assigned device number (its wallet ratchet), and the signer never uses a slot of a period that starts above it.
- After record loss the device forfeits the counter pool and every period through a frozen cut. With confirmed wallet history and a passing chain check, a later period may already be open. Otherwise the node path includes a 144-block margin and requires an explicit height assumption. When neither path is available, only separately approved stateless signing remains. For both paths the owner screens the enrolled node with the local date, hour and time zone.
- At setup the owner enables one or more spending profiles, up to all four. The selection is permanent. Each account’s profile sets P, k and the horizon, from a monthly saver (one slot per key every 4,032 blocks, 644 bytes at D = 2) to a high-volume service (64 slots an hour, 902 bytes at D = 4). Stateless signatures are 5,777 bytes.

The wallet must reserve each one-time slot before signing. Reusing a slot can compromise the key. The [core rules](#core-normative) describe how to prevent reuse. The extensions are optional. We invite feedback on [the saver profile, seed entropy and the cost of finding funds](#three-choices-for-review).

## Core (normative)

### Scope and trust

- **Keys covered.** Hash-based keys whose stateful signature reveals its one-time index, with the two-pool stateful tree of "Slots" and a stateless path for the same key, where the scheme permits this state model (see "Requirements on the signature scheme").
- **Trust.** Seed holders are trusted (decision 11). The owner follows the owner rules. Forged future headers are an accepted risk (decision 4). The host is not trusted (V49) in everyday signing: a request height cannot advance the header ratchet. It can restrict the choice of slots, and a value without a corresponding durable write can invalidate later wallet recovery. The one exception is the wallet path of "State loss", which the owner opts into: it trusts the owner's wallet instances as the node path trusts the owner's node (decision 33).
- **The node (decisions 31 and 37).** Screen the enrolled node with steps 1 to 4 before relying on its tip for recovery, a birth threshold, or the wallet path’s chain check. The owner supplies the local date, hour and time zone independently. An owner's date alone never establishes a recovery bound. For everyday slot unlocks the signer validates headers itself. For transaction validity it still needs the current view required by V197–199, including unspentness, through local validation or an authenticated, trusted validating node.
- **Not covered.** Off-chain protocols that sign many updates with one key; output types (a post-quantum key in a taproot leaf is safe only if key-path spending is disabled by a separate consensus change).

### Definitions

- **Period.** P consecutive blocks. Block height H is in period `p(H) = floor(H / P)`, counting from genesis.
- **Horizon and key epoch.** A key has slots for W periods. Key epoch e begins at period `e·L`, with `L = floor(W / 2)`, and its keys cover periods `e·L` to `e·L + W − 1`.
- **Device counts.** Choose `D_i` from 1 to 15 for each enabled profile i at creation. Disabled entries are zero. All accounts, networks and epochs of that profile share its immutable count. Write `Dmax = max(D_0, D_1, D_2, D_3)`. For a particular key, D always means `D_(account mod 4)`. Never substitute Dmax into derivation, the tree or slot arithmetic.
- **Device role and index.** The owner sees numbers 1 through Dmax. For stateful use in a profile, use `d = role − 1` only after validating `1 ≤ role ≤ D`. This internal zero-based index satisfies `0 ≤ d < D`. When a valid role exceeds this profile’s D, it has no slots here. Never reduce a role modulo D or substitute another role. Only separately authorized stateless signing remains here. Role 0 has no index. A scan maps an index back to device number `d + 1`.
- **Slots per period k.** Each period gives each eligible device number k slots of each key, at positions `0 ≤ j < k`.
- **Account and profile.** A 32-bit account number. Its profile is `account mod 4`, and `floor(account / 4)` numbers the series of that profile (called pools before decision 18).
- **Ratchet R.** For one device and one network, the greatest height reached by a header chain that the device validated from its trusted checkpoint.
- **Recovery bound.** A rollback-protected height for one seed, network and device number. It covers that number’s history if initialized from authenticated empty state, a birth threshold or a successful recovery covering all predecessors, and maintained continuously since. It covers every inherited cut and validated start. It can exceed the active cut without moving that cut.
- **Wallet ratchet Hwallet.** The greatest durable request height in one wallet instance for a seed, network and device number. It never decreases. During recovery Hwallet denotes the maximum of the collected copies for that identity at the snapshot. Q is the height in one signing request. W is always the profile horizon.
- **Slot.** One leaf of one key's tree: one one-time key.
- **Calendar pool.** The right half of each key's tree: the slots of "Slots" given by period, device number and position. The calendar rules (header unlock, banking, cuts, recovery) apply to it alone.
- **Counter pool.** The left half: C counter slots per device number (h, b and C as in "Slots"), used in order without the calendar ("Counter pool"). No slot is in both pools.
- **Counter.** For one device, network and key: the next counter slot it may use, from 0 to C. It never decreases.
- **Open slot.** For one device: a calendar slot of its own number in a period p that has started (its ratchet is at least `p·P`) and that lies after its cut, if it has one. An open slot it has not used is *banked*: it stays available to that device.
- **Slot record.** For one device, network and key: which calendar slots of the device's number it has used, one bit per slot (`W·k` bits). It is complete: every slot the device used since its cut, or since the generating device's empty state, is marked.

### Enabled spending profiles

The owner MUST choose a nonempty set once at wallet creation. Record it in the authenticated wallet policy before issuing any address. Every device and registration of this wallet MUST use that same set across accounts, networks and key epochs. Adding an account under an enabled profile is allowed even if the profile was unused at setup. Adding or removing a profile requires a new wallet.

| Profile i | Enable bit | Intended use |
|---|---|---|
| 0 | `0x01` | Monthly saver |
| 1 | `0x02` | Daily spending |
| 2 | `0x04` | Merchant |
| 3 | `0x08` | High-volume service |

Let `enabled` be the bitwise OR of the chosen bits. Require `1 ≤ enabled ≤ 15` and `enabled & (1 << (account mod 4)) != 0`. With `0x03` the wallet can open accounts 0, 1, 4 and 5, but must reject 2, 3, 6 and 7. With `0x0f` all four profiles are enabled. Changing an account number cannot override this check.

The wallet and signer MUST check the original authenticated selection before registration, address issuance, change creation and either signing path. Reject a missing, conflicting or expanded selection. Never combine sets from different backups. Reject suite 2 and every unknown suite for this wallet. The policy constrains cooperating wallets and signers. A seed holder can still derive keys outside the wallet software. The enabled set does not constrain that person cryptographically.

### Profiles

The four profiles are the table of suite 1 (strawman, for Brian). Each has `W·k` a power of two, so the calendar pool is full when D is a power of two. The table uses the proposed creation defaults for D. An explicitly chosen count changes the derived keys and sizes for that profile. Monthly means two difficulty periods, independent of civil months.

| Profile | D | Period P | k | W (horizon) | Calendar slots per device `W·k` | Calendar slots per key | Counter slots per device | Depth | Calendar signature | Counter signatures | Key generation | Use |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 2 | monthly (4,032 blocks) | 1 | 32 (2.5 y) | 32 | 64 | 10 | 7 | 644 B | 580–644 B | 0.8 s | saver |
| 1 | 4 | daily (144) | 1 | 4,096 (11.2 y) | 4,096 | 16,384 | 17 | 15 | 773 B | 596–773 B | 20.9 s | everyday |
| 2 | 4 | hourly (6) | 2 | 32,768 (3.7 y) | 65,536 | 262,144 | 21 | 19 | 838 B | 596–838 B | 5.4 min | merchant |
| 3 | 4 | hourly (6) | 64 | 16,384 (1.9 y) | 1,048,576 | 4,194,304 | 25 | 23 | 902 B | 596–902 B | 1.4 h | high-volume service |

- **Depth** `h = 1 + bit_length(W·D·k − 1)`: one level for the pool bit above the calendar pool ("Slots"). A stateful signature from a slot at depth h is `531 + 16h + ceil(h/8)` bytes for the pinned BIP 363 encoding. Every calendar slot is at depth h. Counter slots range from depth `2 + b` to h. Each additional level adds 16 or 17 bytes. The counter sequence can skip levels. Years use 52,560 blocks a year.
- **Key generation** is for an ESP32-P4 from the cost model of the reference implementation: 0.69 s for the stateless root plus about 1.23 ms per leaf, over the `2^(h−1) + 2^b·C` leaves of both pools. Without stored tree nodes, a stateful signature costs about the key generation time less 0.69 s; storing the middle level of public tree nodes avoids most of it. A stateless signature takes about 4 s (1,707,229 compressions).
- **D.** Relative to D = 4, choosing D = 2 saves one level and halves the leaf count. D = 1 saves two levels and D = 8 adds one. The stateless root cost is fixed. A saver with D = 2 and only device 1 at birth can use role 2 as a spare. Provisioning both at birth leaves no saver spare even if other profiles have more numbers.
- **Stateful life of an address.** New calendar slots open for between W − L + 1 and W periods, depending on when in its key epoch it was issued. Afterwards a device whose record is intact may still use its banked slots and its counter slots; a device whose cut lies past the horizon spends it statelessly. Slots remaining after the horizon depend on intact records. A period gives capacity and cannot enforce a transaction rate.
- **Many outputs on one address.** Spending n outputs of one key together needs n unused slots. With calendar slots alone, count `ceil(n / k)` started periods from the epoch start or the first period after the cut. For n = 12 they are open from 44 weeks after the key epoch begins in profile 0, 11 days in profile 1 and 5 hours in profile 2, and at once in profile 3. This assumes no prior use or cut and sufficient header and request heights. A device with its full counter pool has C counter slots at once (10 to 25 for the counts shown). The saver still needs two calendar slots, available 4,032 blocks after the epoch begins. Profiles 1–3 can cover all 12 immediately. A restored profile 0 device waits up to 48,528 blocks (337 days) for them from tip T on the node path when `U = T + M` and at least 12 periods remain after the cut in this active key. With fewer periods left, waiting cannot supply 12 slots.
- **Profiles 2 and 3** MUST NOT be recommended until key generation, full batches, protected storage, interrupted signing and recovery are measured on the intended signer.

### Slots

A key's tree has depth `h = 1 + bit_length(W·D·k − 1)`; let `b = bit_length(D − 1)`, `r = h − 1 − b`, `t = min(3, r)` and `C = r − t + 2^t`. A leaf is named (depth, index) as in BIP 363, the index counting from the left at that depth. The root's right half is the calendar pool and its left half the counter pool.

**Calendar pool** (balanced, depth `h − 1` below the root's right child). Device d MAY use, of a key of key epoch e, only the calendar slots of its own number, at period p and position j:

```
s = ((p − e·L)·D + d)·k + j,   0 ≤ j < k,   e·L ≤ p < e·L + W
```

Calendar slot s is the leaf `(h, 2^(h−1) + s)`.
- **Inverse.** `j = s mod k`, `q = floor(s / k)`, `d = q mod D`, `p = e·L + floor(q / D)`. Distinct (p, d, j) give distinct slots.

**Counter pool** (Astra's shape, decision 23). The root's left child splits, balanced to depth b, into one part per device number. Each part keeps the first `r − t` right leaves of a BIP 363 UXMSS chain and completes the remaining left subtree with `2^t` leaves at depth h. Device d MAY use only its own counter slots n, `0 ≤ n < C`, in increasing n: slot n is the leaf `(2 + b + n, d·2^(n+1) + 1)` for `n < r − t`, and slot `r − t + j` is the leaf `(h, d·2^r + j)`, `0 ≤ j < 2^t`. A counter slot is never deeper than a calendar slot.
- **Every position is generated,** used or not (calendar positions from `W·D·k` up, and the parts of numbers from D to `2^b − 1`), so the tree is full and key generation covers `2^(h−1) + 2^b·C` leaves.
- **Leaf selection.** BIP 363's "Custom Shapes" asks for a bijection from the state counter onto every generated leaf, padding included (Astra's text): Let N = 2^b·C. Ordinals below N map by divmod(ordinal,C) to device and counter. For N ≤ ordinal < N + 2^(h−1), use calendar s = ordinal − N. Reject the rest. Convert depth to FXMSS height 255 − depth. Wallet policy separately refuses padding, ineligible and consumed slots.
- **Refusals.** The signer itself refuses a period outside the horizon, an invalid d, j or n, an overflow, any calendar slot at or above `W·D·k`, and a tree depth h above 32 (BIP 363 node indices are 32 bits wide, L361; the rightmost calendar leaf, index `2^h − 1`, sets that limit), before calling the scheme: the pinned `shrincs_sign` signs statelessly when given a counter at or above 2^h.

### Periods, headers and the ratchet

- **Current view.** For every payment the signer establishes a current view of height H as *Wallet Epochs* requires (V195–199). The view's height alone opens no slot.
- **Header unlock.** Before it uses a slot of period p, the device MUST have validated, from its trusted checkpoint, a header chain that reaches height `p·P` (the header that starts the period), and durably raised its ratchet to at least that height. The period has then started for that device, for good. Validation is V203's: every link, target, proof of work and difficulty change, the median-time rule, BIP 54's two timestamp rules, the most accumulated work, and, where the signer holds a trusted time, that time plus the future-time limit (7,200 seconds, Bitcoin Core's `MAX_FUTURE_BLOCK_TIME`). V203 requires that time before headers count as height; this design relaxes it (decision 4): without a trusted clock the ratchet rests on proof of work alone (strawman, for Brian). The owner's date is not a trusted time (decision 31): it bounds header timestamps only by the end of that day plus the future-time limit.
- **The ratchet** is kept per network, in rollback-protected storage, and never decreases.
- **Test networks.** On testnet3, testnet4, signet and regtest, headers prove no height (V203). The rules still run there and protect nothing against forged headers.

### Wallet ratchet

*Decisions 26 and 35.*
- **Write-ahead.** This rule applies to every request to a signer with a device index. A stateless-only restore has no d, never authorizes calendar use and never contributes a device history. Before sending any signing request, each wallet, including an unattended requester, MUST durably raise Hwallet to at least its validated tip height. Serialize the read, maximum and durable update across all writers to one copy, or use an atomic durable maximum. Release the request only after success. The outgoing Q is the height covered by that update. Q MUST be at least the validated tip used to build the request and no greater than the committed Hwallet. Later updates cannot lower it.
- **Signer binding.** A request height used to justify wallet recovery MUST be covered by a durable write for that signing identity. Bind the height to the intended signer, network, registration and operation. A trusted direct channel can supply this binding. Prefer a separate per-signer request after PSBT combination (strawman, item 30). If carried in a common PSBT, disambiguate recipients and reject conflicting or ambiguous values before merging. Two seeds can both have device 1 (index 0). Bind the full policy identifier, the specific registered cosigner key or its unique authenticated position, and d. Require exactly one registered signer. A short fingerprint alone cannot establish uniqueness. A [BIP 174 combiner](https://bips.dev/174/#combiner) can choose either conflicting value. Device number alone cannot identify the recipient. If the owner cannot establish such coverage throughout the number’s history, including requests relayed by other software, the wallet path is unavailable.
- **Request field** (strawman, for Brian). For a single already-bound recipient only, a prototype PSBT global proprietary field uses type `PSBT_GLOBAL_PROPRIETARY` (0xFC), identifier `WalletEpoch`, subtype 0, key data the device number (one byte, internal index d), value Q as a 32-bit little-endian unsigned integer. BIP 174 says the proprietary type "is not to be used by any public specification", so a final version needs an assigned PSBT global type.
- **Signer check.** Before reservation, accept a calendar slot only if its start p·P ≤ Q and the header unlock holds independently. A missing, conflicting or unbound Q authorizes no calendar slot. Q does not attest to its own persistence. With correct writes, each reserved start A satisfies A ≤ Q ≤ Hwallet for the same identity, including a reservation interrupted before signing.
- **Hwallet opens no slot.** The device raises its ratchet only by validated headers. It uses the saved heights only as request ceilings and recovery inputs. No height from a request changes the key, tree or allowance.
- **Several wallets.** Each wallet instance keeps its own Hwallet, and a recovery takes the highest. A copy restored from an old backup, or one that may have been rolled back, gives no guarantee (Astra).

### Device numbers

- **At birth.** Use one assignment sequence per seed across all profiles and networks. Assign the generator number 1 and any other initial devices consecutive numbers through at most Dmax. In the role-encoded format the remaining numbers, in increasing order, are the recovery sequence. In the ordinary format all Dmax devices must be provisioned at creation and later imports are stateless only. A wallet using role-encoded recovery SHOULD keep a spare within each profile that needs stateful recovery. All birth permissions below apply only in profiles admitting that device number. A cut or counter forfeiture for the number still covers every profile on that network.
- **One device per number for life.** Every fresh load after creation consumes the next unused number or remains stateless only. This includes a replacement even if the original device was destroyed, wiped, or permanently retired, with all sessions unable to resume. Never reissue an assigned number.
- **Role-encoded recovery.** With saver at D = 2, spender at D = 4 and only role 1 at birth, the next spare is 2 for both. After consuming 2, roles 3 and 4 are spender-only for stateful signing. Then role 0 remains. A new key epoch never replenishes roles. A final backup cannot revoke an active device.
- **Adding a device or replacing one.** Use the recovery sequence below. A later load has no trusted counter history. It MUST establish a cut under “State loss” before using the calendar pool. The older same-number recovery rules apply only to a device retaining its protected identity and exclusive assignment in place, without reloading the seed. Otherwise take a fresh number if the format permits or remain stateless only.
- **An unaccounted-for device** frees nothing: its number is retired for good, and the funds migrate to a new independent seed (V253–259), because a wait cannot revoke a signer.
- **The generating device.** The one device that generated the seed itself, in this wallet's creation, holds authenticated empty state for its number and may sign at once, from both pools. Its recovery bound covers its number's history from birth.
- **Devices loaded at birth (Astra's text, decision 22).** At birth only, initialize a confirmed fresh device with authenticated empty counter state. It MAY use counters immediately after normal transaction checks. Its one-time calendar opening threshold is separate from a loss cut and preserves that state. A later load, a spare activated later, or ambiguous history never creates fresh counter state. A loss cut permanently disables counters. If the owner cannot confirm freshness, the device takes the recovery path. The threshold is set like a cut, `U = T + M`, with the full recovery check of "State loss" (strawman, for Brian), and the device uses calendar slots only in periods after it. A copy of the words alone never establishes birth, exclusive assignment or an unused slot.

### Recovery sequence

**Read the role before deriving the key.** In the role-encoded format (Extension B), the 24 words carry the role. The device MUST preserve the role separately from the canonical seed. It MUST NOT ask the owner to type a replacement number. A successfully recognized role can restrict signing. It cannot prove that a plate was never used.

A canonical role-0 backup or an ordinary restore is stateless only. No device number, new setting or waiting period can promote it. A role-encoded restore MUST follow the activation and interruption rules in Extension B. Require a distinct unconsumed plate and commit its use before activation. The sequence never wraps. A second copy of a used phrase defeats that protection.

### Reservation and signing

For each request, a device with number d:

1. **Validates** the registration, the complete transaction, the chain evidence and the transaction policy, with session exclusion and preflight as V160–168 require, and derives the number m of fresh signatures needed from each key. It reserves nothing for a key with m = 0. For every stateful request verify the original count vector and the role against each signing profile before reserving anything. Refuse the entire stateful request on mismatch. Never switch paths automatically.
2. **Serializes** the operation per device, across all keys and callers, so that updates to its slot records and cut cannot overwrite each other.
3. **Checks**, for each key, that it has at least m unused slots it may use, counter slots and banked calendar slots of periods that start at or below the request's Q together, and otherwise refuses. It SHOULD take its counter slots first, in order, then its banked calendar slots lowest first (oldest period first).
4. **Commits** the counter and the slot record with those m slots marked used, durably, in rollback-protected storage, before any one-time secret is used.
5. **Signs**, verifies each signature, and caches the complete, verified result durably against the exact approved operation before releasing it.
6. **Retransmits** only that cached result, which uses no slot. Otherwise the committed slots stay used (decision 15). A retry, a fee bump, a cancellation or a further transaction in the same period is a new request: it takes other unused slots, waits for a period to start, or uses the stateless path.

**Interruptions (Astra's text, decision 22).** Recheck authority and all m values under device-wide exclusion. Durably consume all reservations before the first secret use. On ambiguity release nothing, retain every successful burn, and require recovery for unresolved state. Never resume an interrupted session.

**Protected state.** The original format and role, the number, the ratchet, the recovery bound, the slot records, the counters, the cut and the cached results MUST be protected against rollback. A key with no slot record is not thereby unused: only the generating device's authenticated empty state, a birth threshold or a cut permits first use of calendar slots, and only a whole-life record ("Counter pool") first use of counter slots.

**Record size.** One bit per calendar slot is `W·k / 8` bytes per key, from 4 B (profile 0) to 128 KiB (profile 3) ("Reference figures"), plus a counter of 4 or 5 bits. A device MAY keep the record in any encoding that never shows a used slot as unused. A device that uses slots lowest first may keep, per actual derived key across all registrations, one exclusive next-slot position in its own calendar slots of that key, from 0 to the exhausted value `W·k`, every slot below it counting as used; jumping ahead burns every skipped position, while a bitmap can preserve holes. It counts every slot in a period at or before its cut as used.

### Counter pool

- **Who.** Only a device whose rollback-protected records cover its number's whole life on that network: the generating device, or a device that received authenticated empty counter state at birth ("Device numbers"; decision 11). Every other device (a restore, a replacement, a device on a spare number) uses the calendar pool only.
- **How.** It uses its counter slots in order, at any time, with no header, period or wait. As with BIP 363's counter, it commits the counter past the slots it takes before any one-time secret is used. Its safety rests on that record alone. A key missing from its whole-life record has no used counter slot only on authenticated non-membership: the record proves that it holds no entry for that key.
- **Forfeit for good.** A device that loses, or may have rolled back, any of its records, or that sets a loss cut, never uses the counter pool on that network again. The number is never reassigned. A birth threshold is not a loss cut.

### State loss, restores and replacements

A device that has lost, or may have rolled back, its slot records, and every device that loads the seed without them (a restore, a replacement, an added device), MUST NOT use a calendar slot on that network until it has set a cut U by one of two paths:

**Restore authority.** Restoring the words alone confers no stateful signing authority. A signer MUST NOT infer that the encoded role is unused from the words, a chain scan, an old assignment list or elapsed time. Until exclusive assignment and the recovery conditions are established, only separately approved stateless signing is possible. If the original policy, key, required approvals or signature budget cannot be established, refuse both paths. The height check bounds earlier use under its assumptions. It cannot revoke a working device.

**Scope.** The following height calculations apply only after the assignment check. A cut never permits reissuing a number. A fresh number has no prior reservations under the owner assumption. A same-number check is confined to in-place recovery of the still-bound device. In either case end every earlier session for that number first.

**Snapshot (decision 36).** After all previous sessions for this number have ended and all predecessors are retired, block new reservations and snapshot the intact prior bound (prior U), the surviving ratchet R₀ and Hwallet before the recovery check. Keep that snapshot fixed during the check. Do not refresh the historical wallet copies to the checked tip before taking the snapshot. For a fresh number use zero for missing inputs to the maximum. A missing or untrusted required copy prevents use of the wallet path. A zero never stands in for the required node check. Absence never proves continuity. Use checked height arithmetic throughout.

```
wallet path:  U = max(prior U, R₀, Hwallet)
node path:    U = max(prior U, R₀, Hwallet, T + M)
```

T is the verified tip. The device then uses only calendar periods with `p > floor(U / P)` for every profile, including registrations added later. All slots through the cut are forfeit, banked or not, and so is the counter pool, for good. Keep a complete slot record after the cut. The first eligible height is `P·(floor(U / P) + 1)`. Refuse arithmetic overflow. Intersect the later periods with each key’s horizon. If none remain, show exhaustion. Show U and the next-loss bound separately (display layout is a strawman, item 31).

**Commit (decision 36).** Validate through T and retain R₁ = max(R₀, T). Persist the current cut U, forfeiture of counters, the new record and a rollback-protected recovery bound at least max(U, R₁) before enabling reservations. R₁ governs unlocks. The new bound is for a subsequent loss. These updates MUST be durable as a unit before use. A crash with uncertain commit status leaves signing disabled pending recovery. No failed check authorizes the frozen cut.

**Daily example.** With no surviving prior bound or R₀, Hwallet = 908,207 and a successful check at T = 908,208, the wallet cut is 908,207. The period starting at 908,208 is immediately eligible with a fresh Q covering it. The next-loss bound is at least 908,208. A second loss with that bound intact excludes 908,208 and the next daily start is at least 908,352. Taking R₁ into the first cut would have imposed that wait one recovery too soon.

- **Wallet path (decisions 27, 33 and 34).** Only where the owner confirms that the wallet copies are complete and current: every wallet instance that ever sent a request to this number on this network is present, and none was restored from a backup or rolled back; and only after the chain check passes. The owner MUST confirm coverage of every request path under decision 35, including intermediaries and unattended requesters. It trusts the owner's wallet instances as the node path trusts the owner's node: they are the owner's equipment, confirmed by the owner at recovery, and any doubt sends the recovery to the node path. Hwallet then bounds every start ever reserved under the number, so the cut needs no margin, and the device may use any period that starts after U, often at once, banked slots in started periods after U included. The counter pool is still forfeit, and every earlier holder must still be destroyed, wiped, or permanently retired, with all sessions unable to resume.
- **Chain check (decision 34).** Before it uses the wallet path, the device (or a wallet) reads, through a node that passes steps 1 to 4 of the full recovery check, every stateful signature of this seed, network and device number in that node's chain: the spends of every key of the registrations in the policy backup, scanned as in "Finding funds". Each reveals its leaf index (BIP 363: "The FXMSS `leaf_index` is decoded from the signature as a 32-bit integer."). An index of `2^(h−1)` or more is calendar slot `s = index − 2^(h−1)`, whose period p follows by the inverse in "Slots"; a smaller index is a counter slot, which has no period. If any such period starts above Hwallet (`p·P > Hwallet`), Hwallet is stale and the recovery takes the node path. The check catches a stale copy, for example an old phone backup restored silently, whenever a later signature in a period starting above it reached that node's chain; it cannot see a signature never broadcast, not yet confirmed or on a key it did not scan, nor a reservation interrupted before signing.
- **Scan evidence (decision 37).** Bind the scan to the challenged network and tip hash. Check historical spends within the authenticated scope, including fully spent keys. Verify the signature for the actual registered key. Decode depth and index, reject padding and inconsistent coordinates, invert the registered profile and filter by device number. A counter leaf can also have depth h. [BIP 363](https://github.com/SHRINCS/bips/blob/8a7141a37562aecf460ffef9d3bd8fdcc7371a3b/bip-0363.md#L3316-L3339) encodes the index in a variable number of bytes. Report the covered range. An incomplete check or a tip change that invalidates its evidence cannot count as a pass. On a chain change, restart from a verified common checkpoint or repeat the scan (strawman, item 32).
- **Contradictions.** Reject the wallet path if any verified calendar start exceeds Hwallet. Preserve any verified higher start as a lower bound on the required cut, including after a retry. Use the slot start, never the confirmation height. If that evidence contradicts the proposed node bound, defer until the discrepancy is resolved or a protected bound covers the history. A clean scan cannot certify a wallet write. Reservations, unconfirmed spends and signatures disconnected from the selected chain can be invisible.
- **Node path (decision 28).** Without a confirmed wallet copy that passes the chain check, for example when the policy and next unused plate survive but wallet history is missing. Astra's text: If protected history is incomplete, same-number stateful recovery relies on the assumption that **every calendar start ever reserved under this seed, network and number, including an interrupted reservation, is at most T + 144**. The challenge, sync and UTC checks are mandatory screens. Passing them does not establish this assumption. If the assumption cannot be accepted and no protected upper bound covers the history, the signer MUST defer same-number stateful signing. The separately authorized stateless path remains subject to its own limits. An unaccounted-for signer still requires retirement and migration to an independent seed.
- **Recovery bound (decisions 20 and 36).** Bind the protected recovery bound to seed identity, network and device number. Preserve the greater of every inherited cut and the highest validated start. Only the node path includes T + M in the loss cut. Use the frozen inputs in the formulas above. Persist the new bound and counter forfeiture before permitting another reservation. If continuity is uncertain require the full recovery check against all earlier holders. A cut is not the ratchet: a cut ahead of the tip unlocks no slot. A missing or rolled-back bound or cut authorizes nothing. Hwallet joins either maximum (decision 26). Keep the active cut separate from the updated bound.
- **T, the verified tip.** The height of the device's current view, which it MUST also reach by validated headers. While its recovery bound covers the number's history, any such T is safe, because the prior bound and R₀ already bound every earlier start.
- **Full recovery check (decision 19), on the node path; its steps 1 to 4 also screen the chain check's node (decision 31).** Without a protected bound covering the number’s entire history, require the owner’s local date, hour and time zone check and a fresh authenticated response from the enrolled validating node binding network, height and tip hash to the recovery challenge. Match the validated chain at that height. If unavailable, defer same-number stateful recovery. The separately authorized stateless path remains available subject to its limits. In detail, before it sets the cut the device MUST:
  1. obtain from the enrolled validating node a fresh response, authenticated as V199 requires and bound to the recovery challenge, giving the network, the node's tip height and tip hash, and its sync state;
  2. require that the node reports itself synced: Bitcoin Core's `getblockchaininfo` gives `initialblockdownload` false and `blocks` equal to `headers`;
  3. validate its own header chain to that height and match the tip hash there; T is that height;
  4. ask the owner for the current local date, hour and time zone, convert them to UTC, and require the timestamp of that tip header to lie from 3 hours before the start of that hour, inclusive, to 2 hours after its end, exclusive (decisions 29 and 32, values still a strawman for Brian). Use the owner’s actual UTC offset for the stated local hour, preserving fractional-hour offsets. Disambiguate repeated hours. For a nonexistent hour ask again. With S the UTC instant when that local hour began, accept exactly `S − 10,800 ≤ timestamp < S + 10,800` in seconds.

  Otherwise it refuses, and may retry later. Passing checks the timestamp only. It establishes neither discovery time, synchronization nor a maximum block lag. [Bitcoin Core v30.0](https://github.com/bitcoin/bitcoin/blob/v30.0/src/validation.cpp#L4191-L4210) requires a time above the median of the previous 11 blocks and at most [two hours](https://github.com/bitcoin/bitcoin/blob/v30.0/src/chain.h#L24-L34) ahead of the validating node's clock. The comparison occurs at validation. No symmetric limit on how far a timestamp trails real time follows from those checks.

  For example, at 13:45 UTC an owner states the 13:00 hour. A timestamp of 10:00 passes and 16:00 fails. A node with an accurate clock could have accepted that 10:00 header no earlier than 08:00. Thus the earliest possible acceptance on such a node is S − 5 hours, less than 6 hours before the check. An earlier discovery followed by delayed publication remains possible. The same age limit for discovery would require a separate assumption that the timestamp was at most two hours ahead at discovery.

  For a fixed six-hour interval at a constant ten-minute mean, a Poisson count with mean 36 has probability about 1.8 × 10^−42 of reaching 145 blocks. This illustration gives no probability of slot reuse. Reorganization and lag can share the same margin. The node path still requires decision 28.
- **M, the margin.** 144 blocks on the node path, a policy choice (decision 19). Bitcoin Core's `COINBASE_MATURITY = 100` (`src/consensus/consensus.h`, applied in `src/consensus/tx_verify.cpp`) limits the age of a spent coinbase; it sets no maximum reorganization or lag. It and the reorganization history (none on mainnet has reached 100 blocks) are context for the policy choice M = 144, not a bound (decision 30).
- **The ratchet** survived intact only if its own rollback-protected store shows no loss; the same holds for the recovery bound.
- **Why it is sound.** Counter slots are other leaves, which only a device with a whole-life record uses, and none after a loss cut. Every calendar slot used under this number, by this device or an earlier one, banked or not, even one reserved and interrupted before signing, lies in a period whose starting header, at height A, its holder validated before reserving it, under a request whose Q is at least A. So it suffices that A ≤ U for every such reservation. A is at most the intact R₀ for this device's own reservations, at most prior U for those its intact recovery bound covers, and at most Hwallet for every one of them when the wallet copies are complete and current and the signer binding holds (the wallet path, whose bound needs no assumption on reorganizations or the node; its chain check only screens the copies). On the node path the rest rely on A ≤ T + M, which holds under these assumptions:
  1. no reorganization is deeper than M: every header that any holder of the number validated lies on the best chain at the recovery, or on a branch that forks from it at most M blocks below that header (forged future headers are the accepted risk of decision 4);
  2. the enrolled node is synced: T is the height of the best chain's tip;
  3. every earlier holder of the number is destroyed, wiped, or permanently retired, with all sessions unable to resume, before T is taken (owner rules 2 and 3);
  4. each commit precedes its signature, and rollback of protected state is detected (a device that cannot detect it is outside this design, as for BIP 363).

  Under 1 and 2, A is at most the fork height plus M, and the fork lies on the best chain, at or below T; so A ≤ T + M however far the best height fell in between. For the wallet path, conditions 3 and 4 and complete, current, signer-bound writes give A ≤ Q ≤ Hwallet ≤ U. The chain check screens the copies. Its successful completion is required even though that inequality is independent of T.
- **Cost.** The forfeited counter pool and banked slots through U, and a wait of 1 to P blocks from U, within the key's horizon. On the wallet path there is no wait if the next eligible start is already unlocked and a fresh request covers it. On the node path, measured from T it is M + 1 to M + P blocks when `U = T + M`. A monthly saver waits up to 4,176 blocks (29 days) in that case if a later period remains in the active key. The wait is longer when R₀, Hwallet or the prior bound dominates. Until then it may sign statelessly.
- **An unaccounted-for or exposed signer** requires a new independent seed and a verified migration (V253–259); its number is retired ("Device numbers").

**Finding funds.** Use the authenticated policy to recover the enabled profiles and registered accounts. A birthday may guide a mainnet scan. Begin in the key epoch containing the rounded height for each profile. Only the search uses this height. Never infer an unused slot or device number from it. A missing or wrong birthday MUST allow a wider scan. Finding funds in one enabled profile cannot prove completeness, and without authenticated bounds an empty first series can hide a funded later one. The device MUST report exactly which networks, suites, accounts, epochs and indices it scanned, and that a scan that stopped is incomplete. Without a policy backup, a read-only search may start at accounts 0–3, try candidate values of D independently per profile and widen the search. Discovery cannot authorize a profile, device assignment or spend.

### Stateless path

A signer MUST NOT move a request to the stateless path by itself. A stateless signature is made only when the request asks for it and the owner approves that transaction on the trusted display (V223–225), or under an enrolled allowance (Extension C). The registration, chain evidence and transaction policy still apply. Where the scheme limits signatures per key, the devices keep durable accounting across devices and restores, or disjoint quotas; otherwise the signer refuses.

### Keys

**One wallet, several signers.** Derive internally from the canonical words with the same [BIP 39](https://bips.dev/39/) passphrase on every device of that seed. Extension B defines canonicalization for role-encoded phrases. Ordinary words are used as written. A different passphrase changes the seed. In a multisignature policy this restores only that seed’s contribution.

- **Derivation.** Key material is derived from the 64-byte BIP 39 seed (a 24-word mnemonic) by a versioned, domain-separated derivation that excludes the device number and all mutable data. Candidate (Astra, turn 8), with V's tagged hash T, length framing and big-endian integers:

  ```text
  net  = T("WalletEpoch/Network", genesis32 || kind_u8 || frame(extra))
  info = ASCII("key") || 0x00 || net || suite_u16 || shape_u8 || h_u8
         || account_u32 || D_u8 || e_u32 || branch_u8 || i_u32
  OKM  = HKDF-SHA512(IKM=seed, salt=ASCII("WalletEpoch/v2"), info=info, L=48)
  ```

  `kind` is 0 (empty `extra`) for a network with a unique genesis, 1 (the challenge script) for signet, 2 (a distinguishing block hash) otherwise. `shape` is the two-pool flag `2 + b` and `h` the tree depth (strawman, for Brian: BIP 363 assigns no such flag yet). OKM splits into `sk_seed`, `sk_prf` and `pk_seed`, 16 bytes each, for BIP 363.
- **Vector.** Seed bytes 00 through 3f; regtest genesis `0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206`, kind 0, empty `extra` (for this vector only); suite 1; shape 4 (two pools, b = 2); h = 15 (profile 1 at D = 4); account 1; D = 4; e = 3; branch 0; index 0. Then:
  - `net = 01bc2cde3322e9eecb3e71e222ec77950432d7c5ea0a4a1cc3ca802cbdb8abc6`;
  - the 54-byte `info = 6b65790001bc2cde3322e9eecb3e71e222ec77950432d7c5ea0a4a1cc3ca802cbdb8abc60001040f0000000104000000030000000000`;
  - `OKM = 5c9d733bbf4753673d236bf3bcef420741db5505def88cf3f1b0dde34747aa5ea4eda901e3469cc3e1985599d56aa705`.
- **A suite fixes** the derivation, the shape, the depth rule, the profile table and any pruning of the stateless hypertree. Two signers that derive the same key MUST use the same slot map. This draft revises the experimental suite 1 table. Registration version 4 selects this revision of the suite 1 table. Reject a missing or mismatched table revision. Never reinterpret an older weekly key as a monthly key.
- **Why devices agree.** The account selects the profile. Its own D fixes how many device numbers the tree supports. The individual number d selects leaves after derivation. Neither d nor the enabled mask is an input to HKDF. Given the same seed, network, suite, D, account, epoch, branch and index, the same descriptor can spend an output received on another device, subject to the rest of the spending policy. Reproduce the original key epoch even after the wallet starts issuing addresses in a later one.
- **Example.** Use the daily key above with D = 4 alongside saver D = 2. Device 3 must refuse a saver stateful request before computing an index, even with a valid cut. Device 1 received an output. Devices 2 and 3 were set aside as distinct spares at setup. If both are loaded later, each needs an exclusive assignment and its own recovery check. With tip 908,208 and no higher bound, the node path gives U = 908,352. The first eligible daily start is 908,496, provided the header and each request height cover it. At that start devices 1, 2 and 3 (indices 0, 1 and 2) have respective calendar leaf indices 17,044, 17,045 and 17,046 in the same tree, assuming each is eligible and the slots are unused. A later load never regains the counter pool. These indices illustrate access to the same key, not an assurance that the transaction is valid or the output still unspent. Once no eligible period of this key remains, waiting cannot create another.
- **One key per address** by default. Receive addresses come only from keys of the current key epoch, and an exposed address is never reissued.
- **Payment requests** carry optional hints only (Extension E, decision 24).
- **Watch-only wallets and descriptors.** Unchanged from version 4 ("Descriptors (research grammar)"), except that the profile is the account mod 4.

### Record (version 4)

Proposed 93-byte registration. Bind the same complete count vector in every registration, even for an enabled profile without an account yet. Only the selected profile’s count enters its key derivation.

| Bytes | Meaning |
|---|---|
| 0:4 | `57534504` (version 4) |
| 4:36 | genesis block hash |
| 36:68 | ordered descriptor commitment |
| 68:72 | key epoch e |
| 72:76 | account number (4·series + profile) |
| 76:84 | `max_debit` |
| 84:86 | minimum migration confirmations, nonzero |
| 86:87 | enabled spending profiles in bits 0–3, bits 4–6 zero, bit 7 selects role-encoded recovery |
| 87:89 | Profile counts in order. Byte 87 is `(D_0 << 4) + D_1`, byte 88 is `(D_2 << 4) + D_3` |
| 89:93 | the first four bytes of `T("WalletEpoch/Record", record[0:89])` |

- **Refusals.** The signer decodes the authenticated suite first (decision 25). Under suite 1 byte 86 MUST equal `enabled | (role_encoded << 7)` with `role_encoded` equal to 0 for ordinary or 1 for role-encoded (Extension B). The low bit is bit 0. Both values MUST match the authenticated creation policy. Reject an empty mask, nonzero reserved bits, a disabled account, suite 2, an unknown suite, unknown versions or flags, a nonzero count for a disabled profile, zero for an enabled profile or any count different from the authenticated original vector, a wrong length or check, zero confirmations or an excessive debit cap. Reject earlier single-count records. Do not merge counts across registrations. The four-byte check detects errors. It cannot authenticate the original policy. Device numbers, slot records and the ratchet never go in the record.
- **Vector.** Regtest genesis as above; receive `wpkh(0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798)#ucxz0gak`; change `wpkh(02c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5)#wg9vgf99`, so the descriptor commitment `T("WalletEpoch/Descriptors", frame(receive) || frame(change))` is `a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d66170`; e = 3; account 1 (profile 1); cap 250,000; 6 confirmations; enabled `0x03`, role_encoded 1; counts (2, 4, 0, 0); D = 4. The record is `575345040f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206a5456d2834af6c5d8dc9d7d0778f23be9935252dc459c19a2e65a78795d661700000000300000001000000000003d0900006832400be845c85` and its identifier is `be845c85825f952e512272e42d641709ebb4b207a6563515179759d6caa04842`.

### Transaction policy

The *Wallet Epochs* policy applies to every payment (V170–207): validity in block H + 1, one registered policy for all inputs, the debit cap with V193's successor debit, authenticated input amounts and scripts, and owner approval for any other signature.

**Change from old inputs (decision 15).** Only outputs independently matched to the input registration's change descriptor count as change. A transfer to another registration, the next key epoch of the same account included, counts as debit. The signer shows the remaining stateful horizon of old change before approval; after it only banked and counter slots remain, which a cut forfeits.

### Owner rules

A signer SHOULD show these at setup and at every restore.

1. **At birth, save the authenticated policy with the enabled spending profiles. Write down the count for each profile and which device holds each number,** with the spares, beside the seed backup. Keep the seed and the policy backup, and test a recovery spend before funding. Confirm that a number has never been used only when you load it at birth and know that it is true: a wrong answer repeats a slot.
2. **Never repeat a number.** A replacement needs the next unused role-encoded phrase even after the old holder was destroyed, wiped, or permanently retired, with all sessions unable to resume. If you cannot account for a device, move the funds to a new independent seed (V253–259).
3. **A retired device must never resume signing.** Keep it offline and wipe it. A later load follows the same sequence as any replacement. A new number never cancels the old seed.
4. **A device that may be in someone else's hands exposes the seed:** move the funds to a new seed (V253–259).
5. **At a recovery,** have your enrolled node running and synced, and state the current local date, hour and time zone from a source you trust that is independent of the host. Confirm the wallet copies only if you know that every wallet that ever sent requests to this device number still holds its copy, was never restored from a backup, and runs where you would trust the seed; if in doubt, do not. Include anyone who could replace a request height after the durable write. When that history is uncertain, use the node path under its own assumptions or defer.

## Requirements on the signature scheme

BIP 363 as pinned at [`8a7141a3`](https://github.com/SHRINCS/bips/blob/8a7141a37562aecf460ffef9d3bd8fdcc7371a3b/bip-0363.md#on-managing-state) does not permit this design. "On Managing State" requires one counter of signatures issued that never decrements and is incremented before signing; counters never backed up, restored, exported or imported, nor kept in unprotected storage; no concurrent signing; exhaustion recorded before the last counter is used; no other modification of the counter; and the stateless path only for a signer without correct state, "such as when restoring from a static backup". With the balanced shape, `shrincs_sf_leaf_select` returns the leaf whose index equals `state_ctr`, so a slot can be passed as the counter; the two-pool tree needs its own flag (item 6). For a key registered under this document the scheme would need to permit:

1. **Leaf by slot.** The leaf is chosen by slot, from period, device number and position, or from device number and counter, and skipped indices are allowed.
2. **Several signers on disjoint slots,** each serialized within its own set.
3. **Stateful signing after state loss** on a newly assigned number or on a still-bound device recovering in place, only after the cut of "State loss" holds. No counter is imported.
4. **The ratchet, slot records, counters and cut** as the state that never decreases, in place of the one counter.
5. **One budget per key** across devices, where the scheme has one.
6. **A shape flag for the two-pool tree** of "Slots", from the reserved 2–255, so that the reference signer accepts the key: today "The reference signing code rejects keys with reserved shape flags on both signing paths." The tree and its leaf selection ("Slots") follow from the depth byte and the device split b, so one flag per b, `2 + b` (2 to 6; provisional, strawman, for Brian). Verification needs no change: "Verification is agnostic to the tree shape." That is compatibility for verifiers only; it gives no permission to sign. Each device's counter pool alone follows BIP 363's own counter model.

BIP 363 makes stateful signing deterministic only for the same key, slot, message and context with fault-free computation (L1161–1163), which is why a retry retransmits a cached, verified result and never recomputes. **Until the scheme permits the above, a signer MUST refuse calendar stateful registration.** The examples here are research vectors.

## Optional extensions

### Extension A (OPTIONAL): parametric profiles

**Research only.** Decision 39 restricts this version to suite 1. The following suite 2 proposal would require a separate wallet format with its own enabled-profile rules. Instead of naming one of four table rows, a longer profile field describes P, k and W by formulas. In this separate proposal, the profile is then `account mod 65536`, and `floor(account / 65536)` numbers the series. Bit 0 is the least significant bit of the account.

| Bits | Field | Value |
|---|---|---|
| 0–1 | time unit u | 1, 6, 144 or 1,008 blocks (block, hour, day, week) |
| 2–3 | m | P = unit · 2^m |
| 4–5 | family of k | 0: 2^n, 1: 10^n, 2: n², 3: n |
| 6–9 | n of k | 0–15 |
| 10–11 | family of W | as for k |
| 12–15 | n of W | 0–15 |

- **What it reaches.** 16 period lengths from 1 to 8,064 blocks, 50 values of k and 49 of W: 39,200 distinct (P, k, W) with k ≥ 1 and W ≥ 2, of which 26,544 have a tree depth of at most 32 at D = 4. The time unit is the only table; it names calendar units. A log n family is not included: 2^n already spaces values logarithmically.
- **Examples at D = 4.** The four core profiles are expressible, so a suite 2 wallet can use them by value.

  | Name | Profile field | P | k | W | Years | Depth | Calendar signature | Key generation |
  |---|---|---|---|---|---|---|---|---|
  | saver | `0x500b` | 4,032 | 1 | 32 | 2.5 | 8 | 660 B | 0.9 s |
  | everyday | `0xc002` | 144 | 1 | 4,096 | 11.2 | 15 | 773 B | 20.9 s |
  | merchant | `0xf041` | 6 | 2 | 32,768 | 3.7 | 19 | 838 B | 5.4 min |
  | service | `0xe181` | 6 | 64 | 16,384 | 1.9 | 23 | 902 B | 1.4 h |
  | long-saver | `0x700b` | 4,032 | 1 | 128 | 9.8 | 10 | 693 B | 1.4 s |
  | decimal | `0x3452` | 144 | 10 | 1,000 | 2.7 | 17 | 806 B | 81.2 s |

- **Validation.** A signer decodes the authenticated suite first (decision 25), then the field, and refuses: k < 1 or W < 2; any W, k or W·D·k above 2^31, testing each factor before it multiplies, so that no product overflows 64 bits (W·D·k reaches 104 bits otherwise), since W·D·k ≤ 2^31 is exactly a tree depth `h = 1 + bit_length(W·D·k − 1)` of at most 32 (BIP 363's 32-bit node index); a field that is not canonical, that is, not the smallest 16-bit value that decodes to the same P, k and W; and a depth whose key generation, shown at enrollment from the device's own cost model, the owner does not approve. Every other core rule applies with the decoded P, k and W. The key depends on the whole field through the account number, so each key has exactly one slot map.
- **Record.** The proposed suite 2 cannot be used with a version 4 record.

### Extension B (OPTIONAL): role-encoded recovery phrases

**Encoding proposal.** Select the format explicitly at creation and import. Bind the format to the original registration. Use a 24-word [BIP 39 encoding](https://bips.dev/39/#generating-the-mnemonic) for each plate. Number bits from the most significant end of its 256-bit payload. No extra word, external role code or passphrase change is required.

| Bits | Meaning |
|---|---|
| 0–3 | Role r. Zero is the canonical stateless backup. Roles 1 through Dmax name devices. |
| 4–19 | Mainnet birthday B, 16-bit unsigned big-endian |
| 20–255 | The same 236 random bits on every plate |
| 256–263 | First eight bits of SHA-256 of this plate’s 256-bit payload |

1. At creation let H be a known mainnet height no later than the first possible use. Set `B = floor(H / 2016)` if H is known and the result is below 65,535. Otherwise use `0xffff` (unknown). Never wrap or truncate. Generate 236 independent random bits once. Concatenate bits most significant first as `r_u4 || B_u16be || R_u236` with no padding. Equivalently serialize `(r << 252) | (B << 236) | R` as 32 big-endian bytes, where R is the random suffix. The birthday spans the last seven bits of word 1 and the first nine of word 2. Calculate the checksum for that plate and encode the 264 bits in groups of 11 using the same word list. No profile, D, slot or counter is encoded. Read the count vector from the authenticated registration. Do not retrofit an existing mnemonic.
2. Require an explicit format choice. Check the supplied checksum **before** clearing any bits. Read the role from the high four bits of word 1’s zero-based index. Check the wallet’s original registration before enrollment. Never offer a free choice of device number. If the count vector is unknown limit use to read-only discovery. Reject a device role above Dmax. Check the selected profile separately. Keep the presented role and restrictions across restarts. Never reinterpret ordinary words by pattern matching. One in 16 uniformly generated ordinary phrases has zero role bits. Every ordinary 24-word phrase has some apparent role and birthday. Neither the prefix nor a valid checksum identifies the format.
3. Preserve the birthday and random bits on every network. Set only the role bits to zero, regenerate the checksum and re-encode the canonical words. Derive the seed from those words and the original passphrase. Match the original authenticated wallet and signer before enabling any operation. Keep the canonical seed separate from authorization. In particular the internal index 0 is device 1, never the stateless role.
4. On mainnet the scan may begin at `2016 × B` if B is known. The rounding includes up to 2,015 earlier blocks. For unknown, implausible or conflicting birthdays and on every other network, ignore B for discovery. Widen the scan using independent evidence or start at genesis. Report any incomplete search. Never edit the birthday in a phrase to correct a scan. Changing B changes the canonical seed.
5. Only word 1 and possibly word 24 differ between plates. A change confined to the first two letters cannot in general preserve a valid checksum. A conventional importer derives the intended seed directly only from role 0. Entering another role without normalization can open an unrelated wallet. A checksum detects some transcription errors. It does not detect a valid old phrase.

**Synthetic example.** For H = 877,440, B = 435 (`0x01b3`) and the first 236 bits of SHA-256 of the ASCII string `public synthetic index example only` as the English test suffix, the following are zero-based word-list positions. All four encodings have identical words 2–23. The role-0 seed with the same passphrase feeds every derivation.

| Role | Word 1 | Word 24 |
|---|---|---|
| 1 | 128 | 1630 |
| 2 | 256 | 1569 |
| 3 | 384 | 1772 |
| 0 | 0 | 1594 |

**Ordinary format.** All 256 data bits are random. An ordinary restore is stateless only. A failed role-encoded import never falls back to ordinary. If the policy is missing, explicit format selection permits read-only discovery. Never derive authority from a scan. The role and birthday consume 20 of the 256 data bits in the role-encoded format.

#### Enrollment and interruption

| Backup presented | Trusted display and action |
|---|---|
| Canonical role 0 | “Stateless backup. No device slots.” Refuse every counter and calendar signature, even after waiting. |
| Next unused role from 1 through Dmax | “Device N of Dmax. Confirm this recovery copy has never been used.” Require exclusive enrollment and the recovery cut for stateful use. |
| Enrolled role above this enabled profile’s D, at most Dmax | “No stateful slots for this device in this profile. Stateless signing requires separate approval.” Refuse both pools here. Keep the role unchanged. |
| Role-encoded phrase, already assigned or uncertain | “Device number unavailable. Stateful signing disabled.” Never substitute a different number. |
| Ordinary (BIP 39) phrase | “Ordinary backup. Stateless recovery only.” Use the original words as written under the ordinary format. |
| Bad checksum, role above Dmax, missing or unknown format, policy conflict or key mismatch | “Cannot verify this wallet. Check the ordinary or role-encoded format and the original policy.” Stop. Never try another interpretation automatically. |

Every stateless operation still needs the separate authorization and checks in “Stateless path”. A stateless session cannot be promoted by changing a setting, rewriting its role, waiting or supplying a device number. End the session. To enable a new stateful device, separately enroll the next unused device phrase under the original policy. The birth rule is available only at original creation.

**Sequence for Dmax = 3.** The generator already owns role 1. At creation the device securely establishes its role and produces the backups. Never load the canonical backup as a shortcut to role 1. Each arrow consumes a distinct spare. Role 0 can also be kept separately from the start.

```text
role 2, index 1    ->    role 3, index 2    ->    role 0, no index
first recovery           second recovery         stateless only
```

Choose one method at setup. Serialize activations across the entire seed, including all networks. The owner confirms the original wallet, the count vector, and the next unused role. The successor of a spare r is r + 1 if r < Dmax, otherwise 0. Role 0 is terminal. Never wrap to 1.

1. **Separate role-encoded backups.** Prepare one phrase per spare and a role-0 backup. Use the next spare in order. Permanently cancel its plate and confirm the successor before enabling the new device.
2. **Editable plate (“pseudo-stateful”).** Stage the current role. Replace word 1 and the checksum-bearing word 24 as shown on a trusted device. Re-enter the updated phrase on that device. Verify its checksum, expected successor and identical canonical payload before activation. Leave words 2 through 23 untouched. Do not keep a second editable copy.

**Commit order.** Confirm the physical change before committing the current role to one device in rollback-protected storage. No stateful signature may precede that commit and the recovery cut. Interruption never restores a consumed number. Burn an interrupted assignment. If its extent is uncertain, stop stateful recovery. Never resume an ambiguous session.

**Limit.** An owner can retain an unseen copy or confirm an edit without making it. Two restores of the same role-encoded phrase with identical evidence can choose the same leaf even after both wait. On suspected duplication suspend stateful signing on the affected devices. An unaccounted-for or exposed signer still requires migration to an independent seed. The role restricts cooperating importers only. Anyone with the mnemonic can recompute a different role and its checksum. Never rely on role 0 to restrict an untrusted seed holder. Every phrase including role 0 contains the same underlying secret material.

#### Discovery backup

Keep the policy backup. It authenticates the original registration and records which profiles the owner enabled and how many devices each profile allows. The optional discovery index can shorten a rescan. The birthday and device counts help the wallet find candidate keys. Finding a key does not authorize stateful signing.

**What if only the words survive?** Consider a one-year-old wallet at tip 930,000. Its creation height of 877,440 rounds down to 876,960 in the phrase. The owner enabled only the saver and spender profiles. Without the policy backup, the wallet may need to search all four profiles. The estimates below assume one account per profile, 40 keys per account per key epoch, the correct passphrase and serial key generation on the modeled ESP32-P4. They include the first and last epochs, with no cached keys or early stop. They exclude chain lookup and user time.

| Information available | Profiles searched | Device counts by profile | Estimated key generation |
|---|---|---|---:|
| Original policy and birthday | Saver and spender | 2, 4, 0, 0 | 29 minutes |
| Birthday, assuming the default counts | All four | 2, 4, 4, 4 | 5.1 days |
| No birthday, assuming the default counts | All four | 2, 4, 4, 4 | 46.8 days |
| Birthday, device counts unknown | All four | 1–15 | 197.1 days |
| Neither birthday nor device counts | All four | 1–15 | 5.0 years |

A zero marks a disabled profile. Trying the defaults alone can miss funds if the owner chose other counts. With the birthday, each profile spans two key epochs. For the saver the rounded birthday falls in epoch 13 and the tip in epoch 14. Searching every count requires `8 × 15 × 40 = 4,800` candidate keys. Test each profile’s count independently. The role bounds Dmax only. Role 3 cannot exclude a saver with D = 2. Extra accounts or a wider index range increase the work. No such scan proves that the wallet found every account.

**State descriptor.** The part of the policy backup that changes after creation, kept apart from the wallet descriptor. Every field is static or grow-only, so an old copy costs a wider scan, never a repeated slot.
- **Fields.** Static fields include the format version, wallet identifier, registration references and optional birthday. Each registration binds the complete count vector and the enabled spending profiles. Grow-only: for each network, the accounts in use; for each account, the key epochs registered with each record identifier; for each key epoch and branch, the highest index issued (written before exposure) and where exported key batches are. A stale issuance index cannot authorize address reissue. Never infer an unused recovery number from this index.
- **Never held.** Slot records, the ratchet and cuts: a stale copy of those would be unsafe.
- **Authentication.** A MAC under `K_state = HKDF-SHA512(IKM=seed, salt=ASCII("WalletEpoch/v2"), info=ASCII("state") || 0x00, L=32)`, with an explicit algorithm and tag size. It detects damage, another wallet's document and host edits; it does not bind a seed holder.
- **Merging (Astra).** Authenticate each canonical document. Require static agreement, including identical enabled sets and count vectors. Union entries by network, account, epoch, record and branch. Take maxima only for comparable numeric bounds. Report conflicting record bindings and missing history as unresolved.

### Extension C (OPTIONAL): unattended signers

*Astra's turn-10 conditions (strawman, for Brian).* A signer that runs with nobody present, as profiles 2 and 3 do, cannot show every stateless request on a display. For an expressly enrolled unattended policy only:
- the owner MAY preauthorize, through the trusted channel, the class of transactions, the permitted destinations, an aggregate debit including fees and a number of stateless signatures, each **per chain period** of the profile, so no clock is needed;
- the request MUST still ask for the stateless path explicitly; both allowances are charged durably before use, and a crash, reorganization, restart or ambiguous response never replenishes them; loss of the allowance history means refusal; each charge is bound to the approved profile and the current view's period, the period and the remaining allowances are persisted together, after a regression of the view the signer refuses earlier periods or remembers their debits, and spending banked slots never draws on an older allowance (Astra, decision 25);
- allowances are scoped per signer, or a shared allowance is partitioned; the whole-key check stays independent;
- the requester is a wallet: it saves its wallet ratchet before each request and binds the covered Q to the request and recipient (decision 26, "Wallet ratchet");
- an unattended recovery waits for the owner on either path: the owner's local date, hour and time zone and the enrolled node, and, for the wallet path, the owner's confirmation of the requesters' copies and the chain check (decisions 31 to 34, "State loss").

### Extension D (OPTIONAL): owner-date check at signing

An attended signer MAY ask the owner for today's date and time zone at signing. It SHOULD then refuse when that day ends before the average timestamp of the last 2,016 headers of its view (the view claims the future: forged headers or a wrong date), or begins more than 14 days after that average (the view is a week or more stale). Single timestamps are never used (decision 10). The date is not a trusted time: it bounds header timestamps only by the end of that day plus the future-time limit ("Periods, headers and the ratchet"). This check is optional, and no longer bounds a recovery (decision 19), which uses the owner's date, hour and time zone only as the screen of "State loss" (decisions 29 and 31). Here too the date checks only chain data, the view's headers, and can only refuse. It can compare the owner’s date with locally validated headers. The owner’s date alone cannot establish a recovery bound (decision 37).

### Extension E (OPTIONAL): address capacity hints

*Brian 2026-12-16 (decision 24); layout strawman, for Brian.* Address capacity is no longer core. BIP 321 lets a payment request carry extra parameters: "Any other query parameters which are not implemented, but which are not prefixed with a req-, can be safely ignored." A wallet MAY add to a payment request for one of its addresses two hints: `sf-slots`, the nominal calendar slots per device, `W·k`, and `sf-until`, the height `(e·L + W)·P` from which no new calendar slot opens. They give no remaining balance and no guarantee that the address can still be spent statefully: an interrupted reservation, a cut or a payment that needs several signatures uses slots no sender sees. A wallet omits a value it does not know. A sender that knows the hints MAY warn; one that does not ignores them.
**Saver example.** In epoch 14, with D = 2, each eligible device has 32 calendar slots. The request can carry `sf-slots=32` and `sf-until=1032192`. New addresses switch to epoch 15 at height 967,680. Epoch 14 receives its last unlock at 1,028,160. A sender cannot infer how many slots remain.

A static address that is reused, such as a donation address, has no payment request for each payment. An output type whose witness program can carry it MAY start the program with a 3-byte budget header, with the same lack of guarantee. No output type that exists today can; defining one is outside this BIP.

| Bits | Field |
|---|---|
| 0–1 | version: 0 |
| 2–3 | profile (the account mod 4) |
| 4–7 | D for this profile |
| 8–23 | key epoch e (an address with e of 2^16 or more carries no header) |

- **Sender.** It derives each device's nominal slots, `W·k`, and the height `(e·L + W)·P` from the header and the profile table. It MAY warn when the outputs that the address has ever received reach `W·k`, or when the next block's height reaches `(e·L + W)·P`; neither is a promise of spendability.
- **Limits.** Inside a Taproot script leaf the header cannot be read. Counting needs an address index: Bitcoin Core's `scantxoutset` "Scans the unspent transaction output set for entries that match certain output descriptors.", so it misses spent outputs, and asking an index server leaks the lookup. The header cannot see burned slots. It is a fingerprint of the wallet (profile, D, key epoch). Anyone can send dust to the address to inflate the count.
- **So it is a sender warning, never a consensus rule.** A consensus rule was rejected for those reasons: a leaf hides the header, nodes keep no count of the outputs an address has ever received, dust would let anyone exhaust an address, and every such output would carry the fingerprint.

## Removed in version 5

Decision 13 removes, because numbers fixed at birth make them unnecessary and they were most of version 4's complexity and of its Critical findings:
- the **allocator**, **grants** (messages and device cards), the owner's **tally**, **grant challenges** and **grant floors**, with their encodings, vectors and the grant ledger;
- the **date cap** A(t), the trusted pair (tₐ, Hₐ), the **date-cut recovery** and its two-day margin, and the separate R\* (now the ratchet);
- the cut by a new grant, and the order of cuts.

Version 4 (`cbc29b1ed`) holds them, for a future extension (for example a wallet that must add more devices than it has numbers).

Decision 17 replaces the rule of one reservation per device, key and period (one transaction of up to k signatures, which burned all k slots) and its reservation record (the greatest period p\* and the keys reserved in it): superseded 2026-12-16 by decision 17. Version 5 at `ea0f82146` holds them.

## Removed in version 6

Decisions 19 to 24 remove, from version 5 at `f2a0814a0`:
- the **date-only recovery** (a recovery with no trusted node answering, which added the date test's tolerance of 2,016 blocks to M), and the **averaged date test as a recovery bound** (it stays optional at signing, Extension D);
- the assumptions on S and G (the height a header may lie above the best chain, and the lag of T) and the claim that defeating the margin needs more than M blocks of forged work: the margin now rests on no reorganization deeper than M and a synced node (decision 19);
- the **plain counter chain** of `h − b` slots per device (decision 23);
- the **mandatory `sf-left`** of payment requests (decision 24);
- "lost" as an end of a device that frees its number (decision 21);
- in the refold, the **owner's day window** at a recovery (replaced by the date-and-hour window, decision 29) and **coinbase maturity as the basis for M** (now context only, decision 30);
- in the trust fold, the wallet path without any node (it now needs the chain check, decision 34) and the owner's choice between a UTC and a local statement of the time (decision 32).

## Review record

Objections not adopted, or made moot:
1. **Replacing the allocator** (Astra turn 8, Critical): moot: removed by decision 13.
2. **Grant provenance and replay** (turn 8, Critical): moot: removed by decision 13.
3. **The variant's primary as a fallback allocator** (turns 6 and 8): moot: removed by decision 13; the v8 editable backup is a separate option.
4. **The cost of forged headers** (turns 6 and 8): accepted risk (decision 4). Since version 6 recovery rests on no reorganization deeper than M (decision 19): see "Security considerations".
5. **Turn 10, the allocation Critical** (the owner's confirmed upper tally before release): moot: removed by decision 13.
6. **Turn 10, request to test interruptions in grant issuance** (skipped numbers, delayed grants): moot: removed by decision 13.
7. **Recommendation 1, margin of the cut by date:** moot: removed by decision 13.
8. **Recommendation 2, headroom and rate of the cap:** moot: removed by decision 13.
9. **Recommendation 3, a protocol-wide cap line:** moot: removed by decision 13.
10. **Recommendation 4, the tally at every grant:** moot: removed by decision 13.
11. **Recommendation 9, order of the cuts:** moot: removed by decision 13. Astra's preference for an intact ratchet on the same signer survives as the `max` in "State loss".
12. **Recommendations 6 and 11:** adopted as decision 15.
13. **Recommendations 5, 7, 8 and 10:** applied with Astra's conditions in Extensions C and B and in the profile table, pending Brian.
14. **Banked slots (decision 17):** one reservation per period is replaced by any unused slot of a started period after the cut, because the recovery argument needs only that every used slot lies in a period that had started; the record grows to one bit per slot.
15. **Two pools (decision 18):** adopted, with the split at the root of the tree rather than by even and odd index, so that each pool has its own shape; Astra's turn 12 keeps the root split (decision 23).
16. **A third pool** (an emergency pool indexed by restore number, for cheaper spending after a loss): rejected by Brian: "I think the three-way split is stupid. If a user is dumb enough to lose their counter, they shouldn't benefit from a back up, back up for cheaper spending that makes things much more complicated."
17. **Extension F** (planned-spend tree shapes): not added. The counter pool already gives an owner who keeps state the cheapest slots first, at any time, and the calendar pool stays a plain balanced tree: an owner who loses state gets no cheaper backup (Brian).
18. **Address capacity as a consensus rule:** rejected, for the reasons in Extension E.

Astra turn 12 (on version 5 at `f2a0814a0`, SHA-256 matched):
19. **Critical 1, 2, 9, the recovery proof:** her requirement A ≤ U for every earlier reservation, interrupted ones included, adopted in "Why it is sound". Her S, Δ, G inequalities not adopted (Brian, decision 19): M = 144 rests on no reorganization deeper than 100 blocks, with a synced node; the forged-work claim is deleted.
20. **Reject 2 as a guarantee** (the averaged date test cannot certify G): adopted: the date-only path is removed and the date is a sanity check only (decision 19).
21. **Her recovery text:** adopted verbatim in "State loss", with the date window, the sync check and V203 reconciled in "Periods, headers and the ratchet" (decision 19).
22. **Critical, subsequent loss:** her fix adopted verbatim as the recovery bound, `U = max(prior U, R, T + M)`, with the wait of 1 to P blocks from U (decision 20).
23. **Reject 5 for a missing device:** adopted: "permanently retired, with all sessions unable to resume", and an unaccounted-for device retires its number and migrates (decision 21).
24. **Important 3, 10–12, 15, birth:** her birth text adopted verbatim, with the role-encoded plate at birth (strawman) (decision 22).
25. **Support 10–12, interruption and banking:** her interruption text adopted verbatim; the next position per derived key, the verified cache and successor debit kept (decision 22).
26. **Important 4, 13, 14, 16, counter shape:** her hybrid shape adopted (decision 23): weekly 10 → 14, daily 13 → 17, merchant 17 → 21, service 21 → 25 counter slots at D = 4, all her figures machine-checked. The weekly figures are historical. Decision 45 replaces profile 0.
27. **The selector:** her text adopted verbatim in "Slots"; flags 2–6 kept provisional; verifier compatibility separated from permission to sign; D258's sentence kept (decision 23).
28. **Important 17, mandatory `sf-left`:** adopted: dropped; Extension E gives optional hints and keeps the header, with no guarantee; consensus counting stays rejected (decision 24).
29. **Important 6, the suite and byte 86:** adopted: the suite is decoded first; W, k and W·D·k are bounded before they multiply (decision 25).
30. **Important 7, scans:** adopted: completeness, the scan report, authenticated non-membership and stale issuance indices (decision 25); the former mnemonic layout was removed in v8.
31. **Important 8, allowances:** adopted in Extension C (decision 25).
32. **Her preference, 14 immediate weekly slots** (For Brian item 13): adopted with the shape (decision 23). Superseded for saver by decision 45.
33. **Three model transitions** (a falling best height, a second loss before the prior cut opens with a changed margin, a birth-loaded signer crossing its threshold with a partly used counter): added to the model of version 6.

Astra turn 14 (on version 6 at `e158a8b9d`):
34. **The lag case** (her one-day example of a node restored from a morning copy, which passes every check at T = A − 145): adopted. On the node path her minimal text is adopted verbatim (decision 28). The hour check refuses her example's tip, 22 h 15 min old (decision 29). The wallet path does not rest on the node (decisions 26 and 27).
35. **Coinbase maturity:** adopted: `COINBASE_MATURITY` limits the age of a spent coinbase and sets no maximum reorganization or lag; it is context for the policy choice M = 144 (decision 30).
36. **Ceiling F** (an optional, separately surviving, rollback-protected ceiling raised before each new start): not adopted; Brian's wallet ratchet (decision 26) replaces it in core. The wallet that builds every request is the separate store, and the request carries Q, whose coverage is trusted under decision 35. Her warning that a restorable copy repeats the problem is kept: a copy restored from an old backup gives no guarantee.
37. **The fourth model transition** (the node restored while the best height stays nondecreasing; lag 144 excluded, lag 145 reopened under the bare node rule, lag 145 excluded by a surviving F = A): added to the model, with the wallet ratchet in place of F, the hour window and the wallet path.

Brian's rulings of 2026-12-16 on For Brian 25 (decision 33):
38. **Option 2, a margin on the wallet path** (`U = max(prior U, R, Hwallet, T + M)` without the node check): not adopted: it loses the short wait and does not stop a host feeding old headers.
39. **Option 3, signer receipts** (an authenticated receipt of each Hwallet, kept by the wallet and shown at recovery): not adopted: it detects a forged Hwallet, not a deleted copy.

Astra turn 16, adopted in turn 17 (v7).

40. The signer receives an identity-bound Q. Separate the saved height Hwallet from the horizon W (decision 35).
41. Take the snapshot before checking T. Separate the active cut from the bound used on a second loss (decision 36).
42. Qualify the historical chain scan, preserve conflicting evidence and retain the transaction view requirement (decision 37).
43. Distinguish the timestamp, first possible acceptance and discovery time (decision 38).

## Rationale
- **Periods instead of counters.** A counter must be remembered, and a copy or a restore cannot remember it. A period is read from the chain, and no slot of a period that has not started can have been used, so a device that cannot remember cuts above the tip instead.
- **Banked slots (decision 17).** The recovery argument needs only that every used slot lies in a period that had started, and a banked slot does. So unused slots need not expire with their period: a saver who signs rarely can spend many outputs of one address at once (12 saver outputs would take 12 transactions over 44 weeks under one reservation per period), much as unused credit permits bursts in *Wallet Epochs* (V152). The cost is a larger record, kept under the same rollback protection.
- **Two pools (decision 18).** A device that has never lost state needs no calendar: BIP 363's own counter is safe for it, so it spends from its counter pool at once, cheapest first. Only recovery needs the calendar, so the calendar rules apply to the calendar pool alone. Splitting at the root lets each pool take its own shape. Because the counter pool's deepest slot is at the calendar depth, a counter signature never costs more than a calendar one, and every leaf stays within BIP 363's 32-bit node index. The split costs one level on every calendar signature (16 or 17 B), and `2^b·C` more leaves of key generation (31.25% more in profile 0 at D = 2, less in the others). An owner who loses state gets no cheaper backup (Brian: no third pool).
- **The counter shape (decision 23).** A plain chain gives `h − b` slots. The hybrid keeps the first `r − t` chain leaves and puts `2^t` leaves at the calendar depth. For saver at D = 2 the first two sizes agree. Keeping two chain leaves allows eight more at depth 7, giving ten counters. Keeping three gives only seven counters. Key generation grows from 76 to 84 leaves, about 10 ms. For twelve fresh signatures from epoch start, ten counters and two calendar signatures total 7,616 B after 28 days, against 7,568 B after 140 days with six plain-chain counters and six calendar signatures. This assumes a device eligible for both pools and all required unlocks.
- **Device numbers fixed at birth.** Each spare covers one activation. Retiring or losing a number cannot replenish the sequence. The last entry preserves access to the stateless path subject to its policy and budget.
- **The header unlock.** It makes the ratchet a bound on every period in which the device ever used a slot, so one protected value serves for recovery, and moving a device into a future period costs proof of work.
- **The wallet ratchet (decisions 26 and 27).** A wallet that durably covers every request under the right identity supplies an upper bound on all earlier starts. A recovery with confirmed copies then needs no margin and no reorganization assumption for that inequality. The latest validated tip can already unlock a new period because U was frozen before the check. A restored copy can be stale, which is why the owner must confirm the copies and the chain check screens them.
- **Trusting the node (decision 31).** A node can mislead by omission at no cost. A fresh authenticated reply can describe an old chain. The independently stated hour screens the timestamp. Everyday unlocks depend on validated headers. The current transaction view, including unspentness, still requires local validation or an authenticated trusted node under V197–199.
- **Wallet trust and the chain check (decisions 33 and 34).** A start above Hwallet visible in the authenticated scan refutes the wallet copy. A payment that never confirmed or was disconnected can escape the scan. So can a reservation interrupted before a signature exists. A margin cannot repair misattribution of requests, and receipts cannot establish that no receipt was deleted.
- **The margin M (node path).** A device recovering in place without a wallet copy knows that its earlier reservations required headers. M budgets for two ways a header can lie above the tip the replacement sees: a reorganization, and the lag of a node that reports itself synced. M = 144 is a policy choice (Brian, decision 19). Coinbase maturity (100 blocks) and the reorganization history are context for it, not a bound (decision 30). The node checks and the hour window are screens, not proofs (Astra, decision 28).
- **The recovery bound (decision 20).** A ratchet covers only its own device's starts. A cut inherited from an earlier recovery can be higher, so the bound keeps the greatest, and a second loss before that cut opens cannot reopen its slots.
- **Four profiles in two bits.** An account selects one of four schedules. The policy needs four independent bits to express any of the 15 nonempty subsets. A derivation path for one account says nothing about the other permitted accounts.
- **What this replaces in *Wallet Epochs*:** the block-height allowance, bounded recovery (mode 1), "restored keys are stateless only" (a restore waits instead) and signer-drawn branch labels. Kept: registration, network separation (V112), transaction policy, chain evidence, V160–168 and migration.

### Three choices for review

1. **How often should a saver get a new slot?** We propose one slot per device every 4,032 blocks (about 28 days), for 32 periods and two devices. A calendar signature takes 644 bytes, down from 725 bytes in the earlier weekly design with 512 periods and four devices. A smaller tree yields smaller signatures, but the wallet must switch to a fresh key for new addresses more often. At 596 bytes, a key has room for just eight calendar slots. With two devices that covers about 112 days.
2. **Are 236 random bits enough?** This proposal keeps 24 words. The role and birthday take 20 bits, leaving 236 independent random bits. The checksum adds no entropy. If the role and birthday are known, an ideal [Grover search](https://csrc.nist.gov/projects/post-quantum-cryptography/faqs) through 2²³⁶ possibilities takes about 2¹¹⁸ queries, below a 128-bit quantum search target. This estimate concerns seed search alone. For a 2¹²⁸ query scale, keep 256 random bits by storing the metadata separately or using a **26-word phrase**. Its 286 bits fit 20 metadata bits, 256 random bits and a 10-bit checksum. [BIP 39](https://bips.dev/39/#generating-the-mnemonic) stops at 24 words, so 26 would require a dedicated importer.
3. **Should device counts also go in the words?** The current proposal keeps the counts in the policy backup. Each profile’s device count enters key derivation. Changing it changes the addresses for that profile, so a wallet missing the count must try each possible value. In the [one-year example](#discovery-backup), the words give the wallet its birthday. Trying every device count takes about 197 days of key generation on the modeled signer. Trying just the four defaults `(2, 4, 4, 4)` takes about 5 days. The original counts `(2, 4, 0, 0)` cut that to about 29 minutes because the zeros tell the wallet to skip the merchant and service profiles. Encoding all four counts in the 24 words would require a new format and take 16 bits, leaving 220 random bits. Alternatively, a format allowing at most 8 devices per profile would cut this to about 55 days, and a limit of 4 to about 14 days, without spending any random bits. Recovery must use the limit in force when the wallet was created. Keep the policy backup either way.
## Security considerations
- **Forged future headers (decision 4).** A device shown headers more than M blocks above the best chain can use slots of a period the same device after losing its ratchet will later use again, on the node path. That repeats a slot. On the wallet path it cannot: the wallet must have saved Hwallet at least that high. Forging them costs the work of those blocks at the validated targets, and is cheaper where the signer holds no trusted time. Extension D catches gross cases at signing.
- **Withheld headers.** A host can hold back blocks at no cost. That is why a node-path recovery without an intact recovery bound needs a fresh authenticated response from the enrolled node, synced, and matches its tip hash (decision 19).
- **A stale node.** A node can report itself synced after restoration while it still lacks newer headers. The owner’s hour screen rejects the 22 h 15 min timestamp gap in the earlier example. No upper bound on discovery age or block lag follows. A stale node can also hide a later signature from the chain check. Retain the separate recovery assumption even when all mandatory screens pass.
- **The wallet path trusts the wallets** (decision 33). A wallet that loses a saved height, a stale concurrent write, or a request that takes another recipient’s height can break the bound. Even an honest wallet cannot prove that every later request path preserved its height. The owner must account for the whole history. A value in the request cannot by itself advance R.
- **Two devices on one number.** The sequence relies on one exclusive assignment per number. Reusing a backup line, forgetting to edit the plate or copying a device can make two signers choose the same slot. A chain scan cannot see unpublished reservations. A header proves no exclusivity.
- **The counter pool trusts the record and the owner.** A rolled-back counter, two devices on one number, or an owner who confirms a used number as fresh repeats a counter slot at once, with no wait to absorb it (decision 11). A device that is not sure its records cover its number's whole life uses the calendar pool.
- **Rolled-back device state** is covered only when detected. A device that cannot tell it was rolled back is outside this design, as for BIP 363. An undetected rollback of a slot record offers again every slot used since the copy, in any started period.
- **Interruptions.** A commit consumes its slots; only an exact cached result is sent again.
- **Monitoring.** A wallet with the public keys SHOULD warn of: a stateful signature from a period later than its confirming block; two signatures at one slot; a counter slot used after its number's device lost state or was replaced; a number the owner did not write down; more stateful signatures from one number than the owner recalls. On a confirmed anomaly, move the affected funds statelessly.
- **Privacy.** A visible slot reveals, with D, e and the profile, the device number and the slot's period, which with banking need not be the period of signing; where slots are used lowest first, it shows how many slots of that key the device has used. A counter slot shows the device number, how many counter slots of that key the device has used, and that the device has never lost state. Policy backups reveal the accounts and so the profiles. The birthday in the first two words can reveal a 2,016-block creation interval. Keep the whole phrase private. Extension E's optional hints reveal the profile and the key epoch; its header is a fingerprint.
- **Stateless cost.** 5,777 bytes per input. The wallet SHOULD show the fee before approval.
## Backwards compatibility
Only the canonical role-encoded phrase or an ordinary mnemonic uses BIP 39 directly. A generic importer has no role enforcement. The role-encoded phrase has no version field. A later layout requires a new, explicitly selected format. Bind that choice in the authenticated wallet policy. Do not infer it from the words. Never silently convert a phrase or registration. Registration version 4 distinguishes the count vector from earlier single-count records. No version bits are added to the mnemonic. The key derivation label remains `WalletEpoch/v2`. Registration never resets existing key history. BIP 363 still needs the changes listed above.
## Open questions
1. The hour window and its time-zone conversion, the request field and its assigned PSBT type, the chain check's scan, and the authentication of the enrolled node (V199). Items 30–32 cover request transport, the recovery display and scan restart strategy.
2. The profile values, and measurements for profiles 2 and 3.
3. The descriptor grammar and export authentication (BIP 380, 388, 389).
4. The candidate derivation and its vectors.
5. Integration: the rules of *Wallet Epochs* at `8d374dfa` to remove or rewrite (Astra's maps, turns 6 and 8).
6. A Lean proof of the recovery bound with the recovery-bound history, beyond the exhaustive model (Astra's Recovery.lean proves the conditional height bound).
7. The two-pool shape flags and the leaf selector, with BIP 363's authors.
## Decision history
> **Brian's decisions** (1–11 of 2026-12-15, 12–47 of 2026-12-16):
> 1. This design is folded into *Wallet Epochs*, in its existing repository, as that BIP's **only** slot model. It replaces the per-key counter.
> 2. A 4-bit profile spans the range from a long-term holder to a high-volume service. *The 4-bit width is superseded 2026-12-16 by decision 14.*
> 3. Device numbers are assigned when the wallet is created. Afterwards, one signing device, the **allocator**, grants numbers. *"Afterwards, one signing device, the allocator, grants numbers": superseded 2026-12-16 by decision 13.*
> 4. A signer's marks ratchet forward on proof-of-work headers. The owner's knowledge of the date is a trusted input. The cost of forging future headers is an accepted risk. *"The owner's knowledge of the date is a trusted input": limited 2026-12-16 by decision 31: the owner's date, hour and time zone are only the node's sanity check.*
> 5. The SHRINCS BIP (BIP 363) is not asked to change. This document states what would have to change in it.
> 6. The grant count may be kept in every policy backup, updated by the allocator, and is trusted only as a floor. *Superseded 2026-12-16 by decision 13.*
> 7. The variant with metadata in the seed phrase is kept. Human-in-the-loop rules are part of the design. *Kept in reduced form by decision 13: Extension B.* Updated by decisions 40 and 41.
> 8. The profile is the low 4 bits of the account number (account = 16·pool + profile). One seed can hold several spending types at once. D is chosen once per seed. *"Low 4 bits" and "16·pool": superseded 2026-12-16 by decision 14.* *The choice of D once per seed is superseded by decision 47.*
> 9. **Every enrollment attempt counts as a grant**, whether or not it succeeds, and the owner counts attempts. An organization MAY split the duty between two people: one dispenses grants, the other loads the seed onto exactly one device. *Superseded 2026-12-16 by decision 13.*
> 10. **Timestamps correlate with wall time poorly at any moment, but well when averaged over many blocks.** Wall time inferred from block height is used only with care and conservative margins. Headers help.
> 11. **Seed holders are trusted.** Anyone holding the seed either follows the rules, or the seed is as good as stolen. This is accepted.
> 12. A short summary comes first, then a short normative core, then add-ons as clearly marked OPTIONAL sections.
> 13. Every device number is fixed at wallet birth, with spare numbers written down then. There is no allocator, grant, tally, grant challenge or grant floor. Recovery after state loss waits for the next period after the verified tip (relying on decision 4). The date-cut recovery is dropped.
> 14. Four profiles in 2 bits: profile = account mod 4. An optional extension lets longer profile bits describe budgets by formula instead of by table. *Decision 39 limits this draft to the four table profiles.*
> 15. Change from old inputs and interrupted signing follow Astra's turn-10 positions ("I agree with your recommendations for 6 and 11").
> 16. A recovery checks the verified tip against the owner's confirmed date (the view must fall in the range of heights acceptable for that date) and against the tip header of the owner's trusted node. The owner is trusted (decision 11). ("we solved it already by asking user for date and trusting user and comparing date to range of acceptable block heights for range and comparing to trusted node chain tip header") *"(the view must fall in the range of heights acceptable for that date)": superseded 2026-12-16 by decision 19.*
> 17. **Banked slots.** A device may use any unused slot of its own device number, in any period that has already started (proven by a validated header) and that lies after its last cut. Unused slots stay available (banked) to the device that holds their record; a device that forgets takes the recovery cut and forfeits every slot in a period at or before it. This replaces one reservation per device per period. ("This idea is sound. Fold it in to v5")
> 18. **Two pools.** Each device number's slots of a key form two disjoint pools: a **counter pool**, used at any time, in order, only by a device whose record covers its number's whole life, and forfeit for good at any loss of state; and a **calendar pool**, to which the calendar rules (banking, cuts, recovery) apply. There is no third pool. ("I think we should split it up by even an odd reserving some for the case where we never lose the counter and reserving the other half for cases where we do lose the counter; there is no reason to make a user wait until the expected time of spending if they never lost state.")
> 19. **Recovery check.** No mainnet reorganization has reached 100 blocks, and coinbase maturity rests on the same fact (`COINBASE_MATURITY = 100`); M = 144 exceeds it, and that is the basis for M. A recovery without an intact recovery bound requires a fresh, authenticated response from the enrolled validating node, bound to the recovery challenge, that shows the node synced. The owner's UTC date is a sanity check on the time of the node's tip. The date-only path is removed, and Astra's risk-budget inequalities (S, Δ, G) are not adopted. ("Convert date to sanity check. Ignore the risk score idea. A 100 block reorg has never occurred. In fact, that is why 100 blocks was chosen for maturing the Coinbase.") *"and coinbase maturity rests on the same fact (`COINBASE_MATURITY = 100`); M = 144 exceeds it, and that is the basis for M": superseded 2026-12-16 by decision 30. "The owner's UTC date is a sanity check on the time of the node's tip": superseded 2026-12-16 by decision 29. "A recovery without an intact recovery bound requires" the node: limited 2026-12-16 to the node path by decision 27.*
> 20. **Second loss.** The protected recovery bound is bound to seed identity, network and device number, and a later cut is `U = max(prior U, R, T + M)` (Astra's turn-12 fix, adopted verbatim in "State loss").
> 21. **Missing device.** Only a device that is destroyed, wiped, or permanently retired, with all sessions unable to resume, frees its number. An unaccounted-for device retires its number, and the wallet migrates per V253–259 (Astra's "Reject 5").
> 22. **Birth and banking.** Astra's two turn-12 texts are adopted verbatim: a confirmed fresh device at birth keeps authenticated empty counter state across its one-time calendar threshold, which is not a loss cut; and an interrupted reservation releases nothing.
> 23. **Counter shape.** Astra's hybrid: `r = h − 1 − b`, `t = min(3, r)`, `C = r − t + 2^t` counter slots per device, with her leaf selector, padding included. Shape flags 2–6 stay provisional.
> 24. **Address hints.** `sf-left` is no longer core. Extension E becomes an optional BIP 321 hint of nominal calendar slots per device and the height at which new slots stop opening, with no remaining-balance or spendability guarantee, and keeps the optional witness-program header with the same wording. Consensus counting stays rejected.
> 25. **Items 6–8.** Astra's turn-12 texts are adopted as written: the suite is decoded first; scans are reported exactly, with authenticated non-membership; allowances are bound to the profile and period.
> 26. **Wallet ratchet.** Every wallet that sends signing requests keeps a copy of the ratchet, the wallet ratchet Hwallet, for each seed, network and device number. Before it sends a request it durably raises Hwallet to at least its validated tip and puts the covered height Q in the request; the signer refuses a calendar slot whose period starts above it, so Hwallet bounds every start ever used, interrupted reservations included. At a load, restore or recovery the signer takes the greater of its own values and Hwallet; a recovery takes the highest copy of all wallet instances, and a copy restored from an old backup gives no guarantee. Astra's optional ceiling F is not adopted. ("keep a copy of the ratchet in the wallet and signer compares its ratchet with wallet ratchet and advances its ratchet whenever it detects its ratchet is behind"; with the write-ahead and both directions: "Yes, fold")
> 27. **No margin with a confirmed wallet copy** (strawman, for Brian). Where the owner confirms that the wallet copies are complete and current, a recovery uses `U = max(prior U, R₀, Hwallet)`, with no margin and no node check. The counter pool is still forfeit, and the predecessor must still be retired. Otherwise the recovery takes the node path (decision 28). *"(strawman, for Brian)": resolved 2026-12-16 by decisions 33 and 34. "and no node check": superseded 2026-12-16 by decision 34.* R₀ denotes the pre-check ratchet (decision 36).
> 28. **Node path.** Without a confirmed wallet copy (for example a seed-only restore), the node checks and `U = max(prior U, R₀, Hwallet, T + M)` with M = 144 stay, and Astra's turn-14 text states the assumption they rest on and what to do when it cannot be accepted. *"Without a confirmed wallet copy": extended 2026-12-16 by decision 34 to a copy that the chain check finds stale.* R₀ denotes the pre-check ratchet (decision 36).
> 29. **Hour check.** The owner confirms the current UTC date and hour (or local time and zone), and the node's tip timestamp must lie in a window around it, or the device refuses and retries later. It replaces the day window. The timestamp limitation is clarified by decision 38. ("Hour confirmation is approved, but recognize limitation of timestamp in block to something like a 2 hr window") The window's values are a strawman. *"The owner confirms the current UTC date and hour (or local time and zone)": superseded 2026-12-16 by decision 32.*
> 30. **Coinbase maturity.** `COINBASE_MATURITY` limits the age of a spent coinbase and sets no maximum reorganization or lag; with the reorganization history it is context for the policy choice M = 144, not a bound (Astra, turn 14).
> 31. **Node trust.** A node is only ever trusted, that is, relied on to rule out a repeated slot, when it passes the sanity check of the owner's statement of the local date, hour and time zone (steps 1 to 4 of the full recovery check, "State loss"). Only recovery relies on a node that way: its tip on the node path and at a birth threshold, and its chain in the wallet path's chain check (decision 34). The signer validates headers itself for everyday unlocks. The current transaction view is separate (decision 37). The owner's date alone never establishes a recovery bound. ("The node is only ever trusted when it passes the sanity check established by asking the user what today's date is."; "Date and hour and time zone!")
> 32. **Local date, hour and time zone.** The owner always states the local date, hour and time zone; the device converts them to UTC and applies the window of decision 29, whose values stay a strawman, with the two-hour future limit at validation. It replaces "the current UTC date and hour (or local time and zone)".
> 33. **Wallet trust** (For Brian 25, option 1). The wallet path trusts the owner's wallet instances as the node path trusts the owner's node (decision 11): they are the owner's equipment, confirmed by the owner at recovery, and any doubt sends the recovery to the node path. "The host is not trusted" (V49) still holds for everyday signing: a wrong Hwallet cannot advance the header ratchet. It can preclude later wallet recovery (decision 35). The one exception is the wallet-path recovery that the owner opts into. A margin on the wallet path (option 2) and signer receipts (option 3) are not adopted (Review record).
> 34. **Chain check.** Before the wallet path is used, the device (or a wallet) checks Hwallet against the chain through a node that passes the check of decision 31: every stateful signature of this seed, network and device number visible on chain reveals its slot, and if any such slot's period starts above Hwallet, Hwallet is stale and the recovery takes the node path. It catches a stale copy, for example an old phone backup restored silently, when a later start above Hwallet is visible in the checked scope. It cannot see a signature never broadcast.
> 35. **Signer binding.** Every calendar request height must be covered by an atomic durable write for that identity. A device number alone is ambiguous across seeds. Bind the request after combination or separate recipients. Any doubt about historical coverage rules out the wallet path.
> 36. **Frozen cut.** Freeze the recovery inputs before the check. Use the new header ratchet for unlocks and persist a separate upper bound for the next loss. Only the node path adds T + M to the loss calculation.
> 37. **Chain evidence.** Screen the historical spends in the authenticated scope at a single tip. Retain contradictions. A clean scan cannot prove the copies complete. Header unlocks and the current transaction view have different evidence requirements.
> 38. **Hour screen.** Keep the owner's hour check. Interpret the result as a timestamp interval. It establishes neither discovery time nor synchronization. Preserve fractional offsets, disambiguate repeated hours and ask again for a nonexistent hour.
> 39. **Enabled spending profiles.** Choose one or more of the four profiles at wallet creation. The selection is fixed. Selecting all four is allowed. Each account still chooses one of them by its low two bits.
> 40. **Seed and policy.** No spending profile bits in the seed. Keep the enabled set with the registered wallet policy. The recovery information that changes from one backup to the next belongs inside the 24 words.
> 41. **Recovery sequence.** Role 0 is the canonical stateless backup. Roles 1 through 15 designate devices. The owner can keep successive role-encoded phrases or advance a single plate (“pseudo-stateful” recovery). No repeated number on a fresh load, even after retirement. Copying a phrase or forgetting an edit can defeat separation. This replaces the backup layout and fresh-load number reuse in decisions 7, 13, 21 and 22. The bit layout, display and enrollment details are proposals for review.
> 42. **Recipient identity.** A wallet request must identify one signer within a policy. Two cosigners can share a policy identifier and the same device number.
> 43. **Mainnet birthday.** Restore a 16-bit creation-height group to every role-encoded phrase. Mainnet groups have 2,016 blocks. All ones means unknown. Other networks ignore it for scanning. D stays in the registration. The random suffix follows decision 46.
> 44. **Design overview.** Present the three spending conditions, comparison table and phrase layout before the summary. Keep the safety conditions explicit.
> 45. **Monthly saver.** Profile 0 opens one slot every 4,032 blocks for 32 periods per key and device. Use D = 2 as the saver default. The half-horizon epoch rule remains in force.
> 46. **Unversioned phrase.** Use 4 role bits, 16 birthday bits and 236 random bits. Select the format explicitly.
> 47. **Counts per profile.** Roles span the largest enabled count. Each profile admits only its own prefix of the shared sequence. Saver uses 2 and the other profiles use 4 by default.
>
> **Changes in version 10.** The monthly saver replaces the weekly profile. The role-encoded phrase has no embedded version. Its birthday now ends in word 2. Registration version 4 binds per-profile device counts.
>
> **Changes in version 8.** The proposed 92-byte record binds the allowed profiles. The account selects the active profile. Extension B carries a role inside the words. Only the role changes between plates, together with the mnemonic checksum. A worked example shows three devices using separate leaves of the same key.
>
> **Changes in version 7.** Hwallet now names the saved height and W only the horizon. The request carries a signer-specific height Q. A worked daily example distinguishes the current cut from the next-loss bound. The hour screen has explicit endpoints and a separate conditional bound on acceptance time.
>
> **Changes in version 6.** Recovery rests on the reorganization limit and a synced enrolled node; the owner's date is a sanity check, and the date-only path is removed (decision 19). A protected recovery bound covers a second loss (decision 20). A missing device retires its number (decision 21). Birth and interrupted reservations follow Astra's texts (decision 22). The counter pool takes Astra's hybrid shape, 14 to 25 slots per device at D = 4 (decision 23). The payment-request hints and the address header are optional and carry no guarantee (decision 24). Suites, scans and allowances follow Astra (decision 25). Refolded with Astra's turn 14: every wallet saves a wallet ratchet before each signing request, and the signer never uses a slot above it (decision 26); confirmed copies permit zero margin subject to the chain check (decisions 27 and 34); otherwise the node path keeps M = 144 under Astra's stated assumption (decision 28); the owner confirms the hour, not only the date (decision 29); coinbase maturity is context for M, not a bound (decision 30). Refolded again with Brian's rulings 31–34: a node is trusted only after the owner's date, hour and time zone check it, and only recovery relies on one (decision 31); the owner states the local date, hour and time zone (decision 32); the wallet path trusts the owner's wallets as the node path trusts the owner's node (decision 33); a chain check sends a stale wallet copy to the node path (decision 34). See "Removed in version 6".
>
> **Changes in version 5.** Restructured (decision 12). The allocator, grants, tally, cards, floors, date cap and date-cut recovery are removed (decision 13; see "Removed in version 5"). R\* is folded into the ratchet: every reservation now needs a header at its period's start, so the ratchet bounds every reserved period. Four profiles with power-of-two budgets (decision 14; Astra's recommendation 10). Change and interrupted signing per decision 15. The seed-phrase variant keeps a fixed device number per plate (decision 7, reduced). Vectors recomputed for account 1. Banked slots (decision 17) replace one reservation per period, with a slot record per key. Two pools (decision 18) add a counter pool beside the calendar pool, and Extension E states an address's capacity.
>
> **For Brian** (each open item is a strawman in the text; resolved items are kept, marked, for the record):
> 1. The recovery margin M = 144 blocks. *Resolved 2026-12-16 by decision 19.*
> 2. The owner's date test as the only bound on a recovery where no trusted node answers. *Resolved 2026-12-16 by decision 19: that path is removed.*
> 3. Every device that did not generate the seed waits once before its first stateful signature, including devices loaded at birth. *Resolved 2026-12-16 by decision 22: at birth the wait is a one-time calendar threshold, not a loss cut.*
> 4. The four profiles' values.
> 5. A lost device's number may be reused after the wait, but a device that may be exposed still requires migration to a new seed (V253–259). *Resolved 2026-12-16 by decision 21: only a destroyed, wiped or permanently retired device frees its number; an unaccounted-for device retires it.*
> 6. Extension A: the 16-bit parametric layout under suite 2, its time units, and the families 2^n, 10^n, n² and n (log n is not included). Astra's conditions adopted by decision 25; the layout itself stays strawman.
> 7. Extension B. Scan conditions adopted by decision 25 still apply. *Resolved 2026-12-16 by decision 40 and decision 41. Keep the role in the words and the profiles in policy.*
> 8. Extension C: allowances counted per chain period, so an unattended signer needs no clock. Astra's conditions adopted by decision 25; the allowance classes stay strawman.
> 9. Header timestamps are checked against a trusted time only where the signer holds one (as in version 4). Without one, the ratchet rests on proof of work alone, which relaxes V203, and an owner's date bounds header timestamps only by the end of that day plus 2 hours.
> 10. A device SHOULD use its banked slots lowest first (oldest period first). *Resolved 2026-12-16 by decision 22 (Astra supports it).*
> 11. Banked slots of a key stay usable after its horizon ends, by the device whose record is intact; a device whose cut lies past the horizon spends that key statelessly. *Resolved 2026-12-16 by decision 22 (Astra supports it).*
> 12. A slot record MAY use any encoding that never shows a used slot as unused, such as one next-slot position per key (6 to 21 bits). *Resolved 2026-12-16 by decision 22 (Astra supports it, with one exclusive position per derived key).*
> 13. The pools split at the root of the tree (one address bit), not by even and odd index, so each pool has its own shape. Each pool is half the tree, but the counter pool holds only C slots per device (10 to 25 at D = 4), not half the slots. A single UXMSS chain with as many slots as the calendar pool would put most of them deeper than a calendar slot, and in profiles 2 and 3 past BIP 363's 32-bit node index; that holds for the chain, not for every shape with cheap first slots (Astra). The alternative was a balanced counter pool of `W·k` slots per device (your even and odd split), with the same signature size as a calendar slot, no cheap first slots and twice the key generation. *Resolved 2026-12-16 by decision 23.*
> 14. The counter pool's shape: one BIP 363 UXMSS chain per device number in version 5, Astra's hybrid in version 6; its deepest slots are at the calendar depth, so a counter signature never costs more than a calendar one. A device takes its counter slots before its banked calendar slots. *Resolved 2026-12-16 by decision 23.*
> 15. Who may use the counter pool: the generating device, or a device loaded at birth whose owner confirms its number has never been used. A spare number entered later uses the calendar pool only, even if it was never used. A device loaded at birth on the owner's confirmation still waits once for its calendar pool (item 3). *Resolved 2026-12-16 by decision 22.*
> 16. BIP 363 shape flags `2 + b` (2 to 6), one for each device split b, for the two-pool tree; provisional (decision 23).
> 17. Extension E: the hint names `sf-slots` and `sf-until`, the 3-byte budget header (version 2 bits, profile 2, D 4, key epoch 16) and its version 0. Both are optional and carry no guarantee (decision 24).
> 18. The owner's date window at a recovery: the node's tip header's timestamp lies from 2 hours before the start of the owner's UTC day, inclusive, to 2 hours after its end, exclusive. *Resolved 2026-12-16 by decision 29: the date-and-hour window replaces it (item 26).*
> 19. A node cut off from its peers can still report itself synced (`initialblockdownload` false, `blocks` equal to `headers`); the owner's date then catches only a lag of more than about a day. The strawman adds no further check (decision 19). *Resolved 2026-12-16 by decision 29: the hour screen tests the timestamp only (decision 38). The wallet path also requires a screened chain check (decision 34).*
> 20. A device loaded at birth sets its one-time calendar threshold like a cut, `U = T + M`, with the full recovery check (the enrolled node and the owner's date, hour and time zone; decision 31), keeping its counter state.
> 21. Loading a role-encoded plate. *Resolved 2026-12-16 by decision 41. Only confirmed original setup receives birth treatment. A fresh recovery takes a new number.*
> 22. The wallet path (decision 27): with wallet copies the owner confirms complete and current, `U = max(prior U, R₀, Hwallet)`, with no margin and no node check. *Resolved 2026-12-16 by decision 33 (no margin: option 2 is not adopted) and decision 34 (the chain check replaces "no node check").*
> 23. The single-recipient prototype field after combination (decision 35): a PSBT global proprietary field, `PSBT_GLOBAL_PROPRIETARY` (0xFC), identifier `WalletEpoch`, subtype 0, key data the device number (one byte, internal index d), value Q covered by Hwallet as a 32-bit little-endian unsigned integer; a request without it gets no calendar slot. BIP 174 says the proprietary type "is not to be used by any public specification", so a final version needs an assigned PSBT global type.
> 24. Hwallet opens no slot: the signer raises its own ratchet only by validated headers, and takes Hwallet only into its cut and recovery bound; the node path takes Hwallet into its max as well.
> 25. The wallet path trusts every wallet instance it counts like a seed holder (decision 11): a wallet that sends a Q it did not durably cover first defeats it. A wallet on a host the owner does not trust that far gives no wallet copy, and the recovery takes the node path. *Resolved 2026-12-16 by decision 33: option 1; a margin on the wallet path (option 2) and signer receipts (option 3) are not adopted.*
> 26. The hour window (decision 29): the tip header's timestamp lies from 3 hours before the start of the owner's stated hour, converted to UTC (decision 32), inclusive, to 2 hours after its end, exclusive.
> 27. Time conversion uses the actual UTC offset, including fractional hours. Repeated hours require disambiguation and nonexistent hours require a new answer. *Resolved 2026-12-16 by decision 38.*
> 28. Scan historical spends for all keys of the authenticated registrations, including fully spent keys. Missing coverage cannot pass. *Resolved 2026-12-16 by decision 37.*
> 29. Extension D may compare an owner's date with locally validated headers. The date alone cannot establish a recovery bound. *Resolved 2026-12-16 by decision 37.*
> 30. Prefer an authenticated per-signer envelope after PSBT combination. Decision 42 requires a particular signer. The transport and exact encoding remain strawmen.
> 31. Display the first eligible start, the current cut and the next-loss bound separately, with a distinct exhaustion message (strawman).
> 32. For a chain change during a scan, restart from the last independently verified common checkpoint or rescan the entire authenticated range (strawman).
## Reference figures
Signature sizes follow `531 + 16h + ceil(h/8)` at depth h. Figures use the ESP32-P4 model at D = 4 unless marked. At depth 4 a 596 B calendar signature allows at most eight calendar slots per key, four per device at D = 2. With monthly slots that covers 112 days per key and only two periods between new epochs. This short recovery window is why the saver keeps 32 periods. A counter signature can be smaller because its leaf can be shallower.

| Tree | Stateful signature | Key generation |
|---|---|---|
| saver, depth 7 (D = 2) | 644 B | 0.8 s |
| saver, depth 8 (D = 4) | 660 B | 0.9 s |
| two pools, depth 10 | 693 B | 1.4 s |
| two pools, depth 15 | 773 B | 20.9 s |
| two pools, depth 17 | 806 B | 81.2 s |
| two pools, depth 19 | 838 B | 5.4 min |
| two pools, depth 23 | 902 B | 1.4 h |
| first saver counter slot, depth 3 (D = 2) | 580 B | none |
| first counter slot, depth 4 | 596 B | none |
| stateless | 5,777 B | none |

Records per device for one key: one bit per calendar slot of its number (`W·k` bits), the next-slot position that MAY replace it (one value from 0 to `W·k`), and the counter (one value from 0 to `C`, here at D = 4).

| Profile | Slot record per key | Per 1,000 keys | Next-slot position per key | Per 1,000 keys | Counter per key |
|---|---|---|---|---|---|
| 0 | 32 bits (4 B) | 4,000 B | 6 bits (1 B) | 1,000 B | 4 bits (1 B) |
| 1 | 4,096 bits (512 B) | 512,000 B | 13 bits (2 B) | 2,000 B | 5 bits (1 B) |
| 2 | 65,536 bits (8,192 B) | 8,192,000 B | 17 bits (3 B) | 3,000 B | 5 bits (1 B) |
| 3 | 1,048,576 bits (131,072 B) | 131,072,000 B | 21 bits (3 B) | 3,000 B | 5 bits (1 B) |

## Prior art on time-bound keys
- A. Buldas, R. Laanoja and A. Truu. [A Server-Assisted Hash-Based Signature Scheme](https://eprint.iacr.org/2019/671). NordSec 2017, LNCS 10674, pp. 3–17, [Springer, 2017](https://doi.org/10.1007/978-3-319-70290-2_1). In the original BLT scheme, a time stamp proves use within the assigned time slot. The same key can sign several messages simultaneously in that slot. See the [introduction](https://eprint.iacr.org/2019/671).
- A. Buldas, R. Laanoja and A. Truu. [A Blockchain-Assisted Hash-Based Signature Scheme](https://eprint.iacr.org/2019/672). NordSec 2018, LNCS 11252, pp. 138–153, [Springer, 2018](https://doi.org/10.1007/978-3-030-03638-6_9). Sections 3.2 and 3.4 distinguish the original time-bound keys from the later design, which uses one-time keys in sequence as needed.

This proposal combines those ideas with a Bitcoin wallet’s recovery rules. The signer validates Bitcoin block headers to determine when a calendar slot first becomes usable. Each slot permits one signature. An unused slot stays available across periods until spent or forfeited at recovery. The wallet assigns disjoint slots to devices, applies a cutoff after state loss and can encode the device role in the seed phrase.
