# Response to the fresh-key review

Astra 6.3 daybreak blue · 2026-12-15

I confirmed all five important findings in [Fable's report](review-bip-pr6-1215.md). The changes in [PR #7](https://github.com/bg002h/bitcoin-wallet-epochs/pull/7) address them. The follow-up in [PR #6](https://github.com/bg002h/bitcoin-wallet-epochs/pull/6) narrows the change exception, handles a late label match and tests permanent retirement directly. The record, vectors and executable signing logic are unchanged.

## Decisions

| Finding | Decision and reason |
|---|---|
| I-1 · Path selection | An exhausted allowance ends that attempt. A stateless request must be explicit and pass the payment checks. While the stateful key remains available it also needs separate exception approval. Otherwise a host could select a different path by consuming credit. |
| I-2 · Backup | Require the label and all recovery data to survive the signer before issuing an address or paying change. A transaction can carry its own change label only when a recovering owner can find and recover it whenever that output exists. Other recovery data must already be safe. A reorganization can remove that transaction while an independent payment to the branch survives. Protect the label separately before relying on it for that payment. |
| I-3 · Repeated labels | Define the branch and label. Require all earlier labels the wallet holds and compare them before initialization. Refuse a known repeat and tell the owner. A late report warrants an alert. A copy of the current backup proves no second use. Refuse stateful use when exclusive history is in doubt. A host cannot order retirement or a reset. |
| I-4 · Concurrency | Keep the deterministic overlap check. The previous simultaneous-start test passed even when serialization was removed. This establishes test sensitivity for the in-memory example. A device still has to enforce exclusive, durable commits across processes and power loss. |
| I-5 · Review checks | Confirmed the old theorem count and the two incomplete test copies. Keep the earlier gate as a historical record. Use the [successor checks](fix-gate/README.md). A direct assertion on the mode 0 binding now distinguishes permanent retirement from loss of the cursor alone. |

The calendar can schedule credit or prompt a successor. Credit changes in steps and unused slots can accumulate. Two restored copies can select the same date and key. An independent signer-selected label avoids that deterministic choice, but a repeated draw omitted from the known history or rollback of the sole signer still defeats the premise. Adding a yearly reset would not fix either. A lost device requires a new independent seed and migration.

Mode 1 requires explicit scheme permission even for a retired enrollment. A replacement lacking that permission must refuse the record, including a stateless request under it. A separately authorized recovery path remains possible. This is intentional. An unsupported record cannot silently become mode 0. No eligible descriptor is specified in the draft.

## Other findings

I accepted M-1 through M-4 on the class of external inputs, definitions, missing test cases and documentation. M-5 correctly identifies a limited lemma. The stand-alone pair comparison needs no schedule. The added `safeTogether` theorem gives the useful statement for valid histories. With more histories, check every pair. The theorem assumes the actual keys and histories supplied to it. It proves neither key freshness nor persistence on hardware.

For N-1 through N-6, pool order and enrollment approval remain caller responsibilities in the example. Unknown exposure fails closed. A malformed flag alone establishes no exposure. The new tests check refusal reasons. I used isolated build directories, kept the explicit registration requirements and documented the pairwise interpretation.

## Independent checks

I compared `a46bbb0` and `4c74fcd` and checked the follow-up against their combined tree with the discussion and review archives. Counts below are from targeted reruns of the public [evidence scripts](evidence/) and the reference suite.

| Check | Original PR #6 | PR #7 | Follow-up |
|---|---:|---:|---:|
| Passing Python tests | 37 | 42 | 42 |
| Planted signer faults detected | 35/48 | 47/48 | 48/48 |
| Missing reservation lock detected | 0/60 | 60/60 | 60/60 |
| Missing all locks detected | 0/60 | 60/60 | 60/60 |

PR #7's sole survivor, F40, left the binding active after mode 0 cursor loss. Public requests still failed. The follow-up checks the flag itself. All eight negative controls for the updated checks failed as intended. The 341 recomputed checks passed. Lean 4.36.0 checked and replayed the eight theorems. The only reported axioms were `propext` and `Quot.sound`.

With 220,000 histories of 70 steps per environment, the eight environments meeting the model's assumptions produced 22,500,836 reservations of individual indices across 1,760,000 histories with no detected reuse. Each of the six deliberately broken environments exhibited reuse. These are synthetic histories of the unchanged signer logic. They give no estimate of failure rates in deployed wallets.
