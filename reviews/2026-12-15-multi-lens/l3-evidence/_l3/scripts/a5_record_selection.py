"""l3-5: several valid records over the same descriptor pair.

The draft's own three valid vectors commit to the SAME receive/change pair
with different epoch numbers, schedules, caps and recovery modes. Each one
decodes and binds. Nothing in the text says which of them governs a signing
request once more than one has been authorized over time, or that authorizing
one retires another. The host names the record.
"""
import json
import sys
from pathlib import Path

REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Epoch  # noqa: E402

VEC = json.loads((REPO / "bip-XXXX" / "vectors.json").read_text())["valid"]
RECS = [Epoch.decode(bytes.fromhex(v["wire"])) for v in VEC]
NAMES = ["vector 0", "vector 1", "vector 2"]
H = 904_320

print("== the three valid vectors ==")
for name, v, r in zip(NAMES, VEC, RECS):
    r.match(r.genesis, v["receive"], v["change"], r.identifier())   # binds
    print(f"{name}: epoch {r.epoch}  policy {r.policy.hex()[:16]}...  max_debit {r.max_debit}  "
          f"C({H}) = {r.ceiling(H)}  N = {r.last + 1}  recovery {r.recovery}")
print("same genesis          :", len({r.genesis for r in RECS}) == 1)
print("same descriptor pair  :", len({r.policy for r in RECS}) == 1)
print("epoch numbers         :", [r.epoch for r in RECS], "(vector 0 and vector 2 are both epoch 7)")

print()
print("== one request, evaluated under each record the owner once authorized ==")
INPUTS, CHANGE = 100_000_000, 0          # 1 BTC out, no change
CURSOR, WANT = 34, 40                    # 40 more signatures at the worked-example height
for name, r in zip(NAMES, RECS):
    try:
        d = r.debit(INPUTS, CHANGE)
        debit = f"debit {d} allowed"
    except ValueError as e:
        debit = f"debit refused ({e})"
    try:
        first, nxt = r.reserve(H, CURSOR, WANT)
        res = f"reserve [{first},{nxt}) allowed"
    except ValueError as e:
        res = f"reserve refused ({e})"
    print(f"{name}: {debit:32s} {res}")

print()
print("== a 'successor' that lowers the limits does not retire its predecessor in the text ==")
loose, tight = RECS[1], RECS[0]          # epoch 0: no cap; epoch 7: cap 250,000
print(f"predecessor epoch {loose.epoch}: max_debit {loose.max_debit} (no cap)")
print(f"successor   epoch {tight.epoch}: max_debit {tight.max_debit}")
print("successor has the greater epoch number:", tight.epoch > loose.epoch)
print("request citing the predecessor after the successor was registered:",
      "debit", loose.debit(INPUTS, CHANGE), "allowed")
