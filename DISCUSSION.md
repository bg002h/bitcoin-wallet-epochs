# What happens to the first signature after recovery?

**A question for Bitcoin's post-quantum debate**

When comparing signature proposals, ask each one to demonstrate the first safe spend after a failed signing attempt, a restored backup and a lost device. Measure the recovery witness and the cost of moving funds alongside the ordinary signature.

## A payment that never appeared on chain

A signer produces a partial signature using one-time index 33. Its battery dies before the PSBT reaches the host. An older backup says 33 is next. A chain rescan finds no payment.

Now change just one detail. The battery dies immediately before signing. The backup and chain look identical. A wallet that blindly uses 33 again cannot distinguish these histories.

The [draft](bip-XXXX.md) requires durable reservation before signing. A failed attempt may waste a slot. It must never make that slot available again.

## Can a calendar help?

Imagine a savings wallet that typically signs once a month. Give it four initial signing slots per key and one more per 144 blocks. By the end of 30 intervals, it has permission to consume at most 34 indices, numbered 0 through 33. If it has used only three, it can still handle a burst of requests.

If the **same device** loses its exact cursor but retains the original protected key-to-record binding and evidence that no later interval was ever admitted, it could skip to 34 and wait for the next credit. A height alone is ambiguous. A different schedule could give just seven slots at that height. Recovery requires a compatible scheme, a hard ceiling on every allocation under the original schedule, and proof that no other session can use the key. The [Lean model](bip-XXXX/Epoch.lean) describes the arithmetic under those assumptions.

Three counterexamples narrow the claim.

* The height a signer is shown today can be lower than a height it used yesterday. The node it asks may be behind, or the chain may have reorganized.
* Two restored devices can independently choose 34. A verified header cannot decide which one owns the next signature.
* With 256 slots and four available at the start, the recovery ceiling reaches capacity after 252 intervals. A low-volume signer may still have most slots left, yet the calendar can no longer recover them safely.

A calendar can still say when to renew. A new year can prompt the owner to enroll a successor with fresh keys. It cannot show that a key is unused. If keys were derived from the year, two devices restored from one seed in the same January would derive the same key, and both would start at index zero. The draft takes freshness only from key material that the signer itself created. Where that is a label the signer drew under an existing seed, the label has to be stored where it survives the signer before the new keys receive anything. The seed alone no longer finds those funds.

For a device that may be in another party's hands, the proposed rule is simpler. Use a fresh seed. Sweep through the scheme's stateless operation or an independent recovery path and verify the destination and confirmations. A routine renewal of an heir timelock cannot revoke an old signing ancestor.

## What can an owner independently check?

A verified signature may identify the exact leaf used for one input. A user-confirmed date and a trusted earlier observation can also flag implausible heights. [Worked examples](bip-XXXX/evidence.md) cover private signing receipts, the difference between a leaf coordinate and a wallet counter, and a date check using an assumed average of 9 to 11 minutes per block. Neither observation proves that a slot is unused.

## What should different pools of money require?

| Pool | Main design question |
|---|---|
| Everyday spending | Can the signer handle bursts, fee replacements and concurrent requests? |
| Checking | How many attempts can be abandoned without blocking the next payment? |
| Savings | Is waiting for another interval acceptable after a controlled recovery? |
| Retirement or inheritance | Can the owner or heirs recover years later without the original device, online service or current counter? |

A wallet can assign different policies to these pools. On-chain maturity controls when funds become spendable. Signer limits govern offline attempts. A debit cap limits one transaction. Each addresses a different risk.

## Questions for reviewers

1. Should version 1 include bounded recovery at all, or should every loss of trusted state require an independent fallback?
2. What mechanism keeps a coarse bound intact when the exact cursor is lost, and what does that mechanism cost on real hardware?
3. What are the witness size, fees, recovery delay and backup requirements for a wallet with 1, 10 and 100 affected outputs?
4. Should a hardware signer insist on next-block eligibility by default, and how should it authenticate current input data when air-gapped?
5. Can two independent implementations exchange this policy without either silently relaxing a restriction?
6. Where should a wallet store the label of a branch that its signer selected, so that a restore from the seed finds the funds, and what has to be in place before the first address is issued?

[Draft BIP 360](https://bips.dev/360/) concerns an output construction. [Draft BIP 361](https://bips.dev/361/) discusses migration and legacy signature sunset. This wallet draft takes no position on activating either. The goal is to make recovery behavior part of the comparison before choosing a signature system.
