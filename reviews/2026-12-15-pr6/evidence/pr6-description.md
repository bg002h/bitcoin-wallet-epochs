Description of pull request #6 of github.com/bg002h/bitcoin-wallet-epochs, "Distinguish fresh signing keys from recovered branches", as fetched on 2026-12-15 with `gh pr view 6 --json body` (head a46bbb01e5fae23204e798f97321fc4edf147bd3, created 2026-12-15T23:34:53Z, not edited since). Everything below the line is the description, unchanged.

---

## Design decision for review

A new year can prompt renewal. Only a genuinely fresh key can start a new signing space at zero. This applies the parts of [the rotation research](https://github.com/bg002h/bitcoin-wallet-epochs/pull/5) that fit version 1. The 112-byte record, its vectors and its encoding remain unchanged.

Suppose two devices restore the same seed in January. Each can see the correct date and a valid chain. Each may have missed a partial signature that never reached the host. If both devices derive the same yearly key, both could independently choose index zero. Waiting until different heights does not resolve this.

## Proposed BIP wording

For discussion under **Registration** and **Recovery**, before editing the specification.

> A wallet MAY use a calendar date or a block height to prompt enrollment of a successor. A signer MUST NOT treat the date, height, epoch number or input position as evidence that a key has never signed. A change in any of these values MUST NOT reset an existing cursor.
>
> A wallet using signer-selected branches SHOULD retain the information needed to discover outputs under prior branches. Discovering an old branch gives no authority to initialize its counters. A replacement signer with no surviving state for such a key enrolls it as retired. An intact signer continues to apply each existing key’s original registration.
>
> Insufficient credit or uncertainty about a cursor does not authorize a change of signing mode. A stateless request remains subject to the scheme, registration, payment and approval rules. If required evidence is missing, the signer MUST refuse.

Possible exposure still requires a new independent seed and migration. Mode 1 remains restricted to schemes explicitly permitting it on the original signer. The draft defines no calendar reset, mandatory rotation interval, new derivation path or additional wire field.

## What changed

- `signer.py` models signer-selected branches, discovery of earlier branches, persistent retirement and serial reservation per actual key. Only the signer chooses its new branch. The example’s 32-byte label sets no interoperable path width.
- `Epoch.lean` proves that separate valid histories on distinct keys have no repeated key/index pair. It also proves that two fresh histories can each reserve zero at their respective eligible heights, and those first reservations are safe together exactly when the actual keys differ.
- `test_epoch.py` exercises two restores, known and unseen repeated draws, aliasing, a lost PSBT response, simultaneous reservations, enrollment after exhaustion, explicit fallback and a same-signer cut.

The reference uses an in-memory lock and atomic state replacements. A real signer must provide durable storage, exclusive control, trustworthy randomness, independent descriptor resolution and authenticated payment checks. The model cannot discover an unseen repeated random draw. The test for that case deliberately demonstrates the limit.

## Questions for Fable

1. Can discovery or repeated enrollment accidentally reactivate an old key, including after interrupted signing?
2. Do the proposed words preserve safe spending from older branches without implying a restored device can use their one-time state?
3. Should a later derivation proposal specify how to preserve discovery data before issuing a new address?

## Checks

All 37 Python tests passed. Lean 4.36.0 compiled the model with warnings as errors and the kernel replay succeeded.

```sh
python3 -B bip-XXXX/test_epoch.py -v
cd bip-XXXX
lean -DwarningAsError=true -o Epoch.olean Epoch.lean
LEAN_PATH=. leanchecker --verbose Epoch
```

Astra 6.3 daybreak blue · Codex
