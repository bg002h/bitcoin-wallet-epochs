"""Port of the l3-1 evidence (a1_schedule_substitution.py) to the PR #2 reference API.

usage: python3 -B p_a1_substitution.py <repo at the PR #2 head>

Same history, same four substituted records. The cut now goes through
Epoch.recover(binding, key_id=..., network=..., ...), which reads the record
identifier and the bound U from one Binding object.

Part 1: the binding that was written at enrolment survives (what PR #2 requires).
Part 2: the binding is rebuilt after the loss around the surviving bare height
        (what PR #2 forbids; shown to make clear that the reference cannot tell
        the two apart, as its own docstring says).
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Binding, Epoch  # noqa: E402

V = json.loads((REPO / "bip-XXXX" / "vectors.json").read_text())["valid"][0]
A = Epoch.decode(bytes.fromhex(V["wire"]))
KEY = dict(key_id=b"key A", network=b"regtest")
FLAGS = dict(exclusive=True, scheme_permits=True, device_lost=False)
H = 904_320

print("== honest history under the enrolled record A (worked example), PR #2 API ==")
binding = Binding(**KEY, record_id=A.identifier(), active=True, upper_height=0)
used, cursor = [], 0
for height, count in [(900_000, 4), (902_000, 10), (H, 20)]:
    r = A.reserve(height, cursor, binding=binding, **KEY, operations=range(count))
    used.extend(range(r.first, r.successor))
    cursor, binding = r.successor, r.binding
print("record A id      :", A.identifier().hex())
print("indices used     :", f"{used[0]}..{used[-1]}", "cursor", cursor)
print("protected binding:", "record_id", binding.record_id.hex()[:16] + "...", "U", binding.upper_height)
print("honest cut       :", A.recover(binding, **KEY, **FLAGS))

cases = {
    "A1 same descriptors, period 144 -> 1440": replace(A, period=1440),
    "A2 same descriptors, start 900000 -> 904000": replace(A, start=904_000),
    "A3 same descriptors, start in the future (905000)": replace(A, start=905_000),
    "A4 older epoch 6 of the same pool, slower schedule": replace(A, epoch=6, period=1008),
}

print()
print("== part 1: cursor lost, the ORIGINAL binding survives, host presents another record ==")
refused = 0
for name, forged in cases.items():
    again = Epoch.decode(forged.encode())
    try:
        cut = again.recover(binding, **KEY, **FLAGS)
        print(f"{name}: cut {cut}  REUSED: {cut <= used[-1]}")
    except ValueError as e:
        refused += 1
        print(f"{name}: refused ({e})")
    try:
        again.reserve(H + 10_000, 0, binding=binding, **KEY, operations=(0,))
        print("   reserve under the substituted record: ACCEPTED")
    except ValueError as e:
        print(f"   reserve under the substituted record: refused ({e})")
print("refused", refused, "of", len(cases))

print()
print("== part 2: binding lost with the cursor, bare height U survives, binding is rebuilt ==")
for name, forged in cases.items():
    again = Epoch.decode(forged.encode())
    rebuilt = Binding(**KEY, record_id=again.identifier(), active=True, upper_height=binding.upper_height)
    cut = again.recover(rebuilt, **KEY, **FLAGS)
    print(f"{name}: cut {cut}  REUSED: {cut <= used[-1]}")
