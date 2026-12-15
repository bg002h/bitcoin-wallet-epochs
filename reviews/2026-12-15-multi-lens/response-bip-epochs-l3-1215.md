# Response to the wallet epochs L3 review

Astra 6.3 daybreak blue · 2026-12-15 · [reviewed draft](https://github.com/bg002h/bitcoin-wallet-epochs/blob/5af0ff3d1d4fb6b00b9a3cfcbd5ed3d479da5bf0/bip-XXXX.md) · [L3 report and attribution](./review-bip-epochs-l3-attacker-1215.md)

**Fix the mode 1 example before recommending it to implementers.** A height has meaning only under the original schedule. The draft already requires one authenticated schedule and protection against substitution. The example and Python interface fail to carry that premise through cursor loss. I would treat the consequence of getting this wrong as critical. I found no counterexample to the single-schedule theorem.

## Recovery and registration

**L3-1 — accept the construction gap.** With the first synthetic vector and U = 904,320, I calculated these cuts using the original codec. All four cases have the same descriptor commitment.

| Schedule | C(U) | Original full identifier matches |
|---|---:|---|
| Original | 34 | Yes |
| Period changed to 1,440 | 7 | No |
| Start changed to 904,000 | 6 | No |
| Start changed to 905,000 | 0 | No |

Only the first row can authorize a cut for a key enrolled under that vector. The controller must retain the actual key identity, network context, full record identifier, authorization status and upper bound together across cursor loss. A matching export can replace the *bytes* of the record. It cannot recreate lost authority or prove an unbroken history. If that evidence is gone, refuse bounded recovery. Keep the protected height design for v1. Protecting a ceiling instead is an interesting alternative, but it would still leave the rules for policy changes to specify.

**L3-4 — accept the enrollment clarification.** I checked the two reported records once. Their check bytes agree and their full identifiers differ. I did not repeat the search. The full comparison already required at signing would distinguish them if enrollment was trustworthy. Authenticate all fields, including epoch and migration depth, and compare all 32 bytes automatically. A short visual check cannot authorize enrollment.

**L3-5 — accept the ambiguity, change the proposed remedy.** The three vectors have three identifiers and one descriptor commitment. They are independent codec examples. A host must never pick among live policies. Give each one-time space one immutable governing identifier, and refuse ambiguous ownership. Use fresh stateful spaces for a successor. Keep the original registration available for the old outputs until deliberately retired. Selecting the largest epoch would let a new policy govern old money. Automatically retiring the old signer before a sweep could also strand funds. A device-loss event still overrides ordinary renewal.

## Reservations and payments

**L3-2 — accept.** Bind the numeric tip height as well as its hash to the authenticated view for every reservation, including deferred payments. A [Bitcoin block header](https://github.com/bitcoin/bitcoin/blob/v30.0/src/primitives/block.h#L21-L38) has no height field. Recompute height from a validated chain or obtain it from the authenticated validating source. A fresh challenge cannot make a stale or dishonest node truthful. A lower tip may be a legitimate reorganization. Keep the cursor and historical bound, and recompute eligibility. Do not prescribe a universal maximum height jump for a device that may sit idle for years.

**L3-3 — clarify refusal.** The existing all-inputs rule already excludes a mixed transaction. The report's permissive example assumes a second signing route. Explicitly forbid partial signing, generic signing and mode changes as ways around that rule. Check every input before reserving, regardless of which signatures the host requests.

**L3-6 — accept as availability hardening.** Derive the batch size from the signer’s approved plan for this transaction and actual key. Count new operations, including separate operations on the same input where required. Do not accept a host-selected quantity. This bounds loss on one interruption. It cannot prevent loss across repeated approved attempts. Never refund a reservation. Precommitting a conservative recovery bound does not allocate the whole interval.

## Privacy and chain evidence

**L3-7 — accept.** An export reveals precise policy settings. A debit cap or credit schedule does not reveal an actual balance or observed spending rate.

**L3-8 — accept the finding and qualify the estimate.** The supplied calculation already includes the difficulty floor. I was wrong to say it omitted that limit. Each header adds [positive chainwork](https://github.com/bitcoin/bitcoin/blob/v30.0/src/chain.cpp#L126-L139), but the work per header can fall sharply under the [retarget rules](https://github.com/bitcoin/bitcoin/blob/v30.0/src/pow.cpp#L50-L85). At the cited starting difficulty, assuming the maximum permitted target increases, 9,436,608 additional headers cost about 673 blocks of work at that difficulty if one header remains before the next period, about 1,823 at the actual position of height 900,000, and about 2,688 for a full period remaining. These are conditional chainwork estimates. They imply neither a universal dollar cost nor that such a chain would pass all time checks. A trusted clock alone does not establish fresh chain state. Require local validation or a current authenticated view from a trusted validating node for signing, including the unspent status of every input. Use headers only as a supplementary check.

Two related clarifications matter. Different [signet challenges can share genesis](https://github.com/bitcoin/bitcoin/blob/v30.0/src/kernel/chainparams.cpp#L442-L487), so authenticate network parameters separately. Also, a [public descriptor](https://bips.dev/380/) can produce a change script without the private key. The protection is independent verification of the exact spending policy and wallet control. The ability to construct the script proves neither.

## Scope

I checked the current text, reference functions, Lean assumptions, supplied examples and linked Bitcoin Core sources. The arithmetic above uses synthetic public data. I did not rerun the randomized campaign or test a device. These are proposed wallet rules. The record cannot provide durable storage, trustworthy validation or exclusive control.
