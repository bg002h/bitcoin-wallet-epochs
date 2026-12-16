# Wallet Epochs for Stateful Signatures

**An unnumbered Bitcoin Applications BIP draft for discussion.** No submission to the Bitcoin BIPs repository, consensus change or production signing support is implied.

A hardware wallet signs a payment. Power fails before the wallet returns the signed PSBT. The user restores yesterday's backup. The chain shows no payment. **Which one-time key can the wallet safely use next?**

[Read the draft](bip-XXXX.md) · [Read the discussion brief](DISCUSSION.md) · [Inspect the test vectors](bip-XXXX/vectors.json)

## The proposal

A 112-byte record accompanies the wallet's public receive and change descriptors. It binds a signing allowance, a debit cap, a migration confirmation threshold and a recovery policy. The live cursor stays with the signer. The record works at the wallet layer and adds zero bytes to a Bitcoin transaction.

| Event | Wallet behavior |
|---|---|
| Power loss after a reservation | Discard allocated slots and keep the durable successor. |
| Cursor lost, device still controlled | Default to an independent safe fallback or refuse. Experimental recovery requires the original protected key and policy binding, its surviving height bound and exclusive control. |
| Keys restored into a signer that holds no state for them (erased or replaced device, keys not exposed) | The old keys sign only through the fallback. Further stateful use needs fresh keys. |
| A new year, or any date or height the wallet uses to renew | Enroll a successor with fresh keys. No date, height or epoch number resets a cursor or shows that a key is unused. |
| Fresh keys under a label the signer drew | Store the label where it survives the signer before the new keys receive anything. The seed alone does not find those outputs. |
| Key material possibly exposed (device missing, stolen or copied) | Create a new seed and track the migration of each affected output. |
| Old device signs after migration | On the accepted chain the swept inputs are already spent. The new outputs exclude the lost keys. |

The central research question is whether a signer can preserve the original binding and a coarse upper bound more reliably than its exact cursor. If they can be rolled back together, the experimental recovery mode gives no advantage. A block height or a few words on paper cannot, by themselves, prove which indices remain unused.

## Reproduce the checks

The [reference codec](bip-XXXX/epoch.py) uses only the Python standard library. Run with Python 3.10 or later from the repository root.

```sh
python3 -B bip-XXXX/test_epoch.py -v
```

The [Lean model](bip-XXXX/Epoch.lean) has no dependencies beyond Lean 4.36.0 and its standard library. Run the following command from the repository root in a disposable checkout.

```sh
cd bip-XXXX && rm -f Epoch.olean &&
lean -DwarningAsError=true -o Epoch.olean Epoch.lean &&
LEAN_PATH=. leanchecker --verbose Epoch
```

The proof establishes index ordering in a serialized model. The model's cut compares the enrolled key, network, record and status with the request. The ordering result rests on the record alone: inside one history, key and network cannot matter. Three further theorems relate two histories. With different actual keys no pair of key and index repeats. Two fresh histories both take index zero whatever their heights, so with one key that index is used twice. Whether two signers hold different keys is outside the model. The [transition examples](bip-XXXX/test_epoch.py) use a synthetic protected binding, verified input classifications and an approved signing plan. A [signer example](bip-XXXX/signer.py) keeps the per-key state in memory to show a restart and a seed restore. None of the code authenticates a node, provides protected storage, generates signatures or parses descriptors beyond their byte rules and checksum. The conventional public keys in the codec vectors are well known. **Never send funds to them.**

## Review

[Open an issue](https://github.com/bg002h/bitcoin-wallet-epochs/issues) with a proposed rule, a reproducible counterexample using synthetic data, or an alternative encoding. Please keep seed words, descriptors from real wallets, PSBTs and wallet identifiers private.

The record of the first multi-lens review, with its reports, briefs and evidence, is in [reviews/2026-12-15-multi-lens](reviews/2026-12-15-multi-lens/README.md).

Prepared by bg002h with AI assistance from Codex (Astra 6.3 daybreak blue) and Claude Code (Claude Fable 5.2). [BSD 2-Clause](LICENSE).
