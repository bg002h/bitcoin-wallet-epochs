"""Lens l2, experiment 3: what a forced migration costs with hash-based signatures.

Answers the draft's own DISCUSSION.md question 3 ("witness size, fees ... for a wallet
with 1, 10 and 100 affected outputs") with the sizes of the SHRINCS text the draft pins
and of FIPS 205. Lower bound: each input is counted as 41 non-witness bytes plus a
witness holding one signature and one 48-byte public key; the script and control-block
overhead of a future output type is not counted. One input needs one signature (the
BIP 341 style digest commits to the input index).

Limits used: Bitcoin Core v30.0 MAX_STANDARD_TX_WEIGHT = 400000, WITNESS_SCALE_FACTOR = 4.
Usage: python3 -I exp3_migration_cost.py
"""
MAX_STANDARD_TX_WEIGHT = 400_000
SCALE = 4
PUBKEY = 48


def compact(n):
    return 1 if n < 253 else 3 if n <= 0xFFFF else 5


def input_weight(sig):
    non_witness = 36 + 1 + 4
    witness = 1 + compact(sig) + sig + compact(PUBKEY) + PUBKEY
    return SCALE * non_witness + witness


def tx_weight(n_inputs, sig):
    non_witness = 4 + compact(n_inputs) + 1 + (8 + 1 + 34) + 4      # version, counts, one output, locktime
    return SCALE * non_witness + 2 + n_inputs * input_weight(sig)   # 2 = segwit marker and flag


def main():
    schemes = (
        ("SHRINCS stateful, counter 0", 548),
        ("SHRINCS stateful, counter 5 (after a cut)", 628),
        ("SHRINCS stateful, balanced depth 16", 789),
        ("SHRINCS stateless (state lost)", 5777),
        ("SLH-DSA-SHA2-128s (FIPS 205)", 7856),
    )
    print("%-42s %7s %12s %10s %8s %14s" % ("signature", "inputs", "weight (WU)", "vbytes", "std txs", "fee @10 sat/vB"))
    for name, sig in schemes:
        per_tx = (MAX_STANDARD_TX_WEIGHT - tx_weight(0, sig)) // input_weight(sig)
        for n in (1, 10, 100):
            txs, left, weight = 0, n, 0
            while left:
                k = min(left, per_tx)
                weight += tx_weight(k, sig)
                left -= k
                txs += 1
            vb = -(-weight // SCALE)
            print("%-42s %7d %12d %10d %8d %14d" % (name, n, weight, vb, txs, 10 * vb))
        print("%-42s most inputs in one standard transaction: %d" % ("", per_tx))


if __name__ == "__main__":
    main()
