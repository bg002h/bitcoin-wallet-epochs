"""l3-1: mode 1 recovery cut under a substituted or rolled-back schedule.

Uses only the draft's reference code (bip-XXXX/epoch.py) and its first vector.
The protected bound U is a bare height. The cut is C(U), and C comes from
whichever record the device holds when it recovers.
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Epoch  # noqa: E402

V = json.loads((REPO / "bip-XXXX" / "vectors.json").read_text())["valid"][0]
A = Epoch.decode(bytes.fromhex(V["wire"]))
R, C = V["receive"], V["change"]
BOUNDS = dict(exclusive=True, scheme_permits=True, device_lost=False)
H = 904_320

print("== honest history under the enrolled record A (worked example) ==")
used = []
cursor = 0
for height, count in [(900_000, 4), (902_000, 10), (H, 20)]:
    first, cursor = A.reserve(height, cursor, count)
    used.extend(range(first, cursor))
print("record A id      :", A.identifier().hex())
print("indices used     :", f"{used[0]}..{used[-1]}", "cursor", cursor)
U = H
print("protected bound U:", U, "(a bare height, as in the draft's example construction)")
print("honest cut C_A(U):", A.recover(U, **BOUNDS))

print()
print("== cursor and registration lost together; U survives ==")
cases = {
    "A1 same descriptors, period 144 -> 1440": replace(A, period=1440),
    "A2 same descriptors, start 900000 -> 904000": replace(A, start=904_000),
    "A3 same descriptors, start in the future (905000)": replace(A, start=905_000),
    "A4 older epoch 6 of the same pool, slower schedule": replace(A, epoch=6, period=1008),
}
for name, forged in cases.items():
    wire = forged.encode()
    again = Epoch.decode(wire)            # decoder accepts: check bytes are self-consistent
    # The byte bindings hold: same network, same descriptor pair, and the
    # identifier is whatever the re-enrolment stores.
    again.match(A.genesis, R, C, again.identifier())
    same_policy = again.policy == A.policy
    cut = again.recover(U, **BOUNDS)
    # first height at which the substituted record grants one more slot
    h = U
    while again.ceiling(h) <= cut:
        h += 1
    first, nxt = again.reserve(h, cut)
    reused = first in used
    print(f"{name}")
    print(f"   decodes: yes   policy field unchanged: {same_policy}   id: {again.identifier().hex()[:16]}...")
    print(f"   cut C'(U) = {cut}   next reservation at height {h} uses index {first}   REUSED: {reused}")
    print(f"   indices re-issued if the signer keeps going to its old cursor: {cut}..{used[-1]}"
          if cut <= used[-1] else "   no reuse")

print()
print("== the same U with the record it was earned under is safe ==")
print("C_A(U) =", A.recover(U, **BOUNDS), "> last used index", used[-1])
