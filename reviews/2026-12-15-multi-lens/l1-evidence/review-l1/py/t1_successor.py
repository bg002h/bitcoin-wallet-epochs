"""Reviewer trace t1 (lens l1). Not part of the target repository.

One key, more than one registration. Uses only the reference transitions in
bip-XXXX/epoch.py (reserve, recover) and the first valid vector.

Part 1: a successor epoch that keeps the key (draft line 82) and carries a
        later start. recover() is given honest inputs and returns a cursor
        below indices that were already used.
Part 2: the three readings of draft line 82 for an intact cursor.
Part 3: two registrations with IDENTICAL schedule fields that share a key,
        with the protected bound kept per registration instead of per key.
Part 4: a key used under a mode 0 record, then covered by a mode 1 record.
Part 5: part 1 with a protected slot count instead of a protected height.
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Epoch  # noqa: E402

V = json.loads((REPO / "bip-XXXX" / "vectors.json").read_text())
A = Epoch.decode(bytes.fromhex(V["valid"][0]["wire"]))
HONEST = dict(exclusive=True, scheme_permits=True, device_lost=False)


def attempt(label, fn):
    try:
        print(f"  {label}: {fn()}")
    except ValueError as e:
        print(f"  {label}: ValueError({e})")


print("Part 1: successor epoch keeps the key, later start")
print(f"  epoch {A.epoch}: start={A.start} period={A.period} initial={A.initial} rate={A.rate} last={A.last} recovery={A.recovery}")
used = set()
first, cursor = A.reserve(904_320, 0, 34)
used |= set(range(first, cursor))
print(f"  A.reserve(904320, 0, 34) -> ({first}, {cursor}); used indices 0..33; committed cursor {cursor}")

S = replace(A, epoch=A.epoch + 1, start=904_400)
assert Epoch.decode(S.encode()) == S
print(f"  successor epoch {S.epoch}: start={S.start}, all other schedule fields unchanged; decode(encode) round-trips")
attempt("intact cursor, S.reserve(904400, 34)", lambda: S.reserve(904_400, cursor))
h = S.start
while S.ceiling(h) <= cursor:
    h += S.period
print(f"  intact cursor: first height with S.ceiling > {cursor} is {h} ({(h - S.start) // S.period} intervals after the successor's start)")

U = 904_400
print(f"  cursor lost; protected U = {U}; every admitted height (max 904320) is <= U: {904_320 <= U}")
floor = S.recover(U, **HONEST)
print(f"  S.recover({U}, exclusive=True, scheme_permits=True, device_lost=False) -> {floor}")
h2 = 904_544
first2, cursor2 = S.reserve(h2, floor)
print(f"  S.reserve({h2}, {floor}) -> ({first2}, {cursor2})")
print(f"  index {first2} already used under epoch {A.epoch}: {first2 in used}   <-- REUSE" if first2 in used else "  no reuse")

print()
print("Part 2: intact cursor 34, one more signature under the successor epoch: three readings of line 82")
for hh in (904_464, 906_000, 908_864):
    ca, cs = A.ceiling(hh), S.ceiling(hh)
    verdict = lambda c: "signs index 34" if 34 + 1 <= c else "refuses"
    print(f"  tip {hh}: old schedule C={ca}, successor schedule C={cs}: "
          f"(A) both bind, min={min(ca, cs)}: {verdict(min(ca, cs))}; "
          f"(B) successor only: {verdict(cs)}; (C) old schedule keeps governing the key: {verdict(ca)}")

G = replace(A, epoch=A.epoch + 1, initial=100)   # a successor that is more generous than the old schedule
assert Epoch.decode(G.encode()) == G
hh = 904_320
ca, cg = A.ceiling(hh), G.ceiling(hh)
print(f"  more generous successor (initial=100), tip {hh}: old C={ca}, successor C={cg}: "
      f"(A) min={min(ca, cg)}: {verdict(min(ca, cg))}; (B) successor only: {verdict(cg)}; (C) old only: {verdict(ca)}")

print()
print("Part 3: identical schedule fields, two registrations share a key, bound kept per registration")
P = A
Q = replace(A, epoch=0, policy=bytes(32))  # another pool: same five schedule fields, different descriptors
same = all(getattr(P, f) == getattr(Q, f) for f in ("start", "period", "initial", "rate", "last"))
print(f"  schedule fields equal: {same}; record identifiers differ: {P.identifier() != Q.identifier()}")
bound = {"P": 0, "Q": 0}
cursor = 0
used = set()
for name, rec, height, count in [("Q", Q, 900_000, 2), ("P", P, 904_320, 30)]:
    bound[name] = max(bound[name], height)
    first, cursor = rec.reserve(height, cursor, count)
    used |= set(range(first, cursor))
    print(f"  pool {name}: reserve({height}, {first}, {count}) -> cursor {cursor}; bound[{name}] = {bound[name]}")
print(f"  cursor lost. per-registration bounds: {bound}; per-key bound: {max(bound.values())}")
for label, u in [("per-registration bound of Q", bound["Q"]), ("per-key bound", max(bound.values()))]:
    floor = Q.recover(u, **HONEST)
    clash = sorted(i for i in used if i >= floor)
    print(f"  Q.recover({u}) [{label}] -> {floor}; used indices at or above it: {clash[:3]}{'...' if len(clash) > 3 else ''} ({len(clash)} indices)")

print()
print("Part 4: identical schedule fields; the key is used under a mode 0 record, then a mode 1 record is registered for it")
M0 = replace(A, recovery=0)
M1 = replace(A, epoch=A.epoch + 1)
print(f"  mode 0 record (epoch {M0.epoch}, recovery={M0.recovery}); mode 1 record (epoch {M1.epoch}, recovery={M1.recovery}); schedule fields equal: "
      f"{all(getattr(M0, f) == getattr(M1, f) for f in ('start', 'period', 'initial', 'rate', 'last'))}")
first, cursor = M0.reserve(904_320, 0, 34)      # step 3 requires no protected bound under a mode 0 record
used = set(range(first, cursor))
print(f"  under the mode 0 record: reserve(904320, 0, 34) -> cursor {cursor}; step 3 requires no protected bound, none is written")
print("  the mode 1 record is registered; the cursor is lost before any reservation under it")
for label, u in [("bound starts at 0, as in the Lean model's fresh state", 0),
                 ("bound initialized to the tip at registration, 904319 after a one-block reorganization", 904_319)]:
    floor = M1.recover(u, **HONEST)
    clash = sorted(i for i in used if i >= floor)
    print(f"  {label}: M1.recover({u}) -> {floor}; used indices at or above it: {len(clash)} ({clash[:2]}{'...' if len(clash) > 2 else ''})")

print()
print("Part 5: part 1 again, with a protected slot count W in place of the protected height")
W = 0
ceiling_used = A.ceiling(904_320)
W = max(W, ceiling_used)                     # protected mark first: the ceiling under which the slots are issued
first, cursor = A.reserve(904_320, 0, 34)
used = set(range(first, cursor))
print(f"  epoch {A.epoch}: mark W := max(W, C(904320)) = {W}; reserve(904320, 0, 34) -> cursor {cursor}")
print(f"  successor epoch {S.epoch} registered (start={S.start}); cursor lost; cut: cursor := W = {W}")
cursor = W
h = S.start
while S.ceiling(h) <= cursor:
    h += S.period
W = max(W, S.ceiling(h))
first, cursor = S.reserve(h, cursor)
print(f"  S.reserve({h}, {first}) -> ({first}, {cursor}); index {first} already used: {first in used}; mark W = {W}")
