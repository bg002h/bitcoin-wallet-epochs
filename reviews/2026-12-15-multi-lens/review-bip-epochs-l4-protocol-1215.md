**⚠ 3 Important findings, no Critical: next-block eligibility is not a defined test (l4-1); the chain context has no carrier or trust anchor and the PSBT claim does not hold (l4-2); the receive/change pair rule is weaker than BIP 388/389 (l4-3).**
# review-bip-epochs-1215, lens l4: Bitcoin protocol and wallet practice (round 1)
Reviewer model: Fable 5.2 (claude-fable-5-2), max effort. One of six parallel lenses; this report covers lens l4 only.

Target: the draft BIP "Wallet Epochs for Stateful Signatures" by bg002h, repository `bitcoin-wallet-epochs` at commit
5af0ff3d1d4fb6b00b9a3cfcbd5ed3d479da5bf0. Line numbers are lines of `bip-XXXX.md` at that commit unless a file is named.

The lens question: is every Bitcoin-protocol statement and requirement in the draft correct, and can real wallets
implement it?

## Answer in brief

The protocol statements are almost all correct. This review checked them against primary text or against a running
node wherever that was possible, and found one wrong citation (l4-14), one example whose stated cause cannot occur on
mainnet (l4-8) and a handful of statements that need a condition added (l4-5, l4-9). Several subtle points are right:
"A nonzero locktime alone does not imply a future payment", the limits of header and inclusion proofs, and the refusal
to let ignorable BIP 393 annotations carry a signing restriction.

The requirements are a different matter. Three of them cannot be implemented interoperably as written:

1. "Eligible for the next block" names at least three different tests (l4-1).
2. Every signature needs chain data (a height, a median time, input state) that no PSBT field carries, from a party the
   record does not name, over a channel that the PSBT Signer role does not have. The draft says no PSBT change is
   required. For any signer that is not co-located with a node, that is not so (l4-2).
3. The receive and change descriptors are tied together by byte inequality only. BIP 388 and BIP 389 already solve the
   pairing, and the draft uses neither (l4-3).

None of these lets a careful implementation reuse a one-time index or lose funds. They mean that two careful
implementations will not agree, which is the thing an interoperability BIP exists to prevent.

## Method

- Sources were fetched as raw text and searched with `grep`; nothing here is quoted from memory. The list with commits is
  in "Sources" at the end.
- Consensus and policy behaviour was executed on Bitcoin Core regtest, with offline nodes and private data directories.
  The binary is Bitcoin Core 31.1, because the 30.0 release binaries have been withdrawn (l4-16). The functions that
  matter (`IsFinalTx`, `CalculateSequenceLocks`, `EvaluateSequenceLocks`, `CheckFinalTxAtTip`) are byte-identical between
  the v30.0 and v31.1 sources, checked with `diff`.
- Scripts are in `l4work/scripts/` (`lab1.py` to `lab8.py`, `labnode.py`) and their outputs in `l4work/out/`, inside the
  reviewer's copy of the repository. Every code block below is pasted program output. A block may leave out lines that
  are not needed for the point. Inside a shown line nothing is altered, except that long keys and lists are shortened
  where marked with "…", "..." or "[...]".
- Every replacement text that contains a testable condition was checked against those outputs before it was written
  here.
- Test keys only: the two public keys of the draft's own vectors (private keys 1 and 2) and throwaway regtest wallets.

## Findings

### l4-1 (Important) "Eligibility for the next block" is not a defined test: unconfirmed inputs, relay policy, "fees" and "output scripts" are left to the implementer

Quoted, line 112:

> Ordinary payments MUST be checked for eligibility for the next block at the signer's accepted tip, assuming completion with the intended signatures. Check input availability and amounts, absolute and relative locks, the selected script paths, output scripts, signature commitments and fees.

Bitcoin has more than one test that fits the words "eligible for the next block", and they give different answers for
common transactions. The draft does not say which one the MUST means.

- Reading R1 (confirmed inputs, consensus): every input is an unspent output in the UTXO set at the accepted tip, and the
  transaction would be consensus-valid in a block at height H+1.
- Reading R2 (package, consensus): an input may also be an output of an unconfirmed transaction, as long as that
  transaction is itself eligible, because both can be mined in the same next block.
- Reading R3 (relay policy): the transaction must be acceptable to a node's mempool at the tip. That adds a fee-rate floor
  (Bitcoin Core v30.0 `src/policy/policy.h:66`: `DEFAULT_MIN_RELAY_TX_FEE{100}`, 0.1 sat/vB, changed in 30.0 per its release
  notes), a dust rule for outputs (`policy.h:64`), a weight limit of 400,000 units (`policy.h:34`) and package rules.
  Consensus has none of these.

"Check ... fees" and "output scripts" have no stated criterion at all. Is a fee acceptable when it is non-negative, when it
is above a relay floor (whose?), or when it is high enough for the next block template? Consensus accepts any output
script; relay policy does not. So those parts of the MUST cannot be tested.

Executed on Bitcoin Core regtest (`l4work/scripts/lab1.py` and `lab7.py`, outputs under `l4work/out/`). The binary is Core
31.1; its `IsFinalTx`, `CalculateSequenceLocks`, `EvaluateSequenceLocks` and `CheckFinalTxAtTip` are byte-identical to
v30.0, checked with `diff` on the fetched sources.

```
== E: input created by an unconfirmed parent ==
  gettxout(parent output) at the tip      -> None
  child alone (parent not known to node)  -> [{'allowed': False, 'reject-reason': 'missing-inputs'}]
  package [parent, child]                 -> [{'allowed': True, 'fee_btc': 1e-05}, {'allowed': True, 'fee_btc': 1e-05}]
  child after parent entered the mempool  -> [{'allowed': True, 'fee_btc': 1e-05}]
  after one block (height 131): parent blockheight=131 child blockheight=131 (same block)

== G: zero-fee transaction: relay policy vs block validity ==
  fee = 0: testmempoolaccept -> [{'allowed': False, 'reject-reason': 'min relay fee not met'}]
  generateblock with the same raw transaction -> {'hash': '7ec1a16a328ff60a589c142cde07bcb6e963766042afd2363b52ae7351ff80f5'}
  block height 132 contains txid: True

lab7 (zero-fee version 3 parent with a fee-paying child):
parent: version=3 fee=0 sat; child: version=3 fee=2000 sat
parent alone, testmempoolaccept -> [{'allowed': False, 'reject-reason': 'min relay fee not met'}]
submitpackage [parent, child]  -> success {'e9dee32c': 'accepted', '7420d500': 'accepted'}
after one block (height 138): parent blockheight=138 child blockheight=138
```

The same child transaction is "not eligible" under R1 (its input is not in the UTXO set at the tip: `gettxout` returns
nothing) and "eligible" under R2 (it was mined in the very next block with its parent). The same zero-fee transactions
are "eligible" under R1 and R2 (both were mined in the next block) and "not eligible" under R3 when judged alone.

Why it matters in practice:

1. Spending unconfirmed change and child-pays-for-parent fee bumping are ordinary wallet behaviour (Core v30.0
   `src/wallet/wallet.h:127`: `DEFAULT_SPEND_ZEROCONF_CHANGE = true`). Under R1 a pool whose
   only output is unconfirmed change cannot pay again, or bump by CPFP, until a block arrives. Under R2 it can. A
   coordinator in a multi-signer flow cannot know which co-signers will refuse, and a refusal after other signers have
   signed has already cost them slots.
2. Under R2 the signer has to obtain and judge the unconfirmed ancestors too. Line 126 asks the node response to cover "the
   relevant input state". For an unconfirmed parent that state is one node's mempool, which none of the chain evidence in
   lines 126-130 covers and which a replacement can change.
3. A zero-fee parent paid for by its child is a standard pattern today (the lab7 block). A signer on R3 refuses the
   parent. A signer on R1 signs it.
4. The deferred-payment operation of line 114 inherits the gap. "The user MUST see which conditions are deferred", but the
   draft never says which conditions may be deferred: only locks that are not yet satisfied, or also an input that does
   not exist yet. In the second case the signer has no chain view of that input at all (see l4-6 for what that does to
   the debit cap).

The author has to decide two things: confirmed-only or package, and consensus or policy. One self-consistent choice,
written as replacement text for the two quoted sentences of line 112:

> Ordinary payments MUST be next-block eligible at the signer's accepted tip. Let H be the height of the accepted tip. A
> transaction is next-block eligible when, with the intended signatures added, it would be valid under consensus rules in a
> block of height H+1 built on that tip. In version 1 every input MUST spend an output that is confirmed and unspent at the
> accepted tip. An output of an unconfirmed transaction is not available, even when that transaction is itself eligible.
> Eligibility is a consensus test. It does not require that the transaction satisfy any node's relay policy. The signer
> MUST compute the fee as the sum of the input amounts minus the sum of the output amounts and MUST reject a negative fee.
> It SHOULD warn when the fee rate, an output or the transaction weight would fail its configured relay policy.

If the author prefers R2, replace the fourth and fifth sentences with: "An input MAY spend an output of an unconfirmed
transaction only if that transaction is supplied in full, belongs to the same registered epoch and is itself next-block
eligible under this rule. An input with a nonzero relative lock on such an output is not eligible." The lock arithmetic
that either choice needs is in l4-4.

Proposed addition to line 114, after its second sentence:

> Only lock conditions may be deferred: an absolute lock, a relative lock or coinbase maturity that is not yet satisfied.
> The existence, amount and epoch membership of every input may not be deferred.

### l4-2 (Important) The chain context a signer needs has no carrier, no trust anchor and only a SHOULD: a PSBT signer cannot meet line 126, and "no change to PSBT encodings" does not hold

Quoted, line 126:

> The signer MUST use a current view from a trusted validating node or equivalent local validation for the ordinary-payment checks. A hardware device relying on a node SHOULD authenticate a response bound to a fresh challenge, the complete signing request, the network, the tip hash and the relevant input state. [...] If the signer cannot establish its required view it MUST refuse ordinary signing.

Line 72: "The binary record is the interchange object. No string prefix or PSBT field is allocated."
Line 212: "No change to existing outputs, consensus, peer messages or PSBT encodings is required."
Line 86: "For a validated tip height H, the exclusive ceiling C(H) for each key is".

What a signer needs under the draft, for every signature: the tip height H (for C(H) and for the candidate height), the tip's
median-time-past (time locks), each input's amount, confirmation height, coinbase flag and unspent status (lines 112, 119),
and the network (line 78). What the existing formats give it:

- BIP 174, Signer role (bips repo c1adae92, `bip-0174.mediawiki` lines 412 and 416): "The Signer must only use the UTXOs provided
  in the PSBT to produce signatures for inputs." and "The Signer should not need any additional data sources, as all
  necessary information is provided in the PSBT format."
- No PSBT field carries a tip, a height, a median time, a network or this record. Executed over the three field tables:

```
$ cat bip-0174.mediawiki bip-0370.mediawiki bip-0371.mediawiki | grep -o 'PSBT_\(GLOBAL\|IN\|OUT\)_[A-Z0-9_]*' | sort -u | grep -i -E 'TIP|HEIGHT|MEDIAN|HEADER|GENESIS|CHAIN|NETWORK|BLOCK'
PSBT_IN_REQUIRED_HEIGHT_LOCKTIME
PSBT_IN_REQUIRED_HEIGHT_TIMELOCK
```

  (both are locktime requirements of an input, BIP 370, not the chain height).
- The 112-byte record (table at lines 55-70) has no field for the party whose chain view the signer trusts: no node key, no
  checkpoint. The first test vector decodes to exactly `genesis, policy, epoch, start, period, initial, rate, last,
  max_debit, depth, recovery`.
- How signing devices work today. BIP 388 (same commit, Motivation): "the machine that is interacting with the hardware
  signer (and running the software wallet) is considered untrusted." Coldcard firmware docs (`docs/limitations.md` at
  182bcbcf): "we don't know what day it is". Ledger Bitcoin app (`doc/wallet.md` at 4a81b95b): "Because the app is
  stateless, a registered policy is not persisted on the device." SeedSigner README (2cd00e28): "verifiably air-gapped,
  stateless". These devices receive a PSBT and return it signed. The documents consulted describe no chain view and no
  authenticated channel to a node: a search of them for block headers, SPV, a full node, a chain tip or a block height
  finds only Coldcard's use of the nLockTime inside the PSBT (l4-7). Bitcoin Core offers no authenticated statement of its tip or of an output's
  unspent status either: of the 151 RPCs of Core 31.1 the ones matching `sign|proof|attest|commit` are `gettxoutproof`,
  `verifytxoutproof`, `signrawtransactionwithkey`, `enumeratesigners`, `signmessagewithprivkey`, `signmessage` and
  `signrawtransactionwithwallet`, and Bitcoin has no commitment to the UTXO set that a proof could use (the developer
  guide page the draft cites lists "Unspent Transaction Output (UTXO) commitments in the block chain" among "future
  proposals").
- Line 86 says "validated tip height" without saying which evidence of lines 126-130 validates it. The ceiling needs less
  than the eligibility checks do: only a height that is too high is harmful, and a height that is too low fails closed.
  The draft treats both needs as one "current view".

Three defects follow.

1. Nothing interoperates at this step. The draft calls itself "a wallet interoperability proposal" (line 19), yet the one
   place where a signer must take in outside data has no message format, no encoding and no enrolled key. Take a 2-of-3
   pool with a desktop signer and two air-gapped devices from different vendors behind one PSBT coordinator. Each vendor has
   to invent its own challenge, its own response format and its own way to enrol the node key, and the coordinator has to
   implement both. The alternative is that a vendor declares the host "trusted", which is the opposite of the threat model
   quoted from BIP 388.
2. The list in line 126 is incomplete and only a SHOULD. A tip hash does not tell a device the height or the median time
   unless it also holds the headers, and H is the input of the ceiling. And because authentication is a SHOULD, a device
   that takes the "view" from its host without authenticating it can still claim conformance. The host then chooses H
   and the input amounts. Executed with the reference codec on the first vector (start 900,000, period 144, initial 4,
   rate 1) and on regtest:

```
C(904320) = 34
C(1000000) = 698
reserve at real tip 904320, cursor 34, k=1: ValueError(insufficient signing slots)
reserve at host-claimed tip 1000000, cursor 34, k=600: (34, 634)

== K: debit cap vs host-supplied input amounts (segwit v0, the draft's sample wpkh descriptors) ==
  record: first valid vector, id=5b9e5ddb639dc831.. max_debit=250000 sat
  inputs A and B: 200000 sat each (receive address of the registered policy); one output: 200000 sat to an outside address; no change
  honest view: epoch.debit(inputs=400000, verified_change=0) -> ValueError('debit cap')  (a conforming signer refuses)
  session 1: host says A=200000 B=546 -> debit seen by signer = 200546 <= cap 250000: signs. complete=True errors=0
  session 2: host says A=546 B=200000 -> debit seen by signer = 200546 <= cap 250000: signs. complete=True errors=0
  combined (witness A from session 1, witness B from session 2): testmempoolaccept -> [{'allowed': True, 'fee_btc': 0.002}]
  broadcast and mined: txid=e6ca509a85e4f365.. output confirmations=1; real debit = 400000 sat > cap 250000; fee = 200000 sat
```

   (`l4work/scripts/lab5.py`; details of the second block are in l4-6.)
3. Line 212 is wrong as a statement of what an implementer has to do. A signer under this draft is not a BIP 174 Signer
   that works from the PSBT alone. Either new PSBT fields (or proprietary ones) carry the record reference and the chain
   context, or every signer needs a second channel.

The author already asks this in DISCUSSION.md line 45: "Should a hardware signer insist on next-block eligibility by
default, and how should it authenticate current input data when air-gapped?" The draft answers the first half with a
MUST and leaves the second half open.

Grade: Important and not Critical, because the MUST does say "trusted", and a host relay that is not authenticated is not
a trusted node on any careful reading. The replacement text removes the careless reading, under which both limits of the
record (the ceiling and the debit cap) would be set by the host.

Proposed replacement for line 126:

> The signer needs a chain context. For every reservation it needs the network and the hash and height H of the accepted
> tip. For an ordinary payment it also needs the median-time-past of that tip and, for each input, the outpoint, amount,
> output script, confirmation height and coinbase flag, with a statement that the output is unspent at that tip. A signer
> that validates the chain itself, or that runs inside the same trust boundary as a validating node, takes the context
> from that validation. Any other signer MUST verify that the context was produced by a party enrolled with the
> registration, through a key or channel fixed at enrollment and protected like the binding itself, and that it covers
> a fresh challenge issued by the signer and the complete signing request. A context relayed by the host without that
> verification is untrusted input. A challenge prevents replay of an old response. It cannot make a stale node current.
> If the signer cannot establish the context that a request needs it MUST refuse the request.
>
> This version does not define the encoding of the context or of the challenge. BIP 174 and BIP 370 have no field for
> them or for the record. Until a format is specified, two implementations interoperate at this step only by private
> agreement.

Proposed replacement for the first sentence of line 212:

> No change to existing outputs, consensus rules or peer messages is required, and no PSBT field is defined. A signer
> that follows this proposal needs data that a PSBT does not carry (the record, both descriptors and a chain context),
> so it cannot act as a BIP 174 Signer that works from the PSBT alone.

The second paragraph of the first replacement states the gap instead of closing it. Closing it means specifying the
context message and how its key is enrolled, which is a design decision for the author. l4-7 describes one piece of
chain context that needs no node at all; if that addition is adopted, it is the one exception to the second sentence
above.

### l4-3 (Important) The receive/change pair rule is weaker than BIP 388 and BIP 389, and "unambiguous change classification" has no test

Quoted, line 43:

> An export consists of the record and the exact public receive and change descriptors, in that order. [...] Receive and change MUST differ. Signers MUST validate descriptor semantics and ensure unambiguous change classification before authorizing the policy.

Line 122: "Only change derived from the registered change policy qualifies. [...] A self-payment to a receive address counts as a debit."
Line 191: "**Why a separate record?** BIP 388 addresses wallet policy registration. Draft BIP 393 describes recovery annotations whose unknown keys readers must ignore."

The draft binds two free-form descriptor strings and relates them only by "MUST differ". That is a byte comparison
(`epoch.py:24`: `if receive == change`). The real requirement, that no script is both a receive script and a change script,
is left to an undefined signer check. Four pairs, each byte-different, each producing the same scripts, all accepted by
the reference codec as valid records (`l4work/scripts/lab2.py`, output `l4work/out/lab2.log`; Core 31.1
`getdescriptorinfo` and `deriveaddresses`; long keys shortened with "…" here only):

```
== T3: [...] hardened marker h vs ' changes bytes, not scripts ==
  wallet receive (as exported by Core): wpkh([b5c8b50b/84h/1h/0h]tpubDCoLvGXs…GsExSU/0/*)#csa7j9hf
  same with ' markers:                  wpkh([b5c8b50b/84'/1'/0']tpubDCoLvGXs…GsExSU/0/*)#tpzpglq2
    derived addresses 0..2 identical: True  ['bcrt1qjke3yzvll02r3u4j9l5aayku66c559jnwtvp9y', ...]
    as (receive, change):  epoch.py ACCEPTS pair: policy=2354659bd3e15c40.. id=947ca1ddf96c1e4c.. (record decodes)
    honest pair for comparison: epoch.py ACCEPTS pair: policy=e4d9165822923b79.. id=ded0de9a1f675c16.. (record decodes)
    same wallet, receive re-spelled with ': epoch.py ACCEPTS pair: policy=28e69fc31ab36ef6.. id=4175412201971eee.. (record decodes)

== T4: key-origin alias on the draft's own sample key ==
  wpkh([d34db33f/84h/1h/0h]0279be66…f81798)#8h9uj9zk
    address=['bcrt1qw508d6qejxtdg4y5r3zarvary0c5xw7kygt080'] (sample receive address=['bcrt1qw508d6qejxtdg4y5r3zarvary0c5xw7kygt080'])
    as (receive=sample, change=alias): epoch.py ACCEPTS pair: policy=ae6123e7dfc6de05.. id=3036577efedced79.. (record decodes)

== T5: child-xpub alias (the case BIP 388 warns about) ==
  receive: wpkh(tpubDCoLvGXs…GsExSU/0/*)#tvhn3pye
  change:  wpkh(tpubDFSzKAT8…oppyZy/*)#rtj52kxy
    derived addresses 0..2 identical: True  ['bcrt1qjke3yzvll02r3u4j9l5aayku66c559jnwtvp9y', ...]
    epoch.py ACCEPTS pair: policy=a9eac67524766780.. id=07d89e6605ec0094.. (record decodes)

== T8: BIP 389 alone does not guarantee disjoint receive/change (same xpub, swapped tuples, sortedmulti) ==
  wsh(sortedmulti(2,[b5c8b50b/84h/1h/0h]tpubDCoLvGXs…GsExSU/<0;1>/*,[b5c8b50b/84h/1h/0h]tpubDCoLvGXs…GsExSU/<1;0>/*))#up9nq9hh
    Core: OK
    derived addresses 0..2 identical: True  ['bcrt1qq935z0zn9yj3nk5hmdut6ugkvtxn4a2uk3lk9tjvfrltletsq2nsy03psn', ...]
    epoch.py ACCEPTS pair: policy=080c39020b4ec93d.. id=3a79784584b8dc3b.. (record decodes)
```

What this shows:

1. In each pair every receive script is also a change script, so the two rules of line 122 contradict each other for
   the same output: it "qualifies" as change and it "counts as a debit". The reference codec's docstring says it binds
   "already validated" descriptors, so the gap is in the prose, which names the check and does not define it.
2. Two reasonable readings of "ensure unambiguous change classification" give different registration outcomes. Reading A:
   the two strings differ and both parse. All four pairs register. Reading B: the two script sets are provably disjoint.
   None registers, but T5 cannot be detected without searching derivation indices, and the draft gives no bound for that
   search. BIP 388 (bips repo c1adae92, "Optional derivation paths") names exactly this case: "`@0/<0;1>/*` and `@1/*`
   would generate the same pubkeys if the second public key in the key information vector is one of the first two
   unhardened children of the first public key." So the same export registers on one device and is refused on another.
3. This review found no way to move funds out of the wallet through aliasing alone. The damage is to the debit rule (a
   self-payment stops counting) and to interoperability, not to custody.
4. The problem is already solved in deployed standards that the draft does not use. BIP 389 (Status: Deployed) puts both
   descriptors in one string and fixes their order: "wallets should use the first descriptor for producing receiving
   addresses, and the second descriptor for producing change addresses." Core expands it deterministically:

```
== T6: one BIP 389 multipath descriptor already yields the ordered receive/change pair ==
  wpkh([b5c8b50b/84h/1h/0h]tpubDCoLvGXs…GsExSU/<0;1>/*)#jht9mk39
      multipath_expansion[0]=wpkh([b5c8b50b/84h/1h/0h]tpubDCoLvGXs…GsExSU/0/*)#csa7j9hf
      multipath_expansion[1]=wpkh([b5c8b50b/84h/1h/0h]tpubDCoLvGXs…GsExSU/1/*)#fycl0s83
```

   BIP 388 adds the two rules that make the pair disjoint and that T8 breaks ("Additional rules": "The public keys obtained
   by deserializing elements of the key information vector must be pairwise distinct" and "the sets `{M, N}` and `{P, Q}`
   must be disjoint"), and it gives the guarantee that this draft leaves to the owner's eyes at enrollment: "any 'unspent'
   funds (if any) that is sent to a change address will be protected by the same policy" (BIP 388, "Security issues").
5. T3 also shows the cost of committing to bytes: the same wallet exported with `h` or with `'` gets two different policy
   commitments and identifiers. Line 45 says so ("Equivalent scripts can have different registration identifiers"), but
   line 197 then offers a printed identifier to "help find the correct policy", which works only if every tool keeps the
   first exporter's spelling.

Proposed replacement for the two quoted sentences of line 43 (it keeps the two-string commitment, so the existing vectors
and identifiers stay valid; the sample pair `wpkh(G)`, `wpkh(2G)` passes the first bullet):

> Receive and change MUST produce disjoint sets of output scripts. A signer MUST verify this before it authorizes the
> policy and MUST reject a pair it cannot verify. Byte inequality of the two strings is necessary and not sufficient.
>
> * If neither descriptor is ranged, the signer derives every script of both descriptors and rejects the pair if a
>   script appears in both.
> * If either descriptor is ranged, the pair MUST be the two descriptors obtained from one BIP 388 wallet policy by
>   taking, in every key expression, the first alternative of its `/<M;N>/*` step for receive and the second for change
>   (the BIP 389 expansion, in that order), each written with its own checksum. The BIP 388 rules on distinct keys and
>   disjoint `{M, N}` sets apply. A signer rejects every other ranged pair.

And for the Rationale (line 191), one added sentence so that the choice is explained instead of implied:

> The record commits to descriptor strings and not to a BIP 388 wallet policy because [reason]. BIP 388 already lets an
> implementation store "additional metadata" with a registered policy; this record is such metadata, with mandatory
> semantics.

The bracket is the author's to fill. A real reason exists: BIP 388 key placeholders are BIP 32 extended public keys,
and BIP 32 derives a public child by elliptic-curve addition ("The returned child key K_i is point(parse_256(I_L)) +
K_par"), an operation a hash-based public key does not have. A post-quantum pool may therefore have to use fixed keys.
If that is the reason, the draft should say it, because it also decides how slots relate to addresses (l4-13).

### l4-4 (Minor) The lock arithmetic is named but not stated: "the consensus time reference", the strict inequalities and coinbase maturity

Quoted, line 112:

> Height-based finality uses the candidate block height. Time-based finality uses the consensus time reference. A nonzero locktime alone does not imply a future payment.

All three sentences are true, and the third one is a good catch (a locktime is ignored when every input sequence is
final, and wallets set a current-height locktime against fee sniping). But an implementer cannot build the check from
them without reading Core:

- "The consensus time reference" is not one value. For an absolute time lock it is the median-time-past of the tip (BIP 113:
  "calls to IsFinalTx() within consensus code use the return value of `GetMedianTimePast(pindexPrev)`"). For a BIP 68
  time-based relative lock two values are compared: "The timespan starts from the median-time-past of the output's previous
  block, and ends at the MTP of the previous block" (BIP 68, Specification).
- Neither comparison direction is stated. Core v30.0 `src/consensus/tx_verify.cpp:21` is a strict `nLockTime < height-or-time`,
  and lines 88-90 and 101 subtract one and compare with `>=`.
- Coinbase maturity (v30.0 `src/consensus/consensus.h:19` `COINBASE_MATURITY = 100`, enforced at `tx_verify.cpp:179`) is not
  in the list of checks. A signer that reads "input availability" as "present in the UTXO set" passes an immature coinbase.

Grade Minor: the references (BIP 65/68/112/113 and the Core link) do define the right behaviour, so there is one reasonable
reading for a careful reader. The risk is the careless one. Executed on regtest (`lab1.py`), with H the tip height and
MTP the tip's median-time-past:

```
tip height H=130 tip.time=1700078000 MTP(tip)=1700075000 (tip.time-MTP=3000s) mocktime(now)=1700078000

== A: nLockTime, height-based (candidate height = H+1) ==
  nLockTime=H                                      -> [{'allowed': True, 'fee_btc': 1e-05}]
  nLockTime=H+1                                    -> [{'allowed': False, 'reject-reason': 'non-final'}]
  nLockTime=H+1 but every nSequence=0xffffffff     -> [{'allowed': True, 'fee_btc': 1e-05}]

== B: nLockTime, time-based (reference = MTP of the tip) ==
  nLockTime=MTP-1                                                        -> [{'allowed': True, 'fee_btc': 1e-05}]
  nLockTime=MTP                                                          -> [{'allowed': False, 'reject-reason': 'non-final'}]
  nLockTime=tip.time-1 (already 'in the past' by tip time and by clock)  -> [{'allowed': False, 'reject-reason': 'non-final'}]

== C: BIP 68 height-based relative lock on a coin confirmed at height h ==
  coin height h=3, confirmations=128, candidate height H+1=131
  nSequence=128   (h+n = H+1)              -> [{'allowed': True, 'fee_btc': 1e-05}]
  nSequence=129   (h+n = H+2)              -> [{'allowed': False, 'reject-reason': 'non-BIP68-final'}]

== D: BIP 68 time-based relative lock (512 s units) ==
  coin height h=4: MTP(h-1)=1700001200, block(h).time=1700002400; MTP(tip)=1700075000, tip.time=1700078000
  MTP(tip)-MTP(h-1)=73800s  tip.time-block(h).time=75600s  -> largest satisfied k = 144 (73728s)
  k=144 (73728s): by 'tip.time - coin block time' satisfied     -> [{'allowed': True, 'fee_btc': 1e-05}]
  k=145 (74240s): by 'tip.time - coin block time' satisfied     -> [{'allowed': False, 'reject-reason': 'non-BIP68-final'}]

== F: coinbase maturity (100 blocks) ==
  coinbase of height 81: gettxout -> confirmations=51 coinbase=True value=50.0 (present in the UTXO set)
  signed complete=True; spend at candidate height 132 -> [{'allowed': False, 'reject-reason': 'bad-txns-premature-spend-of-coinbase'}]

lab8 (maturity boundary):
tip H=138: coinbase of height h=39, H+1-h=100 -> [{'allowed': True, 'fee_btc': 1e-05}]
tip H=138: coinbase of height h=40, H+1-h=99 -> [{'allowed': False, 'reject-reason': 'bad-txns-premature-spend-of-coinbase'}]
```

Rows B3 and D2 are the fail-open cases: a signer that takes the tip's own timestamp (or its clock) as "the consensus time
reference" would approve two transactions that no block at H+1 can contain.

Proposed replacement for the three quoted sentences (each inequality below was checked against the rows above):

> Let H be the height of the accepted tip and M its median-time-past: the median of the header timestamps of blocks H-10
> through H (BIP 113). The candidate block has height H+1.
>
> * Absolute lock. The transaction is final if nLockTime is 0, or every input has nSequence 0xffffffff, or nLockTime is
>   below 500,000,000 and nLockTime <= H, or nLockTime is 500,000,000 or more and nLockTime < M.
> * Relative lock (BIP 68). For a transaction of version 2 or higher and each input whose nSequence has bit 31 clear, let
>   n be the low 16 bits of nSequence and h the height of the block that confirmed the spent output. If bit 22 is clear the
>   input requires h + n <= H + 1. If bit 22 is set it requires MTP(h - 1) + 512 * n <= M, where MTP(h - 1) is the
>   median-time-past of block h - 1.
> * Coinbase maturity. An input that spends a coinbase output confirmed at height h requires H + 1 - h >= 100.
> * Script locks. The arguments of OP_CHECKLOCKTIMEVERIFY (BIP 65) and OP_CHECKSEQUENCEVERIFY (BIP 112) on the selected
>   script path MUST be satisfied by the transaction's nLockTime and by that input's nSequence.
>
> A nonzero locktime alone does not imply a future payment.

### l4-5 (Minor) The genesis hash does not identify one chain: every signet shares it, and so does any chain that split from Bitcoin

Quoted, line 58: "genesis | Genesis block hash in the byte order of the displayed block hash, leftmost byte first", and line 78:
"the device MUST independently check the network".

BIP 325 ("Genesis Block and Message Start"): "The genesis block is the same for all signet networks, whereas the message
start is defined as the first four bytes of the sha256d of the challenge script". Executed with offline Core nodes
(`l4work/scripts/lab3.py`; the five default values also match the assertions in Core v30.0 `src/kernel/chainparams.cpp`
lines 140, 255, 359, 487, 593):

```
g-main                 chain=main      blocks=0 genesis=000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f
g-testnet3             chain=test      blocks=0 genesis=000000000933ea01ad0ee984209779baaec3ced90fa3f408719526f8d77f4943
g-testnet4             chain=testnet4  blocks=0 genesis=00000000da84f2bafbbc53dee25a72ae507ff4914b867c565be350b0da8bf043
g-signet-default       chain=signet    blocks=0 genesis=00000008819873e925422c1ff0f99f7cc9bbb232af63a077a480a3633bee1ef6 challenge=512103ad5e…c452ae
g-signet-custom-51     chain=signet    blocks=0 genesis=00000008819873e925422c1ff0f99f7cc9bbb232af63a077a480a3633bee1ef6 challenge=51
g-signet-custom-2of2   chain=signet    blocks=0 genesis=00000008819873e925422c1ff0f99f7cc9bbb232af63a077a480a3633bee1ef6 challenge=52210279be…e552ae
g-regtest              chain=regtest   blocks=0 genesis=0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206
```

Three signets with three different challenges, one genesis hash. A record made for one signet passes the network check on
another whose height is unrelated, so the same record yields a different C(H). A new signature scheme has to be tried on
test networks before mainnet, and a signet with its own challenge is one of the options BIP 325 exists for. Outside test networks the same holds for a
chain split: Bitcoin Cash Node's `src/chainparams.cpp` asserts the same mainnet genesis hash `000000000019d668…8ce26f`.
Minor because it needs two unusual conditions: a second chain with the same genesis block, and a signer that follows it.

Proposed addition after the field table:

> The genesis hash names a family of chains, not one chain. All signets share one genesis block (BIP 325), and a chain
> that splits from another keeps its genesis hash. A signer MUST also bind the registration to the chain it validates:
> for a signet the challenge script, and in general a block hash and height of the intended chain that it trusts.

### l4-6 (Minor) Input amounts can and should be authenticated by transaction data, not only by the chain view

Quoted, line 112: "Check input availability and amounts", and line 116: "signatures to commit to all inputs and outputs".

For version 0 witness inputs, a signature that "commits to all inputs" commits to every outpoint but only to its own
input's amount (BIP 143, digest item 6: "value of the output spent by this input"). BIP 174 records the consequence in
its Signer section: "an attacker could trick a user to sending Bitcoin to fees if they are able to convince the user to
sign a malicious transaction multiple times. This is possible because the amounts in `PSBT_IN_WITNESS_UTXO` of other
segwit inputs can be modified without effecting the signature for a particular input." Block K under l4-2 runs exactly
that against the draft's first vector and its sample `wpkh` descriptors: two sessions, each showing a debit of 200,546
sat under the 250,000 cap, combine into a mined transaction with a real debit of 400,000 sat.

The draft's own text stops this for ordinary payments if the amounts come from an authenticated chain view (line 126).
It is still worth one sentence, for three reasons: the deferred-payment operation of line 114 may have no chain view
for an input; l4-2 shows that the authenticated view does not exist in practice yet; and the fix needs no node. Minor
because the attack needs several conditions together: a descriptor type whose signature hash omits other inputs' amounts
(the samples are of that type; BIP 341 commits to all amounts, and BIP 360 reuses that message), amounts taken from the
host, two approvals by the owner, and an attacker who gains only through fees.

Proposed addition to line 116:

> The signer MUST authenticate the amount and output script of every input independently of the host: by the full
> previous transaction whose hash equals the input's outpoint txid, or by a signature hash that commits to the amounts and
> scripts of all inputs, as BIP 341 does. An amount supplied only in `PSBT_IN_WITNESS_UTXO` for a version 0 witness input
> is not authenticated.

### l4-7 (Minor) "A height supplied by a PSBT alone is insufficient" overlooks the one height an offline signer can rely on: the transaction's own nLockTime

Quoted, line 128: "A height supplied by a PSBT alone is insufficient."

True for freshness and for input state. But the allowance C(H) has a one-sided requirement: only an H that is too
high is harmful, and a height that is too low fails closed. Consensus already enforces that side for any transaction
that carries a height lock. `IsFinalTx` (Core v30.0 `src/consensus/tx_verify.cpp:17-37`) rejects a transaction with
nLockTime L in any block of height L or lower unless every input sequence is 0xffffffff. Executed (`lab5.py`):

```
== L: nLockTime as a consensus-enforced floor on the confirmation height ==
  real tip height 134; host claims height 137 to obtain more credit; transaction carries nLockTime=137
    tip=134: [{'allowed': False, 'reject-reason': 'non-final'}]
    tip=135: [{'allowed': False, 'reject-reason': 'non-final'}]
    tip=136: [{'allowed': False, 'reject-reason': 'non-final'}]
    tip=137: [{'allowed': True, 'fee_btc': 1e-05}]
```

So a host that overstates the height to get more credit receives a signature that the network will not accept until the
chain really reaches that height. Wallets already put the current height there against fee sniping (Core v30.0
`src/wallet/spend.cpp:1007`: `tx.nLockTime = block_height;`), and a shipping air-gapped signer already builds a limit
on it. Coldcard firmware `docs/limitations.md` (182bcbcf), "Spending Policy": "velocity limit: based on a max magnitude
per txn, and a required minimum block height gap, based on previous `nLockTime` value in last-signed PSBT. [...] PSBT
creator must put in `nLockTime` block heights (most already do to avoid fee sniping)". That is prior art for a
per-transaction cap and for a height-based signing limit (a minimum gap in blocks, where the draft uses accumulated
credit), enforced with no chain view. The draft does not mention it.

What this does not give: it does not show that the tip is current or that an input is unspent, and a host can still
request signatures locked to later heights, which uses up slots early and raises the protected bound U. The signer
cannot tell an ordinary payment from a deferred one this way.

Proposed addition after the quoted sentence (each condition was checked against `IsFinalTx` and rows A1-A3 of l4-4):

> One height needs no chain evidence. If a transaction has nLockTime L below 500,000,000 and at least one input whose
> nSequence is below 0xffffffff, and the signatures commit to nLockTime and to every nSequence, consensus keeps it out
> of every block of height L or lower. A signer MAY use H = L as the allowance height for that transaction without a
> chain view. It MUST treat L as an admitted height, and it SHOULD show L to the owner, who can compare it with the
> current height from an independent source. This establishes neither that the tip is current nor that an input is
> unspent. Unless the signer has other evidence that L is the current height, the transaction is a deferred payment.

### l4-8 (Minor) The worked example's reorganization, one block down at equal difficulty, cannot happen on mainnet; the realistic way a height falls is not a reorganization

Quoted, line 181: "| 904,319 | 33 | A reorganization reduces credit. Keep cursor 34 and protected height at least 904,320. |",
line 185: "Using the reorganized tip 904,319 instead would repeat index 33.", line 98: "If a reorganization reduces the ceiling
below the current cursor", and DISCUSSION.md line 23: "A chain reorganization can lower today's height below a height the
signer used yesterday."

A node moves to another branch only if that branch has more accumulated work. Within one difficulty period every block
has the same target (Core v30.0 `src/pow.cpp:20,38`: `GetNextWorkRequired` returns `pindexLast->nBits` except when
`(nHeight+1) % 2016 == 0`; on mainnet `fPowAllowMinDifficultyBlocks = false`, `chainparams.cpp:103`), and the work of a
block depends only on its target (`src/chain.cpp:126-139`). So within a period more work means more blocks. Heights
904,319 and 904,320 lie 1,152 blocks into the period that starts at 903,168 (2016 x 448). A reorganization that ends
one block lower therefore needs a fork point below 903,168, a reorganization more than 1,152 blocks deep. Executed at
constant difficulty (`l4work/scripts/lab4.py`, two regtest nodes):

```
isolated: A height=103 tip=27645ae6a92d1ba1.. | B height=102 tip=2aac08454f6348d3..   (fork point height 101)
a signer re-pointed from A to the isolated B sees height 103 -> 102 (no reorganization happened on either node)
reconnected (B caught up: True): A height=103 tip=27645ae6a92d1ba1.. | B height=103 tip=27645ae6a92d1ba1..
A chaintips: [(103, 'active'), (102, 'headers-only')]
B chaintips: [(103, 'active'), (102, 'valid-fork')]
```

The node at 103 never goes down; the node at 102 reorganizes up. The height a signer sees does fall, but for other
reasons: it asks a different or lagging node, an operator invalidates a block, or (rarely) a branch with more work and
fewer blocks wins across a difficulty adjustment. The rule the draft draws from the example is right and important (keep
the cursor, keep the protected height). Only the stated cause is wrong, and a mailing-list reader will stop at it.

Proposed replacements:

- Line 181: `| 904,319 | 33 | The accepted tip drops one block: the signer now asks a node that is one block behind. Keep cursor 34 and protected height at least 904,320. |`
- Line 185: "Using the lower tip 904,319 instead would repeat index 33."
- Line 98: "If the accepted tip height falls so that the ceiling is below the current cursor (a lagging or different node,
  an invalidated block, or a reorganization onto a branch with more work and fewer blocks), the signer MUST keep the
  cursor and suspend further stateful reservations until credit is available."
- DISCUSSION.md line 23: "The height a signer is shown today can be lower than a height it used yesterday. It may be
  asking a different or lagging node, and across a difficulty adjustment a branch with more work can have fewer blocks."

### l4-9 (Minor) Three header-evidence statements hold only with conditions the draft does not state

Quoted, line 128: "A device MAY additionally verify linked block headers from a trusted checkpoint with the necessary
difficulty and time context. It MUST verify the required targets and proof of work and compare accumulated work when
selecting between branches." Line 130: "A transaction inclusion proof can demonstrate that a specific sweep appears under
a header." Line 206: "Manufactured headers have an expected cost in work."

1. The cost claim is a mainnet fact. Testnet3 and testnet4 allow minimum-difficulty blocks (`pow.cpp:22-28`,
   `chainparams.cpp:223,318`), regtest has a trivial limit and no retargeting (`chainparams.cpp:532-537`), and on signet
   a block is valid only with the challenge solution, which sits in the coinbase transaction (BIP 325: "Signet requires all
   blocks to have a BIP 141 commitment in the coinbase transaction"), so a header-only verifier cannot check it. The
   draft's own vectors are regtest records.
2. A header contains no height, and a device has no clock. The height is the checkpoint's height plus the number of
   verified links, so the checkpoint must be a hash with its height. Of the two header time rules (`validation.cpp:4193`
   "time-too-old", `validation.cpp:4209` "time-too-new", limit `MAX_FUTURE_BLOCK_TIME` in `chain.h:29`), a device without
   a clock can apply only the first.
3. A Merkle branch alone does not prove inclusion. BIP 54 (Motivation): a 64-byte transaction "can be interpreted both as
   an intermediate node in the tree and as a leaf", which "makes it possible to trick an SPV verifier into accepting an
   inclusion proof for a transaction that is not part of a block". Its footnote 13 lists the workarounds; the first is "to
   request a Merkle proof for the coinbase transaction in addition to the transaction of interest, to infer the depth of
   the Merkle tree".

Minor: header verification is an optional addition in the draft and each gap needs unusual conditions (a test network; a
device relying on the future-time rule; an attacker able to mine a crafted 64-byte transaction).

Proposed replacement for the two sentences of line 128:

> A device MAY additionally verify linked block headers from a trusted checkpoint, a block hash together with its height,
> with the necessary difficulty and time context. For every header it MUST verify the link to its predecessor, the
> required target, the proof of work and that the timestamp is later than the median of the previous eleven, and it
> MUST compare accumulated work when selecting between branches. A header carries no height: the height is the
> checkpoint height plus the number of verified links. A device without a trusted clock cannot apply the rule that
> rejects timestamps more than two hours ahead. Verified headers have a cost only on mainnet. On testnet3, testnet4,
> signet and regtest they MUST NOT be relied on.

and for the quoted sentence of line 130:

> A transaction inclusion proof can demonstrate that a specific sweep appears under a header, provided the verifier also
> fixes the depth of the Merkle tree, for example with a second proof for the coinbase transaction of the same block.

### l4-10 (Minor) "The selected script paths" has no carrier in a PSBT, and a standard signer signs every leaf its key is in

Quoted, line 112: "the selected script paths", and line 102: "Group required signatures by actual key."

A PSBT does not say which spending path will be used. BIP 371 lists candidate leaves (`PSBT_IN_TAP_LEAF_SCRIPT`: "the leaves
included in this field should be those that the signers of this input are expected to be able to sign for") and stores
one signature "for this pubkey and leaf combination" (`PSBT_IN_TAP_SCRIPT_SIG`). Core's signer tries every leaf
(v30.0 `src/script/sign.cpp:373-388`). Executed with one input and one key that appears in two leaves
(`l4work/scripts/lab6.py`):

```
inputs=1, signing keys=1 (pubkey 79be667ef9dcbbac.. if any), leaves offered=2
taproot_script_path_sigs returned by the signer: 2
final witness: 3 items; signatures used in the witness: 1 of 2 produced
```

With a one-time key that is two slots for one input, one of them wasted, and BIP 360 outputs are spent by script path
only, so every post-quantum signature there is a leaf signature. It fails closed (more slots, or "insufficient signing
slots"), hence Minor. The eligibility check has the same hole: it cannot be evaluated for a path nobody selected.

Proposed addition to step 1 (line 102):

> The request MUST select exactly one spending path for each input. In a PSBT a script-path input carries exactly one
> `PSBT_IN_TAP_LEAF_SCRIPT` entry. A signer MUST NOT sign for a path the request does not select and MUST refuse a
> request that leaves the path open. A signature for another input or another leaf is another slot.

### l4-11 (Minor) Signatures that are not payments (BIP 322 messages, proof of reserves) are a missing case

Quoted, line 102: "Validate the registration, transaction and signing mode.", and line 116: "For ordinary and deferred payments,
version 1 requires all inputs to belong to the registered epoch".

Wallets sign things that are not payments with wallet keys. BIP 322 (Status: Complete) signs a virtual transaction
`to_sign` whose first input spends a virtual `to_spend` output (`vin[0].prevout.hash = to_spend.txid`), which can never be
in a block, and its proof-of-funds form adds the real outputs as further inputs. Shipping signers accept this through
the normal PSBT path: Coldcard firmware `docs/proof-of-reserves-bip-322.md` (182bcbcf): "COLDCARD accepts a specially
crafted PSBT file to sign as BIP-322 Proof of Reserves." Under the draft such a request is neither an ordinary payment
(it is never next-block eligible) nor a deferred one, and its first input belongs to no epoch. Lines 37 and 103 imply
that any signature with the key uses a slot, but no rule says what a signer does with the request. Minor because the
general rules fail closed for a careful implementer; the risk is a message-signing path added beside the slot
accounting.

Proposed addition after line 116:

> Version 1 defines transaction signing only. A signer MUST NOT produce any other signature with a covered key (a signed
> message, a BIP 322 proof, a proof of reserves) unless that operation reserves its slots through the procedure of
> "Signing and interruption". Such operations are outside this payment profile and a signer MUST refuse them unless
> the owner separately authorizes them.

### l4-12 (Minor) A stateless proof of registration (BIP 388) cannot meet lines 78 and 212

Quoted, line 78: "The device MUST protect the resulting binding against rollback and substitution.", and line 212: "A signer
already bound to a record MUST NOT permit omission of the record to bypass its registration."

BIP 388 describes two registration models ("Policy registration as a solution"): "If stateful, the hardware signing device
persists the policy in its permanent memory; if stateless, it returns a 'proof of registration'." A shipping
implementation uses the stateless one. Ledger Bitcoin app `doc/wallet.md` (4a81b95b): "Because the app is
stateless, a registered policy is not persisted on the device. A successful registration instead returns a 32-byte
HMAC-SHA256 [...] so registration is non-revocable", and standard single-key accounts "can be used for address derivation
and signing **without prior registration**." A device of that kind cannot know that it is "already bound", cannot retire
an earlier epoch's registration when a successor is enrolled, and for default accounts signs with no registration at
all. A MAC stops substitution, not rollback. A stateful-signature device needs rollback-protected storage for its
cursor anyway, so the requirement can be met, but the draft should say that the BIP 388 stateless model does not meet
it. Minor: followed literally, the two MUSTs already exclude that model.

Proposed addition to line 78:

> The binding MUST be held in the signer's own rollback-protected storage. A proof of registration that is returned to
> the host and presented again later (the stateless model of BIP 388) does not satisfy this requirement, because an
> earlier proof stays valid after a successor is enrolled and the signer cannot tell that a record was omitted.

### l4-13 (Minor) The per-key rules never meet ranged descriptors, where every address has its own key

Quoted, line 37: "A **slot** is one index in the one-time signing space of one actual secret key.", line 86: "the exclusive
ceiling C(H) for each key", line 173: "permits 65,536 indices per key", and line 193: "The schedule makes the bound
enforceable by a cooperating signer."

In a BIP 380 descriptor that ends in `/*`, "an output script will be produced for every child key index" (BIP 380, Key
Expressions): every address has its own key. Read literally, the draft then gives every address its own slot space,
cursor and ceiling. A wallet with k used addresses can make k x C(H) signatures by height H, so the schedule bounds no
wallet-wide quantity, and the signer must keep a durable cursor (and for mode 1 a protected bound) for every derived
key it has ever signed with. The worked example, with 65,536 indices on one key and a cursor at 31, is the other
structure: one long-lived key behind a reused address. The pinned SHRINCS text separates the two the same way. Its
table under "Why does the stateful path use 'flexible' XMSS?" gives for UXMSS the signature budget "Sign only a few
times" and the primary use cases "Personal wallets; single-use certification; cooperative signing", and for BXMSS "Sign
many times" and "Address reuse; L2 protocols; persistent identity".
BIP 388 calls a key without `/*` "a total loss of privacy". The text supports only the literal reading, so this is
Minor: what is missing is a statement of its consequences and of the structure the example assumes. No descriptor for a
stateful key exists yet (line 214), so no signer faces the choice today.

Proposed addition to "Scope and units":

> With a ranged descriptor every derived key is a separate actual key with its own slot space, cursor and ceiling. The
> schedule then limits each key and not the wallet, and the signer must keep durable state for every derived key it has
> signed with. A pool that needs one bound for the whole wallet uses descriptors over fixed keys, which means reused
> addresses.

### l4-14 (Minor) The Bitcoin Core citation points at the wrong lines

Quoted, line 230: "[Bitcoin Core's finality check](https://github.com/bitcoin/bitcoin/blob/v30.0/src/validation.cpp#L139-L156)
shows the candidate height and median-time calculation."

At tag v30.0 lines 139-156 are the closing brace of `FindForkInGlobalIndex`, a declaration of `CheckInputScripts` and the
first nine lines of `CheckFinalTxAtTip`. The two statements the sentence promises are outside the range:

```
148	bool CheckFinalTxAtTip(const CBlockIndex& active_chain_tip, const CTransaction& tx)
158	    const int nBlockHeight = active_chain_tip.nHeight + 1;
165	    const int64_t nBlockTime{active_chain_tip.GetMedianTimePast()};
168	}
```

The range fits the v25.0 layout, where the function is at lines 139-159. Function position by tag: v25.0 L139-159, v26.0
L138-158, v27.0 L142-162, v28.0 L141-161, v29.0 L146-166, v30.0 L148-168, v31.1 L154-174. Replace the URL with
`https://github.com/bitcoin/bitcoin/blob/v30.0/src/validation.cpp#L148-L168`. Because line 112 also covers relative
locks, add `https://github.com/bitcoin/bitcoin/blob/v30.0/src/consensus/tx_verify.cpp#L17-L105` (`IsFinalTx`,
`CalculateSequenceLocks`, `EvaluateSequenceLocks`).

### l4-15 (Minor) Multi-signer rounds: no way to test a request without consuming slots, and no rule for a request that already carries the signer's signature

Quoted, line 106: "A fresh signing invocation, including a retry or a replacement, needs a fresh slot. Re-transmitting
previously produced signature bytes unchanged needs none.", and line 17: "The record contains no live signing counter."

Every signer has the same ceiling but its own cursor, and nothing lets a coordinator learn whether a co-signer will
accept before the others sign. Traced with the reference transitions on the first vector (2-of-2 pool, ten inputs):

```
2-of-2 pool, one transaction with 10 inputs, tip 904320 C(H) = 34
signer 1: cursor 20 -> reserves (20, 30) and signs; persisted cursor 30
signer 2: cursor 28 -> ValueError(insufficient signing slots): refuses
result: no transaction; signer 1 has used 10 slots = 1440 blocks of credit; credit left for signer 1 at this tip: 4
```

The same happens when the second signer refuses for any other reason (l4-1: unconfirmed input; l4-10: path; debit cap).
A second, smaller waste: a PSBT is often shown to the same signer twice (a rescan of a QR code, a round that comes back
with other signatures added). Read literally, the second presentation is "a fresh signing invocation" and costs a
second slot per input, although the request already holds the signer's own valid signature. Both fail closed, hence
Minor.

Proposed addition after line 106:

> A signer SHOULD offer a check that evaluates a request completely, including the credit available for every key it
> would use, and reports the result without reserving a slot. A coordinator SHOULD obtain a positive check from every
> intended signer before any of them signs. If a request already carries a valid signature by a covered key over the same
> signature hash, the signer SHOULD keep that signature and reserve nothing for that input.

### Nits (one line each)

- l4-16 (Nit) Line 230 pins Bitcoin Core v30.0. The tag is fine for source, but the 30.0 and 30.1 binaries were withdrawn (bitcoincore.org, 2026-01-05, "we have removed the binaries for affected releases"; `https://bitcoincore.org/bin/bitcoin-core-30.0/` now returns 404). A commit permalink, or a current tag with the corrected lines, avoids the question.
- l4-17 (Nit) Lines 43, 106, 191, 228 and 229 link BIPs through bips.dev, a third-party rendering (its pages name `github.com/nickmonad/bips.dev`); the canonical text is `github.com/bitcoin/bips`. The BIP 393 link (line 191) points at `master` of a Draft, while the argument depends on its sentence "Implementations that encounter an unknown annotation key MUST ignore it"; pin a commit (c1adae92e056679a24d0849d46a9909e5f3cbf93 has it).
- l4-18 (Nit) Lines 49-53: `T(t, x)` is the BIP 340 tagged hash ("SHA256(SHA256(tag) || SHA256(tag) || x)", BIP 340 line 120). Say so and cite it. After the fixes above the reference list should also name BIP 389, BIP 388's rules, BIP 370/371, BIP 325 and BIP 341.
- l4-19 (Nit) Line 45 "change checksum spelling": a BIP 380 checksum has one valid spelling (lowercase bech32 characters; `raw(deadbeef)#89F8SPXM` fails both the BIP 380 reference `descsum_check` and Core). The real hazards are re-spelling `h` as `'`, adding or dropping key origin, and recomputing; name those.
- l4-20 (Nit) Line 43 "with no annotations" is not defined where it is used (BIP 393 appears only at line 191). Say "no BIP 393 annotation part (no `?` after the script expression)". The reference codec accepts the BIP 393 test vector `wpkh(0260b2…e600)?bh=150000#8kehtsrj` as a receive descriptor, and a mainnet `xpub` descriptor under the regtest genesis, because it does not parse descriptors; add a sentence that extended keys MUST carry the version bytes of the record's network (Core on regtest rejects the `xpub`), and consider descriptor-level invalid vectors.
- l4-21 (Nit) Line 58: the genesis field uses the displayed byte order. Lightning's `chain_hash` uses the opposite order (BOLT 0, lightning/bolts 19146282: "Unlike `bitcoin-cli`, the hash is not reversed but is used directly", mainnet `6fe28c0a…00000000`). Add the mainnet value `000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f` to the table or the vectors, which today cover regtest only.
- l4-22 (Nit) Line 229: BIP 174 describes "roles" (Creator, Updater, Signer, Combiner, Input Finalizer, Transaction Extractor); the word "stages" does not occur in it.

## Answers to the lens questions

**Next-block eligibility (lines 112-114) against BIPs 65, 68, 112, 113 and Core v30.0.** Correct as far as it goes: rows
A to D and F under l4-4 reproduce each rule on a node. Not enough to implement from: l4-1 (which test), l4-4 (which
inequalities and which times), l4-14 (the cited lines).

**Chain evidence (lines 124-130) against SPV and header-chain facts.** The limits the draft states are right. A header chain
shows a minimum height on one branch and says nothing about freshness. An inclusion proof does not show that an output
is unspent, and Bitcoin has no commitment to the UTXO set, so unspent status can only be asserted by a party the signer
trusts. Conditions to add: l4-9. The structural problem: l4-2. The one height that needs no chain view: l4-7.

**PSBT flow (BIP 174, BIP 370) with several signers and a coordinator.** A signer under this draft is not a BIP 174 Signer
(l4-2). In a round, a coordinator cannot test acceptance without burning the other signers' slots (l4-15), a standard
signer signs every leaf (l4-10), and amounts need the previous transactions (l4-6). A k-of-n round that collects all n
signatures wastes n-k slots per input by design. With PSBT version 2 the signer first computes the transaction's
nLockTime by BIP 370's "Determining Lock Time" rule and clears the modifiable flags, which agrees with the draft's
requirement that signatures commit to all inputs and outputs. A consolidation has to pay to the change descriptor;
paid to a receive address it counts in full against max_debit (line 122).

**How air-gapped hardware signers work today.** They take a PSBT and return it signed. The host is untrusted (BIP 388).
They have no clock (Coldcard), and the documents consulted describe no chain view. Registration is either stored on the device or returned to the host as
a MAC (BIP 388; Ledger is stateless). Some keep no state at all (SeedSigner). Consequences for the draft: a stateless
device cannot implement it (line 203 already says the format provides no storage); a stateful one needs the chain
context of l4-2 or the lock height of l4-7; the stateless registration model fails lines 78 and 212 (l4-12). One
shipping device already enforces a per-transaction cap and a height-based velocity limit from the PSBT's nLockTime
(l4-7).

**BIP 380, BIP 388 and draft BIP 393: is a separate record justified, or should this extend BIP 388?** A separate record
is justified. The draft reads BIP 393 correctly ("Implementations that encounter an unknown annotation key MUST ignore it
and MUST NOT reject the descriptor"), so a restriction cannot ride there, and BIP 380 has no extension point that old
parsers would refuse. But the record should be defined as mandatory metadata of a BIP 388 registration, which BIP 388
invites ("Implementations can add additional metadata that is stored together with the wallet policy for the purpose of
wallet policy registration and later usage"), and it should take its receive/change pair from BIP 388's rules or say
why it cannot (l4-3). The likely reason, that hash-based keys cannot do BIP 32's public child derivation and so do not
fit BIP 388's extended-key placeholders, is nowhere in the draft, and it decides how slots relate to addresses (l4-13).
`Requires: 380` is right. No BIP 380-family descriptor exists for any stateful key today, so no signer can activate the
signing rules yet, as line 214 says.

**The network field per network.** The five default genesis hashes were checked against Core source and against running
nodes (table under l4-5). The field does not separate signets or chain splits (l4-5). Its byte order is the reverse of
Lightning's `chain_hash` (l4-21). Extended keys in the descriptors carry their own network version bytes, which a signer
should compare with the record (l4-20).

**Descriptor rules (charset, checksum, BIP 382 sample).** The character set is BIP 380's input set minus the space.
Nothing is lost: Core rejects every tested descriptor that contains a space, although the checksum algorithm accepts
it. Requiring the checksum is allowed (BIP 380: "applications may choose to reject descriptors that do not contain a
checksum"). The two sample descriptors are valid BIP 382 `wpkh()` expressions over compressed keys, and their checksums
verify with the BIP 380 reference code and with Core. The pair rule is the weak point (l4-3).

## Reference link check

Every link in the draft was fetched on 2026-12-15. All return HTTP 200.

| Line | Target | Says what the draft says it says? |
|---:|---|---|
| 31 | RFC 2119, RFC 8174 (rfc-editor.org) | Yes. |
| 43 | bips.dev/380/ (BIP 380, Deployed) | Yes. Third-party rendering (l4-17). |
| 106, 229 | bips.dev/174/ (BIP 174, Deployed) | Yes, except "stages" (l4-22). |
| 191 | bips.dev/388/ (BIP 388, Complete) | Yes: it "addresses wallet policy registration". |
| 191 | github.com/bitcoin/bips, `master`, bip-0393.mediawiki (Draft, assigned 2026-03-17) | Yes: annotations for recovery; unknown keys MUST be ignored. Unpinned (l4-17). |
| 214 | github.com/SHRINCS/bips at 7bfbd444, `#on-managing-state` | Yes: `Version: 0.2.0`; the heading exists (line 2974); "State counters must not be backed up and restored by any mechanism"; "MUST refuse to sign with the stateful path, and utilize only the stateless signing path". |
| 228 | bips.dev/65/, /68/, /112/, /113/ (all Deployed) | Yes. |
| 229 | bips.dev/382/ (BIP 382, Deployed) | Yes: it specifies `wpkh()` and `wsh()`. |
| 230 | developer.bitcoin.org devguide, `#simplified-payment-verification-spv` | Yes; the anchor exists. "This does not guarantee validity of the transactions that are embedded"; "A full node can simply lie by omission". |
| 230 | github.com/bitcoin/bitcoin v30.0 `validation.cpp#L139-L156` | Right function nearby, wrong lines (l4-14). |
| 231 | rfc-editor.org rfc8554.html `#section-9.2` | Yes; the anchor exists. Section 9.2 "Stateful Signature Algorithm" is about writing key state to storage reliably. |
| DISCUSSION.md 48 | bips.dev/360/, bips.dev/361/ (both Draft) | Yes: "Pay-to-Merkle-Root (P2MR)" and "Post Quantum Migration and Legacy Signature Sunset". |

## What holds

What this review tried to break and could not, one line each.

- The regtest genesis hash in all three valid vectors equals Core's (source assertion at `chainparams.cpp:593` and a running node).
- The sample descriptors' checksums `ucxz0gak` and `wg9vgf99` verify with the BIP 380 reference code and with Core 31.1.
- The allowed bytes 0x21-0x7e are a subset of BIP 380's input set, which is exactly the 95 printable ASCII characters 0x20-0x7e; the excluded space is rejected by Core in all five placements tried.
- The debit limit bound 2,100,000,000,000,000 equals `MAX_MONEY` (`src/consensus/amount.h:26`).
- "A nonzero locktime alone does not imply a future payment": true (row A3; Core's wallet sets nLockTime to the tip height, `spend.cpp:1007`).
- "Height-based finality uses the candidate block height": true (rows A1 and A2; `validation.cpp:158`).
- What lines 126-130 say headers and inclusion proofs cannot show agrees with the developer guide and with the absence of any UTXO commitment.
- "compare accumulated work when selecting between branches" matches node behaviour (lab4: the weaker branch stays headers-only).
- "After finalization a wallet MAY test local mempool acceptance without broadcasting": `testmempoolaccept` does exactly that, and every experiment here used it.
- "A time lock does not expire another spending path" and "Timelocks govern the earliest time a spending path can be used": the lock rules of BIPs 65, 68, 112 and 113 only delay; none disables a path.
- BIP 393 and BIP 388 are described accurately, and DISCUSSION.md's one-line descriptions of BIP 360 and BIP 361 match their titles.
- The SHRINCS link: the commit exists, the version is 0.2.0, the anchor exists, and both rules the draft attributes to it are there in those words.
- RFC 8554 section 9.2 is about reliable storage of the signing state, as the draft says.
- The restore rule (lines 82 and 141: a restored key never starts at zero, a lost or copied device needs a new seed) is the right answer to seed-phrase practice, where every backup is a copy of the key.
- The worked example's ceilings match the reference `ceiling()` (C(904,320) = 34, C(904,464) = 35), and "Using ... 904,319 instead would repeat index 33" is arithmetically right (C(904,319) = 33).
- `T(t, x)` is exactly the BIP 340 tagged hash.
- The slot accounting is sound against Bitcoin's signature-hash rules. Each input, each leaf and each session signs a different message (block K: the same transaction id, two different messages for one input) and the draft charges a slot for each; the one exemption, resending unchanged bytes (line 106), signs nothing.

## Outside my lens

- The export has no container or text form (record plus two descriptors; hex, base64, QR and file layout are all open), which a second implementer meets before anything else (l5).
- The pinned SHRINCS text says UXMSS signatures are "Compact, grows with use", so mode 1's jump to C(U) has a size cost per skipped index that the draft does not price (l2).
- Two epochs of one pool with the same descriptor pair have the same `policy` field, and a PSBT has nothing that says which epoch a request is for (l1, l3).

## Sources

Fetched 2026-12-15 as raw text. Saved under `l4work/src/` in the reviewer's copy.

- github.com/bitcoin/bips at c1adae92e056679a24d0849d46a9909e5f3cbf93 (2026-12-09): BIPs 32, 34, 54, 65, 68, 94, 112, 113, 143, 174, 322, 325, 340, 341, 342, 360, 361, 370, 371, 380, 382, 388, 389, 393.
- github.com/bitcoin/bitcoin at tag v30.0: `src/validation.cpp`, `src/consensus/tx_verify.cpp`, `src/consensus/consensus.h`, `src/consensus/amount.h`, `src/kernel/chainparams.cpp`, `src/pow.cpp`, `src/chain.cpp`, `src/chain.h`, `src/policy/policy.h`, `src/script/descriptor.cpp`, `src/script/sign.cpp`, `src/wallet/spend.cpp`, `src/wallet/wallet.h`, `doc/release-notes.md`. Also `src/validation.cpp` at tags v25.0 to v31.1 (function position) and `src/consensus/tx_verify.cpp` at v31.1 (the `diff`).
- bitcoincore.org: the release directory index and the notice of 2026-01-05, "Wallet Migration Failure May Delete Unrelated Wallet Files In Bitcoin Core 30.0 and 30.1".
- rfc-editor.org: RFC 2119, RFC 8174, RFC 8554 (text and HTML).
- github.com/SHRINCS/bips at 7bfbd444c4dd8b3899413509b4c0fec5a5c3a1de: `bip-XXXX.md`.
- developer.bitcoin.org/devguide/operating_modes.html.
- bips.dev pages 65, 68, 112, 113, 174, 360, 361, 380, 382, 388, 393.
- github.com/LedgerHQ/app-bitcoin-new at 4a81b95bf4b2 (develop): `doc/wallet.md`.
- github.com/Coldcard/firmware at 182bcbcf5425 (master): `docs/limitations.md`, `docs/spending-policy.md`, `docs/proof-of-reserves-bip-322.md`.
- github.com/SeedSigner/seedsigner at 2cd00e28923c (dev): `README.md`.
- github.com/lightning/bolts at 191462825ae3 (master): `00-introduction.md`.
- gitlab.com/bitcoin-cash-node/bitcoin-cash-node, `master` as fetched (commit not pinned): `src/chainparams.cpp`.

Vendor behaviour beyond the quoted documentation lines is not claimed.

SECRET none

C 0 / I 3 / M 12 / N 7
