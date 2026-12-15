"""Reviewer trace t2 (lens l1). Not part of the target repository.

Draft line 155: "It can store the upper end of the admitted interval in
advance, truncated to the height range."

Two readings of "truncated" for a credit interval whose upper end lies above
2^32 - 1: (a) clamp to 2^32 - 1; (b) keep the low 32 bits (what unsigned
32-bit arithmetic does silently). Uses bip-XXXX/epoch.py only.
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Epoch, U32  # noqa: E402

V = json.loads((REPO / "bip-XXXX" / "vectors.json").read_text())
A = Epoch.decode(bytes.fromhex(V["valid"][0]["wire"]))
HONEST = dict(exclusive=True, scheme_permits=True, device_lost=False)

X = replace(A, period=U32)  # one valid way to write "no further credit" (rate 0 and period 0 are rejected)
assert Epoch.decode(X.encode()) == X
H = 904_320
p = (H - X.start) // X.period
upper = X.start + (p + 1) * X.period - 1
print(f"record: start={X.start} period={X.period} initial={X.initial} rate={X.rate} last={X.last} recovery={X.recovery}; decode(encode) round-trips")
print(f"admitted height H={H}: credit interval index {p}, interval = [{X.start + p * X.period}, {upper}]")
print(f"upper end {upper} > 2^32-1 ({U32}): {upper > U32}")

first, cursor = X.reserve(H, 0, 3)
used = set(range(first, cursor))
print(f"X.reserve({H}, 0, 3) -> ({first}, {cursor}); used {sorted(used)}")
print("cursor lost; recovery with the stored 'upper end of the admitted interval':")

try:
    X.recover(upper, **HONEST)
except ValueError as e:
    print(f"  not truncated ({upper}): ValueError({e})   [fails closed]")

clamped = min(upper, U32)
floor = X.recover(clamped, **HONEST)
print(f"  reading (a) clamp  -> U={clamped}: recover -> {floor}; used indices at or above it: {sorted(i for i in used if i >= floor)}")

wrapped = upper & U32
floor = X.recover(wrapped, **HONEST)
print(f"  reading (b) low 32 bits -> U={wrapped} (below start {X.start}: {wrapped < X.start}): recover -> {floor}; "
      f"used indices at or above it: {sorted(i for i in used if i >= floor)}")
again = X.reserve(H, floor, 1)
print(f"  X.reserve({H}, {floor}, 1) -> {again}; index {again[0]} already used: {again[0] in used}   <-- REUSE")

print()
print("which schedules reach this: interval 0 ends above 2^32-1 exactly when start + period - 1 > 2^32-1")
for start, period in [(900_000, U32), (900_000, U32 - 900_000), (900_000, U32 - 899_999), (0, U32), (1, U32), (900_000, 2**31)]:
    end0 = start + period - 1
    print(f"  start={start} period={period}: interval 0 ends at {end0}: {'above' if end0 > U32 else 'within'} the 32-bit range")
