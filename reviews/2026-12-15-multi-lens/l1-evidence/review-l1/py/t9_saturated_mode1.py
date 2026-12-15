"""Reviewer check t9 (lens l1). Not part of the target repository.

A record with recovery = 1 whose ceiling is already N at `start` (initial = N)
is accepted by the codec; its mode 1 cut can only report exhaustion.
Also: the largest ceiling any valid record can reach.
"""
import sys
from pathlib import Path

REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO / "bip-XXXX"))
from epoch import Epoch, U32, U64  # noqa: E402

HONEST = dict(exclusive=True, scheme_permits=True, device_lost=False)
r = Epoch(bytes(32), bytes(32), 0, 900_000, 144, 8, 1, 7, 0, 6, 1)
print(f"initial={r.initial} = N={r.last + 1}, recovery={r.recovery}: decode(encode) round-trips: {Epoch.decode(r.encode()) == r}")
print(f"ceiling at start: {r.ceiling(r.start)}; intact signer can reserve: {r.reserve(r.start, 0, 3)}")
for u in (r.start, r.start + 1, U32):
    try:
        print(f"recover({u}) -> {r.recover(u, **HONEST)}")
    except ValueError as e:
        print(f"recover({u}) -> ValueError({e})")
print(f"recover({r.start - 1}) -> {r.recover(r.start - 1, **HONEST)}   (bound below start: nothing was ever admitted)")

big = Epoch(bytes(32), bytes(32), 0, 0, 1, U32, U32, U64, 0, 1, 1)
top = big.ceiling(U32)
print(f"largest ceiling of any valid record (start 0, period 1, initial = rate = 2^32-1, height 2^32-1): {top} = 2^64 - 2^32: {top == 2**64 - 2**32}; below N = 2^64: {top < 2**64}")
