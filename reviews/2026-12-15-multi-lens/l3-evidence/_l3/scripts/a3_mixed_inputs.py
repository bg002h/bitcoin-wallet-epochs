"""l3-3: one transaction, two readings of lines 116 and 122.

Line 116: "version 1 requires all inputs to belong to the registered epoch"
Line 122: "Mixed-policy transactions are outside this payment profile."

Reading A: a signer refuses a transaction that has an input outside the epoch.
Reading B: such a transaction is not an ordinary or deferred payment of this
           profile, so the profile's checks (debit, change) are not the ones
           that apply to it; the device signs it under its other rules.

The record is the draft's first vector (max_debit 250,000 sat). The debit
function is the reference one.
"""
import json
import sys
from pathlib import Path

REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Epoch  # noqa: E402

V = json.loads((REPO / "bip-XXXX" / "vectors.json").read_text())["valid"][0]
A = Epoch.decode(bytes.fromhex(V["wire"]))

TX = dict(
    inputs=[("epoch", 1_000_000_000),      # 10 BTC held under the registered epoch
            ("foreign", 1_000)],           # 1,000 sat added by the host from its own wallet
    outputs=[("attacker", 999_990_000)],   # no change
)
TX["fee"] = sum(v for _, v in TX["inputs"]) - sum(v for _, v in TX["outputs"])


def reading_a(rec, tx):
    if any(kind != "epoch" for kind, _ in tx["inputs"]):
        return "REFUSED: an input is outside the registered epoch"
    total = sum(v for _, v in tx["inputs"])
    change = sum(v for kind, v in tx["outputs"] if kind == "change")
    return f"signed, debit {rec.debit(total, change)}"


def reading_b(rec, tx):
    if any(kind != "epoch" for kind, _ in tx["inputs"]):
        own = sum(v for kind, v in tx["inputs"] if kind == "epoch")
        return (f"SIGNED outside the profile: debit check not run; "
                f"{own} sat of epoch funds leave in one transaction (cap {rec.max_debit})")
    total = sum(v for _, v in tx["inputs"])
    change = sum(v for kind, v in tx["outputs"] if kind == "change")
    return f"signed, debit {rec.debit(total, change)}"


print("transaction:", TX)
print("the same payment without the foreign input:")
try:
    print("   ", A.debit(1_000_000_000, 0))
except ValueError as e:
    print("    refused by the reference debit():", e)
print("reading A:", reading_a(A, TX))
print("reading B:", reading_b(A, TX))
