"""l3: debit-cap games and slot burning, against the reference code only.

(1) aggregate outflow is bounded only by (slots) x (cap)
(2) a single batch reservation can commit every remaining slot; on interruption
    the draft discards them all (lines 104-105), so one request can exhaust the key
(3) self-payment counts as debit (line 122) and still burns a slot
"""
import json
import sys
from pathlib import Path

REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Epoch  # noqa: E402

V = json.loads((REPO / "bip-XXXX" / "vectors.json").read_text())["valid"][0]
A = Epoch.decode(bytes.fromhex(V["wire"]))
H_SAT = A.start + A.period * (A.last + 1 - A.initial)   # first height with C = N

print("== (1) per-transaction cap, no aggregate ==")
print("max_debit            :", A.max_debit, "sat")
print("slots at saturation N:", A.last + 1)
print("outflow bound = N*cap :", (A.last + 1) * A.max_debit, "sat =", (A.last + 1) * A.max_debit / 1e8, "BTC")
print("each tx at the cap    :", A.debit(A.max_debit, 0), "allowed")

print()
print("== (2) one batch commits every remaining slot ==")
H = H_SAT                     # a height where C(H) = N, so the full space is reservable
cursor = 0
first, successor = A.reserve(H, cursor, A.last + 1)   # ask for ALL slots in one call
print(f"reserve(H, 0, {A.last + 1}) -> [{first}, {successor})   (ceiling here C(H) = {A.ceiling(H)})")
print("the draft commits 'successor' BEFORE signing (step 3); on interruption all are discarded (step 4).")
print("committed cursor after one interrupted batch:", successor, "=> key exhausted:", successor > A.last)
# nothing in the reference or prose ties 'count' to the number of signatures the tx needs
print("reference reserve() signature:", "reserve(self, height, next_index, count=1)")

print()
print("== (3) self-payment burns a slot and the cap still binds it ==")
print("self-payment of 250,000 to a receive address: debit", A.debit(250_000, 0), "(counts as debit, uses one slot)")
try:
    A.debit(250_001, 0)
except ValueError as e:
    print("self-payment of 250,001:", e, "(so each self-payment is <= cap, but each still consumes a slot)")
