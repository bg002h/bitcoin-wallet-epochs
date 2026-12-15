# What can a wallet learn from a signature or a date?

Discussion examples for [Wallet Epochs](../bip-XXXX.md). Neither example changes the record, the PSBT or the transaction.

## Which index did this transaction use?

For a signature scheme that authenticates a one-time coordinate, **read it from the verified signature**. First establish the exact input, spending path, key, message and scheme parameters. Verify the signature under that key and message before interpreting the coordinate. A transaction can contain several signatures under one key or signatures under different keys. There need not be a single index for the transaction.

For example, the [SHRINCS draft stateful encoding](https://github.com/SHRINCS/bips/blob/7bfbd444c4dd8b3899413509b4c0fec5a5c3a1de/bip-XXXX.md#L3233-L3237) already includes leaf height and leaf index. A [stateless signature](https://github.com/SHRINCS/bips/blob/7bfbd444c4dd8b3899413509b4c0fec5a5c3a1de/bip-XXXX.md#L3293-L3314) has no FXMSS slot. These are scheme examples, not deployed Bitcoin signature types.

Invert [leaf selection](https://github.com/SHRINCS/bips/blob/7bfbd444c4dd8b3899413509b4c0fec5a5c3a1de/bip-XXXX.md#L3112-L3134) using the enrolled shape and depth d. The pairs below are in (index, height) order.

* Balanced, 1 ≤ d ≤ 64. Require height 255−d and index below 2^d. The ordinal equals the index.
* Unbalanced, 1 ≤ d ≤ 255. For index 1 the ordinal is 254−height and must lie in [0, d). The final pair (0, 255−d) gives ordinal d. Reject other pairs.

At unbalanced depth three, the four pairs are (1, 254), (1, 253), (1, 252), and (0, 252). Recording the index field alone would give three indistinguishable ones. Even a verified ordinal proves use of that slot, never the absence of later signatures.

### A private signing receipt

If the signer needs an audit trail, keep it authenticated and private under the scheme's storage rules. For a scheme without a public coordinate, this is a statement by the signer. The transaction alone may provide no way to check it.

| Event | Evidence to retain when permitted | Meaning |
|---|---|---|
| Durable reservation | Bind the local operation ID, enrolled key and record, input outpoint and position, signing path, signature mode, exact message digest and allocated ordinal to the commit. | Slot consumed. Signature production unknown. |
| Signature produced | Link a digest of the exact verified signature bytes to that operation. | A signature exists. Delivery and broadcast remain unknown. |
| Final transaction inspected | Match the signature in the actual input and record the final transaction identifiers, including the witness identifier where applicable. | Evidence for this transaction. Confirmation remains a separate observation. |

When the signature exposes a coordinate, check that it maps back to the reserved ordinal before release. On a mismatch, withhold the result and stop stateful use. Keep the reservation consumed.

For example, a receipt for slot 31 can show a produced signature while slot 32 has only a reservation after a power loss. Both are consumed. A replacement that needs fresh signing gets fresh slots. Never resume a half-finished reservation. If the receipt and trusted signer state conflict, stop stateful use and resolve the discrepancy.

A [SegWit txid excludes witness data](https://bips.dev/141/). A [PSBT](https://bips.dev/174/) can also contain signatures never included in the final spend. Keep receipts local. Publishing stable key handles, policy identifiers or counters can connect payments. Do not add an on-chain counter or export a restorable cursor. An incomplete, old or even authentic receipt log cannot authorize the next index. Follow the [scheme's state rules](https://github.com/SHRINCS/bips/blob/7bfbd444c4dd8b3899413509b4c0fec5a5c3a1de/bip-XXXX.md#L2977-L2998).

## Does the height look plausible for today's date?

Suppose the owner can attest today's UTC date on the signer. Start with a trusted observation of the current tip on an earlier UTC date, including network, height and hash. The date is when a current tip was independently observed. Do not substitute the timestamp in an old header. Check that the anchor is still on the accepted branch. If that fails, obtain a new independent anchor. Never refresh the anchor from a plausibility check alone.

Bitcoin mainnet [targets ten minutes](https://github.com/bitcoin/bitcoin/blob/v30.0/src/kernel/chainparams.cpp#L100-L103) per block. For illustration assume an average waiting time of 9 to 11 minutes. Individual blocks can arrive outside that range. If the dates differ by D days and both times of day are unknown, elapsed time can range from max(0, D−1) to D+1 days. With exact observation times, use their actual difference instead.

| Days apart | Nominal additional blocks, rounded out | With illustrative random variation |
| ---: | ---: | ---: |
| 1 | 0–320 | 0–394 |
| 30 | 3,796–4,960 | 3,540–5,216 |
| 365 | 47,650–58,560 | 46,799–59,411 |

For a trusted observation at 900,000, the 30-day row suggests inspecting a reported tip outside 903,540 through 905,216 before proceeding. Both the date uncertainty and the assumed range of rates matter. The check gets less precise in absolute blocks as the observation ages.

### Reproduce the table

```python
from math import isqrt

def block_window(days):
    if type(days) is not int or days < 0:
        raise ValueError("dates out of order")
    low = 1440 * max(0, days - 1) // 11
    high = 160 * (days + 1)
    radius = 1 + isqrt(12 * high - 1)  # ceil(sqrt(12 * high))
    margin = 12 + radius
    return (low, high), (max(0, low - margin), high + margin)
```

The last column assumes a [Poisson count](https://www.itl.nist.gov/div898/handbook/eda/section3/eda366j.htm) X over a fixed observation interval, with mean μ in [low, high]. For a margin m, the exponential moment E[exp(tX)] = exp(μ(exp(t)−1)) gives the two-sided bound

```
Pr(|X − μ| ≥ m) ≤ 2 exp(−m² / (2(μ + m))).
```

The chosen m satisfies m² ≥ 12(high + m), so the chance of falling outside the padded interval in this model is at most 2 exp(−6), under 0.5% per fixed observation. This is a conditional illustration. Changes in hash rate and difficulty, reorgs, an inaccurate date, adaptive timing or a dishonest source can invalidate the interpretation. It gives no probability that a reported tip is honest.

Use a discrepancy to pause and obtain better evidence. A passing result cannot authenticate the tip, enforce precise timestamp rules, establish unspentness, release credit or replace the protected historical bound. Never use the upper end as the signing height or the recovery cut.
